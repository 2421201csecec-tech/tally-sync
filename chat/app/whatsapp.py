"""WhatsApp Cloud API helpers: signature check, message parsing, sending."""
import hashlib
import hmac
import logging
import httpx
from . import config

log = logging.getLogger("chat")


def signature_ok(raw_body: bytes, header: str | None) -> bool:
    if not config.WHATSAPP_APP_SECRET:
        return False  # refuse to accept webhooks until the app secret is configured
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(config.WHATSAPP_APP_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header[7:])


def extract_text_messages(payload: dict):
    """Yield (message_id, from_number_digits, text) for each text message."""
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for m in change.get("value", {}).get("messages", []) or []:
                if m.get("type") == "text":
                    yield m.get("id"), m.get("from"), (m.get("text") or {}).get("body", "")


def send_text(to_digits: str, text: str):
    if not (config.WHATSAPP_ACCESS_TOKEN and config.WHATSAPP_PHONE_NUMBER_ID):
        return
    url = f"https://graph.facebook.com/{config.GRAPH_API_VERSION}/{config.WHATSAPP_PHONE_NUMBER_ID}/messages"
    r = httpx.post(url, timeout=20,
                   headers={"Authorization": f"Bearer {config.WHATSAPP_ACCESS_TOKEN}"},
                   json={"messaging_product": "whatsapp", "to": to_digits, "type": "text",
                         "text": {"body": text[:4000]}})
    if r.status_code >= 400:
        log.error("whatsapp send failed %s: %s", r.status_code, r.text[:300])
