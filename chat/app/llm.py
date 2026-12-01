"""Layer 3/6 model wrapper. Groq's API is OpenAI-compatible; swap this file to change provider."""
import json
import time
import httpx
from . import config


class LLMError(Exception):
    pass


def chat(messages, json_mode=False, temperature=0.0, max_tokens=2000):
    if not config.GROQ_API_KEY:
        raise LLMError("GROQ_API_KEY is not set")
    body = {"model": config.GROQ_MODEL, "messages": messages,
            "temperature": temperature, "max_tokens": max_tokens}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    for attempt in range(3):
        try:
            r = httpx.post(config.GROQ_URL, json=body, timeout=60,
                           headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"})
        except httpx.HTTPError as e:
            raise LLMError(f"network error talking to the model: {type(e).__name__}")
        if r.status_code == 429:
            if attempt == 2:
                raise LLMError("rate_limited")
            try:
                wait = float(r.headers.get("retry-after", 5 * (attempt + 1)))
            except ValueError:
                wait = 5 * (attempt + 1)
            time.sleep(min(wait, 30))
            continue
        break
    if r.status_code >= 400:
        raise LLMError(f"model API error {r.status_code}: {r.text[:200]}")
    try:
        return r.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, ValueError):
        raise LLMError("unexpected model response")


def chat_json(messages, **kw):
    text = chat(messages, json_mode=True, **kw)
    try:
        return json.loads(text)
    except ValueError:
        raise LLMError("model did not return valid JSON")