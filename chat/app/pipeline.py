"""ask(phone, question): the whole product, independent of WhatsApp."""
import json
import logging
import time
from collections import defaultdict, deque
from datetime import date
from pathlib import Path

from . import config, identity, executor, llm, validator

log = logging.getLogger("chat")
NOTES = (Path(__file__).parent / "notes" / "tally_rules.md").read_text(encoding="utf-8")
EXAMPLES = json.loads((Path(__file__).parent / "notes" / "examples.json").read_text(encoding="utf-8"))

_hits = defaultdict(deque)


def _rate_ok(phone):
    now = time.time()
    q = _hits[phone]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= config.MAX_QUESTIONS_PER_HOUR:
        return False
    q.append(now)
    return True


def _is_empty(rows):
    return not rows or all(all(v is None for v in r.values()) for r in rows)


def _system_prompt(ctx):
    led = {}
    for r in ctx["ledgers"]:
        led.setdefault((r["company"], r["ledger_group"] or "(none)"), []).append(r["ledger"])
    ledger_text = "\n".join(f"- [{c}] {g}: {', '.join(names)}" for (c, g), names in led.items())
    ex = "\n".join(f"Q: {e['q']}\nA: {json.dumps({'sql': e['sql'], 'refuse': None})}" for e in EXAMPLES)
    return (
        f"{NOTES}\n\nTODAY: {date.today().isoformat()}\n"
        f"THIS OWNER'S COMPANIES: {', '.join(ctx['companies']) or '(none)'}\n"
        f"VOUCHER DATA PERIOD: {ctx['first_voucher']} to {ctx['last_voucher']} ({ctx['voucher_count']} vouchers)\n"
        f"LEDGERS BY GROUP (names you may match):\n{ledger_text or '(none)'}\n\n"
        f"EXAMPLES (generic, for style only):\n{ex}"
    )


def _fallback_text(rows):
    if not rows:
        return "No matching records found."
    lines = []
    for r in rows[:15]:
        lines.append(", ".join(f"{k}: {v}" for k, v in r.items()))
    more = f"\n(+{len(rows) - 15} more)" if len(rows) > 15 else ""
    return "\n".join(lines) + more


def _write_answer(question, sql, rows, assumption=None):
    data = rows[: config.MAX_ROWS_TO_WRITER]
    try:
        text = llm.chat(
            [
                {"role": "system", "content": (
                    "You write short WhatsApp replies for a shop owner using ONLY the data rows given. "
                    "Lead with the answer. Use the numbers exactly as given; do not calculate, estimate or invent. "
                    "Format money as Rs with Indian digit grouping when natural. Max 6 short lines. "
                    "If rows are empty, say no matching records were found for that question and mention the "
                    "period may not be in the synced data. Never mention SQL, databases or views. "
                    "If an assumption is given, end with one short line stating it. Reply in the language of the question.")},
                {"role": "user", "content": json.dumps(
                    {"question": question, "rows": data, "total_rows": len(rows), "assumption": assumption}, default=str)},
            ],
            max_tokens=350,
        )
        return text.strip()
    except llm.LLMError:
        return _fallback_text(rows)


def ask(phone: str, question: str, debug: bool = False) -> dict:
    """Returns {"answer": str, "status": ..., plus sql/rows when debug}."""
    question = (question or "").strip()[: config.MAX_QUESTION_CHARS]
    out = {"status": "error", "answer": "Sorry, something went wrong. Please try again."}
    if not question:
        out.update(status="empty", answer="Please type your question.")
        return out

    merchant = identity.merchant_for_phone(phone)
    if not merchant:
        out.update(status="unknown_number", answer="This number is not registered. Please sign up on the website first.")
        return out
    if not _rate_ok(identity.normalize_phone(phone)):
        out.update(status="rate_limited", answer="You have asked many questions in the last hour. Please try again later.")
        return out

    try:
        ctx = executor.prompt_context(merchant)
        if not ctx["companies"]:
            out.update(status="no_data", answer="No company data has been synced yet.")
            return out
        messages = [{"role": "system", "content": _system_prompt(ctx)},
                    {"role": "user", "content": question}]

        sql = rows = assumption = None
        last_err = None
        fallback = None
        for attempt in range(2):
            plan = llm.chat_json(messages)
            if plan.get("refuse") or not plan.get("sql"):
                out.update(status="refused", answer=str(plan.get("refuse") or "I can't answer that from your accounts data."))
                return out
            try:
                sql = validator.validate(plan["sql"])
                rows = executor.run_sql(merchant, sql)
                assumption = plan.get("assumption")
                if attempt == 0 and _is_empty(rows):
                    fallback = (sql, rows, assumption)
                    last_err = ("The query returned no data. Check whether you filtered too narrowly "
                                "(voucher_type, exact ledger name, dates) and try a broader query. "
                                "If the data really is empty, return the same query")
                else:
                    last_err = None
                    break
            except validator.Rejected as e:
                last_err = f"Rejected: {e}"
                log.warning("validator rejected sql: %s | %s", e, plan.get("sql"))
            except Exception as e:  # database error (wrong column, timeout...)
                last_err = f"Database error: {str(e)[:200]}"
                log.warning("sql failed: %s | %s", e, plan.get("sql"))
            messages += [{"role": "assistant", "content": json.dumps(plan)},
                         {"role": "user", "content": f"That failed. {last_err}. Fix it and answer again in the same JSON format."}]
        if last_err and fallback:
            sql, rows, assumption = fallback
            last_err = None
        if last_err:
            out.update(status="sql_failed", answer="I couldn't work that out. Try asking in a simpler way, for example with a ledger name and a month.")
            return out

        out = {"status": "ok", "answer": _write_answer(question, sql, rows, assumption)}
        if debug:
            out.update(sql=sql, rows=rows)
        return out
    except llm.LLMError as e:
        log.error("llm error: %s", e)
        msg = "I'm busy right now, please try again in a minute." if str(e) == "rate_limited" else out["answer"]
        out.update(status="llm_error", answer=msg)
        return out
    except Exception:
        log.exception("ask failed")
        return out
