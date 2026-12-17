# Demo plan: a privacy-safe RAG pipeline on MongoDB in about 4 hours

Dec 17, 2026 · for tomorrow's demo. This is a time-boxed subset of [PLAN.md](PLAN.md) and follows the decisions in `docs/decisions/2026-12-17-*`, above all [the EU-provider stack](decisions/2026-12-17-eu-only-product-stack.md). Anything not listed here is out of scope for the demo.

## The 2-minute story

1. Show one synthetic email from "Acme Maschinenbau GmbH": *"Project Falcon ships on 3 March at €49, margin 32%. Talks with Bosch about an acquisition continue."*
2. Run the pipeline. In the Atlas UI, `raw_documents` holds only the Fernet-encrypted original, while `chunks` holds only *"An unreleased product ships in Q1 at a confidential price, margin a confidential percentage."* The M&A sentence never reaches `chunks`.
3. Ask: **"What did we discuss with suppliers in Q1?"** `$vectorSearch` finds the relevant screened chunks, `mistral-embed` embeddings feed it, and the Mistral API (`mistral-small-latest`) answers with citations and a note that content was withheld.
4. Show the vault: in the web page the original sits side by side with the screened text (an audited view), and a user clicks **Reveal** on a generalised span to see that one original. Both are written to `audit_log`, which never contains the original text.
5. Closing line: *"A full RAG pipeline on MongoDB, and the model never saw a single secret."*

## The pipeline

```mermaid
flowchart LR
  A[data/synthetic/*.md] -->|1 ingest, opaque doc-NN IDs| R[(raw_documents, encrypted)]
  R -->|2 screen: regex + glossary + policy| G[generalise / withhold sentence]
  G -->|originals, Fernet-encrypted| V[(secret_vault)]
  G -->|3 chunk + embed| C[(chunks + vector index)]
  Q[question] -->|screen + embed| S[4 $vectorSearch]
  C --> S --> L[5 Mistral API: small, fallback medium] --> ANS[answer + citations]
  G & S & V --> AU[(audit_log: IDs + categories only)]
```

| Stage | What happens | MongoDB |
|---|---|---|
| 1. Ingest | Load `data/synthetic/*.md`, assign opaque IDs (`doc-01`...), screen the title, encrypt the original with Fernet; each run resets the collections | `raw_documents` |
| 2. Screen | Rule-based screening in `domain/screening.py` and `domain/policy.py`; originals of generalised spans go to the vault, Fernet-encrypted | `secret_vault`, `screened_documents`, `audit_log` |
| 3. Index | Split screened text into paragraph chunks, embed with `mistral-embed`, store | `chunks` with the Atlas Vector Search index `chunks_vector` |
| 4. Retrieve | Screen the question too, embed it, `$vectorSearch` top-k | `chunks` |
| 5. Answer | Prompt Mistral with screened chunks only; return answer, citations and "withheld" note; reveals and original views are audited | `audit_log` |

## Infrastructure

The providers are EU-based: MongoDB Atlas hosted in AWS Frankfurt, and Mistral AI (a French company). Mistral's data-processing location and retention terms are still to be verified. Only screened text and screened questions go to Mistral.

- **MongoDB:** Atlas free M0 in AWS Frankfurt (`eu-central-1`), with Atlas Vector Search index `chunks_vector` on `eu_private_rag.chunks` (created by `just index`). Local Atlas Docker (`mongodb/mongodb-atlas-local`) is for tests later; only `MONGODB_URI` differs. *Verify the image tag and pin it before use.*
- **Embeddings:** Mistral `mistral-embed`, 1024 dims.
- **LLM:** Mistral `mistral-small-latest`, falling back to `mistral-medium-latest` on overload. Overload and 5xx are retried with backoff; a 429 is surfaced clearly. IDs live only in `config.py` and are recorded in `docs/models.md`. The fallback has not been called yet.
- **Claude** is a development tool only (Claude Code) and never receives product data.
- **No offline fakes in the running demo.** Fakes appear only in unit tests.

## Code layout (our own pipeline, no framework)

