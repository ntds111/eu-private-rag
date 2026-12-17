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
- **Test for leaks, not just features.** Tests check that no secret reaches the model, the index or the audit log.
- **Policy is a product decision.** The pipeline enforces rules. Someone in the company has to own them.

### 4. Solution: triage by business purpose, then screen

| Document category | AI may answer | Never known |
| --- | --- | --- |
| Procurement notes | Topics, suppliers by role, next steps | Supplier names, prices, volumes |
| Product roadmap | Product areas, timing by quarter | Codenames, launch dates, target costs |
| Board and M&A | Nothing: never indexed | Everything |

**Built today:** ingest → screen → vault → embed → Atlas `$vectorSearch` → answer, with MongoDB Atlas in Frankfurt and Mistral in France. One policy covers every document today; per-category triage is the next step.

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

## The problem

Companies want to ask an LLM about their own emails and meeting notes, but those documents are full of things that must not leak: unreleased product plans, prices and margins, deal terms, M&A talks, proprietary processes. Most redaction tools look for personal data such as names and IBANs. Trade secrets are fuzzier: "Project Falcon ships on 3 March at €49" contains no personal data, yet it is exactly what must not leave the company.

Under the EU Trade Secrets Directive 2016/943, information only counts as a trade secret if its holder takes "reasonable steps" to keep it secret (Art. 2(1)(c)). This pipeline is meant to be such a step.

## What it does (planned)

- Encrypts raw documents on arrival and keeps original secret values in a separate vault.
- Detects sensitive spans in three layers, cheapest first: rules and a company glossary, personal data (Presidio), and a local LLM classifier that gives a category, confidence and reason.
- Applies a per-company policy to each span: allow, generalise ("an unreleased product ships in Q1"), block, or send to a human reviewer.
- Answers questions using only screened text, with citations and a note when content was withheld.
- Supports GDPR erasure for personal data found in documents.

## How it works

```mermaid
flowchart LR
    A[Raw document] -->|encrypted| B[(raw_documents)]
    B -->|change stream| C[Detectors: rules, glossary, Presidio, local classifier]
    C --> D[Policy engine]
    D -->|allow / generalise| E[(chunks + vectors)]
    D -->|borderline| F[(review_queue)]
    D -->|original values| G[(secret_vault)]
    F -->|reviewer verdict| E
    E --> H[Answering LLM]
```

The code follows Clean Architecture: business rules in `domain/` know nothing about MongoDB, Presidio or any LLM vendor, and reach them only through ports. Details, the taxonomy and milestones are in [docs/PLAN.md](docs/PLAN.md).

## Tools and services

All services that receive data are EU-based or EU-hosted; only screened text leaves the machine. Claude is a development tool only (Claude Code) and never receives product data. See [the decision](docs/decisions/2026-12-17-eu-only-product-stack.md).

| Technology | What we use it for | Where in the code |
|---|---|---|
| MongoDB Atlas (free M0, AWS Frankfurt) + Atlas Vector Search | Only datastore: encrypted originals, vault, screened documents, chunks with the `chunks_vector` index, audit log; `$vectorSearch` retrieval | `adapters/mongo_store.py`, `config.py` |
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

- Secrets live only in `.env`, which is gitignored. `just scan` runs gitleaks and trivy over the working tree.
- Planned: field-level encryption for raw documents, a separate vault for original secret values, an append-only audit log, and fail-closed screening (if a detector is down, the text is held back).
- A threat model will go in `docs/threat-model.md`.

## Evaluation

Planned: a labelled set of synthetic documents with injected secrets, and an eval script reporting precision, recall and leak rate per secret category.

## Licence

All rights reserved. Visible publicly only for evaluation by the Buildathon judges. See LICENSE.
