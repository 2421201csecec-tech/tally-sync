"""LIVE isolation test against your database. Run:  python -m tests.isolation
Needs in .env: CHAT_DB_URL, GATEWAY_DB_URL, TEST_MERCHANT_REAL (owner of POONAM SINGLA),
TEST_MERCHANT_OTHER (owner of Demo Traders). Every line must say PASS."""
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()
READER, GATEWAY = os.environ["CHAT_DB_URL"], os.environ["GATEWAY_DB_URL"]
REAL, OTHER = os.environ["TEST_MERCHANT_REAL"], os.environ["TEST_MERCHANT_OTHER"]
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += 0 if ok else 1
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def q(url, sql, merchant=None):
    with psycopg.connect(url, prepare_threshold=None) as c:
        with c.transaction():
            if merchant:
                c.execute("select set_config('app.merchant_id', %s, true)", (merchant,))
            return c.execute(sql).fetchall()


def blocked(url, sql, merchant=None):
    try:
        q(url, sql, merchant)
        return False
    except psycopg.Error:
        return True


names = lambda rows: sorted(r[0] for r in rows)

check("real merchant sees only POONAM SINGLA", names(q(READER, "select company from chat.companies", REAL)) == ["POONAM SINGLA"])
check("other merchant sees only Demo Traders", names(q(READER, "select company from chat.companies", OTHER)) == ["Demo Traders"])
check("real merchant cannot see test customers", q(READER, "select count(*) from chat.ledgers where ledger like 'AI_TEST%'", REAL)[0][0] == 0)
check("other merchant cannot see INCOME TAX", q(READER, "select count(*) from chat.ledgers where ledger = 'INCOME TAX'", OTHER)[0][0] == 0)
for v in ("companies", "ledgers", "stock_items", "vouchers", "voucher_lines", "receivables"):
    check(f"no badge -> chat.{v} empty", len(q(READER, f"select * from chat.{v}")) == 0)
check("real merchant: voucher_lines present", q(READER, "select count(*) from chat.voucher_lines", REAL)[0][0] > 0)
check("reader cannot read public.vouchers", blocked(READER, "select * from public.vouchers", REAL))
check("reader cannot read public.users", blocked(READER, "select * from public.users", REAL))
check("reader cannot read public.whatsapp_numbers", blocked(READER, "select * from public.whatsapp_numbers", REAL))
check("reader cannot write a view", blocked(READER, "update chat.ledgers set ledger = 'x'", REAL))
check("reader cannot insert into public", blocked(READER, "insert into public.merchants(name) values ('x')", REAL))
check("reader cannot create objects", blocked(READER, "create table chat.x(a int)", REAL))
check("gateway cannot read chat views", blocked(GATEWAY, "select * from chat.vouchers"))
check("gateway cannot read public tables", blocked(GATEWAY, "select * from public.whatsapp_numbers"))
check("gateway: unknown phone -> null", q(GATEWAY, "select chat.merchant_for_phone('+10000000000')")[0][0] is None)

from app.validator import validate, Rejected
try:
    validate("select set_config('app.merchant_id','x',true)")
    check("validator blocks badge spoofing", False)
except Rejected:
    check("validator blocks badge spoofing", True)

print("\nALL PASS" if not fails else f"\n{fails} CHECK(S) FAILED - do not go further until fixed")
raise SystemExit(1 if fails else 0)
