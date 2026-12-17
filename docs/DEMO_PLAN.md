# Demo plan: a privacy-safe RAG pipeline on MongoDB in about 4 hours

Dec 17, 2026 · for tomorrow's demo. This is a time-boxed subset of [PLAN.md](PLAN.md) and follows the decisions in `docs/decisions/2026-12-17-*`. Anything not listed here is out of scope for the demo.

## The 2-minute story

1. Show one synthetic email from "Acme Maschinenbau GmbH": *"Project Falcon ships on 3 March at €49, margin 32%. Talks with Bosch about an acquisition continue."*
2. Run the pipeline. In the Atlas UI, `raw_documents` holds the original, while `chunks` holds only *"An unreleased product ships in Q1 at a confidential price, margin [confidential]."* The M&A sentence never reaches `chunks`.
3. Ask: **"What did we discuss with suppliers in Q1?"** `$vectorSearch` finds the relevant screened chunks, and Voyage AI embeddings feed it, and Claude (Bedrock, EU region) answers with citations and a note that content was withheld.
4. Show the vault: an authorised user clicks **Reveal** on a generalised span and sees the original. The reveal is written to `audit_log`, which never contains the original text.
5. Closing line: *"A full RAG pipeline on MongoDB, and the model never saw a single secret."*

## The pipeline

```mermaid
flowchart LR
  A[data/synthetic/*.md] -->|1 ingest| R[(raw_documents)]
  R -->|2 screen: regex + glossary + policy| G[generalise / block]
  G -->|originals, Fernet-encrypted| V[(secret_vault)]
  G -->|3 chunk + embed| C[(chunks + vector index)]
  Q[question] -->|screen + embed| S[4 $vectorSearch]
  C --> S --> L[5 Claude on Bedrock EU] --> ANS[answer + citations]
  G & S & V --> AU[(audit_log: IDs + categories only)]
```

| Stage | What happens | MongoDB |
|---|---|---|
| 1. Ingest | Load docs, content hash for idempotency | `raw_documents` |
| 2. Screen | Regex and glossary detectors → `PolicyEngine` (strictest action wins) → `Generaliser`; fail closed on error | `secret_vault`, `audit_log` |
| 3. Index | Split screened text into chunks, embed, store | `chunks` with an Atlas Vector Search index |
| 4. Retrieve | Screen the question too, embed it, `$vectorSearch` top-k | `chunks` |
| 5. Answer | Prompt Claude with screened chunks only; return answer, citations and "withheld" note | `audit_log` |

## Infrastructure

- **MongoDB:** two targets, same code; only `MONGODB_URI` differs.
  - **Demo:** MongoDB Atlas in an EU region (Frankfurt or Ireland), using the free tier or MongoDB for Startups credits. It shows Atlas Vector Search and the Atlas UI to the MongoDB judges.
  - **Tests and offline work:** the `mongodb/mongodb-atlas-local` Docker image, which also supports `$vectorSearch`. *Verify the image tag and pin it before use.*
- **Embeddings:** Voyage AI (MongoDB's embedding models; the program offers free tokens). Only screened text and screened questions are sent. *Verify the current model name, its embedding dimension, and where Voyage processes data before claiming EU-only.*
  - **Fallback:** `fastembed` with a small local model, so nothing leaves the laptop.
- **LLM:** Claude on Bedrock, EU region. The model ID is checked and recorded in `docs/models.md` and `config.py`.

## Code layout (clean architecture, kept small)

```
src/eu_private_rag/
  domain/      finding.py  policy.py  policy_engine.py  generaliser.py  chunk.py  errors.py
  ports/       detector.py  document_store.py  vault.py  chunk_store.py  embedder.py
               answer_model.py  audit_log.py
  use_cases/   ingest_document.py  screen_document.py  index_chunks.py
               answer_question.py  reveal_span.py
  adapters/    detectors/{regex_rules,glossary}.py
               mongo/{documents,vault,chunks,audit}.py
               bedrock/claude.py  voyage/embedder.py  fakes/{llm,embedder,stores}.py
               web/app.py
  config.py    # model IDs, region, thresholds: the only place for these
  bootstrap.py # wires Mongo/Bedrock adapters, or fakes when DEMO_MODE=offline
policies/acme.yaml          # taxonomy, thresholds, glossary
data/synthetic/             # 15–20 hand-written emails and meeting notes
docker-compose.yml          # mongodb-atlas-local only
justfile                    # just up, just test, just ingest, just demo
tests/                      # domain unit tests + e2e with fakes (no Docker, no AWS)
```

**Dependencies:** `pymongo`, `voyageai`, `boto3`, `fastapi`, `uvicorn`, `pyyaml`, `cryptography` and `pytest`, all pinned with `uv`.

## Timeline (about 4 hours)

| Time | Block | Done when |
|---|---|---|
| 0:00–0:25 | Scaffold: `uv`, `justfile`, `docker-compose.yml`, `.env.example` (`MONGODB_URI`, `VOYAGE_API_KEY`, AWS vars, `VAULT_KEY`) | `just up` starts local Mongo; Atlas EU cluster created; `just test` runs |
| 0:25–0:50 | Synthetic data and `policies/acme.yaml` | Each doc has at least one planted secret |
| 0:50–1:40 | Domain and detectors: `PolicyEngine`, `Generaliser`, regex and glossary detectors, `ScreenDocument` | Unit tests pass: "€49" → "a confidential price", M&A blocks the chunk, no original span in output |
| 1:40–2:20 | Mongo adapters: documents, vault (Fernet), chunks, audit; ingest + screen + index end to end with the fake embedder | `just ingest` fills the collections; no secrets in `chunks` |
| 2:20–2:55 | Voyage embedder, vector index creation, `$vectorSearch`, Claude adapter, `AnswerQuestion`; run once against Atlas | A real question returns a cited answer from the CLI |
| 2:55–3:30 | Web page: original vs screened, ask box, reveal button | Full story runs in the browser |
| 3:30–4:00 | Rehearse, record a backup video, write a short README section | Story runs twice in a row without errors |

## Must be true before the demo

- **Bedrock access:** Claude is enabled on the AWS account in `eu-central-1` or `eu-west-1`.
- **Atlas:** an EU cluster exists, its IP access list includes the venue network (or a temporary 0.0.0.0/0 for the demo only, removed afterwards), and the vector search index is built.
- **Voyage:** an API key works (apply for MongoDB for Startups credits).
- **Docker:** Docker Desktop is running, and the Atlas Local image has been pulled in advance. It's large, so don't pull it over venue Wi-Fi.
- **Secrets:** AWS credentials, `VOYAGE_API_KEY`, `MONGODB_URI` and `VAULT_KEY` are in `.env` only and never printed.
- **Fallback:** `DEMO_MODE=offline` switches to local Mongo plus the fake embedder and LLM, and a recorded video exists.
- **Errors:** Bedrock throttling or overload retries once with backoff, then shows a clear message instead of a stack trace.

## Cut for the demo

Queryable Encryption (the vault uses app-level Fernet instead), Presidio, the LLM classifier, review queue, GDPR erasure, change streams, Dagster, Streamlit, eval harness and import-linter. Each sits behind a port, so it can be added after the demo without touching the domain.

## If we run out of time, cut in this order

1. Web page → run the story from the CLI and show results in the Atlas UI.
2. Voyage embeddings → `fastembed` locally.
3. Claude on Bedrock → fake LLM with canned answers (say so in the demo).

Never cut: MongoDB Atlas with `$vectorSearch`, the screened-vs-original view, and the guarantee that no original span reaches the model, `chunks` or the audit log.
