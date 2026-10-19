# Drishti (ದೃಷ್ಟಿ)

Conversational crime intelligence over the Karnataka State Police FIR database, built for
**KSP Datathon 2026** (PS-1: Intelligent Conversational AI for KSP Crime Database).

Ask in plain language, English or Kannada, and every answer arrives with its evidence: the exact
query that ran, the rows it cited, and the reasoning path. If a verifiable query cannot be produced,
Drishti refuses instead of guessing.

## Live

- **App:** https://drishti-60079104992.development.catalystserverless.in/app/index.html
- **API:** https://drishti-api-50044165384.development.catalystappsail.in (interactive docs at `/docs`)

Built end to end on Zoho Catalyst: AppSail hosts the orchestrator API, Web Client Hosting serves the
UI, and a Serverless Function (`drishti-earlywarning`) serves the live alert feed.

## Measured, not estimated

A pre-registered 25-question eval, written before tuning and value-checked against hand-written gold
SQL: **23/25 (92%) accuracy with deterministic rails only, no LLM in the loop**, p50 10 ms, p95 37 ms,
and a `DROP TABLE` injection attempt refused.

The dataset is 50,000 synthetic FIRs over the official KSP ER schema. This is a schema-only event, so
no real crime data is used and the product says so on screen. The generator plants known patterns
(three spatial hotspots, a twelve-member burglary ring, a festival-season burglary wave) and a
13-check verifier confirms they are rediscoverable, so the analytics findings are checkable rather
than decorative.

## Where things are

| path | what |
|---|---|
| [`drishti/README.md`](drishti/README.md) | full technical README: architecture, how to run it locally, repo layout |
| `drishti/backend/` | FastAPI orchestrator: rails, verification gate, schema card |
| `drishti/appsail/` | deployable Catalyst AppSail bundle |
| `drishti/client/`, `drishti/frontend/` | the UI |
| `drishti/datagen/` | synthetic data generator, gazetteer and 13-check verifier |
| `drishti/eval/` | pre-registered questions with gold SQL, plus the runner |
| `drishti/functions/` | the early-warning Serverless Function |
| `drishti/docs/` | demo video, captions and the voiceover script |

Start with [`drishti/README.md`](drishti/README.md).
