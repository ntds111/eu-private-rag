# Model IDs

The one place agents look up model IDs. **Verify before hardcoding**: these change monthly.
Product code should read its model IDs from a single config file (e.g. `src/config/models.ts` or `app/config.py`), never from string literals.

Last verified: 2026-11-26 (Gemini), 2026-12-16 (Claude).

| Vendor | ID | Use |
|---|---|---|
| Gemini | `gemini-4-hydrogen` | fast default, free tier |
| Gemini | `gemini-4-carbon` | strongest |
| Gemini | `gemini-3.8-flash` | cheap |
| Claude | `claude-opus-5-5` | hardest reasoning, coordinator, security review |
| Claude | `claude-sonnet-5-5` | default for building |
| Claude | `claude-haiku-5-5` | cheap, fast, high volume |

In Claude Code agent and skill files, use the aliases `opus`, `sonnet`, `haiku` instead of these IDs.
Sources: `gemini-docs` MCP / [Gemini models](https://ai.google.dev/gemini-api/docs/models), [Claude models overview](https://platform.claude.com/docs/en/about-claude/models/overview).
