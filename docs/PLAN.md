# Private RAG for EU documents: repo plan

Dec 16, 2026 · @Nurgul

> **Superseded in part (2026-12-17).** These decisions in `docs/decisions/` override this plan where they conflict:
> - no clearance levels in v1;
> - the product stack is EU-only: the Mistral API for answers and embeddings, and MongoDB Atlas (free M0, AWS Frankfurt) with Atlas Vector Search; Claude is a development tool only and never sees product data (see `2026-12-17-eu-only-product-stack.md`);
> - reversible vault in v1;
> - Dagster, Streamlit, SetFit and the local-LLM classifier moved to later;
> - ADRs go in `docs/decisions/`, and commands use `just`.

## Summary

Build **eu-private-rag**: a pipeline that finds *business secrets* in internal documents before any AI model sees them. These include unreleased product plans, pricing and margins, deal terms, M&A talks and proprietary processes. It then generalises or blocks them and answers questions over what is safe to share. Personal data is still handled (Presidio), but it is one detector among several, not the headline.

The hard part, and the part that impresses, is that trade secrets are fuzzy. “Project Falcon ships on 3 March at €49” has no name or IBAN in it, yet it is exactly what a company must not leak. So the core is a layered sensitivity engine: cheap deterministic rules, a company glossary, and a local classifier that returns a category, a confidence and the reason. A per-company policy then decides: allow, generalise (“an unreleased product launches in Q1”), block, or send to a human reviewer.

The legal anchor is the EU Trade Secrets Directive 2016/943. Information only counts as a trade secret if the holder took “reasonable steps” to keep it secret (Art. 2(1)(c)), and this pipeline is such a step. GDPR and the AI Act still apply to the personal data and logging parts.

MongoDB is the only datastore: encrypted raw zone, secret vault, per-company policies and glossary, review queue, clean chunks with vector search, and audit log. Target: about 6 weeks part-time for one person.

**Demo story:** load 300 synthetic internal emails and meeting notes from a fictional German manufacturer. Ask “What did we discuss with suppliers in Q1?” The answer is useful but says “a confidential price change” instead of the real margin, and one borderline chunk sits in the review queue. Approve it, ask again, and the answer changes.

## Architecture

Raw text is encrypted on arrival. A change stream triggers detection, and the company’s policy decides what happens to each sensitive span. Only allowed or generalised text is embedded and sent to the LLM; borderline spans wait for a human.

*Diagram: Business secrets never reach the answering LLM (data flow · 5 pipeline steps, 5 MongoDB collections)*

Detection runs in three layers, cheapest first, and every layer returns the same `SensitivityFinding` (span, category, confidence, reason, detector):

1. **Rules and glossary:** regex for money, percentages, dates and volumes, plus a per-company glossary of codenames, key customers and supplier names. Near-certain hits, no model needed.
2. **Personal data:** Presidio with EU recognisers, kept from the original plan.
3. **Context classifier:** a small local model (Ollama) labels each sentence against the company’s taxonomy and explains why. It must run locally, because sending text to an outside API to ask “is this secret?” would already leak it.

The policy engine then combines findings with simple, testable rules, for example *pricing at confidence ≥ 0.8 → generalise; 0.5 to 0.8 → review; M&A at any confidence → block the whole chunk*. Generalisation swaps the specific for the category: “Project Falcon ships 3 March at €49” becomes “an unreleased product ships in Q1 at a confidential price”.

## Clean Code principles applied

The design follows Robert C. Martin’s *Clean Code* and *Clean Architecture*: business rules sit in the middle and know nothing about MongoDB, Presidio or any LLM vendor. Every outside system is reached through a port (an interface) and plugged in by an adapter.

