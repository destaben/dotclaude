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
- Memory: shared with Claude Code, one store, never a second one. See "Shared memory" below.
- Tool names differ (Read, Grep, Edit...). Map them to the equivalent tool you have.
  If a step needs a tool or MCP server you lack, skip it and say so, with one exception:
  the computer-use MCP tools (`mcp__computer-use__*`) are not available here. For a read-only task in
  a native app, check that `agent-desktop` is installed and follow the `agent-desktop-ops` skill
  instead of giving up. Skills that need full-screen control are excluded; for `ps4-ops` that means its Mac and computer-use steps, and its Linux section has its own path.

## GitHub from OpenCode

The `github-ops` skill defaults to the GitHub MCP connector, which OpenCode does not load. Use
`gh` instead, with one caveat: OpenCode may run inside a Flatpak sandbox (`/.flatpak-info`
exists), where `gh` has no token because it lives in the host keyring (`gh auth status` says
"not logged in" while the host is). In that case run every `gh` call on the host:

- `flatpak-spawn --host gh <args>`; check with `flatpak-spawn --host gh auth status`.
- The host does not see the sandbox's `/tmp` or working directory. Pass bodies on stdin
  (`... | flatpak-spawn --host gh issue comment N -R owner/repo --body-file -`), give inline
  `--body` text, and always pass `-R owner/repo` and `--head <branch>` instead of relying on the
  current directory. Plain `git` over SSH works inside the sandbox, so push from there.
- Outside a sandbox, plain `gh` works. Pull requests still go through `commit-and-pr`, and
  closing or commenting on an issue still needs the owner's go-ahead.

## Shared memory

Claude Code and OpenCode read and write the same memory, so nothing is lost when the owner
switches tool. The directory is `~/.claude/projects/<dir>/memory/`, where `<dir>` is the
current working directory with every non-alphanumeric character replaced by `-` (for example
`/a/b/c` becomes `-a-b-c`). If a matching directory already exists under
`~/.claude/projects/`, use it; create the directory only if there is none.

- At the start, read `MEMORY.md` there (the index) and open the files it links when relevant.
- One memory per file, named `<short-kebab-slug>.md`, with this frontmatter:
  `name` (the slug), `description` (one line, used to decide relevance), and
  `metadata.type`, one of `user` (who the owner is, preferences), `feedback` (guidance on how
  to work, with a **Why:** and **How to apply:** line), `project` (ongoing work, goals or
  constraints not derivable from the code; use absolute dates), `reference` (a pointer such as
  a URL or ticket id).
- After writing a file, add one line to `MEMORY.md`: `- [Title](file.md) - short hook`. The
  index holds no memory content and no frontmatter.
- Before saving, read the index and update an existing memory instead of adding a duplicate;
  delete one that turns out to be wrong. Re-read a file just before editing it, since the
  other tool may have changed it.
- Save only what is not already in the code, git history or `CLAUDE.md`. Never save secrets,
  tokens or personal data that does not belong there. Write memories in English.
- A memory is a note from when it was written: check that a file, function or flag it names
  still exists before relying on it.
