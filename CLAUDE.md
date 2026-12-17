@AGENTS.md

<!-- Claude Code v2.1.277+ can read AGENTS.md on its own, but only when no CLAUDE.md exists. This file keeps the import so
     every session (older versions, Bedrock, first session after an upgrade) gets AGENTS.md exactly once.
     Only Claude-specific notes go below; anything that applies to every agent belongs in AGENTS.md. Keep this short. -->

## Claude Code specifics

- **Guardrails are enforced, not just written.** `.claude/settings.json` and `.claude/hooks/guard-bash.mjs` block pushes to `main`, force pushes, `--no-verify`, `agy`, and reading `.env`, and ask before merges, deploys and repo changes. They apply in every permission mode, including bypass. If one blocks you, stop and ask a human; never work around it.
- **Subagents** in `.claude/agents/` (builder, reviewer, security, designer, researcher) wrap the shared briefs in `.agents/roles/`. Delegate reviews, security passes and research to them so their output stays out of your context. Builder and designer run in their own worktree (`isolation: worktree`).
- **Skills** live in `.agents/skills` and are symlinked into `.claude/skills` by `just skills-link`. Add skills with `npx skills add ... -a claude-code ...`; never edit `.claude/skills` by hand.
- **Parallel work without Orca:** `just wt <issue>-<slug>` (= `claude --worktree`) starts an isolated session; `.worktreeinclude` copies `.env` into it.
- **Model choice:** use aliases (`opus`, `sonnet`, `haiku`) in agent files rather than full IDs, so they don't go stale. Product code reads model IDs from one config file (see `docs/models.md`).
