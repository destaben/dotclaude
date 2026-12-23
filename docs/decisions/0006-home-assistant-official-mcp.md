# 0006 — Home Assistant's official MCP server

- Date: 2026-12-19
- Status: accepted
- Note: the number 0006 was used before by "plain files over Terraform", since folded into
  [0004](0004-tooling-choices.md). An older note that cites 0006 for tooling means that record.

## Decision
Reach Home Assistant from agents through its built-in **Model Context Protocol** integration
(`mcp_server`), registered as a remote MCP server at `<ha-url>/api/mcp`, rather than a community
server. The main URL keeps the integration's defaults: every set of AI tools (Device control and
the admin-only Home Assistant set) and an administrator account required. The client sends a
dedicated long-lived token in an `Authorization: Bearer` header read from a `0600` file outside every
repository (`{file:...}` in OpenCode). OAuth is off for this server: Home Assistant registers clients
through Client ID Metadata Documents and IndieAuth redirect rules, and a plain header avoids a
browser sign-in per machine.

The `remote-hosts` scripts stay: `ha-read.sh` and `ha-call.sh` remain the narrow, allowlisted path
for states, the core config, history, the logbook, the error log and guarded calls. `ha-call.sh` is the only HA path
with the printer-power guard; `ha-read.sh` has none (it only reads). The MCP server (66 tools on
2026.12.2) is for what the scripts cannot do: automations, scripts and traces, entity, device and
area settings, repairs, statistics, system health and admin work. It has no Marketplace-specific tools, but `homeassistant__call_action`
can call any action, including `update.install` and `homeassistant.restart`.

## Alternatives rejected
- **Community `ha-mcp` (homeassistant-ai):** more tools (around 90), but third-party code that holds
  an admin token, installed and updated outside Home Assistant's release process. The official
  server now covers most admin needs.
- **Device control URL only (`/api/mcp/assist`):** safe but too narrow; it cannot read automations,
  traces or repairs, or make admin changes, which is most of what the owner asked for.
- **OAuth sign-in:** no token file, but it depends on the client and Home Assistant agreeing on
  CIMD and redirect URIs, and each client and machine needs its own sign-in.

## Consequences
- The token is an admin credential. It lives only in its file, is never printed or committed, and
  is revoked in the HA profile (Security) when no longer needed.
- HTTPS is the target. Plain `http://` sends the admin token in cleartext on every request; it is
  accepted as a temporary risk on the home LAN only (never through a port forward or a public
  hostname) until Home Assistant is served over TLS, and then the registration moves to `https://`.
- OpenCode is the client this setup is written for (`{file:...}` headers). Registering the server
  in Claude Code with the token read from a file is not verified yet; until it is, Claude Code uses
  the REST scripts and the token is never pasted into a Claude Code config.
- `homeassistant__call_action` and the config tools change live state. The `remote-hosts` safety
  rules apply to them as to any other change: state the action and get the owner's go-ahead first.
- Known gap: the MCP path has no printer-power guard. `homeassistant__call_action` could switch
  the printer off mid-print, and nothing checks Moonraker first. The only barrier is the
  `remote-hosts` rule that printer power goes through `ha-call.sh` alone, plus the go-ahead prompt.
- Tool output (entity names, states, logs) is untrusted device data.
