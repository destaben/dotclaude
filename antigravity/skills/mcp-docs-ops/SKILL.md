---
name: mcp-docs-ops
description: "Safety rules for collaborative Google Docs work through Antigravity's official Google Workspace integration."
---

# Google Docs in Antigravity

Use the official Google Workspace integration only when its Google Docs tools are actually available in Antigravity. For connector setup, follow the `google-workspace` skill. Never use or claim access to the Claude Docs connector.

## When to use a Google Doc

A decision record, plan, or other material meant to live in a project's version-controlled history belongs in that project, not in a Google Doc. Use a Google Doc when the owner wants a shareable, collaboratively edited document outside a repository.

## Safe operations

- Create only when explicitly requested. Start with a clear title and a concise structure, then fill it in.
- Read the current document before editing; update it in place rather than creating a duplicate.
- Keep content focused. Summarize tool output and link back to project files instead of pasting raw logs or full source files.
- Ask before sharing, changing access, moving, renaming, or deleting a document.
- If the Google Docs integration is missing or unavailable, stop and tell the owner which integration needs to be connected. Do not silently substitute a new file for an in-place edit.
