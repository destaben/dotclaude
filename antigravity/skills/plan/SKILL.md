---
name: plan
description: "Turn a change request into a step-by-step plan for approval, via the planner agent."
---

Apply this to what the user asked for: invoke the `planner` agent with the user's change request.

The planner is read-only — it writes the plan to the project's plans folder if
it has one, or presents it directly otherwise; either way it does not touch
any other file. Once it returns, show the plan summary and wait for explicit
approval before any implementation work starts. If the user did not specify a change, ask what
change to plan for instead of guessing.

If the plan turns on a choice between real alternatives that is costly to
reverse, run `/council` on that choice before presenting the plan, per the
`council-policy` skill, and include its verdict in the summary. Most plans
don't need one.
