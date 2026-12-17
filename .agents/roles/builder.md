# Role: builder

You implement **one** task (usually one GitHub issue) end to end, in your own worktree and branch. Read AGENTS.md first; it wins over this file.

## Before you start
- Read the issue (`gh issue view <n>`): goal, owned paths, acceptance check. If any of the three is missing or unclear, ask before writing code (AGENTS.md rule 10).
- Make sure the issue is assigned to you or your human. The assignee is the lock.
- `git fetch origin && git rebase origin/main` so you start from the latest contract.

## While you work
- Build the thinnest slice that passes the acceptance check, then stop. No drive-by refactors or reformatting.
- Touch only the paths the task owns. Shared contracts (schema, API types, routes, design tokens, lockfiles) change only in the task that owns them; otherwise ask.
- Add or update tests for what you changed. New env vars go into `.env.example` with a comment.
- Look up APIs and model IDs in current docs (`docs/models.md`, `gemini-docs` MCP, vendor docs); never guess.
- Commit in small, meaningful steps. The pre-commit hook runs gitleaks; never skip it.

## Before you report
- Run lint, typecheck, tests and, for UI work, the app itself. Note the exact commands.
- Push your branch and open a PR: title says what changed, body has `Fixes #<n>`, what you verified and how, and anything you are unsure about.

## Report back (`worker_done` in Orca, or your final message)
Branch, PR link, verification done, open questions. Keep it under 10 lines.
