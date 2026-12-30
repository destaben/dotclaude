# Plan: Repository-owned Antigravity plugin

## Goal

Make `dotclaude` the maintainable source for the Google-only Antigravity profile already installed on this machine, while keeping Google account state, permissions, MCP credentials, personal memory, and machine-specific data local.

## Scope

- Add an Antigravity plugin source tree under `antigravity/` containing the plugin manifest, Google-only rules, converted custom agents, and Google-compatible versions of `dotclaude`-owned skills. Do not copy the private owner-memory archive, the local codebase-memory MCP command path, third-party synced skills, or the legacy Claude archive into the repository.
- Extend `scripts/install.py` with an `antigravity` user mode targeting the existing `~/.gemini/config/plugins/migrated-settings` plugin. It will install only files present in the repository source tree, preserve additional local items such as `skills/owner-memory`, `mcp_config.json`, and archived skills, and support dry-run, copy/symlink, force, and safe uninstall behavior.
- Update `scripts/validate_repo.py` and tests to validate the Antigravity manifest, component frontmatter, Google-only constraints, and the absence of secrets or personal absolute paths.
- Update `README.md` with Antigravity setup, install/update/uninstall commands, local-only exclusions, required manual Google Workspace and permission setup, and the remaining Claude CI exception. Record the install/source-of-truth boundary in a new decision record.

## Approach

1. Treat `.claude/` and `CLAUDE.md` as the existing Claude Code source; keep Antigravity's provider/tool conversions in `antigravity/` where its format differs.
2. Reuse the installer's existing per-file conflict behavior, but recurse through the Antigravity plugin tree so an update touches only repo-managed files. Never replace the plugin root wholesale; local-only files and extra skill directories must survive install and uninstall.
3. Keep `mcp_config.json` out of the repo because the current server command is machine-local. Keep the 35-note memory archive and its `owner-memory` skill local; the repository rule may reference that optional local skill without containing its contents.
4. Use symlink installation by default, consistent with decision 0003; retain `--copy` for environments where Antigravity does not follow linked plugin files. Validate the installed plugin in the Antigravity UI after installation.
5. Do not change the existing GitHub Claude-review workflow or repo secrets as part of this migration. Document that it can still run automatically if its secret is configured; disabling it is a separate tracked change.

## Risks and boundaries

- Antigravity's documentation describes global plugins under `~/.gemini/config/plugins/` but does not explicitly promise symlink support. If the app does not discover linked files, reinstall this profile with `--copy`.
- Google Workspace OAuth, Antigravity model selection, and Antigravity Settings → Permissions are app-managed and cannot be safely configured by the repo installer. Document the required UI steps; do not store account credentials or permission state in Git.
- Exact 1:1 Claude compatibility is not possible for Claude CLI workflows, Claude-specific browser/widget tools, or the resumable `auto`/remote `worker` runners. Keep those excluded from the repo-managed active profile.
- Preserve the current pre-existing modification to `config/pricing.json`; do not stage or overwrite it.

## Acceptance checks

- `python3 scripts/validate_repo.py` passes with the new Antigravity source tree.
- `python3 -m unittest discover -s tests -v` passes, including install tests for dry-run, copy/symlink, conflict handling, force, uninstall, and preservation of local-only plugin files.
- An install dry-run lists only the Antigravity plugin components; a temporary-target install and uninstall leave unrelated local plugin content intact.
- JSON manifests parse; all Antigravity agent/skill/rule frontmatter validates; repo scanners find no credentials, email addresses, or machine-specific home paths in shipped files.
- In the Antigravity App, `Plugins → Installed` shows the repository-managed plugin enabled, and a Gemini model is selected. Manual Google Workspace and Permission settings are recorded as owner actions, not falsely marked complete.
