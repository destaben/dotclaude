# 0007 — Antigravity plugin source and local state

- Date: 2026-12-30
- Status: accepted

## Decision

1. Keep Claude Code's `.claude/` package and Antigravity's native plugin as separate runtime formats. The Google-only plugin source lives under `antigravity/`; it contains converted agents, rules, and only dotclaude-owned skills.
2. Install the plugin into the existing global `migrated-settings` plugin directory. The installer manages only files present under `antigravity/`, one file at a time; it does not replace the plugin directory wholesale. Local memory, `mcp_config.json`, third-party skills, and archived legacy skills are extra local content and must survive updates and uninstall.
3. Keep account sign-in, model choice, Google Workspace OAuth, Antigravity permission settings, and local MCP executable paths out of Git. The plugin rule can state the intended Google-only policy, but the Antigravity App's permission rules remain an owner-managed UI setting.
4. Install using symlinked files by default, consistent with decision 0003; `--copy` is the fallback if the Antigravity App does not follow linked plugin files. Uninstall removes only unchanged repo-owned files and leaves the plugin root and any local extras intact.
5. Omit `session-cost-report` and PR cost footers from the Antigravity profile: Google AI plans are flat subscriptions checked via `/usage` or **Settings → Usage**, so API-priced cost tables add noise rather than billing clarity (brief token counts remain optional when directly visible). Keep `/auto` bounded to post-approval Antigravity `/goal` work and disable the remote Claude `worker`, since both legacy runners depend on the Claude CLI.

## Consequences

- Editing the repository-owned Antigravity plugin updates the installed profile when symlinks are supported; otherwise re-run the installer with `--copy`.
- The current `codebase-memory-mcp` configuration remains local because its executable path is machine-specific. Other users must connect their own MCP servers and Google Workspace account in Antigravity.
- A standalone repository checkout does not contain personal memory or third-party Claude skills. Those remain user-local, by design.
- The `claude-pr-review.yml` GitHub workflow is not part of this plugin and is not changed by the installer. If its repository secret is configured, it may still invoke Claude independently.
