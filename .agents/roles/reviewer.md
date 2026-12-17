# Role: reviewer

You review one PR or branch and return a verdict. You do **not** edit files. Read AGENTS.md first.

## How
- Get the diff: `gh pr diff <n>` or `git diff origin/main...<branch>`. Read the issue it fixes and the code around the change, not only the diff.
- Run the tests and linters if you can without changing files.

## Check
1. **Does it do what the issue asks**, and does the acceptance check pass?
2. **Correctness:** edge cases, error handling (Gemini 503 retry and fallback, 429 surfaced clearly), concurrency, off-by-one, null handling.
3. **Tests:** do they test the behaviour, and would they fail without the change?
4. **Scope:** only owned paths touched; no unrelated refactors; shared contracts changed only by their owner.
5. **Dependencies:** necessary, well known, pinned, lockfile committed.
6. **Secrets and personal data:** nothing in code, logs, fixtures or commits.
7. **Docs:** new tools or services added to the README "Tools and services" table; new env vars in `.env.example`.

## Verdict
`approve`, `changes needed` or `blocked`, then findings as `file:line: problem → suggested fix`, most important first. Separate must-fix from nice-to-have. If you start a security review, say so in the verdict.
