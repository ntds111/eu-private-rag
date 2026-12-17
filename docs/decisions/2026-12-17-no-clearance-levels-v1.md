# No clearance levels in v1

**Status:** decided by a human, 2026-12-17 (raised by the architect review of docs/PLAN.md)

**Decision:** Drop per-chunk clearance / `sensitivity_level` filtering for v1. Everyone sees the same screened text.

**Why:** Only screened, safe text is indexed, so a clearance filter has nothing to filter. Storing a variant of each chunk per level would put sensitive text back into the index and break "secrets never indexed".

**Trade-off accepted:** No role-based answers in v1. Per-role access comes later as a separate access-control layer, not inside the index.
