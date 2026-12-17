# Product stack: EU-only, Mistral API and MongoDB Atlas Frankfurt

**Status:** decided by a human, 2026-12-17. Supersedes `2026-12-17-answering-model-claude-bedrock-eu.md` and the Voyage AI part of `2026-12-17-demo-atlas-eu-and-voyage.md`.

**Decision:**
- Every service the product sends data to is EU-based or EU-hosted.
- **LLM and embeddings:** the Mistral API. Chat uses `mistral-small-latest`, falling back to `mistral-medium-latest` on overload. Embeddings use `mistral-embed` (1024 dims).
- **Database:** MongoDB Atlas free M0 in AWS Frankfurt (`eu-central-1`), with the Atlas Vector Search index `chunks_vector` on `eu_private_rag.chunks`. Local Atlas Docker is for tests later.
- **Claude** is a development tool only (Claude Code). It never receives product data or `.env`.
- **No offline fakes in the running demo.** Fakes appear only in unit tests.
- **Our own RAG pipeline**, no framework: ingest, screen, encrypted vault (Fernet), chunk, embed, `$vectorSearch`, answer. The question is screened too, and document IDs are opaque (`doc-01`...).
- **Demo scope:** CLI plus one FastAPI page, with the original shown side by side as an audited view, and per-span audited reveal.

**Why:** A clear EU story for the demo, and one API key instead of an AWS account plus Bedrock model access, with only hours left.

**Trade-offs accepted:**
- No Voyage AI (MongoDB-partner) embeddings.
- Answers may be weaker than Claude's.
- Atlas is a US company, although the data is hosted in Frankfurt.
- Mistral and Atlas are data processors that receive screened text only, and the demo needs internet access.

**Verified live, 2026-12-17:** `mistral-small-latest` and `mistral-embed` both worked through the API, and the 1024-dim Atlas index accepted the embeddings.

**Still to verify:**
- `mistral-medium-latest` (the fallback) has not been called yet.
- Mistral's data processing location and retention terms (DPA, zero-retention option) before claiming EU-only processing.
- Whether to pin dated model IDs instead of `-latest` aliases (see `docs/models.md`).
- The Atlas Local image tag, once tests need it.
