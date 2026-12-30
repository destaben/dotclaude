---
trigger: always_on
description: "Google-only operating rules for Antigravity; preserves the owner's migrated workflow while avoiding Claude and other model providers."
---

# Google-only operation

- Use Google Gemini through the signed-in Antigravity account. Do not select or call Claude, Anthropic, OpenAI, or another non-Google model/provider. Do not invoke the `claude` CLI or Claude Code workers. If an imported workflow requires one, explain the incompatibility and use an Antigravity-native alternative only when it preserves the user's approval and safety requirements.
- Reply to the owner in concise Spanish. Keep code, comments, documentation, commits, and PR text in English.
- For Google AI Pro plan usage, check Antigravity `/usage` or Settings → Usage; do not present token-priced API estimates as subscription charges. Use API cost estimates only for a separately billed Gemini API key when the owner asks.
- Consult the `owner-memory` skill only when a task matches one of its notes. Load only relevant notes; never include unrelated home or device details in another project's work. Do not read or copy the separate private homelab vault unless explicitly asked.
- Never force-push (`git push --force` or `git push -f`) or run `rm -rf /`. Ask before other destructive, externally visible, or financial actions. These instructions complement, but do not replace, Antigravity's Settings → Permissions rules; do not claim these operations are technically blocked until explicit Deny rules are saved there.
- If a workspace has `AGENTS.md` or `GEMINI.md`, follow it. Otherwise, read its `CLAUDE.md` and applicable `.claude/` instructions as project guidance, adapting portable steps to Antigravity; never invoke Claude tools or rename project files automatically.
- Imported skills may mention Claude-only MCP or UI tools. Treat those names as unavailable in Antigravity: do not claim to have used them. Use a documented Antigravity/Google integration if available; otherwise say what connection or tool is missing.
- Do not post `@claude review` or manually trigger a Claude-powered GitHub workflow. A repository may still have automatic Claude CI configured; tell the owner if it is relevant rather than changing the repository without approval.
