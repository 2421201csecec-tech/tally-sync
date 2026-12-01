"""Layer 2: phone number -> merchant id, using the restricted chat_gateway role.
chat_gateway can only call chat.merchant_for_phone(); it cannot read any table."""
import re
import psycopg
from . import config

E164 = re.compile(r"^\+[1-9][0-9]{7,14}$")


def normalize_phone(raw: str) -> str:
    raw = (raw or "").strip().replace(" ", "").replace("-", "")
    if not raw.startswith("+"):
        raw = "+" + raw  # WhatsApp sends digits without the plus
    return raw


def merchant_for_phone(phone: str):
    phone = normalize_phone(phone)
    if not E164.match(phone):
        return None
    with psycopg.connect(config.GATEWAY_DB_URL, prepare_threshold=None, connect_timeout=10) as conn:
        row = conn.execute("select chat.merchant_for_phone(%s)", (phone,)).fetchone()
    return str(row[0]) if row and row[0] else None
