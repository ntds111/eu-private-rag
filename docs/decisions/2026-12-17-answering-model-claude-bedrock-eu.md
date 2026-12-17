# Answering model: Claude on AWS Bedrock, EU region

**Status:** superseded by `2026-12-17-eu-only-product-stack.md` (Mistral API). Originally decided by a human, 2026-12-17.

**Decision:** The answering LLM is Claude, called through AWS Bedrock in an EU region (Frankfurt `eu-central-1` or Ireland `eu-west-1`). Screened text may leave the machine only to this endpoint.

**Why:** It gives a clear EU data-residency story under AWS's DPA, and the team already works with Claude.

**Trade-offs accepted:** Requires an AWS account, IAM credentials, and Bedrock model access. Which Claude models are available varies by region.

**Follow-ups:**
- Verify which Claude models Bedrock offers in the chosen EU region, and their model IDs, before hardcoding. Record them in `docs/models.md`.
- Model IDs live in one config file (AGENTS.md rule 6).
- Put the answering model behind the `AnswerModel` port, wrapped in a resilient decorator: retry with backoff, then fall back on overload or 5xx; surface throttling or quota errors clearly.
- Add the AWS env vars to `.env.example`.
- AGENTS.md rule 6 is currently written for Gemini; it needs updating to match.
