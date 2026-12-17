# Workspace tasks. Run `just` to list them.

default:
    @just --list

# One-time per clone: git hooks, MCP configs for every agent, Claude skill links
setup:
    git config core.hooksPath .githooks
    node scripts/mcp/sync.mjs
    bash scripts/skills/link-claude.sh
    @test -f .env || echo "Next: cp .env.example .env and fill in your keys (never commit .env)."

# Show installed tools and which keys are set (never prints values)
doctor:
    bash scripts/setup/doctor.sh

# Regenerate MCP configs (Claude Code, Antigravity, opencode, Cursor) from mcp/servers.json
mcp-sync:
    node scripts/mcp/sync.mjs

# Enable an MCP server for all agents, e.g. `just mcp-enable clickhouse`
mcp-enable name:
    node scripts/mcp/sync.mjs --enable {{name}}

# Disable an MCP server for all agents
mcp-disable name:
    node scripts/mcp/sync.mjs --disable {{name}}

# Re-install the skills pinned in skills-lock.json (after editing the lock, or to repair .agents/skills)
skills-restore:
    npx -y skills@1.11.0 install -a claude-code -a antigravity -a opencode -a codex -a cursor
    bash scripts/skills/link-claude.sh

# Mirror .agents/skills into .claude/skills (Claude Code only reads .claude/skills)
skills-link:
    bash scripts/skills/link-claude.sh

# Start Claude Code in an isolated git worktree, e.g. `just wt 12-settings-page` (copies .env via .worktreeinclude)
wt name:
    claude --worktree {{name}}

# Drop records of worktrees whose folders are gone, then list the rest (removes nothing on disk)
wt-prune:
    git worktree prune
    git worktree list

# Secret and vulnerability scan of the working tree
scan:
    gitleaks dir . --redact --no-banner
    trivy fs --scanners vuln,secret,misconfig --skip-dirs node_modules --skip-dirs .venv .
