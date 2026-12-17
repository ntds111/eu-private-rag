#!/usr/bin/env bash
# Claude Code only reads .claude/skills. This mirrors every skill in .agents/skills there as a relative symlink.
# Antigravity, opencode, Codex and Cursor read .agents/skills directly.
# Commit the links (they are relative) so fresh clones and worktrees get the skills without running this first.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p "$root/.claude/skills"
# Remove links whose skill was deleted from .agents/skills
for link in "$root"/.claude/skills/*; do
  if [[ -L "$link" && ! -e "$link" ]]; then rm "$link"; echo "removed stale $(basename "$link")"; fi
done
for d in "$root"/.agents/skills/*/; do
  [[ -f "$d/SKILL.md" ]] || continue
  name="$(basename "$d")"
  link="$root/.claude/skills/$name"
  if [[ -e "$link" || -L "$link" ]]; then continue; fi
  ln -s "../../.agents/skills/$name" "$link"
  echo "linked $name"
done
