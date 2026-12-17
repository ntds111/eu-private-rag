# Start here: how this setup works

This is the **human guide**. It explains how to work with AI agents in this repo, and which services to set up and how. (The agents read [AGENTS.md](AGENTS.md); this file is for you.)

**Reading order:**
1. this file
2. [docs/PLAYBOOK.md](docs/PLAYBOOK.md): copy-paste prompts for the coordinator
3. [docs/setup/SETUP.md](docs/setup/SETUP.md): one-time machine setup, for reference

---

## 1. The setup in one minute

| Thing | What it is | Who pays |
|---|---|---|
| **Orca** | Desktop app that runs many coding agents side by side, each in its own copy of the repo (a *worktree*) | free |
| **Claude Code** | Coding agent; our best one for planning, reviewing and security | your Claude subscription |
| **Antigravity (`agy`) in Orca** | Google's coding agent, running on a **Gemini API key** | your Gemini API key (AI Studio) |
| **`agy` in your own terminal** | The same agent on your **Google AI Pro login**, with `/swarm` and cloud agents | your Pro subscription. **Never inside Orca** (Google's terms) |
| **This repo** | The template: rules for agents (AGENTS.md), 15 skills, MCP servers, a security baseline, these docs | |

---

## 2. Working with agents

### 2.1 Roles

| Role | Who | Does |
|---|---|---|
| **Lead** (one person) | you | Runs the **coordinator** agent. Owns the plan (`docs/PLAN.md`) and the GitHub issue board. Is the **merge captain**: decides what goes into `main` |
| **Lane owners** (if others join) | each collaborator | Owns one area (e.g. UI/design, backend/API, ML/LLM). Works on that lane's issues with 1–3 agents in Orca, or with whatever agent tool they like |
| **Agents** | Claude, Antigravity | Write code, tests, reviews and security fixes in their own worktree, and open PRs. They **stop and ask** before merging, deploying, publishing, contacting real people or making product decisions (AGENTS.md rule 10) |

There is **one coordinator for the whole project**, not one per person. More coordinators mean more parallel branches, and the bottleneck is human review, not typing speed.

### 2.2 Words you'll hear

| Word | Meaning |
|---|---|
| **Issue** | A task on GitHub (#4 "Settings page"). The **assignee owns it**, and nobody else touches it |
| **Worktree** | A separate folder with its own branch, so agents never overwrite each other. Orca creates them under `~/orca/workspaces/` |
| **PR** | A pull request: "please merge my branch into `main`" |
| **Contract** | The shared basics everything depends on: data schema, API types, routes, design tokens. It's built and merged **first** |
| **Coordinator** | A Claude Code session (Opus) that plans, starts worker agents, collects their results and merges after your OK |
| **Worker** | An agent the coordinator started for one task, with a role: architect, builder, reviewer, security or researcher (`.agents/roles/`) |
| **Run** | Orca's container for one batch of coordinator tasks and workers |

### 2.3 How one task flows, click by click

1. **The issue exists** on GitHub, e.g. #4, assigned to you.
2. **Create a worktree.** In Orca, click **+** next to the repo → name it `4-settings-page` → agent **Claude Code** → start from **main**.
3. **Prompt it:**
   ```text
   Implement issue #4 (read it with `gh issue view 4`).
   Follow .agents/roles/builder.md. Open a PR that says "Fixes #4" when done.
   ```
4. **The agent works.** It commits on its branch and opens the PR, which shows up in Orca's Source Control panel and on GitHub.
5. **Review.** Tell the coordinator: "review PR #12". A reviewer worker checks it and the coordinator reports the verdict.
6. **Merge.** "merge #12". The coordinator runs `gh pr merge 12 --squash --delete-branch`, and GitHub closes issue #4 automatically because of "Fixes #4".
7. **Everything else updates.** Agents with open branches run `git fetch && git rebase origin/main` before their next PR. The coordinator tells them to.

### 2.4 Five rules that prevent chaos
1. **Only assigned issues.** Nobody works on an issue assigned to someone else, human or agent.
2. **Contract first.** Changes to schema, API types, routes or tokens go only through the lead.
3. **`main` must always work.** Merge one PR at a time, with the lead's OK.
4. **Small tasks** of 1–2 hours, each with an acceptance check ("`just test` passes, `/settings` renders").
5. **Integration check regularly.** Walk the main user flow on the latest `main` every few merges.

### 2.5 Collaborators who don't use Orca
They don't need it. Any agent tool (Claude Code, Cursor, Antigravity, Codex, opencode) picks up the same rules (AGENTS.md) and skills (`.agents/skills`). What matters is the same **issue → branch → PR → lead merges** flow. Orca also runs on macOS and Windows if they want it.

---

## 3. Services and keys

The boilerplate is prewired for these services. Set up only the ones the product needs; each must do real work and get a line in the README's "Tools and services" table.

| Service | What it gives us | Sign up | `.env` variable |
|---|---|---|---|
| **Google Gemini** | LLMs, image generation, voice (Live API), embeddings | aistudio.google.com/api-keys | `GEMINI_API_KEY` |
| **Tavily** | Web search, extract, crawl and research for agents and apps | app.tavily.com | `TAVILY_API_KEY` |
| **Aikido** | Security scanning of the repo (dependencies, code, secrets, IaC) | app.aikido.dev (sign in with GitHub) | `AIKIDO_API_KEY` (only for the MCP server) |
| **ClickHouse** | Very fast analytics DB for events, logs, LLM traces and dashboards | clickhouse.cloud (30-day trial), or local chDB with no account | `CLICKHOUSE_HOST`, `_USER`, `_PASSWORD` |
| **Vonage** | 2FA / Verify (SMS, WhatsApp, email), plus messaging and voice | dashboard.nexmo.com | `VONAGE_API_KEY`, `VONAGE_API_SECRET` |
| **Gradium** | Realtime text-to-speech and speech-to-text | gradium.ai | `GRADIUM_API_KEY` (check the exact name in their docs) |
| **distil labs** | Fine-tunes small models that run offline | `distil signup` in the terminal | (the CLI stores its own login) |

### 3.1 Step by step

After each step, put the key into `.env` (never into chat or git). Then run `just doctor` to see what's set. You can also ask Claude to test a key; it tests without printing it.

1. **Gemini** (5 min):
   1. Create a key at aistudio.google.com/api-keys and put it in `GEMINI_API_KEY`.
   2. Set a spend cap at aistudio.google.com/spend. A 429 means you hit it; don't set it so high that a leaked key could do serious damage.
   3. Also put the key into Orca → Settings → Agents → Antigravity → Environment. Do this **before** creating worktrees, because each worktree copies `.env` when it's created.
2. **Tavily** (5 min):
   1. Sign up at app.tavily.com and copy the API key (it starts with `tvly-`) into `TAVILY_API_KEY`. The free plan gives 1,000 credits a month.
   2. This also activates the Tavily MCP server for all agents. In a project: `uv add tavily-python`, or `pnpm add @tavily/core`.
3. **Aikido** (5 min):
   1. Sign in at app.aikido.dev with GitHub and connect the repo. The first scan takes about a minute.
   2. For the MCP server, create a token under Settings → Integrations → IDE → MCP, put it in `AIKIDO_API_KEY`, then run `just mcp-enable aikido`.
4. **ClickHouse** (optional):
   - **Local (no account):** `uv add chdb` runs ClickHouse inside the app.
   - **Cloud:** the 30-day trial starts at signup, so sign up when you need it. Then run `just mcp-enable clickhouse`.
5. **Vonage** (optional, 10 min):
   1. Sign up at dashboard.nexmo.com. The API key and secret are on the dashboard start page.
   2. **Add your phone number as a test number.** Trial accounts can only send to those.
   3. SDK: `uv add vonage` or `pnpm add @vonage/server-sdk`.
   4. For 2FA, use the Verify v2 API: send a code, then check it.
6. **Gradium** (optional, 5 min):
   1. Sign up at gradium.ai and create an API key.
   2. Python SDK: `uv add gradium`. Quick test: `uvx gradium tts "Hello" -o test.wav`.
   3. Gradium has no official JS SDK, so voice work happens in Python.
7. **distil labs** (optional):
   1. Run `distil signup` (or `distil auth` if you already have an account), then `distil skill install`.
   2. Officially, running the model locally needs vLLM on a GPU. Their hosted deployment is the fallback.

---

## 4. Your checklist

- [ ] Machine setup: `bash scripts/setup/install-system.sh`, `just setup`, `just doctor` ([SETUP](docs/setup/SETUP.md))
- [ ] Gemini key in `.env` and in Orca
- [ ] Tavily key
- [ ] Aikido account, repo connected
- [ ] Any other service the product needs
- [ ] Read [docs/PLAYBOOK.md](docs/PLAYBOOK.md) once, and try the kickoff prompt
