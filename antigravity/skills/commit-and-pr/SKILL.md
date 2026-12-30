---
name: commit-and-pr
description: Stage, commit, push a branch, and open a PR using the configured GitHub integration; do not report session cost.
---

## When the tree is dirty
1. Run `git status`. Never stage with a broad `git add -A` or `git add .` if anything secret-like is present (`.env`, credentials, keys) — stage files explicitly by name instead.
2. Before staging, skim the contents of anything unfamiliar, not just the filename — a file named `notes.txt` can still hold a token.
3. Commit with a Conventional Commits message (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`) describing *why*, not a diff restatement.
4. Push to a feature branch. **Never push to `main`. Never force-push.**
5. **Open the PR by default** — pushing alone is not the end of this skill. Only skip the PR if the user explicitly asks for push-only. Open it through a configured GitHub integration or authenticated `gh` CLI (see `github-ops`), **never starting from a blank body** — don't write a PR body from scratch when a template exists. If neither a GitHub integration nor authenticated `gh` is available, stop and say what connection is missing; don't pretend the PR was opened. GitHub pre-fills new PRs from a template automatically in the web UI, but API-created PRs don't get that for free, so find one yourself, in this order:
   1. The *current project's own* `.github/pull_request_template.md`, if it has one — a project's own convention always wins.
   2. Otherwise, use the personal default at `references/pull_request_template.md` beside this skill. Use it as-is in any project that has no template of its own.
   3. Otherwise, use a minimal inline shape: `Summary`, `Why`, `Test plan` (tested / not tested, per `testing-mindset`), and say in the PR that no template was found.
   Fill in every section and drop a "Severity findings" section entirely if this PR skipped `/release` (e.g. via `/pr`). Do not add a session-cost footer; if a project's own template still contains legacy `<!-- session-cost:start -->` / `<!-- session-cost:end -->` markers, leave them empty.
6. Do not track or report session cost. If actual token usage is directly available and useful, you may note the token count briefly, without converting it to money or inventing numbers.

## If the tree is clean
Say so and stop. There is nothing to commit.

## Branch naming
Prefer a Conventional-Branch-style name: `<type>/<short-slug>`, matching the commit type (e.g. `fix/install-symlink-switch`).
