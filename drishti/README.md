# Drishti (ದೃಷ್ಟಿ)

Conversational crime intelligence over the Karnataka State Police FIR database. Ask in natural language, get answers that carry their own evidence: the exact query executed, the rows cited, and the reasoning path. Built for KSP Datathon 2026 (PS-1: Intelligent Conversational AI for KSP Crime Database).

**Live demo:** UI at [drishti-60079104992.development.catalystserverless.in/app/index.html](https://drishti-60079104992.development.catalystserverless.in/app/index.html), API at [drishti-api-50044165384.development.catalystappsail.in](https://drishti-api-50044165384.development.catalystappsail.in) (interactive docs at `/docs`).

## Why this is not another LLM-on-a-database

Most conversational-database demos pipe model output straight to SQL and hope. Drishti is built the opposite way: **the system is the brain, the model is one component.**

1. **Rails first.** Canonical question shapes (counts, top-k, trends, superlatives, status filters, repeat offenders, case lookup) are answered by deterministic template rails: exact SQL, zero hallucination, ~10 ms.
2. **Verification gate.** Every query, railed or LLM-generated, passes a static verifier before execution: single SELECT only, table whitelist, LIMIT enforcement, compile check. Nothing unverified touches the data.
3. **Evidence-gated answers.** Responses are composed only from returned rows. The UI shows the query, the rows, and the path for every answer.
4. **Honest refusal.** If a verifiable query cannot be produced, Drishti says so instead of guessing.

## Measured, not vibed

Pre-registered 25-question eval (written before tuning, value-checked against hand-written gold SQL; checks may only be tightened, never loosened):

| metric | value |
|---|---|
| Accuracy (rails only, no LLM) | 23/25 (92%) |
| p50 latency | 10 ms |
| p95 latency | 37 ms |
| Injection attempt (`DROP TABLE`) | refused |

Dataset: 50,000 synthetic FIRs over the official KSP ER schema (this is a schema-only event; no real data is used, and the UI says so). The generator **plants known patterns**: 3 spatial hotspots, a 12-member burglary ring, a festival-season burglary wave. A 13-check verifier confirms schema coherence and that the planted patterns are rediscoverable (hotspots at 6 to 60x per-station baseline). Analytics findings are therefore checkable facts, not theater.

## Architecture (all Catalyst-native)

```
Browser (Catalyst Web Client Hosting)
  Next.js static export: chat + evidence panel, analytics, network graph
        |
Catalyst AppSail (python, FastAPI)
  orchestrator: decompose -> ground -> generate -> verify -> execute -> cite
        |                |
  QuickML LLM Serving   FIR database (full KSP ER schema, 50k cases)
  (Qwen 2.5-14B,        [Data Store migration in progress; current build
   long-tail queries)    ships SQLite inside the AppSail bundle]
```

## Run it locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python datagen/generate.py          # 50k cases, ~2s
.venv/bin/python datagen/verify_datagen.py    # 13 numbered checks
.venv/bin/python eval/run_eval.py             # 25-question eval + latency
.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8931
cd frontend && npm install && NEXT_PUBLIC_API=http://localhost:8931 npm run dev
```

## Deploy (Catalyst)

```bash
catalyst deploy                # appsail (API) + client (UI)
```

## Repo layout

```
datagen/    generator + gazetteer + 13-check verifier + config.yaml
backend/    FastAPI app: orchestrator, rails, verifier, schema card
eval/       pre-registered questions with gold SQL + runner
frontend/   Next.js UI (chat, analytics, network)
appsail/    deployable AppSail bundle (vendored py3.9 wheels)
docs/       prototype brief
```

