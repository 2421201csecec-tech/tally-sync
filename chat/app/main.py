import hmac
import json
import logging
from collections import OrderedDict

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from . import config, pipeline, whatsapp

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