| Principle | How it shows up in this repo |
| --- | --- |
| Dependency Rule | `domain/` imports nothing from `adapters/`. A CI check (import-linter) fails the build if it does. |
| Single Responsibility | One class per job: each `SensitivityDetector` only finds spans, `PolicyEngine` only decides, `Generaliser` only rewrites, `ReviewQueue` only holds pending decisions. No “PipelineManager” god class. |
| Open/Closed | A new secret category (for example “supplier rebates”) is a taxonomy entry in the company policy, plus an optional detector class registered in config. The policy engine is not edited. |
| Liskov Substitution | `GlossaryDetector`, `PresidioDetector` and `LlmClassifierDetector` all pass one detector contract suite, so the engine treats them alike. Same for `InMemoryVault` and `MongoVault`. |
| Interface Segregation | Small ports: `VectorIndex.search()` is separate from `ChunkRepository.save()`. The query service never sees write methods; the reviewer API never sees the classifier. |
| Dependency Inversion | Use cases receive ports in their constructor. One `bootstrap.py` composition root wires real adapters; tests wire fakes. |
| Meaningful names | Domain words, not tech words: `SensitivityFinding`, `SecretCategory`, `PolicyDecision`, `ReviewVerdict`. No `data`, `info`, `helper`, `utils`. |
| Small functions | Functions do one thing at one level of abstraction, ideally under 20 lines with 0 to 2 arguments. Ruff and a complexity limit (max McCabe 8) enforce it. |
| No side effects, command/query separation | `detect()` returns findings and changes nothing; `decide()` returns decisions; only the use case persists. |
| Errors over return codes | Typed exceptions such as `ClassifierUnavailable` and `PolicyNotFound`. If the classifier is down, the chunk fails closed (held back), never open. |
| Tests as first-class code (F.I.R.S.T.) | TDD for the domain: red, green, refactor. Fast unit tests with fakes, plus a slower integration suite against real MongoDB in a container. |
| Boy Scout Rule | Each PR leaves the code cleaner; refactors get their own commits so history reads well. |

Keep comments for *why*, never *what*. Architecture decisions go in short ADRs under `docs/adr/` so reviewers can see the reasoning.

## Folder structure

The layout mirrors the architecture, so a reviewer can see the Dependency Rule from the tree alone.

```
eu-private-rag/
├── src/eu_private_rag/
│   ├── domain/                 # pure Python, no I/O, no frameworks
│   │   ├── model.py            # RawDocument, SensitivityFinding, SecretCategory, SafeChunk
│   │   ├── policy.py           # CompanyPolicy, PolicyRule, PolicyDecision
│   │   ├── policy_engine.py    # findings + policy -> decisions (pure function)
│   │   ├── generaliser.py      # "€49" -> "a confidential price"
│   │   └── errors.py
│   ├── ports/                  # interfaces (typing.Protocol)
│   │   ├── sensitivity_detector.py
│   │   ├── policy_repository.py
│   │   ├── secret_vault.py
│   │   ├── review_queue.py
│   │   ├── document_repository.py
│   │   ├── vector_index.py
│   │   ├── embedder.py
│   │   ├── llm.py
│   │   └── audit_log.py
│   ├── use_cases/              # one file per application action
│   │   ├── ingest_document.py
│   │   ├── screen_document.py
│   │   ├── resolve_review.py
│   │   ├── index_chunks.py
│   │   ├── answer_question.py
│   │   └── erase_subject.py
│   ├── adapters/
│   │   ├── detectors/          # regex_rules, glossary, presidio, llm_classifier
│   │   ├── mongo/              # repositories, vault, review queue, vector index, audit, change stream
│   │   ├── embeddings/         # sentence-transformers, fake embedder
│   │   ├── llm/                # Ollama local, Mistral API, fake LLM
│   │   └── api/                # FastAPI routes
│   ├── orchestration/          # Dagster assets and sensors
│   └── bootstrap.py            # composition root: wires adapters into use cases
├── policies/
│   └── acme_manufacturing.yaml # example taxonomy, thresholds, glossary
├── tests/
│   ├── unit/                   # domain + use cases with fakes, < 5 s total
│   ├── contract/               # one suite per port, run against fake AND real adapter
│   ├── integration/            # Testcontainers MongoDB
│   └── e2e/                    # ingest -> screen -> review -> ask demo scenario
├── eval/
│   ├── labelled_set.jsonl      # synthetic docs with hand-labelled secret spans
│   └── run_eval.py             # precision / recall per category, leak rate
├── data/synthetic/             # generated emails and notes, no real company
├── docs/
│   ├── adr/                    # architecture decision records
│   ├── compliance-map.md       # feature -> Trade Secrets Directive / GDPR / AI Act
│   └── threat-model.md         # what leaks where, and what stops it
├── docker-compose.yml          # mongod + mongot, Ollama, API, Dagster
├── pyproject.toml              # uv, ruff, mypy --strict, import-linter
├── Makefile                    # make test, make eval, make demo
└── README.md
```

## Components

