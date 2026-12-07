# dotclaude

Personal Claude Code configuration: global rules, agents, skills, commands,
and a non-blocking change pipeline. Public, MIT-licensed, no secrets.

> **This repo is not a project you work inside — it's the source for config
> that gets *installed* into `~/.claude/` (or a project's own `.claude/`) and
> used everywhere else.** Everything under `.claude/`, plus `CLAUDE.md` and
> the GitHub templates, must stay agnostic to dotclaude's own layout — never
> assume some other project has a `docs/decisions/`, a `docs/plans/`, this
> repo's test runner, or any other dotclaude-specific structure just because
> dotclaude itself does. `scripts/validate_repo.py` enforces this
> automatically on every change (see `docs/decisions/0003-shipped-config-is-portable.md`).
> Only `scripts/validate_repo.py`, `tests/`, and the `docs/` folder are
> dotclaude's own dev tooling — those are never installed anywhere.

## Install

```
python3 scripts/install.py                 # user scope (default): -> ~/.claude/
python3 scripts/install.py --mode project --target /path/to/some/repo
python3 scripts/install.py --copy           # copy instead of symlink (default: symlink)
python3 scripts/install.py --dry-run        # preview with no changes
python3 scripts/install.py --uninstall      # remove what a prior run installed
```

- **User scope** (default): installs `CLAUDE.md`, `.claude/settings.json`,
  `.claude/{agents,commands,skills}`, the PR/issue templates (to
  `~/.claude/templates/`), and `session_cost.py` + its config (to
  `~/.claude/dotclaude-scripts/`), and `headset-connected.sh` (macOS-only, to
  `~/.claude/scripts/`; the Voice section of `CLAUDE.md` uses it) — all applied
  across every project you work in afterward. If a real file already sits at
  `~/.claude/scripts/headset-connected.sh`, the installer skips it: delete it or
  run once with `--force`.
- **Project scope**: installs `CLAUDE.md` and `.claude/{agents,commands,skills}`
  into one specific project. Use project scope for a project where you want a
  GitHub Actions workflow (like `claude-pr-review.yml`) to see these agents — a
  CI runner only checks out that project, not your `~/.claude/`. The workflow and
  its `.github/scripts/check_review.py` and `review_context.py` are copied by hand, not by `install.py`.
- Everything is symlinked (or copied with `--copy`) whole, **except
  `settings.json`, which is merged** — every run, not just the first. Your
  existing `hooks`, `theme`, `model`, or anything else dotclaude doesn't own
  is left untouched; only `permissions` (unioned) and `statusLine`/`model`
  (added only if entirely absent) come from dotclaude, and a run that
  changes nothing reports `unchanged`. See
  `docs/decisions/0003-shipped-config-is-portable.md`.
- The installer never overwrites a file that already differs from this
  repo's version unless you pass `--force`; it never touches files it didn't
  create itself. `--uninstall` leaves `settings.json` alone entirely (it's
  merged content, not a file this installer fully owns).

Personal overrides (API keys, local-only permissions) go in that project's
`.claude/settings.local.json`, which is gitignored — never in
`.claude/settings.json`.

## Components

| Type | Name | Purpose |
|---|---|---|
| Agent | `planner` | Read-only analysis and plan output (Sonnet, medium) |
| Agent | `implementer` | Makes the approved change (Haiku, high) |
| Agent | `bug-hunter` | Security, contracts, bad-practice review (Haiku, medium) |
| Agent | `documenter` | Updates docs after review passes (Haiku, low) |
| Agent | `token-auditor` | On-demand context-bloat report (Haiku, low) |
| Agent | `council-*` (contrarian, outsider, first-principles, visionary, executor, chair) | Decision advisors and the binding chair (Sonnet or Haiku) |
| Command | `/plan` | Entry point: planner → plan for approval |
| Command | `/council` | Decision council: quick by default, `full` on request |
| Command | `/auto` | Autonomous mode: you approve the plan once, then it runs unattended to an open PR and pauses across usage-limit resets (each wait capped at 6 h and at most 3 automatic resumes by default, then it stops with a resume command; see the `auto` skill) |
| Command | `/release` | Full pipeline: tests → bug-hunter → docs → PR |
| Command | `/pr` | Commit and open a PR without the full pipeline |
| Skill | `commit-and-pr`, `github-ops`, `testing-mindset`, `release-policy`, `council-policy`, `token-budget`, `session-cost-report`, `remote-hosts`, `auto`, `worker` (needs an owner-listed SSH host with Docker: see "What the owner's host must provide" in its SKILL.md), `mcp-gmail-ops`, `mcp-drive-ops`, `mcp-calendar-ops`, `mcp-docs-ops`, `browser-ops`, `codebase-memory-ops`, `adguard-ops` (passive AdGuard Home DNS analysis; needs an AdGuard Home instance and a vault, see its SKILL.md), `telegram-ops` (read and verify messages in Telegram Desktop through computer use, or through `agent-desktop` when the computer-use tools are absent or the user names it), `ps4-ops` (discover, register, view and drive a PS4 on the LAN with chiaki-ng; computer use on a Mac, bundled scripts and named Settings shortcuts on Linux GNOME/Wayland), `agent-desktop-ops` (drive native apps from the shell with the `agent-desktop` CLI, the alternative when the computer-use tools are not available, as in OpenCode) | See `.claude/skills/*/SKILL.md` |

See `docs/pipeline.md` for the prose walkthrough and `docs/references.md` for
what was adapted from [awesome-copilot](https://github.com/github/awesome-copilot).

## Using this config from OpenCode

[OpenCode](https://opencode.ai) already reads `~/.claude/CLAUDE.md` and `~/.claude/skills/`, but
not Claude Code agents or slash commands. Rather than keep a second copy of them,
`opencode/claude-compat.md` is one short instruction file that tells OpenCode to read
`~/.claude/commands/<name>.md` and `~/.claude/agents/<name>.md` directly and to ignore the
Claude-only frontmatter (`model`, `effort`). It is not installed by `install.py`, which only
manages `~/.claude`. Link it and list it under `instructions` in `~/.config/opencode/opencode.jsonc`:

```
ln -s "$PWD/opencode/claude-compat.md" ~/.config/opencode/claude-compat.md
# opencode.jsonc: { "instructions": ["~/.config/opencode/claude-compat.md"] }
```

The same file makes OpenCode read and write Claude Code's memory in `~/.claude/projects/<dir>/memory/`,
so both tools share one store.

Do not create a global `~/.config/opencode/AGENTS.md` for this: its presence stops OpenCode
falling back to `~/.claude/CLAUDE.md`. Agents there are followed as instructions, not run as
real subagents, so a read-only agent stays read-only by the model's compliance, not by a block.

### The delegation ladder

OpenCode V2 has no native model fallback, so a small task goes to a ladder of subagents and falls
to the next rung when a model is unavailable, a run times out, or the agent fails twice. Rung 1
and 2 are free OpenCode models (non-sensitive code only), rung 3 is Haiku on the Claude plan, rung
4 is Haiku through OpenCode Zen, and rung 5 is the orchestrator doing the work itself. The policy
is `opencode/delegation-ladder.md`; the rungs are the tiny agents in `opencode/agents/`. From the
root of this repo, link both (safe to re-run) and add the policy file to `instructions`:

```
mkdir -p ~/.config/opencode/agents
ln -sfn "$PWD/opencode/delegation-ladder.md" ~/.config/opencode/delegation-ladder.md
for f in opencode/agents/ladder-*.md; do ln -sfn "$PWD/$f" ~/.config/opencode/agents/; done
# opencode.jsonc: add "~/.config/opencode/delegation-ladder.md" to "instructions"
```

A machine opts out of a rung by deleting that symlink; the ladder uses whichever `ladder-*`
agents exist. `install.py` is unchanged, so nothing here is installed automatically. See
`docs/decisions/0005-opencode-delegation-ladder.md` for the benchmark behind the order.

## GitHub PR review and templates

`.github/workflows/claude-pr-review.yml` (this repo's own CI — project
scope, see the Install section to use it in another repo) runs `bug-hunter`
and `documenter` against a pull request — same agents and severity policy
as `/release`, no duplicate agent (see
`docs/decisions/0001-pipeline-and-agents.md`). It's inactive
until you add a `CLAUDE_CODE_OAUTH_TOKEN` secret.
It runs automatically on every non-draft, same-repo PR (`opened`/`synchronize`/`reopened`/
`ready_for_review`; a newer push cancels the run in progress), using
`claude-haiku-5-5` at low effort to keep the per-run cost down, plus the
`@claude review` comment and manual dispatch as a fallback — see
`docs/decisions/0002-cost-and-quota.md` for why. Waiting on that review from a session
is described in `docs/pipeline.md`. The workflow posts only a finished review (it
validates the agent's message with `.github/scripts/check_review.py`, retries
once, then posts a "not reviewed" notice and stays green; a setup error still fails the run). Reviews carry a ledger of findings between pushes (see
`docs/pipeline.md`). `install.py` does not copy the scripts: put `check_review.py` and
`review_context.py` in the project together with the workflow file.

The PR/issue templates are different: they're personal defaults, installed
to `~/.claude/templates/` and used by `commit-and-pr`/`github-ops` in *any*
project — preferring that project's own `.github/` template when it has one.
They also happen to double as this repo's own native GitHub templates. See
`docs/decisions/0003-shipped-config-is-portable.md`.

## Pipeline

<!-- pipeline:start -->
```mermaid
flowchart TD
    A[Change request] --> B["/plan (Sonnet, medium)"]
    B -.->|design choice| Q["/council quick: council-contrarian, council-outsider, then council-chair. /council full adds council-first-principles, council-visionary, council-executor"]
    Q -.-> B
    Q -.->|two cases: see council-policy| U["you: asked with numbered options (push notification if away)"]
    U -.-> B
    B -->|you approve| C["Implement (Haiku, high)"]
    C --> D[Scoped tests]
    D -->|fails twice| E[Escalate to Sonnet]
    E --> D
    D -->|pass| F["/release"]
    F --> G[Full test suite]
    G --> H["Bug hunter (Haiku, medium)"]
    H --> I{Severity}
    I -->|severe| J[Auto-fix, max 2 loops]
    J --> H
    I -->|non-severe| K["Ask you (under /auto: listed in the PR, none applied)"]
    K --> M
    I -->|none| M["Documenter (Haiku, low)"]
    M --> N["Commit and PR (auto-commit)"]
    N --> O[Push branch, open PR]
    O --> P[Session cost footer updated]
```

The diagram's boxes map to the `planner`, `implementer`, `bug-hunter`, and
`documenter` agents (in that order), invoked by `/plan` and `/release`. The
dotted "you" box is an escalation, not a step, so it is not one of those
boxes.
`/council` is the decision step: a quick council (contrarian, outsider, chair)
by default, or a full one (adding first principles, visionary, executor),
whose chair's verdict settles the choice (except the escalation cases in the
`council-policy` skill). `/auto` runs the same stages unattended after one plan approval and pauses across usage-limit resets (see the
`auto` skill). Other entry points sit outside the diagram: `/pr`
runs the `commit-and-pr` skill directly, for a change you've already verified
yourself and don't want the full `/release` pipeline for, and the `worker` skill,
which you start yourself and which publishes its result as a draft pull request for you
to review (the outcomes are in the skill's *Running it* exit codes and its *Publishing* section). The
`token-auditor` agent runs on demand (not part of this diagram) to report context bloat
in `CLAUDE.md`, skills, and agents.

Severe findings are security issues, data loss, failing tests, and broken
public contracts. Everything else asks you first (except under `/auto`, which lists it in the PR instead; see the `auto` skill, and except a PR you have explicitly delegated, where cheap, evident fixes are applied once and the rest listed; see `release-policy`). No step here is a hook —
`.claude/settings.json` has no `hooks` key; this is a sequence of steps
inside `/release` itself.
<!-- pipeline:end -->

## Token efficiency

- Keep `CLAUDE.md` at most 150 lines; put detail in the skill that owns it.
- Read files with `offset`/`limit`; delegate MCP-heavy or exploratory work to
  a Haiku subagent; run `/clear` between unrelated tasks.
- Explore code graph-first when the `codebase-memory-mcp` tools are available
  (see the `codebase-memory-ops` skill).
- Enable only the MCP connectors a given project actually needs.
- `scripts/validate_repo.py` enforces the structural rules above on every PR
  (advisory, via `.github/workflows/docs-check.yml` — it never blocks local
  work).

## Cost reporting

`scripts/session_cost.py` is installed to `~/.claude/dotclaude-scripts/` (see
Install) and reads the current session's transcript from wherever you're
working, printing a Markdown table of estimated USD cost per model from its
pricing config. Pricing is a dated cache, not a hardcoded constant — it
carries `_fetched_at`/`_max_age_days`, and the script warns when it's stale
rather than silently using outdated numbers; see `session-cost-report` for
the refresh procedure. This is an **estimate at API list prices** — a
Pro/Max plan is a flat subscription, not billed per token — and
`commit-and-pr` writes it into every PR body as a footer.
