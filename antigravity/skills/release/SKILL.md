---
name: release
description: "Run the release pipeline on the current change — full tests, bug-hunter review, documentation, then commit-and-pr."
---

Run this sequence in order. Each step must complete before the next starts; this is a sequence of instructions, not a hook on any tool-call event.

1. **Full test suite.** Run every test, not just the scoped ones from implementation. If it fails, stop and report — don't proceed to review.
2. **Bug hunter.** Invoke the `bug-hunter` agent on the diff. Classify every finding as severe or non-severe per the `release-policy` skill.
3. **Severity routing.**
   - Severe: auto-fix, then re-run step 1 and step 2. Cap this loop at 2 passes. If still severe after 2 passes, stop and ask the user — do not keep looping.
   - Non-severe: list the findings and ask the user before changing anything, unless the owner delegated the PR (see "Delegated exception" in `release-policy`).
   - None: continue.
4. **Documenter.** Invoke the `documenter` agent. It must complete — and any structural checks the current project has of its own must still pass — before step 5 starts.
5. **Commit and PR.** Run the `commit-and-pr` skill. Open or push externally only when the owner asked for that action and a configured GitHub integration or authenticated `gh` CLI is available. For Google AI Pro, do not add a per-session dollar-cost footer.

Report what happened at each step, not just the final state — if a step was skipped, say so rather than staying silent.
