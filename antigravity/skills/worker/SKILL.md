---
name: worker
description: "Legacy remote-worker workflow; do not invoke on the Google-only Antigravity setup."
---

# Worker workflow unavailable in Google-only mode

The previous remote-worker implementation starts a Claude Code process in a container and is not supported in this Google-only profile.

If the owner asks for parallel or isolated work, offer Antigravity's native `/swarm` or worktree mode and wait for approval of the concrete task. Do not start a remote worker, clone a repository, or use another model provider as a substitute.
