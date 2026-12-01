"""Layer 5: run validated SQL as chat_reader, in a read-only transaction, with the merchant badge set.
The badge is set with set_config(..., is_local=true) so it vanishes at the end of the transaction
and can never leak to another request on a pooled connection."""
import datetime
import decimal
import uuid
import psycopg
from psycopg.rows import dict_row
from . import config
from .validator import wrap_limit


def _jsonable(v):
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    return v


def run_sql(merchant_id: str, sql: str, max_rows: int | None = None):
    """Run already-validated SQL for one merchant. Returns list of dict rows."""
    uuid.UUID(merchant_id)  # refuses anything that is not a real UUID
    final_sql = wrap_limit(sql, max_rows or config.MAX_ROWS)
    with psycopg.connect(config.CHAT_DB_URL, prepare_threshold=None, connect_timeout=10,
                         row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("select set_config('app.merchant_id', %s, true)", (merchant_id,))
            cur = conn.execute(final_sql)
            rows = cur.fetchall()
    return [{k: _jsonable(v) for k, v in r.items()} for r in rows]


def prompt_context(merchant_id: str):
    """Companies, data period and ledger names for THIS merchant only (goes into the prompt)."""
    uuid.UUID(merchant_id)
    with psycopg.connect(config.CHAT_DB_URL, prepare_threshold=None, connect_timeout=10,
                         row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("select set_config('app.merchant_id', %s, true)", (merchant_id,))
            companies = [r["company"] for r in conn.execute("select company from chat.companies order by 1")]
            period = conn.execute(
                "select min(date) as first, max(date) as last, count(*) as n from chat.vouchers"
            ).fetchone()
            ledgers = conn.execute(
                "select company, ledger, ledger_group from chat.ledgers order by company, ledger_group, ledger limit %s",
                (config.MAX_LEDGERS_IN_PROMPT,),
            ).fetchall()
    return {
        "companies": companies,
        "first_voucher": period["first"].isoformat() if period["first"] else None,
        "last_voucher": period["last"].isoformat() if period["last"] else None,
        "voucher_count": period["n"],
        "ledgers": ledgers,
    }