Six use cases carry all the behaviour; everything else is a port or an adapter they depend on.

| Use case | What it does | Ports it needs |
| --- | --- | --- |
| `IngestDocument` | Stores a raw document with its company, source and any personal `SubjectId`, encrypted at field level. Idempotent on a content hash. | `DocumentRepository`, `AuditLog` |
| `ScreenDocument` | Runs every detector, merges overlapping findings, asks the `PolicyEngine` for a decision per span, then generalises, blocks or queues for review. Original spans go to the vault. Fails closed if a detector is down. | `SensitivityDetector` (many), `PolicyRepository`, `SecretVault`, `ReviewQueue`, `AuditLog` |
| `ResolveReview` | A reviewer marks a queued span as secret or not secret. The verdict is applied and saved as a labelled example for the eval set and future glossary entries. | `ReviewQueue`, `PolicyRepository`, `AuditLog` |
| `IndexChunks` | Splits screened text into chunks, embeds them, stores chunk + vector + source links + sensitivity level. | `Embedder`, `VectorIndex` |
| `AnswerQuestion` | Screens the question too, retrieves top-k chunks the asker’s clearance allows, prompts the LLM, returns an answer with citations and a note when content was withheld. | `SensitivityDetector`, `VectorIndex`, `Llm`, `AuditLog` |
| `EraseSubject` | GDPR erasure for personal data that appears in documents. Deletes raw docs, vault entries and chunks linked to one person and verifies nothing is left. | `DocumentRepository`, `SecretVault`, `VectorIndex`, `AuditLog` |

**Example taxonomy** (lives in the company policy, not in code):

| Category | Typical signals | Default action |
| --- | --- | --- |
| Pricing and margins | Prices, discounts, cost per unit, margin % | Generalise |
| Product roadmap | Codenames, launch dates, unreleased features | Generalise |
| Customer and deal terms | Contract values, rebates, exclusivity, named key accounts | Generalise |
| M&A and strategy | Acquisition targets, board discussions, restructuring | Block chunk |
| Proprietary process and R&D | Recipes, tolerances, supplier specs, formulas | Block chunk |
| Security internals | Hostnames, credentials, network layout | Block chunk |
| Personal data | Names, emails, IBANs (Presidio) | Pseudonymise |

**MongoDB adapters, one collection each:**

- `raw_documents`: Queryable Encryption on `body`. Even a DB admin sees ciphertext.
- `policies`: one versioned document per company with taxonomy, thresholds and glossary. Schema validation with `$jsonSchema`. Every finding records the policy version it was judged under.
- `secret_vault`: `{placeholder_id, category, original_encrypted, doc_id}`, separate DB user with narrow roles.
- `review_queue`: pending spans with context, confidence and reason; a partial index on `status: "pending"` keeps the reviewer view fast.
- `chunks`: safe text, embedding, `sensitivity_level`, `subject_ids`, source links, with a vector search index that filters on `sensitivity_level` for clearance checks.
- `audit_events`: append-only (app user has `insert` only), TTL index for retention.

**Change Streams** on `raw_documents` trigger screening, and on `review_queue` re-index a chunk once a reviewer decides. Resume tokens are persisted, so restarts never skip or reprocess.

**API (FastAPI):** `POST /documents`, `POST /ask`, `GET /reviews`, `POST /reviews/{id}/verdict`, `POST /subjects/{id}/erasure`, `GET /health`. Roles and clearance come from a simple API-key header; real auth is out of scope and the README says so.

## Tech stack

Everything runs locally with `docker compose up`, and every external service has a free or self-hosted option, so a reviewer can clone and run it.

