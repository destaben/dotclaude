# Plan: `adguard-ops` skill (passive AdGuard Home analysis)

"Analyze the DNS traffic" runs a read-only report, then Claude follows a fixed triage that fixes
problems at the source first.

## Files
- `.claude/skills/adguard-ops/SKILL.md` (new)
- `.claude/skills/adguard-ops/scripts/adguard_report.py` (new, one file, stdlib only, Python 3.8+, must run
  under `python3 -I -`: no `__file__`, no sibling imports)
- `tests/test_adguard_ops.py` (new)
- `README.md` skill row, `docs/pipeline.md` ("On demand" bullet),
  `docs/decisions/0004-tooling-choices.md` new item (REST only, GET only, privacy fail-closed, config passed
  as an argument, no rule writes), `CHANGELOG.md` dated entry

## CLI
- `--env-file PATH` (default `~/.config/adguard-ops/env`)
- `--config PATH` | `--config-b64 STR` (exclusive, max 64 KB; default `~/.config/adguard-ops/adguard-ops.conf`
  if present; no config = no domain detail)
- `--hours N` (24), `--max-entries N` (50000, max 200000), `--top N` (10, max 30), `--max-clients N` (40),
  `--cluster-threshold N` (5 errors per minute)
- `--client ID` (repeatable; IP or persistent client name; grants detail for this run)
- `--json` (aggregate snapshot instead of text; refused with `--client`, exit 2)
- `--render FILE [--compare OLD]` (offline: no env file, no network); `--compare OLD` also on a live text run
- `--timeout S` (20)
- Exit: 0 ok, 1 request failed, 2 usage, 4 setup (env, config, unknown snapshot `schema`)

## Fetch and safety
- Env file parsed line by line (`KEY=VALUE`, optional `export`, surrounding quotes stripped, no expansion);
  only `ADGUARD_URL`, `ADGUARD_USER`, `ADGUARD_PASS` read; errors never quote a line.
- URL http/https only; userinfo, query, fragment refused; the URL is never printed.
- One opener with `ProxyHandler({})` and a redirect handler refusing every 3xx. GET only, Basic auth.
- Never print bodies, headers or tracebacks: path plus status or exception class. Stop at the first 401/403.
- Per-response cap about 20 MB.
- Endpoints: `/control/status`, `/control/stats`, `/control/clients`, `/control/filtering/status`,
  `/control/querylog/config`, `/control/querylog?limit=500&older_than=<oldest>`. Verify field names against
  the upstream `openapi.yaml` (AdguardTeam/AdGuardHome) when reachable.
  Status 2026-11-28: field names checked against that file; not yet run against a real instance.
- Pagination stops on empty `oldest`, non-advancing `oldest`, `--hours` reached, `--max-entries` (reported
  truncated) or a page cap. Empty `data` with an advancing `oldest` continues.
- Own RFC3339 parser (nanoseconds, `Z`, offsets). `elapsedMs` is a string; tolerate bad values.

## Privacy (applied during aggregation: hidden domains never reach stdout or JSON)
- Detail only if the client matches at least one class rule and every matching rule is in `detail_classes`,
  or the owner named it with `--client`.
- Match by IP (exact or CIDR) or an admin-defined persistent client's IP/CIDR ids. Runtime names (rDNS,
  DHCP hostname, `client_info.name`, ClientID) never grant detail.
- `anonymize_client_ip` true, or log config unreadable: no class-based or named detail.
- Domain lists, error clusters, periodic lists and rule lines are built only from detail-visible entries.
- `top_queried_domains`, `top_blocked_domains` and other global domain lists are never read into output.
- `user_rules`: total count; text shown only if it matches a visible domain and any `$client=` scope
  includes only visible clients.

## Sanitizing
`clean(text, limit)` for every API string and again on `--render` input: replace Unicode `C*`, `Zl`, `Zp`,
truncate (domain 120, client 60, rule 160), whitespace in domains replaced. Output starts with an
"untrusted data" header line.

## Output sections
1. Coverage: window, duration, entries, truncated, retention, warning (log may be short / in RAM), config loaded.
2. Service: version, running, protection, filtering.
3. Upstream health: `avg_processing_time`, `top_upstreams_responses`, `top_upstreams_avg_time` (ms, labelled
   as the stats window); from the log per upstream: count, median and p95 `elapsedMs` of non-cached entries,
   SERVFAIL/REFUSED; cache hit ratio.
