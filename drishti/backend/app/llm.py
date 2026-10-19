"""LLM layer. Two providers behind one interface:
- QuickMLClient: Catalyst QuickML LLM Serving endpoint (Qwen 2.5-14B). Configured via env.
- rails(): deterministic template rails for the ~10 canonical question shapes.
  The orchestrator tries rails FIRST (fast, exact), then the LLM for the long tail.
"""
import difflib
import os
import re

import urllib.request
import json as _json

DISTRICTS = ["Bengaluru City", "Bengaluru Rural", "Mysuru", "Mangaluru City", "Belagavi",
             "Hubballi-Dharwad", "Kalaburagi", "Ballari", "Tumakuru", "Shivamogga",
             "Davanagere", "Vijayapura", "Raichur", "Hassan", "Udupi", "Chikkamagaluru",
             "Mandya", "Kolar", "Bidar", "Bagalkote"]
CRIMES = ["Murder", "Attempt to Murder", "Grievous Hurt", "Kidnapping", "Rape",
          "Cruelty by Husband/Relatives", "Sexual Harassment", "Dowry Death", "Theft",
          "Chain Snatching", "Robbery", "Dacoity", "House Burglary", "Vehicle Theft",
          "Cheating", "Criminal Breach of Trust", "Counterfeiting", "UPI/OTP Fraud",
          "Social Media Harassment", "Online Job Fraud", "NDPS Possession",
          "NDPS Trafficking", "Rioting", "Unlawful Assembly", "Fatal Road Accident",
          "Non-Fatal Road Accident", "Missing Person", "Unnatural Death (UDR)"]
CRIME_SYNONYMS = {
    "murders": "Murder", "murder": "Murder", "homicide": "Murder",
    "theft": "Theft", "thefts": "Theft", "stealing": "Theft",
    "chain snatching": "Chain Snatching", "snatching": "Chain Snatching",
    "burglary": "House Burglary", "burglaries": "House Burglary", "house break": "House Burglary",
    "vehicle theft": "Vehicle Theft", "bike theft": "Vehicle Theft", "car theft": "Vehicle Theft",
    "robbery": "Robbery", "robberies": "Robbery", "dacoity": "Dacoity",
    "rape": "Rape", "rapes": "Rape", "kidnapping": "Kidnapping", "kidnappings": "Kidnapping",
    "cheating": "Cheating", "fraud": "UPI/OTP Fraud", "upi fraud": "UPI/OTP Fraud",
    "otp fraud": "UPI/OTP Fraud", "cyber fraud": "UPI/OTP Fraud", "online fraud": "Online Job Fraud",
    "drugs": "NDPS Possession", "ndps": "NDPS Possession", "drug trafficking": "NDPS Trafficking",
    "accident": "Fatal Road Accident", "accidents": "Fatal Road Accident",
    "missing": "Missing Person", "rioting": "Rioting",
}


def _find_district(q):
    ql = q.lower()
    for d in DISTRICTS:
        if d.lower() in ql:
            return d
    # loose single-word match (bengaluru, mysuru...)
    for word in re.findall(r"[a-z]+", ql):
        hits = difflib.get_close_matches(word.title(), [d.split()[0] for d in DISTRICTS], n=1, cutoff=0.85)
        if hits:
            return next(d for d in DISTRICTS if d.split()[0] == hits[0])
    return None


def _find_crime(q):
    ql = q.lower()
    for k in sorted(CRIME_SYNONYMS, key=len, reverse=True):
        if k in ql:
            return CRIME_SYNONYMS[k]
    for c in CRIMES:
        if c.lower() in ql:
            return c
    return None


def _find_year(q):
    m = re.search(r"\b(20[12]\d)\b", q)
    if m:
        return m.group(1)
    if "this year" in q.lower():
        return "2026"
    if "last year" in q.lower():
        return "2025"
    return None


CRIME_JOIN = ("FROM CaseMaster c JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID "
              "JOIN Unit u ON c.PoliceStationID=u.UnitID JOIN District d ON u.DistrictID=d.DistrictID")