| Layer | Choice | Why |
| --- | --- | --- |
| Language and tooling | Python 3.12, uv, ruff, mypy --strict, import-linter | Fast setup; strict types and enforced layer boundaries back up the Clean Code claims. |
| Database | MongoDB Community with mongot (Search and Vector Search are now GA for Community, [source](https://www.mongodb.com/products/updates/now-ga-mongodb-search-and-vector-search-for-community-edition/)); optional Atlas free tier in an EU region (Frankfurt or Ireland) | One store for documents, policies, vault, review queue, vectors and audit. |
| Field encryption | Queryable Encryption via `pymongo[encryption]` with a local KMS key for dev | Automatic encryption needs Atlas or Enterprise; on Community use explicit encryption. Note this in an ADR. |
| Rule and glossary detection | Python regex + FlashText or Aho-Corasick for glossary terms | Fast, explainable, near-zero false negatives on known codenames. |
| Personal data detection | Microsoft Presidio + spaCy English and German models | Industry standard, kept as one detector. |
| Context classifier | A small instruction model in Ollama (for example a Mistral or Qwen 7B-class model) with a JSON-schema prompt; later a fine-tuned DeBERTa or SetFit classifier trained on reviewer verdicts | Runs locally, so secrets never leave the machine. SetFit learns from few labels, which suits a growing review log. |
| Embeddings | `intfloat/multilingual-e5-small` via sentence-transformers | Runs on CPU, handles German and English. |
| Answering LLM | Ollama locally; Mistral API as a second adapter | Proves the `Llm` port is real; the API adapter only ever gets screened text. |
| Orchestration | Dagster (assets + sensors) | Lineage view makes the pipeline visible in screenshots. Airflow is fine if you prefer it on your CV. |
| API and reviewer view | FastAPI + Pydantic v2; a small Streamlit page for the review queue | Typed contracts; the reviewer page makes human-in-the-loop visible in the demo. |
| Testing and eval | pytest, Hypothesis, Testcontainers, a custom eval script | See Testing approach. |
| CI | GitHub Actions: lint, types, unit, contract, integration, eval gate | Green badges on the README. |
| Synthetic data | An LLM-assisted generator with templates and injected, labelled secrets, plus Faker for names | Realistic internal documents with known ground truth, no real company. |

## Milestones in build order

Build from the inside out: domain first with fakes, real adapters second, orchestration and polish last. Each milestone ends with something demoable and a merged PR.

1. **Week 1, walking skeleton.** Repo scaffold, CI, import-linter rule. Domain model, ports, `PolicyEngine` and `Generaliser` as pure functions, all built test-first. `ScreenDocument` and `AnswerQuestion` working end to end with in-memory fakes.
   - Done when: `make test` passes in under 5 seconds and the e2e test runs with zero infrastructure.
2. **Week 2, ground truth first.** Write the taxonomy and the example policy YAML. Generate about 300 synthetic emails and meeting notes with injected, labelled secrets, and hold out 100 as the eval set. Build `run_eval.py` before any real detector exists.
   - Done when: `make eval` prints precision, recall and leak rate per category (all zero for now).
3. **Week 3, detectors.** Regex and glossary detector, Presidio detector, local LLM classifier with a JSON output schema and confidence. Detector contract tests. Tune thresholds on the training split only.
   - Done when: the eval shows a baseline and a written note explains which categories are weak.
4. **Week 4, MongoDB and review loop.** Mongo adapters with Queryable Encryption, versioned policies, vault, review queue, Change Streams with resume tokens. Streamlit reviewer page. `ResolveReview` feeds verdicts back as labelled examples.
   - Done when: a borderline span goes to the queue, gets approved, and the chunk is re-indexed automatically.
5. **Week 5, retrieval and clearance.** Embeddings, `$vectorSearch` with a `sensitivity_level` filter, `/ask` with citations and “content withheld” notes. GDPR erasure for personal data.
   - Done when: two users with different clearance get different answers to the same question.
6. **Week 6, orchestration and story.** Dagster assets and sensors, docker compose for everything, README with diagram, compliance map and eval results table, ADRs, threat model, a 2-minute demo GIF.
   - Done when: a stranger can clone, run `make demo`, and see the whole flow.

If time is short, cut Dagster first (Change Streams already automate the flow), then the clearance levels. Never cut the eval set: it is what turns “I used an LLM” into “I measured it”.

## Testing approach

Most tests are fast unit tests against fakes; a thinner layer checks real MongoDB and Presidio. Write the test first for every domain rule.

| Layer | What it proves | Tools | Runs |
| --- | --- | --- | --- |
| Unit | Domain rules, for example “M&A at any confidence blocks the chunk” or “a classifier error fails closed” | pytest, fakes | Every commit, < 5 s |
| Property-based | The generaliser never outputs an original span; overlapping findings always merge to the strictest action | Hypothesis | Every commit |
| Contract | Every detector returns valid `SensitivityFinding`s; each fake behaves like its real adapter | pytest fixtures | Every PR |
| Integration | Encryption, vector search with clearance filter, change-stream resume, review re-index | Testcontainers MongoDB | Every PR |
| Eval gate | On the 100-document holdout: leak rate (secret spans that reach a chunk) stays under a ceiling you set after week 3, and recall per category does not drop | `run_eval.py` | Every PR that touches detectors or policy |
| End to end | Ingest, screen, review, ask; answer contains no labelled secret | docker compose | Nightly + before release |
| RAG usefulness | 20 questions with expected sources; report hit rate at k=5, to show screening did not destroy usefulness | Small script, results in README | On demand |

The headline metric is **leak rate**, not accuracy: one missed margin figure matters more than ten over-cautious flags. Report the trade-off honestly in the README (leak rate vs. share of text withheld).

Test names read as specifications, for example `test_erasure_removes_subject_from_every_zone`. One assert concept per test, arrange-act-assert layout, no logic in tests.

## README outline

The README is the part hiring managers actually read, so it leads with the demo and the compliance map, not the install steps.

1. **One-line pitch and badges** (CI, coverage, eval leak rate).
2. **Demo GIF:** ingest, screen, review, ask.
3. **Why this exists:** companies want RAG over internal documents but cannot let pricing, roadmaps or deal terms reach an outside model.
4. **Architecture diagram** and a short note on ports and adapters.
5. **Eval results:** a table of precision, recall and leak rate per category, plus known weaknesses.
6. **Compliance map** (table below).
7. **Quick start:** `make demo`.
8. **Design decisions:** links to ADRs (why a local classifier, why fail closed, why policies live in MongoDB, why explicit encryption on Community).
9. **Limitations and disclaimer:** not legal advice; no detector catches every secret; the human review step is part of the control, not optional.
10. **Roadmap.**

**Compliance map for the README:**

| Feature | Trade Secrets Directive (EU) 2016/943 | GDPR | EU AI Act |
| --- | --- | --- | --- |
| Screening before any model or index | Art. 2(1)(c) “reasonable steps” to keep information secret; without them it is not a protected trade secret at all | Art. 25 data protection by design | Art. 10 data governance |
| Encrypted raw zone and separate vault | Art. 2(1)(c) reasonable steps; supports defence against unlawful acquisition under Art. 4 | Art. 32 security of processing | Art. 15 robustness and cybersecurity |
| Versioned company policy and taxonomy | Documents what the holder treats as secret and how | Art. 5(2) accountability | Art. 9 risk management |
| Human review queue | Shows active, ongoing protection measures | Art. 22 where decisions affect people | Art. 14 human oversight |
| Audit collection | Evidence of protection measures if a leak is ever litigated | Art. 30 records of processing | Art. 12 record-keeping |
| Personal data pseudonymisation and erasure |  | Art. 4(5), Art. 17 right to erasure |  |
| Eval set and published leak rate |  |  | Art. 15 accuracy, Art. 13 transparency |
| Local classifier, EU-region cluster | Secrets never leave the controlled environment | Chapter V international transfers |  |

Two nuances worth stating in the README. First, Art. 5 of the Directive protects whistleblowing that reveals wrongdoing, so the tool hides secrets from an AI assistant; it is not meant to stop lawful disclosure. Second, a document Q&A tool is usually not high-risk under the AI Act, so articles 9 to 15 are followed as good practice. In Germany the Directive is implemented by the GeschGehG, whose § 2 has the same “appropriate secrecy measures” test, which is a nice local hook if you apply there. Source: [Directive (EU) 2016/943 on EUR-Lex](https://eur-lex.europa.eu/eli/dir/2016/943/oj).

## Scope guardrails and stretch goals

Keep v1 small enough to finish; a finished, tested repo beats an ambitious half-built one.

**Out of scope for v1:** real authentication, PDFs and OCR, multi-tenant isolation, any real company documents, fine-tuning a large model.

**Stretch goals, in order of hiring value:**

- [ ] Active learning: retrain a SetFit classifier weekly on reviewer verdicts and show the leak rate dropping over time in the README.
- [ ] Inference-risk check: flag chunks that are harmless alone but reveal a secret when combined (for example a supplier name in one chunk and a volume in the next).
- [ ] Fraud angle: flag messages that ask for changed bank details or urgent payments, working only on screened text. Ties to your fraud interest.
- [ ] Terraform for an EU-region Atlas cluster.
- [ ] Blog post or LinkedIn write-up: “Keeping trade secrets out of your RAG pipeline with MongoDB”.
