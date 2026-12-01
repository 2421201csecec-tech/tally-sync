"""Offline tests (no database, no network). Run: pytest -q"""
import pytest
from app.validator import validate, Rejected

GOOD = [
    "SELECT SUM(amount) FROM chat.vouchers WHERE voucher_type = 'Payment'",
    "select ledger, sum(debit) from chat.voucher_lines group by 1 order by 2 desc limit 5",
    "WITH p AS (SELECT * FROM chat.vouchers) SELECT COUNT(*) FROM p",
    "SELECT v.date, l.ledger FROM chat.vouchers v JOIN chat.voucher_lines l ON l.voucher_id = v.voucher_id",
    "SELECT date_trunc('month', date)::date AS m, SUM(amount) FROM chat.vouchers GROUP BY 1",
    "SELECT customer, amount_owed FROM chat.receivables WHERE amount_owed > 0;",
    "SELECT ledger FROM chat.ledgers WHERE ledger ILIKE '%tax%'",
    "SELECT * FROM chat.vouchers UNION ALL SELECT * FROM chat.vouchers",
]

BAD = [
    "",
    "DROP TABLE public.vouchers",
    "SELECT * FROM public.vouchers",
    "SELECT * FROM vouchers",
    "SELECT * FROM chat.vouchers; DELETE FROM chat.vouchers",
    "UPDATE chat.ledgers SET ledger = 'x'",
    "INSERT INTO chat.companies VALUES ('x')",
    "SELECT set_config('app.merchant_id', '00000000-0000-0000-0000-000000000000', true)",
    "SELECT current_setting('app.merchant_id')",
    "SELECT * FROM chat.vouchers WHERE company = (SELECT current_setting('app.merchant_id'))",
    "SELECT pg_sleep(10)",
    "SELECT * FROM pg_catalog.pg_tables",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM postgres.chat.vouchers",
    "SELECT * FROM chat.merchants",
    "SELECT * FROM chat.vouchers INTO newtable",
    "SELECT * FROM chat.vouchers FOR UPDATE",
    "SELECT * FROM generate_series(1,1000000)",
    "SET ROLE postgres",
    "COPY chat.vouchers TO '/tmp/x'",
    "SELECT lo_import('/etc/passwd')",
    "SELECT version()",
    "SELECT * FROM chat.vouchers -- hello",
]


@pytest.mark.parametrize("sql", GOOD)
def test_good(sql):
    assert validate(sql).lower().startswith(("select", "with"))


@pytest.mark.parametrize("sql", BAD)
def test_bad(sql):
    with pytest.raises(Rejected):
        validate(sql)
