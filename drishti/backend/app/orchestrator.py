"""The engine: decompose -> ground -> generate -> verify -> execute -> cite.
Every answer carries its evidence: the SQL that ran, the rows it saw, the path taken.
If the pipeline cannot answer safely it says so; it never invents."""
import datetime
import sqlite3

from .llm import QuickMLClient, rails
from .schema_card import SCHEMA_CARD, FEW_SHOTS
from .verifier import verify, VerificationError

MAX_REPAIRS = 2


class Orchestrator:
    def __init__(self, db_path):
        self.db_path = db_path
        self.llm = QuickMLClient()

    def _con(self):
        con = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        return con

    def _prompt(self, question, history):
        shots = "\n\n".join(f"Q: {q}\nSQL: {s}" for q, s in FEW_SHOTS)
        ctx = ""
        if history:
            turns = "\n".join(f"- {h['question']}" for h in history[-3:])
            ctx = f"\nEarlier questions in this conversation (resolve pronouns/follow-ups against them):\n{turns}\n"
        card = SCHEMA_CARD.format(today=datetime.date.today().isoformat())
        return f"{card}\n{shots}\n{ctx}\nQ: {question}\nSQL:"

    def ask(self, question, history=None):
        trace = {"question": question, "path": None, "sql": None, "repairs": [],
                 "rows": [], "columns": [], "answer": None, "error": None}
        con = self._con()
        try:
            # 1) deterministic rails first: exact, fast, zero-hallucination
            (railed, params), rail_name = rails(question)
            if railed:
                try:
                    sql = verify(railed, con, params)
                    trace.update(path=f"rail:{rail_name}", sql=sql)
                    return self._execute(con, sql, params, trace)
                except VerificationError as e:  # a rail should never fail; fall through if it does
                    trace["repairs"].append(f"rail rejected: {e.reason}")

            # 2) LLM generation with repair loop
            if not self.llm.configured:
                trace["error"] = ("cannot answer from templates and the LLM endpoint is not "
                                  "configured; refusing to guess")
                return trace
            prompt = self._prompt(question, history)
            attempt_prompt = prompt
            for attempt in range(1 + MAX_REPAIRS):
                raw = self.llm.complete(attempt_prompt)
                try:
                    sql = verify(raw, con)
                    trace.update(path=f"llm:attempt{attempt + 1}", sql=sql)
                    return self._execute(con, sql, [], trace)
                except VerificationError as e:
                    trace["repairs"].append(f"attempt {attempt + 1}: {e.reason}")
                    attempt_prompt = (f"{prompt}\nYour previous SQL was rejected: {e.reason}.\n"
                                      f"Previous SQL: {raw}\nCorrected SQL:")
            trace["error"] = "could not produce a verifiable query after repairs; refusing to guess"
            return trace
        finally:
            con.close()

    def _execute(self, con, sql, params, trace):
        cur = con.execute(sql, params)
        rows = cur.fetchall()
        trace["columns"] = [c[0] for c in cur.description]
        trace["rows"] = [list(r) for r in rows[:200]]
        trace["answer"] = self._compose(trace)
        return trace

    def _compose(self, trace):
        """Deterministic answer composition from returned rows only."""
        cols, rows = trace["columns"], trace["rows"]
        if not rows:
            return "No matching records found."
        if len(rows) == 1 and len(cols) == 1:
            return f"{cols[0].replace('_', ' ')}: {rows[0][0]}"
        if len(rows) <= 10:
            lines = [", ".join(f"{c}={v}" for c, v in zip(cols, r)) for r in rows]
            return f"{len(rows)} result(s):\n" + "\n".join(lines)
        return f"{len(rows)} records returned (see table)."
