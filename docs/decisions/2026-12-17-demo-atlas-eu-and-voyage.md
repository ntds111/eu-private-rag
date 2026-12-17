# Demo: Atlas EU for the demo, local Atlas for tests; Voyage AI embeddings

**Status:** decided by a human, 2026-12-17 (MongoDB-sponsored buildathon in Berlin)

**Decision:**
- The demo runs on MongoDB Atlas in an EU region (Frankfurt or Ireland). Tests and offline work use the `mongodb/mongodb-atlas-local` Docker image. The code is the same; only `MONGODB_URI` differs.
- Embeddings use Voyage AI. Only screened text and screened questions are sent.

**Why:** The MongoDB judges will look for Atlas Vector Search and MongoDB's own tooling, and the MongoDB for Startups program offers Atlas credits and Voyage tokens.

**Trade-offs accepted:**
- This brings Atlas forward from "later" (it amends `2026-12-17-mongodb-local-then-atlas-eu.md` for the demo).
- Atlas and Voyage become data processors, and the demo needs internet access.

**To verify:** where Voyage processes data, before claiming EU-only processing; the Voyage model name and its embedding dimension; and the Atlas Local image tag.
