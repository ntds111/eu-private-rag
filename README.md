# eu-private-rag

> Finds business secrets in internal documents before any AI model sees them, then answers questions over what is safe to share.

**Status:** demo pipeline built (CLI plus one FastAPI page); the full design is in [docs/PLAN.md](docs/PLAN.md) and the demo scope in [docs/DEMO_PLAN.md](docs/DEMO_PLAN.md).

## Demo: what counts as a business secret?

### 1. The problem

**AI needs your documents. EU law doesn’t list which parts are secret.**

The EU Trade Secrets Directive (2016/943, Art. 2(1)) uses three tests, not categories:

| Test | Meaning |
| --- | --- |
| Secret | Not generally known or readily accessible |
| Valuable | Its commercial value comes from being secret |
| Protected | The holder takes reasonable steps to keep it secret |

“€49 per unit” is secret before launch and public on the price list. Context decides; a rule only sees the words.

Most redaction tools look for personal data such as names and IBANs, and miss trade secrets. “Project Falcon ships on 3 March at €49” contains no personal data, yet it is exactly what must not leave the company. Under Art. 2(1)(c), information only counts as a trade secret if its holder takes “reasonable steps” to keep it secret. This pipeline is meant to be such a step.

### 2. Insight: privacy vs. usefulness

**Rules remove the values. The strategy still shows.**

Real demo answer to “What is our strategy for next year?”:

> “…reducing dependency on single suppliers by engaging alternative casting suppliers… price-adjustment clauses tied to public steel indices… launch an unreleased product line of next-generation gear motors in Q3…”

No names, prices or exact dates, yet the plan is there.

- **Redact more:** answers get vague, and the AI stops being worth asking.
- **Redact less:** useful answers, but the strategy and its intent slip through.

There is no single right balance. It depends on the document and why you ask.

### 3. Insight: building the pipeline

- **Leaks hide in metadata.** File names in document IDs and unscreened titles reached the model and the screen. Both are fixed and tested.
- **Retrieval is the easy part.** Atlas `$vectorSearch` worked on the first run. Deciding what goes into the index is the real work.
- **Generalising keeps answers useful.** “a steel supplier” and “a confidential price” still let the model answer.
- **Screen the question too.** “Nordstahl” in a question becomes “a steel supplier” before it is embedded.
- **Test for leaks, not just features.** Tests check that no caught value reaches the model, the index or the audit log.
- **Policy is a product decision.** The pipeline enforces rules. Someone in the company has to own them.

### 4. Solution: triage by business purpose, then screen

| Document category | AI may answer | Never known |
| --- | --- | --- |
| Procurement notes | Topics, suppliers by role, next steps | Supplier names, prices, volumes |
| Product roadmap | Product areas, timing by quarter | Codenames, launch dates, target costs |
| Board and M&A | Nothing: never indexed | Everything |

**Built today:** ingest → screen → vault → embed (`mistral-embed`) → Atlas `$vectorSearch` → answer (Mistral chat). The models see only screened text: names, prices, dates and other values the screen catches never reach them. Atlas (AWS Frankfurt) stores the screened text and its vectors in `chunks`; originals stay encrypted in `raw_documents` and `secret_vault`. One policy covers every document today; per-category triage is next. The providers are EU-based: MongoDB Atlas hosted in AWS Frankfurt, and Mistral AI (a French company). Mistral’s data-processing location and retention terms are still to be verified.

### 5. What’s next: from one policy to purpose-aware screening

- **Triage by purpose.** Sort documents into categories, each with its own “may answer” and “never known” policy.
- **A local classifier.** Catch secrets written in plain words, running locally so no text leaves to ask.
- **Measure the leak rate.** A labelled test set, such as real contracts, scoring what slips through per category.
- **Human review.** Borderline spans go to a reviewer; their verdicts grow the company glossary.
- **Personal data and GDPR.** Detect names and IDs, and erase a person from the vault and the index on request.
- **Production hardening.** Real sign-in for reveals, database-level encryption, and automatic re-indexing.

### The demo page

![Demo page: the original supplier call next to what the AI sees, with generalised secrets highlighted, the ask box and the audit log](docs/images/demo-screenshot.png)

*Synthetic data. Left: the original, encrypted at rest and audited when viewed. Right: what the AI sees, with supplier names, prices, percentages, volumes and dates generalised. Below: the ask box and the audit log, which records IDs and categories only.*

## What it does (full design, partly built)

- **Built:** encrypts raw documents on arrival and keeps original secret values in a separate encrypted vault.
- **Built:** detects sensitive spans with rules and a company glossary. **Planned:** personal data (Presidio) and a local LLM classifier that gives a category, confidence and reason.
- **Built:** applies one policy to each span: generalise ("an unreleased product ships in Q1") or withhold the sentence. **Planned:** per-category policies and a human reviewer for borderline spans.
- **Built:** answers questions using only screened text, with citations and a note when content was withheld.
- **Planned:** GDPR erasure for personal data found in documents.

## How it works

What is built today:

