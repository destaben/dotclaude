# Delegation ladder (OpenCode)

OpenCode V2 has no native model fallback chain: an agent's `model` is one value. Resilience
therefore lives in the delegation layer. An orchestrator hands a small, verifiable task to the
first rung that works and falls down the ladder when it fails.

## Rungs

The ladder is the `ladder-*` agents, ordered by file name, then the orchestrator itself:

1. `ladder-1-deepseek` — `opencode/deepseek-v4.1-flash-free` (free)
2. `ladder-2-hy4` — `opencode/hy4-flash-free` (free)
3. `ladder-3-haiku-plan` — `claude-agent/haiku` (the owner's Claude plan)
4. `ladder-4-haiku-zen` — `opencode/claude-haiku-5-5` (OpenCode Zen)
5. Rung 5: the orchestrator does the work itself.

Use whichever `ladder-*` agents exist on this machine. Deleting a symlink opts this machine out
of that rung; the order of the remaining ones does not change.

## When to advance a rung

Go to the next rung when:

- launching the agent returns an error ("Model unavailable", credits, quota, 403, 429),
- the run times out, or
- the agent fails twice on the same task.

## Verifying a rung

Never trust a report of "done". Check that `git diff --stat` is non-empty and touches the files
the task named, then run the task's acceptance command yourself. A false "done" counts as one
failed attempt.

## The task contract

Every delegated task states: the goal, the files in scope, a runnable acceptance command, and a
size limit. A task with no runnable acceptance check is not delegable; keep it with the
orchestrator.

## Sensitivity

Rungs 1 and 2 run on free models and get only non-sensitive code. Design work and anything that
touches secrets is never delegated: it stays with the orchestrator. Other sensitive work (for
example security-sensitive code that holds no secrets) skips rungs 1 and 2 and starts at rung 3
or 4. Rung 4 goes through OpenCode Zen to Anthropic's API: the OpenCode Console privacy page says
those requests are retained for 30 days under Anthropic's data policy and not used for training,
which the owner accepted for sensitive code without secrets (2026-12-06).

Zero retention for rungs 1 and 2 is what those providers declared at the time of the benchmark
(2026-12-06). Other free models may train on submitted data, so do not add other free models to
the ladder.

## Model rotation

Free OpenCode models rotate roughly monthly. When one disappears, change only that agent's
`model:` line; the ladder order and the policy stay the same.

## Cost and quota

Rung 3 draws on the owner's Claude plan quota and needs Claude Code installed and logged in.
Prefer rungs 1 and 2 for bulk work and save rung 3 for what the free rungs cannot take.

There is no local or Ollama rung and no local offline agent: the benchmark showed poor tool use
(decision 0005 in the dotclaude repo records it).

## Relationship to the pipeline

The ladder sits around the pipeline's `implementer` step, not in place of it: it is another way
to run a task the implementer would otherwise do. Do not copy the Claude agents into
`opencode/agents/`; `~/.claude/agents/` stays the single source of truth, and the ladder agents
are deliberately tiny.

The ladder is followed by instruction, not enforced. Nothing checks that a run started at rung 1
or advanced correctly; the verification step above is what catches a wrong or failed rung.
