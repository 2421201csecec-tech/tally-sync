"""Twilio WhatsApp (sandbox or production): signature check and sending."""
import base64
import hashlib
import hmac
import logging
import httpx
from . import config

log = logging.getLogger("chat")
WEBHOOK_PATH = "/twilio/webhook"


def signature_ok(params: dict, header: str | None) -> bool:
    """Twilio signs: full public URL + each POST param (sorted by name) as name+value, HMAC-SHA1 with the auth token."""
    if not (config.TWILIO_AUTH_TOKEN and config.PUBLIC_BASE_URL and header):
        return False
    data = config.PUBLIC_BASE_URL.rstrip("/") + WEBHOOK_PATH
    for k in sorted(params):
        data += k + params[k]
    expected = base64.b64encode(
        hmac.new(config.TWILIO_AUTH_TOKEN.encode(), data.encode("utf-8"), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(expected, header)


def send_text(to: str, text: str):
    """to looks like 'whatsapp:+91...'."""
    if not (config.TWILIO_ACCOUNT_SID and config.TWILIO_AUTH_TOKEN):
        return
    url = f"https://api.twilio.com/2010-04-01/Accounts/{config.TWILIO_ACCOUNT_SID}/Messages.json"
    r = httpx.post(url, timeout=20, auth=(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN),
                   data={"From": config.TWILIO_WHATSAPP_FROM, "To": to, "Body": text[:1500]})
    if r.status_code >= 400:
        log.error("twilio send failed %s: %s", r.status_code, r.text[:300])
