# v1 scope: keep the vault, cut the rest

**Status:** decided by a human, 2026-12-17

**Decision:** Keep the 6-week timeline and the reversible vault. Move these to "later":
- Dagster orchestration (use synchronous use-case calls; change streams can also wait)
- Streamlit UI
- SetFit classifier
- the local-LLM classifier

**Order:**
1. Thin slice: ingest → screen (regex + glossary) → index → answer, using in-memory fakes.
2. Vault, with encryption, access control, audit and erasure.
3. Real adapters: local Mongo, then Claude on Bedrock EU.

**Why:** The reversible vault roughly doubles the security work, so other features make room for it.
