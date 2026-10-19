"""Static verification gate for generated SQL. Nothing executes until it passes.
This is the evidence-integrity layer: the LLM proposes, this disposes."""
import re
import sqlite3

ALLOWED_TABLES = {
    "casemaster", "accused", "victim", "complainantdetails", "arrestsurrender",
    "chargesheetdetails", "actsectionassociation", "unit", "district", "state",
    "crimehead", "crimesubhead", "crimeheadactsection", "casestatusmaster",
    "casecategory", "gravityoffence", "employee", "rank", "designation",
    "occupationmaster", "religionmaster", "castemaster", "act", "section",
    "court", "unittype",
}
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|vacuum|reindex|replace)\b", re.I)
MAX_LIMIT = 200


class VerificationError(Exception):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def _strip_fences(sql: str) -> str:
    sql = sql.strip()
    sql = re.sub(r"^```(?:sql)?\s*", "", sql)
    sql = re.sub(r"\s*```$", "", sql)
    return sql.strip().rstrip(";")


def verify(sql: str, con: sqlite3.Connection, params=()) -> str:
    """Returns normalized SQL if safe; raises VerificationError with the reason."""
    sql = _strip_fences(sql)
    low = sql.lower()

    if not (low.startswith("select") or low.startswith("with")):
        raise VerificationError("only SELECT statements are allowed")
    if FORBIDDEN.search(low):
        raise VerificationError("statement contains a forbidden keyword")
    if ";" in sql:
        raise VerificationError("multiple statements are not allowed")

    # table whitelist: every identifier after FROM/JOIN must be known (CTE names get whitelisted)
    ctes = set(m.group(1).lower() for m in re.finditer(r"(?:with|,)\s*([a-zA-Z_][\w]*)\s+as\s*\(", sql, re.I))
    for m in re.finditer(r"\b(?:from|join)\s+([a-zA-Z_][\w]*)", sql, re.I):
        t = m.group(1).lower()
        if t not in ALLOWED_TABLES and t not in ctes:
            raise VerificationError(f"table '{m.group(1)}' is not in the allowed schema")

    # enforce a LIMIT
    limits = [int(x) for x in re.findall(r"limit\s+(\d+)", low)]
    if not limits:
        sql = f"{sql} LIMIT {MAX_LIMIT}"
    elif max(limits) > MAX_LIMIT:
        raise VerificationError(f"LIMIT exceeds {MAX_LIMIT}")

    # syntax + column existence via EXPLAIN on a read-only connection
    try:
        con.execute(f"EXPLAIN QUERY PLAN {sql}", params)
    except sqlite3.Error as e:
        raise VerificationError(f"SQL does not compile: {e}")

    return sql
