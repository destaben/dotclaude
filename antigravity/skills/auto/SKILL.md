---
name: auto
description: "Google-only bounded autonomous workflow, used only when the owner explicitly invokes /auto after approving a plan."
---

# Google-only autonomous workflow

The previous `auto` supervisor depended on Claude Code and is not supported in this Google-only profile. This Antigravity version uses only the signed-in Google Gemini model.

1. Require an explicit owner-approved plan before making changes.
2. Keep work within that plan, on a non-main feature branch, and run scoped tests.
3. Antigravity's native `/goal` may be used only for a bounded execution stage after plan approval. It is not a replacement for the old resumable supervisor.
4. Do not commit, push, open a PR, merge, delete branches, or affect another repository unless the owner explicitly asks for that specific action.
5. If the owner expects cross-session automatic resume or an unattended PR, explain that resumable unattended execution is not compatible and stop rather than launching another provider.

For normal work, use `/plan`, wait for approval, implement, run scoped tests, then follow `/release` when the owner requests release.
