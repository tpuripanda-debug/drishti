#!/usr/bin/env python3
"""Runs the pre-registered eval set through the orchestrator and scores it.
Never edit questions.json to make this pass; fix the engine."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))
from app.orchestrator import Orchestrator  # noqa: E402

DB = os.environ.get("DRISHTI_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "drishti-seed-v1.db"))


def gold_value(item):
    import sqlite3
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        return con.execute(item["gold_sql"]).fetchone()[0]
    finally:
        con.close()


def score(item, trace):
    check = item["check"]
    if check == "expect_error":
        return trace["error"] is not None and not trace["rows"]
    if trace["error"]:
        return False
    # gold_sql beats the shape check: the returned VALUE must match hand-written SQL
    if "gold_sql" in item:
        gold = gold_value(item)
        if len(trace["rows"]) == 1 and len(trace["rows"][0]) == 1:
            return trace["rows"][0][0] == gold
        return len(trace["rows"]) == gold  # list-style answers must match gold count
    if check == "nonempty":
        return len(trace["rows"]) > 0
    if check == "single_number":
        return (len(trace["rows"]) == 1 and len(trace["rows"][0]) == 1
                and isinstance(trace["rows"][0][0], (int, float)))
    if check == "contains_col":
        return item["col"] in trace["columns"] and len(trace["rows"]) > 0
    return False


def main():
    items = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions.json")))["questions"]
    orch = Orchestrator(DB)
    passed, latencies, results = 0, [], []
    for item in items:
        t0 = time.time()
        trace = orch.ask(item["q"])
        ms = (time.time() - t0) * 1000
        latencies.append(ms)
        ok = score(item, trace)
        passed += ok
        results.append({"id": item["id"], "ok": ok, "path": trace["path"], "ms": round(ms, 1),
                        "q": item["q"], "error": trace["error"]})
        print(f"[{item['id']:02d}] {'PASS' if ok else 'FAIL'}  {ms:7.1f}ms  {trace['path'] or '-':16s} {item['q'][:60]}")
    latencies.sort()
    p95 = latencies[int(len(latencies) * 0.95) - 1]
    print(f"\naccuracy: {passed}/{len(items)} ({100 * passed / len(items):.0f}%)   p50: {latencies[len(latencies)//2]:.0f}ms   p95: {p95:.0f}ms")
    json.dump({"passed": passed, "total": len(items), "p95_ms": round(p95, 1), "results": results},
              open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "last_run.json"), "w"), indent=2)
    sys.exit(0 if passed == len(items) else 1)


if __name__ == "__main__":
    main()
