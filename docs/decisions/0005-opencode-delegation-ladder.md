# 0005 — OpenCode delegation ladder

- Date: 2026-12-06
- Status: accepted

## Decision
OpenCode V2 has no native model fallback chain (`model` is one value), so resilience lives in the
delegation layer. Add an ordered ladder of tiny `opencode/agents/ladder-*.md` subagents — DeepSeek
V4.1 Flash Free, Hy4 Flash Free, `claude-agent/haiku`, `opencode/claude-haiku-5-5` — and a policy
file, `opencode/delegation-ladder.md`, that says when to advance a rung (launch error, timeout,
two failed attempts), how to verify a rung (non-empty `git diff --stat` on the expected files plus
the task's own acceptance command), and what a delegable task must contain (goal, files in scope,
runnable acceptance check, size limit). Rung 5 is the orchestrator doing the work itself. The
ladder is followed by instruction, not enforced.

## Alternatives rejected
- **Native fallback chain:** none in OpenCode V2; there is no config for a second model.
- **Instructions only, no ladder agents:** instructions cannot pin a model per rung, so every
  rung would inherit the current default and falling to a different model would not be possible.
- **A local Ollama rung:** unreliable. In the benchmark the local models scored 1/7 and showed no
  tool use, so a rung there would waste attempts before failing anyway.
- **A duplicated OpenCode copy of the Claude agents:** it breaks the single source of truth. The
  ladder agents stay one line long and the real agent bodies remain in `~/.claude/agents/`.

## Evidence
On 2026-12-06, six chained agentic tasks with hidden tests on a small Python project were run once
per model, graded as seven checks (the six tasks plus a check that the project's own tests stay
green). Haiku, DeepSeek V4.1 Flash Free and Hy4 Flash Free each scored 7/7. Local Ollama
`qwen3:4b` and `qwen2.5-coder:7b` on a 4 GB GTX 1650 scored 1/7 each: no tool use, and one of them
claimed completion without changing a file. This is a single run per model, not a repeated
measure, and cost was not measured.

`claude-agent/haiku` is OpenCode's built-in Claude Agent provider, which runs Claude Code on the
machine (see the OpenCode providers documentation); it launched and completed the run on the
same date. The zero-retention claim for rungs 1 and 2 is what the OpenCode console models page
stated that day; it is the provider's statement, not something verified here.

## Consequences
- A rung that falsely reports "done" is only caught if the orchestrator verifies the diff and runs
  the acceptance command; a task with no runnable check is not delegable.
- The first two rungs are free models used only for non-sensitive code; sensitive work starts at
  rung 3 or 4 and design or secrets work stays with the orchestrator. Rung 4 (Haiku through
  OpenCode Zen) is acceptable for sensitive code without secrets: the OpenCode Console privacy page
  states 30-day retention under Anthropic's data policy and no training use. The owner accepted
  that on 2026-12-06; it is the provider's statement and has to be re-read if it changes.
- Zero retention for the free rungs is the provider's claim at benchmark time. It has to be
  re-checked when free models rotate, which happens roughly monthly; only that agent's `model:`
  line changes then.
- Rung 3 spends the owner's Claude plan quota, so bulk work prefers rungs 1 and 2.
- Nothing enforces the order: a run that starts at the wrong rung or skips verification is a
  process failure the orchestrator must avoid by following the file.
