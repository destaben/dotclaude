---
name: pr
description: "Commit the current working tree and open a PR, without running the full release pipeline."
---

Run the `commit-and-pr` skill directly on the current working
tree: stage, commit with a conventional message, push a branch (never `main`),
and open the PR (without a per-session dollar-cost footer on Google AI Pro).

This skips the test suite, bug-hunter, and documenter steps that `/release`
runs — use it for small changes you've already verified yourself. If the tree
has changes that look like they'd benefit from the full pipeline, say so and
suggest `/release` instead of running this silently.
