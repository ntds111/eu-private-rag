# AGENTS.md

These instructions apply to every coding agent in this repo. Antigravity (`agy` and the App), opencode, Codex, Cursor and Claude Code all load it (Claude Code through the `@AGENTS.md` import in `CLAUDE.md`). Keep it short (under ~150 lines) and put details in the linked files.

## What we're doing
_TBD: what we're building, who it's for, and the first end-to-end flow. Record it here once decided._
- **Treat security and privacy as features.** Assume the product will handle secrets and personal data.

## Ground rules
1. **Thin slice first.** Build the thinnest end-to-end path that works, then widen it. Cut scope before you cut quality.
2. **Never put secrets in git.**
   - Keys live in `.env` (gitignored). Add every new variable to `.env.example` with a placeholder and a comment.
   - Never print keys in logs, output or commits. Public scanners find pushed keys within minutes; Google revokes leaked Gemini keys.
3. **Verify before you say "done".** Run the relevant lint, typecheck and tests, or run the app. Say how you verified.
4. **Keep diffs small and focused.** One task per branch. Don't reformat or refactor code you weren't asked to touch.
5. **Add dependencies sparingly.** Prefer well-known packages, pin versions and commit lockfiles. Every dependency shows up in the security scan.
6. **Don't guess APIs, model IDs or endpoints.** Check current docs first (context7, vendor docs or their MCP servers); model names change monthly.
   - The last verified IDs are in [docs/models.md](docs/models.md), with the date they were checked. Re-check them (`gemini-docs` MCP, vendor docs) before hardcoding, and update that file when they change.
   - Product code reads model IDs from **one** config file, never from string literals scattered through the code.
   - When writing Gemini code, use the `gemini-api-dev` / `gemini-live-api-dev` skills.
   - Handle errors in the product:
     - **503** (model overloaded): retry with backoff, then fall back to another model.
     - **429** (spend cap or rate limit): surface it clearly; a human raises the cap.
7. **Document tools as you use them.** Each API, framework or service gets a line in the README section "Tools and services": what it is, where it is in the code, and why we use it.
8. **Record decisions.** When a human settles a product or scope question, write it down in `docs/decisions/` (one short file per decision) so later agents don't re-ask.
9. **Never invoke `agy` (Antigravity CLI) from another agent or tool** (Claude Code, opencode, scripts run by agents, orchestrator apps).
   - Google's terms forbid driving a consumer Antigravity login through third-party software, and accounts get banned for it.
   - For programmatic Gemini use, call the Gemini API with `GEMINI_API_KEY`.
10. **Stop for human decisions.** Agents here often run without permission prompts, so stopping is your job. (Claude Code also enforces part of this list in `.claude/settings.json`; other tools rely on you.)
    - Ask a human first: in Orca with `orca orchestration ask`, otherwise in chat.
    - Ask before anything irreversible or outward-facing:
      - pushing or merging to `main`
      - deploying
      - deleting data or branches
      - publishing or making a repo public
      - sending SMS, email or other messages to real people
      - changing keys
      - spending beyond the task
    - Also ask before product or scope decisions that the task doesn't settle.

## Working in parallel (many agents, several humans)
- **One task = one GitHub issue = one git worktree and branch = one small PR.** Parallel agents never edit the main checkout.
- **The issue assignee is the lock.** Assign yourself, or ask a human to, before starting work.
- **Shared contracts have one owner.** Change the schema, API types, routes, design tokens and lockfiles only in the task that owns them; otherwise ask.
- Rebase on `main` before opening a PR. Humans merge, one PR at a time.
- Give each worktree its own dev-server `PORT` (and database, if any) so parallel instances don't collide.
- The team workflow and copy-paste prompts for coordinators are in **[docs/PLAYBOOK.md](docs/PLAYBOOK.md)**. The Orca mechanics are in the `fleet` skill.

## Repo map and commands
_TBD once the project is scaffolded: dev, test, lint, build, deploy, security scan._
