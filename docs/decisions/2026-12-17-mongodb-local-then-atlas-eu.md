# MongoDB: local now, Atlas EU later

**Status:** decided by a human, 2026-12-17

**Decision:** Develop and test against local MongoDB (Docker). Add an Atlas adapter, hosted in an EU region (Frankfurt or Ireland), when we deploy.

**Why:** Local is free, works offline and in CI, and keeps all data under our control while we build. Atlas EU gives managed backups and vector search for production.

**Trade-offs accepted:** We will eventually test two setups. Local Mongo has no managed Atlas Vector Search, so vector search sits behind the `ChunkSearch` port and may use a local implementation until the Atlas adapter exists.
