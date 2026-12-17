# Model IDs

The one place agents look up model IDs. **Verify before hardcoding**: these change monthly.
Product code should read its model IDs from a single config file (e.g. `src/config/models.ts` or `app/config.py`), never from string literals.

Last verified: 2026-11-26 (Gemini), 2026-12-16 (Claude), 2026-12-17 (Mistral).

| Vendor | ID | Use |
|---|---|---|
| Gemini | `gemini-4-hydrogen` | fast default, free tier |
| Gemini | `gemini-4-carbon` | strongest |
| Gemini | `gemini-3.8-flash` | cheap |
| Claude | `claude-opus-5-5` | hardest reasoning, coordinator, security review |
| Claude | `claude-sonnet-5-5` | default for building |
| Claude | `claude-haiku-5-5` | cheap, fast, high volume |
| Mistral | `mistral-small-latest` | product chat model (called live 2026-12-17) |
| Mistral | `mistral-medium-latest` | product chat fallback on overload; **not yet called** |
| Mistral | `mistral-embed` | product embeddings, 1024 dims (called live 2026-12-17) |

Mistral IDs live in `src/eu_private_rag/config.py`. Per docs.mistral.ai (checked 2026-12-17), `mistral-medium-latest` points to Mistral Medium 3.5 (`mistral-medium-3-5`). The models page lists no pinned ID for the current Small (Small 4 is listed without an API ID; `mistral-small-2506` is deprecated, retirement 2026-07-31) or for `mistral-embed` (listed as version 23.12). UNVERIFIED: which dated IDs the `-latest` aliases resolve to; pin them once confirmed.

In Claude Code agent and skill files, use the aliases `opus`, `sonnet`, `haiku` instead of these IDs.
Sources: `gemini-docs` MCP / [Gemini models](https://ai.google.dev/gemini-api/docs/models), [Claude models overview](https://platform.claude.com/docs/en/about-claude/models/overview)., [Mistral models](https://docs.mistral.ai/getting-started/models/models_overview/).