```mermaid
flowchart LR
    A[Document] -->|Fernet-encrypted original| B[(raw_documents)]
    A --> C[Screen: regex rules + company glossary + policy]
    C -->|generalise, or withhold the sentence| D[(screened_documents)]
    C -->|originals, Fernet-encrypted| E[(secret_vault)]
    D --> F[Chunk]
    F --> G[mistral-embed]
    G --> H[(chunks + Atlas Vector Search index)]
    Q[Question] --> QS[Screen + embed]
    QS --> V[$vectorSearch]
    H --> V
    V --> M[Mistral chat]
    M --> ANS[Answer with citations]
    C -.-> AU[(audit_log: IDs and categories)]
    V -.-> AU
```

Planned, not built yet: change streams to trigger screening, personal-data detection with Presidio, a local classifier, a review queue for borderline spans, and GDPR erasure.

The code follows Clean Architecture: `domain/` is pure (screening and policy, no I/O, no MongoDB, no LLM vendor), and `ports.py` defines the interfaces the use cases need: `Embedder`, `AnswerModel`, `Cipher` and `Store`. The adapters in `adapters/` implement them. Details, the taxonomy and milestones are in [docs/PLAN.md](docs/PLAN.md).

## Tools and services

The providers are EU-based: MongoDB Atlas hosted in AWS Frankfurt, and Mistral AI (a French company). Mistral’s data-processing location and retention terms are still to be verified. Only screened text is sent to the models: names, prices, dates and other values the screen catches never reach them. Claude is a development tool only (Claude Code) and never receives product data. See [the decision](docs/decisions/2026-12-17-eu-only-product-stack.md).

| Technology | What we use it for | Where in the code |
|---|---|---|
| MongoDB Atlas (free M0, AWS Frankfurt) + Atlas Vector Search | Only datastore: encrypted originals, vault, screened documents, chunks with the `chunks_vector` index (`chunks` holds the screened text, its 1024-dimension `mistral-embed` vector, the opaque doc ID and the screened title), audit log; `$vectorSearch` retrieval | `adapters/mongo_store.py`, `config.py` |
| Mistral API (`mistral-small-latest`, fallback `mistral-medium-latest`, `mistral-embed`) | Answers and 1024-dim embeddings, EU provider; IDs in [docs/models.md](docs/models.md) | `adapters/mistral_http.py`, `embedders.py`, `answerers.py`, `config.py` |
| FastAPI + uvicorn | The demo web page and its JSON API | `web.py`, `static/index.html` |
| pymongo + certifi | MongoDB driver; certifi supplies CA certificates for the Atlas TLS connection | `adapters/mongo_store.py` |
| cryptography (Fernet) | Encrypts originals and vault entries with `VAULT_KEY` | `adapters/crypto.py` |
| httpx | HTTP client for the Mistral API, with retry and fallback | `adapters/mistral_http.py` |
| uv | Python 3.12 and dependency management | `pyproject.toml`, `uv.lock` |
| just + pytest | Task runner and tests (fakes only, no network) | `justfile`, `tests/` |

Paths are under `src/eu_private_rag/`. Planned, not yet built: Presidio, a local classifier, the review queue. Add a row whenever a new tool, API or service goes into the code.

## Run the demo

```bash
cp .env.example .env   # set MONGODB_URI, MISTRAL_API_KEY, VAULT_KEY
just index             # create the Atlas Vector Search index
just ingest            # screen, encrypt, embed and index data/synthetic
just ask "What did we discuss with suppliers in Q1?"
just demo              # web page on http://localhost:8000
just test              # unit tests
```

## Setup

### Prerequisites

- Python 3.12 and [uv](https://docs.astral.sh/uv/)
- For the agent workspace: Node.js and [just](https://github.com/casey/just) (see [START_HERE.md](START_HERE.md))

### Install

```bash
cp .env.example .env   # fill in the keys listed there; never commit .env
uv sync                # creates .venv and installs dependencies
source .venv/bin/activate
just setup             # git hooks, MCP configs, agent skill links
```

## Working with agents

This repo is set up for several coding agents working in parallel. Start with [START_HERE.md](START_HERE.md), then [AGENTS.md](AGENTS.md) for the rules every agent follows, and [docs/PLAYBOOK.md](docs/PLAYBOOK.md) for the task flow.

## Security and privacy

**Built:**

- Secrets live only in `.env`, which is gitignored. `just scan` runs gitleaks and trivy over the working tree.
- Originals are Fernet-encrypted at application level (not database-level encryption) before they are stored.
- Original secret values sit in a separate encrypted vault (`secret_vault`).
- The audit log records IDs and categories only, never original text. It is not enforced as append-only.
- Questions are screened before they are embedded or sent to the model.
- Document IDs are opaque (`doc-01`) and titles are screened.
- Leak tests check that no caught value reaches the model, the index or the audit log (`tests/test_pipeline.py`).
- Embeddings are computed only from screened text, so even text recovered from a vector would only contain the generalised wording (for example “a steel supplier”).

**Planned:**

- Fail-closed screening: if a detector is unavailable, the text is held back.
- Database-level encryption (MongoDB Queryable Encryption).
- Real authentication for reveals.
- A threat model in `docs/threat-model.md`.

## Evaluation

Does not exist yet. Planned: a labelled set, first synthetic documents with injected secrets, then real contracts (for example the CUAD dataset), with an eval script reporting precision, recall and leak rate per secret category.

## Licence

All rights reserved. Visible publicly only for evaluation by the Buildathon judges. See LICENSE.
