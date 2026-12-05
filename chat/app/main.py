import hmac
import json
import logging
from collections import OrderedDict
from urllib.parse import parse_qsl

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel

from . import config, pipeline, twilio_wa, whatsapp

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("chat")
app = FastAPI(title="Tally chat service", docs_url=None, redoc_url=None)

_seen = OrderedDict()  # WhatsApp retries webhooks; remember message ids


def _first_time(msg_id):
    if not msg_id or msg_id in _seen:
        return False
    _seen[msg_id] = True
    while len(_seen) > 2000:
        _seen.popitem(last=False)
    return True


@app.get("/health")
def health():
    return {"ok": True}


class AskBody(BaseModel):
    phone: str
    question: str


@app.post("/ask")
def ask(body: AskBody, x_admin_key: str | None = Header(default=None)):
    """Dev/test endpoint. Disabled unless ADMIN_API_KEY is set."""
    if not config.ADMIN_API_KEY or not x_admin_key or not hmac.compare_digest(x_admin_key, config.ADMIN_API_KEY):
        raise HTTPException(status_code=404)
    return pipeline.ask(body.phone, body.question, debug=True)


@app.get("/webhook")
def verify(mode: str = Query(None, alias="hub.mode"), token: str = Query(None, alias="hub.verify_token"),
           challenge: str = Query(None, alias="hub.challenge")):
    if (mode == "subscribe" and config.WHATSAPP_VERIFY_TOKEN and token
            and hmac.compare_digest(token, config.WHATSAPP_VERIFY_TOKEN)):
        return PlainTextResponse(challenge or "")
    raise HTTPException(status_code=403)


def _handle(from_digits, text):
    try:
        res = pipeline.ask(from_digits, text)
        whatsapp.send_text(from_digits, res["answer"])
    except Exception:
        log.exception("handling whatsapp message failed")


@app.post("/webhook")
async def incoming(request: Request, background: BackgroundTasks,
                   x_hub_signature_256: str | None = Header(default=None)):
    raw = await request.body()
    if not whatsapp.signature_ok(raw, x_hub_signature_256):
        raise HTTPException(status_code=403)
    try:
        payload = json.loads(raw)
    except ValueError:
        return {"ok": True}
    for msg_id, sender, text in whatsapp.extract_text_messages(payload):
        if sender and _first_time(msg_id):
            background.add_task(_handle, sender, text)
    return {"ok": True}  # reply 200 immediately; the answer is sent in the background


def _handle_twilio(sender, text):
    try:
        res = pipeline.ask(sender[len("whatsapp:"):], text)
        twilio_wa.send_text(sender, res["answer"])
    except Exception:
        log.exception("handling twilio message failed")


@app.post("/twilio/webhook")
async def twilio_incoming(request: Request, background: BackgroundTasks,
                          x_twilio_signature: str | None = Header(default=None)):
    raw = await request.body()
    params = dict(parse_qsl(raw.decode("utf-8", "replace"), keep_blank_values=True))
    if not twilio_wa.signature_ok(params, x_twilio_signature):
        raise HTTPException(status_code=403)
    sender, text = params.get("From", ""), params.get("Body", "").strip()
    if (sender.startswith("whatsapp:") and text and not text.lower().startswith("join ")
            and _first_time(params.get("MessageSid"))):
        background.add_task(_handle_twilio, sender, text)
    return Response(content="<Response></Response>", media_type="text/xml")
