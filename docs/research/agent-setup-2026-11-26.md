# Agent setup research: running many agents in parallel, team-compatible

Researched Thu 2026-11-26 in three parallel web-research passes plus checks on a Linux laptop (Arch/Hyprland, 12 cores, 15 GB RAM, RTX 3060 with 6 GB).
Items marked **UNVERIFIED** could not be confirmed.

---

## 1. Gemini API keys: limits and billing

- **Limits** ([AI Studio billing](https://aistudio.google.com/docs/billing)):
  - The real limits are rate limits and a **project spend cap** you set yourself at aistudio.google.com/spend. A 429 means the cap was hit. Don't set it too high, in case the key leaks.
  - A 503 means the model is overloaded: retry or switch model.
  - Leaked keys get revoked.
- **Use the Gemini skill** ([google-gemini/gemini-skills](https://github.com/google-gemini/gemini-skills)) in any agent harness, so agents use current model IDs and APIs.
- **Billing gotchas** ([AI Studio billing](https://aistudio.google.com/docs/billing), [plans](https://aistudio.google.com/docs/google-ai-plans)):
  - Since March 2026, Cloud free-trial and Welcome credits cannot pay for the Gemini API.
  - Promo credits on a Prepay account apply only after at least $5 of paid balance.
  - New paid accounts start at Tier 1, which comes with spend caps.
  - Google AI Pro and Ultra plans include monthly API credits (Pro $10, Ultra $40–100) that you claim in AI Studio.

## 2. Google stack as of late Nov 2026

| Product | Status | Use it? |
|---|---|---|
| **Antigravity CLI `agy`** (1.5.18 installed) | Google's main coding agent. Consumer Gemini CLI users moved here on 18 Jun 2026 ([blog](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/), 19 May 2026) | **Yes: this is the Google lane** |
| Antigravity App 2.0 (2.35.2) | Desktop "command center": Swarm board, worktree mode, browser agent. Linux tarball from [antigravity.google/download](https://antigravity.google/download?os=linux); the AUR package `antigravity-latest-bin` is a community repack | Optional, for a visual view of agy work |
| Gemini CLI | Paid API keys, Vertex and Code Assist Enterprise only; "not optimized for Gemini 4+" | No |
| Jules | No new sessions since 11 Nov; shuts down 31 Dec 2026 ([changelog](https://jules.google/docs/changelog/)) | No |
| Firebase Studio | Shuts down 22 Mar 2027 | No |
| AI Studio Build mode | Vibe-codes a full-stack app and deploys it to Cloud Run | Maybe, for throwaway prototypes |
| Stitch | Text-to-UI designs; exports to Antigravity or Figma; has an MCP server | Yes, for UI mockups |

### agy multi-agent features
Sources: [antigravity.google/docs](https://antigravity.google/docs/) (swarm, dynamic-workflows, subagents, remote-agents, remote-control, cli/headless) and the local `agy changelog`.

- **`/swarm <task>`** turns the conversation into a coordinator.
  - It spawns named workers plus one `@verifier` per 2–4 workers.
  - Watch them with `/swarm board` (Alt+S).
  - Workers that edit code get `workspace: share` or `branch`.
  - Every worker draws from your quota.
- **`/run-workflow`**: the agent writes a Python orchestration script using `agent(...)`, `parallel(...)`, `pipeline(...)` and `phase(...)`, and it runs after you approve it.
  - Save reusable scripts under `scripts/*.py`.
  - One failure in a `parallel` batch cancels the rest of that batch.
- **Subagents** are `.agents/agents/<name>.md` files with YAML frontmatter.
  - `workspace: branch` gives the subagent its own git worktree.
  - `model` can be `inherit`, `flash` or `pro`.
  - Invoke one with `@name` or `agy --agent <name>`.
- **Orchestrator model** (`/model`): one model plans (Neon, Carbon or Argon) and another executes (Hydrogen).
- **Remote agents** (`agy --remote-agent`) run in Google's cloud against GitHub repos and need a paid plan.
  - Not available remotely: local MCP servers, plugins, skills, and `-p`.
  - How many can run at once, and whether they open PRs: UNVERIFIED.
- **Remote Control** (`agy remote-control start`): watch and steer every CLI session from a browser, including on a phone.
- **Headless fan-out:** run `agy -p "…" --output-format json` once per worktree.
  - Approval prompts that nobody answers are silently denied, so pre-allow the commands you need in `permissions.allow`.
- **Project files agy reads:**
  - `AGENTS.md` and `GEMINI.md` (but **not** `CLAUDE.md`)
  - `.agents/rules/*.md`, `.agents/skills/`, `.agents/hooks.json`, `.agents/mcp_config.json`
  - Confirmed in the local built-in docs.
- **Migrating a Claude Code setup:** `agy plugin import claude`, or the built-in `migrate-agent-settings` skill.

### Plans, quotas, terms of service
- **The current agy login is a paid Google AI plan.** It lists Claude Opus/Sonnet 5.5, Neon and Carbon, which also unlocks `/teamwork`, `/boost`, remote agents and the Orchestrator.
- **Quota buckets are separate:** Gemini and Claude/GPT each have their own 5-hour window plus a weekly cap. Putting some agy workers on Claude 5.5 spends a second bucket.
- **API-key mode:**
  - Set `{"modelProvider":"gemini"}` in `~/.gemini/antigravity-cli/settings.json`, or for a single session via `--settings`, plus `GEMINI_API_KEY`.
  - It gives Gemini 4 only, local features only, billed per token.
  - The environment variable alone does nothing, and `.env` files are ignored.
- **ToS ([Antigravity FAQ](https://antigravity.google/docs/faq?id=GoogleAntigravity), confirmed 26 Nov):**
  - Using third-party software with an **Antigravity login** is a ToS violation. The FAQ names **Claude Code, OpenClaw and OpenCode** as examples.
  - "Wrapping agy inside third-party coding agents or applications, or automating account rotation, is not supported under consumer plans."
  - The docs call headless `agy -p` "intended for direct scripting and CI workflows". Whether a personal script counts is debated on the forum, with no binding answer.
  - [Ban waves have been reported](https://discuss.ai.google.dev/t/urgent-mass-403-tos-bans-on-gemini-api-antigravity-for-open-source-cli-users-paid-tier/124508).
  - **Consequences for us:**
    - Use the consumer login **only inside official tools** (agy TUI, `/swarm`, `/run-workflow`, remote agents, the App).
    - Never let Claude Code, opencode or an orchestrator invoke agy.
    - For anything programmatic, use an **API key**; that is the sanctioned route.
  - Avoid the AUR "account switcher" and "proxy" Antigravity packages.

## 3. Parallel-agent cockpits on Linux (verified on GitHub and AUR, 26 Nov)

| Tool | Install | Agents it drives | Notes |
|---|---|---|---|
| **[Orca](https://github.com/stablyai/orca)** (MIT, ~140k★, v1.4.278 26 Nov) | AUR `stably-orca-bin` | Claude Code, agy, opencode, Codex, Cursor | Desktop + mobile app; GitHub/Linear issues become worktrees; a coordinator runs worker agents. Ships daily, so pin a build. **Don't run agy with the consumer login inside Orca**: the FAQ wording ("wrapping agy inside third-party … applications") covers it. Use Orca for Claude Code and opencode, or for agy on an API key |
| **[workmux](https://github.com/raine/workmux)** (MIT, 3k★) | `cargo install workmux` (needs tmux) | all CLIs | Terminal-native and light on RAM: one worktree per tmux window, `workmux merge` |
| [Agent of Empires](https://github.com/agent-of-empires/agent-of-empires) (5k★) | AUR `agent-of-empires-bin` | CC, agy, opencode, Codex | TUI + web UI, Docker sandboxes, phone view |
| [Emdash Classic](https://github.com/generalaction/emdash) (6k★) | AUR `emdash-bin` | all | Desktop app; worktrees and SSH |
| Vibe Kanban (29k★) | `npx vibe-kanban` | CC, opencode, Codex (no agy) | Vendor shut down 10 Apr 2026 ([blog](https://vibekanban.com/blog/shutdown)); now community-run, no cloud |
| Claude Squad, ccmanager | AUR / npm | CC, opencode, Codex | Older; agy support missing or limited |
| Conductor | macOS only | – | Acquired by Meta 4 Nov; no new users |

**Capacity on this laptop:** 15 GB RAM, of which about 7–8 GB is used at idle.
- Three `claude` processes take about 1.5 GB RSS, and their MCP servers add about 1.4 GB.
- Plan on **4–6 local agents at most**, and switch off heavy MCP servers inside worktrees (e.g. the pentest MCP).
- Push overflow to the cloud: agy remote agents, Claude Code cloud sessions, or the `@claude` GitHub App.

## 4. One config source for the whole team

| Tool | Instructions | Skills (project) | MCP (project) |
|---|---|---|---|
| Claude Code ≥ 2.1.277 | `CLAUDE.md` containing `@AGENTS.md` (reads AGENTS.md natively only when there is no CLAUDE.md) | `.claude/skills` **only** | `.mcp.json` |
| agy | `AGENTS.md` / `GEMINI.md`, `.agents/rules/` | `.agents/skills` | `.agents/mcp_config.json` |
| opencode | `AGENTS.md` (falls back to CLAUDE.md) | `.agents`, `.opencode`, `.claude` skill dirs | `opencode.json` (`mcp` key) |
| Codex | `AGENTS.md` | `.agents/skills` | `.codex/config.toml` |
| Cursor | `AGENTS.md` | `.agents`, `.cursor`, `.claude` skill dirs | `.cursor/mcp.json` |

Sources: [Claude Code memory](https://code.claude.com/docs/en/memory#agents-md) and [skills](https://code.claude.com/docs/en/skills) docs, [Antigravity rules](https://antigravity.google/docs/rules), [opencode skills](https://opencode.ai/docs/skills), [Cursor skills](https://cursor.com/docs/context/skills).

**Recipe**
- `AGENTS.md` is the single source of truth, and `CLAUDE.md` is just `@AGENTS.md`. Both are done in this repo.
- Install skills with [`npx skills`](https://github.com/vercel-labs/skills) (41k★): `npx skills add <repo> --skill <name> -a claude-code -a antigravity -a opencode -a codex -a cursor`.
  - It installs into `.agents/skills`, symlinks into `.claude/skills` and writes `skills-lock.json`.
  - Use `--copy` for Windows teammates.
- Add MCP servers with `npx add-mcp <url> -a …`.
  - It only writes agy's global config, so write `.agents/mcp_config.json` by hand.
  - Alternatively, [rulesync](https://github.com/dyoshikawa/rulesync) has agy targets.
  - Commit only OAuth URLs or `${ENV}` placeholders.
- Skip **Ruler**: it writes agy's legacy `.agent/` paths.
- Skip plugins for team sharing. Skill folders are the portable unit; Agent Plugins 1.0 is not uniform across tools.

## 5. Team workflow for parallel agents

- **One queue:** GitHub Issues plus a Projects board. The assignee is the lock (cf. the lock files in [Anthropic's 16-agent compiler write-up](https://www.anthropic.com/engineering/building-c-compiler)).
- **Hour 0:** a "contract PR" with the schema, API types, route stubs and design tokens. After that, the lanes don't collide.
- **Lanes:**
  - 1 issue = 1 worktree = 1 small PR, with owned paths. Plan on at most 3–5 agents per human.
  - One planner assigns the work; workers don't coordinate with each other.
- **Merging:**
  - Merge the lanes others depend on first, one PR at a time, then rebase the rest.
  - The lockfile, router and schema each get a single owner.
  - Each worktree gets its own `PORT` and DB. Claude Code copies `.env` into worktrees via `.worktreeinclude`.
- **Gates:** required CI (typecheck, lint, tests, build), plus a preview deploy per PR.
- **"Automatic" issue → PR:**
  - The `@claude` GitHub App: `/install-github-app`, then `claude setup-token` saved as `CLAUDE_CODE_OAUTH_TOKEN` ([docs](https://code.claude.com/docs/en/github-actions)).
  - Orca turns issues into worktrees.
  - agy remote agents.
  - Jules and the Gemini Code Assist GitHub App are gone.

## 6. Services: free tiers and setup

| Service | Free tier / credits | Install | MCP | Notes |
|---|---|---|---|---|
| Google Gemini | `gemini-4-hydrogen` on the free tier | `uv add google-genai` · `pnpm add @google/genai` | Gemini API docs MCP | A personal AI Studio key |
| Tavily | 1,000 credits/month | `uv add tavily-python` · `pnpm add @tavily/core` | Remote `https://mcp.tavily.com/mcp/` | Key. There's an official [Tavily × Gradium integration](https://docs.tavily.com/documentation/integrations/gradium) |
| Gradium | 45k credits/month (~1 h TTS) | `uv add gradium` (Python only); `uvx gradium tts "Hello" -o out.wav` | Beta `https://mcp.gradium.ai/mcp` | Get a key |
| ClickHouse | Cloud trial $300 / 30 days; chDB runs locally | `uv add chdb clickhouse-connect` | [`mcp-clickhouse`](https://github.com/ClickHouse/mcp-clickhouse) | Decide when to start the trial. ClickHouse owns Langfuse (LLM tracing) |
| Vonage Verify v2 | Trial ~€2, **sends to test numbers only** | `uv add vonage` · `pnpm add @vonage/server-sdk` | – | **Register your phone as a test number**; send one test SMS |
| Aikido | Free: 2 users, 10 repos | GitHub App; [Safe Chain](https://github.com/AikidoSec/safe-chain); Zen (`@aikidosec/firewall` / `aikido_zen`) | `npx -y @aikidosec/mcp` | Connect the repo from the first commit |
| distil labs | – | `curl -fsSL https://cli-assets.distillabs.ai/install.sh \| sh` (read it first), `distil signup`, `distil skill install` | Claude Code skill | Run one [onboarding example](https://github.com/distil-labs/distil-labs-onboarding-examples). **Local inference is officially vLLM on GPU only** ("Ollama is not supported"): a small GPU means a small student model, a hosted deployment, or DIY GGUF (UNVERIFIED) |

## 7. Add-ons worth installing (repos verified 26 Nov)

- **Design:**
  - [Impeccable](https://github.com/pbakaus/impeccable) (117k★): a design vocabulary plus critique. `hallmark` is already installed, so pick one as the default.
  - The [anthropics/skills](https://github.com/anthropics/skills) `frontend-design` skill.
- **Browser testing:**
  - [Playwright CLI + skills](https://github.com/microsoft/playwright-cli) uses fewer tokens than the Playwright MCP.
  - [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp).
- **UI:** the [shadcn MCP](https://ui.shadcn.com/docs/mcp), plus [Stitch skills + MCP](https://github.com/google-labs-code/stitch-skills).
- **Security:**
  - [Trail of Bits skills](https://github.com/trailofbits/skills) (Semgrep/CodeQL, supply chain)
  - Aikido Safe Chain
  - gitleaks as a pre-commit hook
  - trivy (already installed)
- **Demo video:**
  - [Remotion skills](https://github.com/remotion-dev/skills) turn the demo video into code.
  - For a screen recorder on Hyprland, use OBS or gpu-screen-recorder. Check that screen sharing through `xdg-desktop-portal-hyprland` works (Loom in Chrome needs it).
- **Evals (if you fine-tune with distil labs):**
  - The headline number is distil's built-in teacher/base/tuned report.
  - Our own table: [promptfoo](https://www.promptfoo.dev/docs/providers/vllm/) or [inspect-ai](https://inspect.aisi.org.uk/providers.html) against vLLM (`base` vs `model`), plus a cloud-model column.

## 8. Skip list
Gemini CLI · Jules · Firebase Studio · Conductor (macOS-only) · Ruler · Vibe Kanban's cloud features (shut down) · the AUR Antigravity account-switcher and proxy packages (ToS).

## Main sources
- Google: [Antigravity docs](https://antigravity.google/docs/) · [AI Studio models](https://aistudio.google.com/docs/models) · [Gemini 4 Hydrogen model card](https://deepmind.google/models/model-cards/gemini-4-hydrogen/) · [9to5Google, 12 Nov 2026](https://9to5google.com/2026/11/12/gemini-4-hydrogen/)
- Orchestration: [Orca](https://github.com/stablyai/orca) · [workmux](https://github.com/raine/workmux) · [Claude Code worktrees](https://code.claude.com/docs/en/worktrees)
- Services: [distil labs docs](https://www.distillabs.ai/docs/) · [Tavily MCP](https://docs.tavily.com/documentation/mcp) · [Gradium docs](https://docs.gradium.ai/guides/installation) · [Aikido MCP](https://help.aikido.dev/ai-and-dev-tools/aikido-mcp) · [Vonage Verify v2](https://developer.vonage.com/en/api/verify.v2) · [Langfuse joins ClickHouse](https://langfuse.com/blog/joining-clickhouse)
