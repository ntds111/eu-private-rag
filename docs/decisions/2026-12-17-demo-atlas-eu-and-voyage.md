# Demo: Atlas EU for the demo, local Atlas for tests; Voyage AI embeddings

**Status:** decided by a human, 2026-12-17 (MongoDB-sponsored buildathon in Berlin). The Atlas part stands; the Voyage AI part is superseded by `2026-12-17-eu-only-product-stack.md` (embeddings now use `mistral-embed`).

**Decision:**
- The demo runs on MongoDB Atlas in an EU region (Frankfurt or Ireland). Tests and offline work use the `mongodb/mongodb-atlas-local` Docker image. The code is the same; only `MONGODB_URI` differs.
- ~~Embeddings use Voyage AI.~~ (Superseded: Mistral `mistral-embed`.) Only screened text and screened questions are sent.

**Why:** The MongoDB judges will look for Atlas Vector Search and MongoDB's own tooling, and the MongoDB for Startups program offers Atlas credits and Voyage tokens.

**Trade-offs accepted:**
- This brings Atlas forward from "later" (it amends `2026-12-17-mongodb-local-then-atlas-eu.md` for the demo).
- Atlas and the embedding provider become data processors, and the demo needs internet access.

**To verify:** the Atlas Local image tag. (The Voyage items are superseded.)
