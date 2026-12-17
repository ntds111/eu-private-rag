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

# --- eu-private-rag demo (loads .env without printing it) ---

# Create the Atlas Vector Search index and wait until it is READY
index:
    VIRTUAL_ENV= scripts/mcp/with-env.sh uv run eu-private-rag setup-index

# Screen, encrypt, embed and index data/synthetic into Atlas
ingest:
    VIRTUAL_ENV= scripts/mcp/with-env.sh uv run eu-private-rag ingest

# Ask a question from the terminal, e.g. just ask "What did we discuss with suppliers in Q1?"
ask question:
    VIRTUAL_ENV= scripts/mcp/with-env.sh uv run eu-private-rag ask "{{question}}"

# Start the demo web page on http://localhost:8000
demo:
    VIRTUAL_ENV= scripts/mcp/with-env.sh uv run uvicorn eu_private_rag.web:app --port 8000

# Run the tests
test:
    VIRTUAL_ENV= uv run pytest -q
