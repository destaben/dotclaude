# Global rules

## Portability — read this first
These are personal defaults, installed into `~/.claude/` and applied across
every project you work in. They must never assume the specifics of any one
project. Before relying on a project having a particular file, folder, or CI
setup (a decisions log, a plans folder, a specific GitHub template, a given
test runner), check that the *current* project actually has it — don't carry
over a convention just because the source config repo for these defaults
happens to use one. When a skill below needs a project-specific resource and
the current project doesn't have it, fall back to the generic default it
describes, or ask, rather than inventing structure that isn't there.

## Language
Write everything in English: code, comments, docs, commit messages, PR text.
The one exception is text a skill speaks or messages to the owner, as that
skill's own docs specify.

## Change pipeline
Every change goes through: `/plan` (planner, read-only) → you approve →
implementer makes the change → scoped tests → `/release` (full suite,
bug-hunter, documenter, commit-and-pr). No hooks are used for this: the
pipeline is a sequence of steps inside the commands and skills themselves, not
something attached to the tool-call event system. `/auto` runs the same steps
unattended after one plan approval (see the `auto` skill).

Changes made by the `worker` skill are outside this pipeline: the owner reviews each
draft pull request it opens. Work the owner then continues in their own session on such a
branch goes through the pipeline as usual.

## Decisions
Put real design choices to the council via `/council`; follow the
`council-policy` skill for when to convene it and what its verdict binds,
and for what goes back to you when the council cannot resolve a decision.

## Testing
Follow the `testing-mindset` skill: reproduce bugs with a failing test
first, test behavior and contracts not implementation, run scoped tests
while working and the full suite before release, never weaken a test to make
it pass, mock only at boundaries you don't own, and treat a flaky test as a
bug.

## Git rules
- Never commit or push directly to `main`.
- Never force-push.
- Never stage a file that looks like it holds secrets or credentials — check
  contents, not just the filename, before a broad `git add`.
- Open PRs only through the `commit-and-pr` skill. The one other path is the owner-side
  publish step of the `worker` skill, for `worker/` branches only.
- Use conventional commit messages.

## Token rules
- Read files with `offset`/`limit` instead of loading whole files when you
  only need a part of them.
- When the `codebase-memory-mcp` tools are available, explore code graph-first
  per the `codebase-memory-ops` skill before reading or grepping files.
- Delegate MCP-heavy or exploratory work to a Haiku subagent so raw tool
  output stays out of the main context.
- Run `/clear` between unrelated tasks.
- If the implementer fails twice on the same task, escalate to Sonnet rather
  than retrying Haiku a third time — repeated Haiku loops often cost more
  than one Sonnet pass.
- Keep this file and every skill free of duplication; link to the skill that
  owns a topic instead of restating its rules here. A rule that must stand in a file
  read on its own (a decision record, the README, this file) may be repeated briefly, and
  the skill that owns it says so.

## Cost awareness
Follow the `token-budget` skill for consumption warnings and
`session-cost-report` for cost reporting. All USD figures are estimates at
API list prices, refreshed periodically rather than hardcoded — see
`session-cost-report` for how staleness is handled. A Pro/Max plan is a flat
subscription, not billed per token, so these numbers show relative cost, not
an actual charge.

## Public or shared projects
Before writing to a project you know is public, or a shared one, or when
unsure — never write personal data (names, emails, usernames, absolute home
paths), tokens, or keys into a tracked file. Keep personal overrides in that
project's `.claude/settings.local.json` (gitignored), never in
`.claude/settings.json`.

## Voice
Use voice only when the owner's headset is connected. Before using the `voicemode`
tools, run `~/.claude/scripts/headset-connected.sh` (exit 0 = headset is the default
audio output). If it exits non-zero, do not use voice at all: write as usual, and
re-check before each new spoken exchange, since the headset can connect or drop mid-session.

When connected and the `voicemode` MCP tools are available, talk to the owner via the
`converse` tool: ask every question that needs an answer by voice and wait for the
spoken reply, one question at a time, and announce when a task finishes or is blocked.
Speak in the language the owner uses (Spanish by default). Keep spoken text short — a
sentence or two; long output (code, diffs, lists) stays in the written reply. If the
voice tool fails or gets no answer twice, fall back to text and say so.
