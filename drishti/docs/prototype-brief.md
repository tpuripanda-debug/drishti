# Prototype Brief: Drishti

**Problem statement addressed:** PS-1, Intelligent Conversational AI for KSP Crime Database (with the analytics and visualization capabilities of PS-2 absorbed as the second face of the same engine).

**One line:** Ask your crime database anything and watch it prove every answer.

## The problem

Investigators and SCRB analysts work across silos and Excel sheets. Existing conversational-AI approaches bolt a language model onto a database and hope; in law enforcement, a hallucinated number is not a bug, it is a liability in court.

## The solution

Drishti is an evidence-gated conversational intelligence platform over the KSP FIR schema:

1. **Conversational interface** with follow-up context. Deterministic template rails answer canonical question shapes with exact SQL in ~10 ms; the QuickML-served LLM handles the long tail. Every generated query passes a static verification gate (SELECT-only, table whitelist, limit enforcement, compile check) before touching data.
2. **Explainable by construction.** Every answer ships with its evidence: the query executed, the rows cited, the reasoning path, visible in one click. If no verifiable query can be produced, the system refuses rather than guesses. This is the PS-1 explainability requirement implemented as architecture, not as a disclaimer.
3. **Crime analytics:** spatiotemporal hotspot detection, monthly trend analysis, seasonal patterns.
4. **Criminal network analysis:** co-accused graphs with shared-case weights, repeat-offender surfacing, case history per person.
5. **Honest benchmarking:** synthetic data (schema-only event) with planted ground truth, so detection claims are measured against known answers: 23/25 (92%) on a pre-registered gold-SQL eval, p95 37 ms, hotspots rediscovered at 6 to 60x baseline.

## Technology stack

Catalyst AppSail (Python/FastAPI), Catalyst Web Client Hosting (Next.js), QuickML LLM Serving (Qwen 2.5-14B), Catalyst Data Store (migration in progress), SQLite (dev), pure-SVG visualizations.

## Impact and use case

- Investigator: case lookup, similar cases, offender history, in plain language.
- Analyst/SCRB: hotspots, trends, network structures without writing SQL.
- Policymaker: defensible numbers, every figure traceable to rows.
- The verification-gate pattern generalizes to any government database where wrong answers carry legal weight.
