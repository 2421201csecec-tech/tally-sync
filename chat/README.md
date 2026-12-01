# Tally chat service

Merchant asks a question (WhatsApp later) -> number lookup -> Groq writes SQL -> validator -> read-only DB role with the
merchant badge -> short reply. Separate service: it holds only the two restricted DB roles, never the main DATABASE_URL.

```
app/main.py        FastAPI: /health, /ask (dev, needs ADMIN_API_KEY), /webhook (WhatsApp)
app/pipeline.py    ask(phone, question): the whole product
app/identity.py    phone -> merchant (chat_gateway role)
app/validator.py   single SELECT, chat.* views only, no set_config / pg_* / comments
app/executor.py    chat_reader role, read-only transaction, badge via set_config(..., true), row cap
app/llm.py         Groq wrapper (swap this file to change provider)
app/notes/         Tally rules + generic examples (these go into the prompt: keep merchant-specific names OUT)
tests/             test_validator (offline), isolation (live DB), question_set (live DB + Groq)
scripts/ask_cli.py ask from the terminal
```

## Run locally (Arch)
```
cd chat
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env        # then edit .env yourself
```
Order of tests, stop at the first failure:
```
pytest -q                                   # 1. offline validator tests
python -m tests.isolation                   # 2. live: every line must say PASS
python -m scripts.ask_cli +91XXXXXXXXXX "total payments in March 2017"
python -m tests.question_set                # 3. 15 questions with expected answers
uvicorn app.main:app --reload               # 4. server on :8000
```
For `tests.isolation` set TEST_MERCHANT_REAL (UUID of merchant "Himanshu") and TEST_MERCHANT_OTHER (UUID of "try").
For `question_set` set TEST_PHONE_REAL to the number you inserted into public.whatsapp_numbers (verified_at must be set).

## Deploy on Render (second Web Service, same repo)
Root Directory `chat`, Runtime Docker (uses chat/Dockerfile). Add the env vars from .env.example in Render's dashboard.
Leave ADMIN_API_KEY empty in production so /ask is disabled. Use the Supabase pooler URLs.
Free instances sleep after ~15 min idle; first message after a sleep can be slow, and Meta retries (the service dedupes by message id).

## WhatsApp webhook (last step)
Callback URL: https://<service>.onrender.com/webhook, verify token = WHATSAPP_VERIFY_TOKEN. The app secret (WHATSAPP_APP_SECRET)
must be set or every POST is rejected. GRAPH_API_VERSION is a setting; check Meta's current version.

## Known limits
- "Total expenses / profit" are refused on purpose until the agent syncs Tally's group tree.
- TallyPrime vouchers synced before the agent 0.2.4 fix have doubled ledger lines (e.g. Demo Traders sale).
- Prompts contain the merchant's ledger names and result rows and go to Groq. Check Groq's retention terms.
- Free Groq tier is rate limited; the service answers "busy" on HTTP 429 and falls back to plain rows if the writer call fails.
- The DB role may still call set_config (spoof the badge). Only validator.py stops that. Do not bypass it.
