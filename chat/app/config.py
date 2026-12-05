"""All settings come from environment variables (.env locally, Render env vars in production)."""
import os
from dotenv import load_dotenv

load_dotenv()


def _int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


CHAT_DB_URL = os.environ.get("CHAT_DB_URL", "")
GATEWAY_DB_URL = os.environ.get("GATEWAY_DB_URL", "")

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY", "")

WHATSAPP_VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
WHATSAPP_ACCESS_TOKEN = os.environ.get("WHATSAPP_ACCESS_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_APP_SECRET = os.environ.get("WHATSAPP_APP_SECRET", "")
GRAPH_API_VERSION = os.environ.get("GRAPH_API_VERSION", "v21.0")

MAX_QUESTIONS_PER_HOUR = _int("MAX_QUESTIONS_PER_HOUR", 30)
MAX_ROWS = _int("MAX_ROWS", 200)
MAX_QUESTION_CHARS = 500
MAX_LEDGERS_IN_PROMPT = 300
MAX_ROWS_TO_WRITER = 40

TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.environ.get("TWILIO_WHATSAPP_FROM") or "whatsapp:+14155238886"
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "")  # e.g. https://xxxx.trycloudflare.com (no trailing slash)