```
src/eu_private_rag/
  config.py      # model IDs, dimensions, TOP_K, index name: the only place for these
  ports.py       # Embedder, AnswerModel, Cipher, Store protocols
  bootstrap.py   # wires Mistral + Atlas adapters from env
  pipeline.py    # use cases: ingest, ask, reveal, raw_original
  cli.py         # setup-index | ingest | ask | reveal
  web.py         # FastAPI app: /api/ingest, ask, documents, raw, reveal, status
  static/index.html   # the one demo page
  domain/        # screening.py, policy.py (no I/O)
  adapters/      # mistral_http.py (retry), embedders.py, answerers.py,
                 # crypto.py (Fernet), mongo_store.py
data/synthetic/  # 8 hand-written emails and meeting notes
tests/           # test_screening.py, test_pipeline.py (fakes, no network)
```

**Dependencies** (`pyproject.toml`): `pymongo`, `certifi`, `cryptography`, `httpx`, `fastapi`, `uvicorn`; dev: `pytest`. All locked with `uv`.

## Timeline (about 4 hours)

| Time | Block | Done when |
|---|---|---|
| 0:00–0:25 | Scaffold: `uv`, `justfile`, `docker-compose.yml`, `.env.example` (`MONGODB_URI`, `MONGODB_DB`, `MISTRAL_API_KEY`, `VAULT_KEY`) | Atlas Frankfurt cluster created; `just test` runs |
| 0:25–0:50 | Synthetic data | Each doc has at least one planted secret |
| 0:50–1:40 | Domain and detectors: `domain/screening.py` and `domain/policy.py` | Unit tests pass: "€49" → "a confidential price", M&A withholds the sentence, no original span in output |
| 1:40–2:20 | Mongo store, Fernet vault, ingest + screen + index as one flow (tests use fakes) | `just ingest` fills the collections; no secrets in `chunks` |
| 2:20–2:55 | Mistral embedder and answerer, `just index`, `$vectorSearch`; run once against Atlas | A real question returns a cited answer from the CLI |
| 2:55–3:30 | Web page: original vs screened, ask box, reveal button | Full story runs in the browser |
| 3:30–4:00 | Rehearse, record a backup video, write a short README section | Story runs twice in a row without errors |

## Must be true before the demo

- **Mistral:** `MISTRAL_API_KEY` works with a spend limit set. Verified 2026-12-17 for `mistral-small-latest` and `mistral-embed`; **`mistral-medium-latest` (the fallback) has not been called yet.**
- **Atlas:** the Frankfurt cluster exists, its IP access list includes the venue network (or a temporary 0.0.0.0/0 for the demo only, removed afterwards), and `just index` reports the vector index READY.
- **Data loaded:** `just ingest` has run against Atlas.
- **Secrets:** `MONGODB_URI`, `MISTRAL_API_KEY` and `VAULT_KEY` are in `.env` only and never printed.
- **Tests:** `just test` passes.
- **Backup:** a recorded video exists. There is no offline mode, so the demo needs internet access.
- **Errors:** Mistral overload retries with backoff, then falls back to `mistral-medium-latest`; a 429 or unavailable model shows a clear message instead of a stack trace.

## Run the demo

```bash
just index                                   # create the Atlas Vector Search index, wait until READY
just ingest                                  # screen, encrypt, embed and index data/synthetic
just ask "What did we discuss with suppliers in Q1?"
just demo                                    # web page on http://localhost:8000
just test                                    # unit tests, no network
```

## What we learned

Two leaks caught while building, both fixed and covered by tests in `tests/test_pipeline.py`:

- **File names in document IDs:** IDs were derived from file names, and IDs reach the model as citations, so a name containing a secret would leak. IDs are now opaque (`doc-01`...).
- **Unscreened titles:** the first line of a document was stored and shown as its title without screening. Titles are now screened before they are stored or displayed.

## Cut for the demo

Queryable Encryption (the vault uses app-level Fernet instead), Presidio, the LLM classifier, review queue, GDPR erasure, change streams, Dagster, Streamlit, eval harness and import-linter. Each sits behind a port or module boundary, so it can be added after the demo.

## If we run out of time, cut in this order

1. Web page → run the story from the CLI (`just ask`) and show results in the Atlas UI.
2. Per-span reveal and the side-by-side original view → show the vault in the Atlas UI (encrypted).

Never cut: MongoDB Atlas with `$vectorSearch`, the screened-vs-original view, and the guarantee that no original span reaches the model, `chunks` or the audit log.
