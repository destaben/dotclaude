# Claude Code compatibility (OpenCode)

The owner's workflow lives in `~/.claude` and is the single source of truth. Never copy,
duplicate or edit those files unless asked; read them when needed.

- Slash commands (`/plan`, `/release`, `/pr`, `/auto`, `/council`) are not native here.
  When the user types one, read `~/.claude/commands/<name>.md` and follow it, using the
  rest of the line as `$ARGUMENTS`.
- Agents: when a command or skill says to invoke an agent (planner, implementer,
  bug-hunter, documenter, council-*, token-auditor), read `~/.claude/agents/<name>.md`
  and follow its body (via the task tool with the general agent if available, passing the
  body as the prompt). Ignore Claude-only frontmatter (`name`, `model`, `effort`): use
  the current default model. Treat `tools` as a restriction you impose on yourself: if
  it does not list edit/write/bash, do not use them.
- Skills: use `~/.claude/skills/<name>/SKILL.md` when a task matches its description.
- Memory: if it exists, read `~/.claude/projects/<project path with / replaced by ->/memory/MEMORY.md`
  at the start and follow its links.
- Tool names differ (Read, Grep, Edit...). Map them to the equivalent tool you have.
  If a step needs a tool or MCP server you lack, skip it and say so.
