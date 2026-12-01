"""Layer 4: plain-Python check that LLM-written SQL is one harmless SELECT on chat.* views.

This is NOT the only protection. The database role (chat_reader) is read-only and can see only
the chat schema. This validator exists mainly because that role may still call set_config(),
which could change the merchant badge (app.merchant_id), so it must never reach the database.
"""

import re
import sqlglot
from sqlglot import exp

ALLOWED_SCHEMA = "chat"
ALLOWED_VIEWS = {"companies", "ledgers", "stock_items", "vouchers", "voucher_lines", "receivables"}

# Anonymous (unrecognised-by-sqlglot) functions we still allow.
SAFE_FUNCTIONS = {
    "date_trunc", "to_char", "age", "coalesce", "nullif", "greatest", "least",
    "round", "abs", "lower", "upper", "trim", "initcap", "length", "replace", "split_part",
    "extract", "date_part", "make_date", "ceil", "floor", "sign", "left", "right", "substr", "substring",
}

FORBIDDEN_TEXT = re.compile(
    r"(set_config|current_setting|app\.merchant_id|pg_|information_schema|\bdblink\b|\blo_\w+|"
    r"\bcopy\b|\bexecute\b|\bprepare\b|\bset\s+(local\s+|session\s+)?role\b)",
    re.IGNORECASE,
)


class Rejected(Exception):
    pass


def validate(sql: str) -> str:
    """Return a cleaned, single SELECT statement or raise Rejected."""
    if not sql or not sql.strip():
        raise Rejected("empty query")
    if len(sql) > 4000:
        raise Rejected("query too long")
    if "--" in sql or "/*" in sql:
        raise Rejected("comments are not allowed")
    if FORBIDDEN_TEXT.search(sql):
        raise Rejected("query uses a forbidden name or function")

    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.SqlglotError as e:
        raise Rejected(f"cannot parse query: {str(e)[:150]}")
    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise Rejected("exactly one statement is allowed")
    tree = statements[0]

    if not isinstance(tree, (exp.Select, exp.Union, exp.With)) and not tree.find(exp.Select):
        raise Rejected("only SELECT is allowed")
    if isinstance(tree, (exp.Insert, exp.Update, exp.Delete, exp.Create, exp.Drop, exp.Command, exp.Alter)):
        raise Rejected("only SELECT is allowed")
    if tree.find(exp.Insert, exp.Update, exp.Delete, exp.Create, exp.Drop, exp.Command, exp.Alter,
                 exp.Into, exp.Lock, exp.Set):
        raise Rejected("only plain SELECT is allowed")

    cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}

    for t in tree.find_all(exp.Table):
        if not isinstance(t.this, exp.Identifier):
            raise Rejected("table functions are not allowed")
        name = t.name.lower()
        schema = (t.db or "").lower()
        if t.catalog:
            raise Rejected("catalog-qualified tables are not allowed")
        if schema:
            if schema != ALLOWED_SCHEMA or name not in ALLOWED_VIEWS:
                raise Rejected(f"table {schema}.{name} is not allowed")
        elif name not in cte_names:
            raise Rejected(f"use chat.{name} with the schema prefix")

    for f in tree.find_all(exp.Anonymous):
        if str(f.this).lower() not in SAFE_FUNCTIONS:
            raise Rejected(f"function {f.this} is not allowed")

    return tree.sql(dialect="postgres")


def wrap_limit(sql: str, max_rows: int) -> str:
    return f"SELECT * FROM (\n{sql}\n) AS q LIMIT {int(max_rows)}"