def rails(question):
    """Return (sql, rail_name) or (None, None)."""
    q = question.strip()
    ql = q.lower()
    crime, dist, year = _find_crime(q), _find_district(q), _find_year(q)
    # bare "NDPS"/"drugs" means the whole narcotics head, not one subhead
    crimes = ["NDPS Possession", "NDPS Trafficking"] if (
        crime and crime.startswith("NDPS") and "possession" not in ql and "trafficking" not in ql
    ) else ([crime] if crime else [])
    status = None
    joins = ""
    if re.search(r"under investigation|still pending|pending cases|\bpending\b", ql):
        status = "Under Investigation"
    wc, params = [], []
    if crimes:
        wc.append(f"s.CrimeHeadName IN ({','.join('?' * len(crimes))})"); params.extend(crimes)
    if dist:
        wc.append("d.DistrictName=?"); params.append(dist)
    if year:
        wc.append("STRFTIME('%Y', c.CrimeRegisteredDate)=?"); params.append(year)
    if status:
        joins += " JOIN CaseStatusMaster st ON c.CaseStatusID=st.CaseStatusID"
        wc.append("st.CaseStatusName=?"); params.append(status)
    if re.search(r"charge ?sheeted|chargesheet", ql):
        joins += " JOIN ChargesheetDetails cs ON c.CaseMasterID=cs.CaseMasterID AND cs.cstype='A'"
    where = (" WHERE " + " AND ".join(wc)) if wc else ""

    if re.search(r"\bcase\s+(status|of)|status of\b", ql) and re.search(r"\b\d{18}\b", q):
        cn = re.search(r"\b(\d{18})\b", q).group(1)
        return (("SELECT c.CrimeNo, s.CrimeHeadName AS crime, st.CaseStatusName AS status, "
                 "c.CrimeRegisteredDate, u.UnitName AS station, d.DistrictName AS district "
                 f"{CRIME_JOIN} JOIN CaseStatusMaster st ON c.CaseStatusID=st.CaseStatusID "
                 "WHERE c.CrimeNo=? LIMIT 1"), [cn]), "case_status"

    if re.search(r"repeat offender|habitual|more than \d+ cases|multiple cases", ql):
        n = re.search(r"more than (\d+)", ql)
        thresh = int(n.group(1)) if n else 2
        return (("SELECT a.AccusedName, a.AgeYear, COUNT(DISTINCT a.CaseMasterID) AS case_count "
                 "FROM Accused a GROUP BY a.AccusedName, a.AgeYear HAVING case_count > ? "
                 "ORDER BY case_count DESC LIMIT 50"), [thresh]), "repeat_offenders"

    m = re.search(r"top\s+(\d+)?\s*(districts|stations|police stations)", ql)
    sup = re.search(r"(which|what)\s+(district|station|police station).*\b(most|highest|maximum)\b", ql)
    if (m or sup) and crimes:
        k = int(m.group(1) or 5) if m else 1
        ent_word = m.group(2) if m else sup.group(2)
        ent = "d.DistrictName" if "district" in ent_word else "u.UnitName"
        return ((f"SELECT {ent} AS name, COUNT(*) AS cases {CRIME_JOIN}{joins}{where} "
                 f"GROUP BY {ent} ORDER BY cases DESC LIMIT {min(k, 50)}"), params), "top_k"

    if re.search(r"trend|month wise|monthly|by month", ql) and crimes:
        return (("SELECT STRFTIME('%Y-%m', c.CrimeRegisteredDate) AS month, COUNT(*) AS cases "
                 f"{CRIME_JOIN}{joins}{where} GROUP BY month ORDER BY month LIMIT 60"), params), "trend"

    if re.search(r"how many|count|number of|total", ql) and (crimes or status or dist):
        return ((f"SELECT COUNT(*) AS cases {CRIME_JOIN}{joins}{where} LIMIT 1"), params), "count"

    if re.search(r"(list|show|recent|latest).*(cases|firs)", ql) and (crimes or dist):
        return (("SELECT c.CrimeNo, s.CrimeHeadName AS crime, c.CrimeRegisteredDate, "
                 "u.UnitName AS station, d.DistrictName AS district "
                 f"{CRIME_JOIN}{joins}{where} ORDER BY c.CrimeRegisteredDate DESC LIMIT 25"), params), "list_cases"

    return (None, None), None


class QuickMLClient:
    """Catalyst QuickML LLM Serving. Env: QUICKML_ENDPOINT, QUICKML_TOKEN."""

    def __init__(self):
        self.endpoint = os.environ.get("QUICKML_ENDPOINT", "")
        self.token = os.environ.get("QUICKML_TOKEN", "")

    @property
    def configured(self):
        return bool(self.endpoint and self.token)

    def complete(self, prompt, max_tokens=400, temperature=0.1):
        if not self.configured:
            raise RuntimeError("QuickML endpoint not configured")
        body = _json.dumps({
            "prompt": prompt, "max_tokens": max_tokens, "temperature": temperature,
        }).encode()
        req = urllib.request.Request(
            self.endpoint, data=body, method="POST",
            headers={"Content-Type": "application/json",
                     "Authorization": f"Zoho-oauthtoken {self.token}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            out = _json.loads(r.read())
        # QuickML response shape pinned down during integration; tolerate both styles
        return out.get("completion") or out.get("output") or out.get("response", "")
