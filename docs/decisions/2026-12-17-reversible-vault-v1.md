# Reversible vault in v1

**Status:** decided by a human, 2026-12-17

**Decision:** v1 includes a reversible vault. It stores the mapping from pseudonyms or generalisations back to the original spans, so approved users can restore them.

**Consequences (all in v1 scope):**
- **Encryption:** original spans are encrypted at rest. The master key comes from `.env` / KMS and is never logged. A separate ADR covers key rotation and loss.
- **Access control:** restoring a span requires an authorised caller, and every restore is audited.
- **Audit:** events carry IDs, category and confidence only, never span text or the classifier `reason`.
- **GDPR erasure:** the vault holds personal data, so `EraseSubject` must delete vault entries.

**Sequencing:** The vault lands in milestone 2, after the thin slice (ingest → screen → index → answer) works end to end. See `2026-12-17-v1-scope-cuts.md`.