4. Errors: per status counts and rates; blocked (`reason` starts `Filtered`) counted apart; non-NOERROR
   minutes above threshold, adjacent merged, worst 10 (status, upstream, client count, visible domains).
5. Clients: IP, name, class, total, errors, blocked, detail yes/hidden; remainder summed.
6. Per visible client: top (domain, qtype): count, median interval, status mix, blocked.
7. Periodic series (visible only): >= 6 events after collapsing repeats within 1 s, median interval >= 5 s,
   >= 80% of intervals within 10% of median. Labelled "periodic" (TTL refresh looks the same).
8. Unnamed clients: no persistent, runtime or log client name.
9. Rules (filtered as above).
10. Compare (optional): per-hour query and error rates, upstream latency, new/vanished clients and periodic
    series (visible only); warn on overlapping or very unequal windows.
Every list is capped and says how many items were omitted. Snapshot has a `schema` number.

## Config (parsed, never sourced; unknown key, bad address, oversized = exit 4)
```
ssh_alias <alias>
env_file <path on that host>
detail_classes iot speaker tv infra
client <ip-or-cidr> <class>
persistent <persistent client name> <class>
```
Vault layout: `<vault>/config/adguard-ops.conf`, `<vault>/adguard/findings.md` (client, pattern, source,
classification, evidence, decision, date, rule and undo), `<vault>/adguard/snapshots/`.

## SKILL.md
Frontmatter `name`, one-line `description` (triggers: analyze DNS traffic, AdGuard query log, which device
queries what, DNS latency or errors). Content:
- Flow: find the vault from the user's notes (ask if unknown) -> read config and findings -> run -> compare
  with last snapshot -> triage -> report -> update findings.
- Run: `ssh -o BatchMode=yes -o ConnectTimeout=5 -- <alias> 'python3 -I - --env-file <path> --json
  --config-b64 <b64>' < <skill dir>/scripts/adguard_report.py > <vault>/adguard/snapshots/<stamp>.json`, then
  `--render` locally. Nothing is written remotely. ssh/alias/printer-guard rules: refer to `remote-hosts`.
- Nothing from API data goes onto a command line; `env_file` and `--client` match a safe character set; over
  ssh use the IP for names with spaces.
- `--client` only when the owner names that client in the current request.
- Passive only: no `dig`, `nslookup`, `ping`, `test_upstream_dns`, `check_host` or other generated traffic;
  prefer an IP in `ADGUARD_URL`.
- Triage per pattern: who generates it, why (read-only check of the origin), then normal / fix at source /
  block candidate. Unknown origin or purpose = investigate, never block.
- Periodic or probe-like series: find the generator, check whether an existing metric or parameter already
  answers its question, propose removing or slowing it at the source.
- Fixing: state the change, what could break, the undo; apply with the owner's approval (through the origin's
  repo when it has one), then verify nothing broke.
- Blocking last: source fix ruled out, purpose understood, approval per rule, `$client=` scope, exact rule and
  undo; the owner adds the rule in the AdGuard UI (no write calls). Post-check: re-run, rule listed, hits only
  that client, no new errors or retry bursts, owner confirms the device works; record in findings.
- Warnings: never grant detail to a forwarder, NAT gateway, VPN or tunnel host; IP classes need DHCP
  reservations; credentials stay on the host, never read the env file; plain-HTTP URL on another machine sends
  Basic auth in clear text over the LAN.
- Public skill: no instance data; only generic lessons.

## Tests (fake `http.server` on loopback, no real network; privacy and credential tests first)
Transport (GET only, redirect not followed, proxies ignored, one request on 401, size cap, sentinel password
and its base64 never in output); env/config parsing; privacy (each fail-closed case above; hidden sentinel
domain absent from text, JSON, compare, clusters, rules, stats lists); pagination; analysis; sanitizing and
bounds; `--json` with `--client` exits 2; script piped to `python3 -`.
Verify: `python3 -m unittest discover -s tests -v` and `python3 scripts/validate_repo.py`.

## Out of scope
Writing rules/settings, scheduling, alerting, the on-disk query log, instance files in the private vault.
