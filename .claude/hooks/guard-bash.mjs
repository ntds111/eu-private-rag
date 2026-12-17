#!/usr/bin/env node
// PreToolUse hook for Bash. Enforces the parts of AGENTS.md rules 2, 9 and 10 that a
// machine can check, so they hold even in bypassPermissions ("Yolo") and auto mode.
//
// Denies:
//   - pushing to main/master (explicitly, via HEAD:main, or a bare push while on main)
//   - plain force pushes (--force / -f); --force-with-lease on your own branch is allowed
//   - skipping git hooks (--no-verify, commit -n), which would skip the gitleaks pre-commit hook
//   - invoking agy (Antigravity CLI) from an agent, AGENTS.md rule 9
//
// Anything else: no decision, so the normal permission flow (settings.json rules, mode) applies.
// Docs: https://code.claude.com/docs/en/hooks (PreToolUse, permissionDecision)
import { execFileSync } from "node:child_process";

const deny = (reason) => {
  process.stdout.write(
    JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "PreToolUse",
        permissionDecision: "deny",
        permissionDecisionReason: `${reason} (blocked by .claude/hooks/guard-bash.mjs; ask a human instead of working around it)`,
      },
    }),
  );
  process.exit(0);
};

let input;
try {
  let raw = "";
  for await (const chunk of process.stdin) raw += chunk;
  input = JSON.parse(raw);
} catch {
  deny("Hook could not read its input");
}

const cmd = String(input?.tool_input?.command ?? "");
const cwd = input?.cwd || process.cwd();
if (!cmd.trim()) process.exit(0);

// Split on shell separators so "cd x && git push" and "bash -c '...'" are both inspected.
// Quoted strings that are themselves commands (bash -c "git push ...") are inspected as well.
const inner = [...cmd.matchAll(/'([^']*)'|"([^"]*)"/g)].map((m) => m[1] ?? m[2]).filter((q) => /^\s*(git|agy)\b/.test(q));
const segments = [cmd, ...inner]
  .flatMap((c) => c.split(/&&|\|\||;|\||\n|\$\(|`/))
  .map((s) => s.trim())
  .filter(Boolean);
const words = (s) => s.replace(/^["'(]+|["')]+$/g, "").split(/\s+/);

const currentBranch = () => {
  try {
    return execFileSync("git", ["-C", cwd, "branch", "--show-current"], { encoding: "utf8", timeout: 3000 }).trim();
  } catch {
    return "";
  }
};

const PROTECTED = new Set(["main", "master"]);

for (const seg of segments) {
  // agy anywhere as a command word, including inside bash -c "..."
  if (/(^|[\s"'(])agy(\s|$|["')])/.test(seg)) deny("Agents must never invoke agy (AGENTS.md rule 9)");

  // Drop quoted strings (commit messages etc.) before looking at git flags.
  const w = words(seg.replace(/'[^']*'|"[^"]*"/g, "''"));
  const gi = w.findIndex((x) => x === "git");
  if (gi === -1) continue;
  // Skip git's global options (some take a value) to find the subcommand.
  const sub = w.slice(gi + 1);
  let i = 0;
  while (i < sub.length && sub[i].startsWith("-")) {
    i += ["-C", "-c", "--git-dir", "--work-tree", "--namespace"].includes(sub[i]) ? 2 : 1;
  }
  const verb = sub[i];
  const args = sub.slice(i + 1);

  if (verb === "commit" && args.some((a) => a === "--no-verify" || /^-[a-zA-Z]*n[a-zA-Z]*$/.test(a))) {
    deny("Commits must run the pre-commit hooks (gitleaks); --no-verify / -n is not allowed");
  }

  if (verb === "push") {
    if (args.some((a) => a === "--force" || a === "-f" || /^-[a-zA-Z]*f[a-zA-Z]*$/.test(a))) {
      deny("Plain force push is not allowed; use --force-with-lease on your own branch");
    }
    if (args.includes("--no-verify")) deny("git push --no-verify is not allowed");
    const positional = args.filter((a) => !a.startsWith("-"));
    const refs = positional.slice(1); // first positional is the remote
    const targetsProtected = refs.some((r) => {
      const dst = r.includes(":") ? r.split(":").pop() : r;
      const name = dst.replace(/^\+/, "").replace(/^refs\/heads\//, "");
      return PROTECTED.has(name) || (name === "HEAD" && PROTECTED.has(currentBranch()));
    });
    if (targetsProtected) deny("Pushing to main/master needs a human (AGENTS.md rule 10)");
    if (refs.length === 0 && PROTECTED.has(currentBranch())) {
      deny("You are on main/master; push from a feature branch and open a PR (AGENTS.md rule 10)");
    }
  }
}

process.exit(0);
