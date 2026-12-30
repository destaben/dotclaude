---
name: github-ops
description: "Daily GitHub operations through a configured GitHub integration or authenticated gh CLI. Use with Google Gemini only; never trigger Claude-powered review workflows."
---

# GitHub operations in Antigravity

Use a GitHub integration only when its tools are visible in the current Antigravity session. Otherwise use `gh` only if installed and authenticated. If neither is available, stop and tell the owner what needs connecting; do not assume the previous Claude GitHub MCP is available.

## Safe operations

- **Open a PR:** use `commit-and-pr`; do not open it directly from this skill.
- **Open an issue:** only when explicitly asked. Check the project's `.github/ISSUE_TEMPLATE/` first; otherwise use `references/ISSUE_TEMPLATE/` beside this skill. If neither fits, ask before inventing a one-off format.
- **Check PR status:** ask for checks/status only. Read the diff only when code review is needed or requested.
- **List PRs/issues:** use narrow filters instead of paging through everything.
- **Comments:** post only when explicitly asked. Avoid duplicate status comments; update in place when possible.
- **Workflow runs:** only inspect or wait for a run when the owner asks or the current task requires verification. Never rerun a workflow or post a trigger comment without explicit approval.

## Local-only reviews

PR reviews run locally via `/release` (`bug-hunter` + `documenter`). Do not configure, trigger, or wait on automated CI PR-review workflows.

## Never

- Force-push through any GitHub operation.
- Close or merge a PR without being asked.
- Push to `main`.
