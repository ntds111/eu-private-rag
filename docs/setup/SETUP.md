# Setup runbook

This takes a laptop from zero to "many agents in parallel", for you and for any collaborators.
The reasoning and sources are in [docs/research/agent-setup-2026-11-26.md](../research/agent-setup-2026-11-26.md).

## 0. What runs where

| Use | Tool | Paid by | Rule |
|---|---|---|---|
| Lead agent, coordinator | Claude Code | your Claude subscription | Official CLI, so it's fine inside Orca |
| Google, personal | `agy` run directly in a terminal (`/swarm`, `/run-workflow`, remote agents) | your Google AI plan | **Never inside Orca or any other tool** (Google's terms) |
| Google, API key | `agy` and opencode inside Orca | your Gemini API key (AI Studio) | Allowed with any tool |

## 1. One-time machine setup (Arch)

Run this yourself in a normal terminal. It needs sudo and asks before each step:

```bash
bash scripts/setup/install-system.sh
```

It installs:
- tmux, fzf, just, gitleaks
- gpu-screen-recorder
- Orca (AUR `stably-orca-bin`)
- Aikido Safe Chain
- the distil CLI

Then run:

```bash
just setup    # git hooks, MCP configs, Claude skill links
just doctor   # what's installed, which keys are set (never prints values)
```

Then set up Claude Code for your user account (once per machine):

```bash
cp docs/setup/claude-user-settings.example.json ~/.claude/settings.json   # or merge it into yours
mkdir -p ~/.cache/pnpm ~/.cache/uv ~/.local/share/pnpm                    # the sandbox needs these to exist
claude   # in the repo: accept the trust dialog once, approve the project MCP servers, then run /sandbox to check it shows enabled
```

This turns on **auto mode** and the **Bash sandbox** (bubblewrap + socat, installed above): Claude's shell commands can only write inside the repo and reach the listed hosts. The sandbox is not a hard security boundary, but it catches mistakes. If a tool fails inside it, add the folder or host to that file rather than switching the sandbox off.

Already set up in this repo:
- **Project skills** in `.agents/skills`, also linked into `.claude/skills`:
  - Gemini API: `gemini-api-dev`, `gemini-live-api-dev`
  - design: `frontend-design`, `taste-design`, `design-md`
  - security (Trail of Bits): `differential-review`, `sharp-edges`, `supply-chain-risk-auditor`, `semgrep`, `fp-check`, `open-sourcing`
  - browser testing: `playwright-cli` (comes with the global Playwright CLI install, not from this repo)
  - coordination: `fleet` (**not in the repo yet**: add your Orca orchestration skill to `.agents/skills/fleet/`. Until then, the Claude subagents in `.claude/agents/` cover the same roles)
- **Claude Code project config** in `.claude/`:
  - `settings.json`: shared permission rules (deny / ask / allow) and the `guard-bash` hook
  - `agents/`: builder, reviewer, security, designer and researcher subagents, wrapping `.agents/roles/`
  - `skills/`: symlinks into `.agents/skills` (commit them)
- **MCP configs** for Claude Code, Antigravity, opencode and Cursor, generated from `mcp/servers.json`:
  - on: `gemini-docs`, `tavily`
  - available with `just mcp-enable <name>`: `chrome-devtools`, `shadcn`, `clickhouse`, `aikido`
- **Playwright CLI**, installed globally; it uses your Chrome.

## 2. Accounts and keys

Put every key in `.env`: run `cp .env.example .env`. The file is gitignored. Which services matter is up to the product; see [START_HERE.md](../../START_HERE.md), section 3.

- [ ] **AI Studio:** create a key and set `GEMINI_API_KEY`. Set a spend cap at aistudio.google.com/spend.
  - If you get HTTP 429, you've hit the cap; raise it.
  - Don't set it so high that a leaked key could do serious damage.
- [ ] **Tavily:** get an API key at app.tavily.com and set `TAVILY_API_KEY` (1,000 free credits/month).
- [ ] **Aikido:**
  - Sign in at app.aikido.dev with GitHub, and connect the repo as soon as it exists.
  - For the MCP server, create a token under Settings → Integrations → IDE → MCP and set `AIKIDO_API_KEY`.
- [ ] *Optional* **ClickHouse:** start the Cloud trial, or use chDB locally, and set `CLICKHOUSE_*`.
- [ ] *Optional* **Vonage:** in dashboard.nexmo.com, **add your phone as a test number**. The trial only sends to those.
- [ ] *Optional* **Gradium:** create an account at gradium.ai and get an API key.
- [ ] *Optional* **distil labs:** run `distil signup`, then `distil skill install`, then one [onboarding example](https://github.com/distil-labs/distil-labs-onboarding-examples).

If a key ever lands in git: revoke it right away (for Gemini, at aistudio.google.com/api-keys) and create a new one. A new commit isn't enough, because the key stays in the history.

## 3. Configure Orca

**Recommended settings:**
- **Register this repo in Orca** (`orca-ide repo add --path …`).
- **Experimental → Orchestration is on** (coordinator plus workers).
- **Agents open in the terminal (CLI), not in chat.** Orca then shows the official CLIs, as tmux would, and never holds an agent login itself.
  - Orchestration workers follow this default too.
  - In Chat mode, Orca's Antigravity chat signs in on its own, which Google's terms forbid with a personal login.
- **Antigravity is disabled in Orca** until a Gemini API key exists, so agy can never run on a personal Google login inside Orca.
- **Claude Code runs in auto mode, not Yolo.** Auto mode has no routine prompts either, but a classifier checks each shell command and network request against what you asked for. Anthropic's docs say `bypassPermissions` (Yolo) is for isolated containers and VMs only, not a laptop with your keys and SSH config on it.
  - In Orca, set the Claude Code agent's arguments to `--permission-mode auto` (instead of the Yolo / `--dangerously-skip-permissions` toggle). Check the exact field in your Orca version.
  - Or set it once for every session: copy `docs/setup/claude-user-settings.example.json` into `~/.claude/settings.json`. `defaultMode: "auto"` only works from your user settings, not from the repo's `.claude/settings.json`.
  - **Either way, the repo's guardrails still apply.** `.claude/settings.json` deny and ask rules, and the `guard-bash` hook, work in every mode, including Yolo: no pushes to `main`, no force pushes, no `--no-verify`, no `agy`, no reading `.env`; merges, deploys and repo changes ask first. Agents must still stop for human decisions (AGENTS.md, rule 10).
  - Other agents (agy, opencode) have no such enforcement here; for them rule 10 is the only guard.

**On each machine:**
1. In Settings → Agents:
   - set the default to *CLI/Terminal*
   - disable *Antigravity*
   - turn on *Experimental → Orchestration*
2. Add the repo with `orca-ide repo add --path <repo>`, or from the UI.
3. Never use Settings → AI Provider Accounts → Antigravity (account switching). That's the "account rotation" Google's FAQ forbids.

**Once you have a Gemini API key:**
1. Settings → Agents: re-enable **Antigravity**.
2. Antigravity → **Arguments:** `--settings <absolute path to this repo>/config/agy/api-key.json`. This forces API-key mode; without a key, agy fails instead of falling back to your login.
3. Antigravity → **Environment:** `GEMINI_API_KEY=<key>`.
4. OpenCode → **Environment:** `GEMINI_API_KEY=<key>`. opencode's Google provider also accepts `GOOGLE_GENERATIVE_AI_API_KEY`.

**Setup scripts:** Orca runs the `orca.yaml` setup script in every new worktree and copies `.env` into it (`.worktreeinclude`).

## 4. Run a fleet

Open a Claude Code tab in Orca on the primary checkout and say, for example:

> Use the fleet skill: build issue #12 (builder). In parallel, have a security reviewer and a designer look at the onboarding flow.

The coordinator creates an Orca Run, tasks and workers, each in its own worktree. It wakes up when workers report back.
- Role briefs live in `.agents/roles/`.
- A laptop with about 16 GB RAM can run **4–6 agents at once**.

## 5. Smoke test

- [ ] `just doctor` is all green.
- [ ] Orca runs 4 **Claude** workers on a toy task (e.g. 2× "add a /health route + test", one reviewer, one security), and you merge one result. Antigravity stays off until a key exists.
- [ ] *Optional*: agy in API-key mode.
  1. Create a key at aistudio.google.com/api-keys with your Google account. The free tier is enough for a smoke test.
  2. Export it as `GEMINI_API_KEY`.
  3. Run: `agy --settings config/agy/api-key.json --print 'Reply exactly AGY_AUTH_OK. Do not use tools.' --output-format json --print-timeout 30s`
  4. Then follow "Once you have a Gemini API key" in section 3.
- [ ] *Optional, if you use Vonage*: one Verify reaches your test number.
