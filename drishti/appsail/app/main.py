"""Drishti API. FastAPI app served locally in dev and via Catalyst AppSail in prod."""
import os
import sqlite3

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from pydantic import BaseModel

from .orchestrator import Orchestrator

DB_PATH = os.environ.get(
    "DRISHTI_DB",
    os.path.join(os.path.dirname(__file__), "..", "..", "data", "drishti-seed-v1.db"))

app = FastAPI(title="Drishti API", version="0.1.0")
# In production the Catalyst API Gateway already injects the CORS headers (it echoes
# the caller origin + allow-credentials). Adding allow_origins=["*"] here too produced
# TWO Access-Control-Allow-Origin values on every response, which browsers reject as
# invalid, so every fetch failed. Only add app-level CORS for local dev, where there
# is no gateway in front. Set DRISHTI_LOCAL=1 to enable it.
if os.environ.get("DRISHTI_LOCAL"):
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
orch = Orchestrator(DB_PATH)


def q(sql, params=()):
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cur = con.execute(sql, params)
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()


class ChatIn(BaseModel):
    question: str
    history: list = []


@app.get("/")
def root():
    return {
        "service": "Drishti API",
        "description": "Conversational crime intelligence over the KSP FIR database (synthetic data)",
        "endpoints": ["/api/health", "/api/chat (POST)", "/api/analytics/hotspots",
                      "/api/analytics/trends", "/api/graph/network?name=", "/api/lookups", "/docs"],
    }


@app.get("/api/health")
def health():
    n = q("SELECT COUNT(*) AS n FROM CaseMaster")[0]["n"]
    return {"status": "ok", "cases": n}


@app.post("/api/chat")
def chat(inp: ChatIn):
    return orch.ask(inp.question, inp.history)


@app.get("/api/analytics/hotspots")
def hotspots(subhead: Optional[int] = None, days: int = 365, grid: float = 0.02):
    wc, params = ["c.CrimeRegisteredDate >= DATE('2026-07-15', ?)"], [f"-{days} days"]
    if subhead:
        wc.append("c.CrimeMinorHeadID = ?"); params.append(subhead)
    return q(f"""
        SELECT ROUND(latitude/{grid})*{grid} AS lat, ROUND(longitude/{grid})*{grid} AS lon,
               COUNT(*) AS cases, s.CrimeHeadName AS top_crime
        FROM CaseMaster c JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID
        WHERE {' AND '.join(wc)}
        GROUP BY lat, lon HAVING cases >= 5 ORDER BY cases DESC LIMIT 400""", params)


@app.get("/api/analytics/trends")
def trends(subhead: Optional[int] = None, district: Optional[int] = None):
    wc, params = ["1=1"], []
    if subhead:
        wc.append("c.CrimeMinorHeadID = ?"); params.append(subhead)
    if district:
        wc.append("u.DistrictID = ?"); params.append(district)
    return q(f"""
        SELECT STRFTIME('%Y-%m', c.CrimeRegisteredDate) AS month, s.CrimeHeadName AS crime,
               COUNT(*) AS cases
        FROM CaseMaster c JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID
        JOIN Unit u ON c.PoliceStationID=u.UnitID
        WHERE {' AND '.join(wc)}
        GROUP BY month, crime ORDER BY month LIMIT 3000""", params)


@app.get("/api/graph/network")
def network(name: str, depth: int = 1):
    """Co-accused network around a person (name-based entity resolution, depth<=2)."""
    depth = min(depth, 2)
    seeds = {name}
    edges, seen_pairs = [], set()
    for _ in range(depth):
        if not seeds:
            break
        marks = ",".join("?" * len(seeds))
        rows = q(f"""
            SELECT a.AccusedName AS src, b.AccusedName AS dst, COUNT(DISTINCT a.CaseMasterID) AS cases
            FROM Accused a JOIN Accused b ON a.CaseMasterID=b.CaseMasterID AND a.AccusedName != b.AccusedName
            WHERE a.AccusedName IN ({marks})
            GROUP BY src, dst LIMIT 500""", list(seeds))
        nxt = set()
        for r in rows:
            key = tuple(sorted([r["src"], r["dst"]]))
            if key not in seen_pairs:
                seen_pairs.add(key)
                edges.append(r)
                nxt.add(r["dst"])
        seeds = nxt
    cases = q("""
        SELECT DISTINCT c.CrimeNo, s.CrimeHeadName AS crime, d.DistrictName AS district,
               c.CrimeRegisteredDate, a.AccusedName
        FROM Accused a JOIN CaseMaster c ON a.CaseMasterID=c.CaseMasterID
        JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID
        JOIN Unit u ON c.PoliceStationID=u.UnitID JOIN District d ON u.DistrictID=d.DistrictID
        WHERE a.AccusedName = ? ORDER BY c.CrimeRegisteredDate DESC LIMIT 50""", (name,))
    return {"center": name, "edges": edges, "cases": cases}


@app.get("/api/lookups")
def lookups():
    return {
        "districts": q("SELECT DistrictID, DistrictName FROM District ORDER BY DistrictName"),
        "subheads": q("SELECT CrimeSubHeadID, CrimeHeadName FROM CrimeSubHead ORDER BY CrimeHeadName"),
        "statuses": q("SELECT CaseStatusID, CaseStatusName FROM CaseStatusMaster"),
    }
