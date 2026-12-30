# Changelog

All notable changes to this repo are recorded here. Entries explain why a
change was made, not just what changed — the diff already shows what.

## 2026-12-30 — Remove automated Claude PR review CI; keep reviews local

The owner no longer uses Claude and wants all PR reviews handled locally via
`/release` (`bug-hunter` + `documenter`) rather than by a GitHub Actions review
bot. Removed `.github/workflows/claude-pr-review.yml`, its helper scripts
(`.github/scripts/check_review.py` and `.github/scripts/review_context.py`),
their unit tests (`tests/test_check_review.py` and
`tests/test_review_context.py`), and the repository's `CLAUDE_CODE_OAUTH_TOKEN`
Actions secret. Updated `bug-hunter`, `github-ops`, `release-policy`,
`antigravity/rules/google-only.md`, `README.md`, `docs/pipeline.md`, and
decision records `0002`/`0007` so no instruction refers to triggering or waiting
on automated CI PR reviews.

## 2026-12-30 — `antigravity/`: repository-owned Google Antigravity plugin source

The owner's Google-only Antigravity profile lived only in the local
`~/.gemini/config/plugins/migrated-settings/` directory, so edits to rules, agents, and skills
were neither version-controlled nor repeatable across machines, while copying that whole folder
into Git would have leaked personal memory, machine-specific MCP paths, and third-party skills.
`antigravity/` now holds the portable, dotclaude-owned plugin source (`plugin.json`, Google-only
rules, converted agents, and adapted skills), leaving local memory, `mcp_config.json`, account
sign-in, Google Workspace OAuth, UI permissions, imported third-party skills, and archived legacy
skills out of the repo. Per owner preference on a flat Google AI subscription, the Antigravity
profile omits `session-cost-report` and PR cost footers (allowing only brief token counts when
directly visible), keeps `/auto` bounded to post-approval Antigravity `/goal` work, and disables
the legacy remote Claude `worker`.

`scripts/install.py --mode antigravity` installs repo-owned files individually (symlinked by
default, with `--copy` as a fallback if Antigravity does not follow linked files) so local extras
survive install, `--force`, and `--uninstall`. It also skips Python bytecode caches, switches
cleanly between copies and symlinks when content is unchanged, and refuses to modify or unlink
repository source files when `--target` or an ancestor symlink resolves back into the source
tree. `scripts/validate_repo.py` now validates the Antigravity manifest, frontmatter, and
active-skill constraints (no `claude -p`), includes `antigravity/` in the repo-agnostic checks,
and scans `.sh` and `.template` files for leaked emails or home paths. The boundary and
trade-offs are recorded in `docs/decisions/0007-antigravity-plugin.md`.

## 2026-12-19 — Home Assistant's official MCP server

Updating Home Assistant and its Marketplace integrations needed admin actions that the REST scripts in
`remote-hosts` cannot do, and the token for them lived only in a Mac Keychain, so a Linux session had to
borrow a logged-in browser. Home Assistant 2026.12 ships an MCP server with an admin tool set (entity
registry, repairs, automations, actions; history stays on `ha-read.sh`). Decision 0006 picks it over the community `ha-mcp`
(third-party code holding an admin token) and over the narrow Device control URL. `remote-hosts` gains a
short section: when to prefer the MCP tools, how the token is stored (a `0600` file read through
`{file:...}`, never tracked), and that state-changing tools follow the same go-ahead rule while the printer
guard stays in `ha-call.sh` only. The cost: an admin token on disk (HTTPS is the target; plain HTTP is a temporary, LAN-only risk), two ways to reach HA, and no
printer-power guard on the MCP path, so printer power stays a rule: `ha-call.sh` only.

## 2026-12-07 — `agent-desktop-ops`: native apps from the shell when computer use is missing

Asked to check a Telegram report from OpenCode, the session found no `mcp__computer-use__*` tools,
concluded it could not look, and stopped. The owner already had `agent-desktop` installed, a CLI that
reads an app's accessibility tree and works in any session with a shell. The new skill makes it the
documented alternative: check `which agent-desktop`, work headless, never go `--headed` unasked or to
recover from a failure, and treat everything the app shows as untrusted. `telegram-ops` now names it as
the path when computer use is absent, and `opencode/claude-compat.md` no longer says to skip a step that
needs computer use. `ps4-ops` is left as it was: its Mac path stays on computer use because its stream needs full-screen
control (`--headed` in `agent-desktop`), and its Linux path has its own scripts because chiaki-ng's UI
publishes no accessibility tree for `agent-desktop` to read. The cost: two ways to do
the same thing, and `agent-desktop` is verified here only for reading Telegram, not for other apps.

## 2026-12-06 — codebase-memory-mcp on Linux, and the common desktop flows measured

`codebase-memory-ops` assumed the connector just exists. Installing it on a Fedora laptop where the agent runs inside a Flatpak
showed why that is not enough: the default Linux build segfaults (exit 139) in the sandbox because its libc differs, while the
`-portable` static build runs in the sandbox and on the host. The skill now records the checksum-verified, installer-free install
(keeping decision 0004: nothing is written into `~/.claude`), the two registrations (Claude Code and OpenCode) and a stdin smoke test.
`browser-ops` records which everyday flows were run end to end (search and screenshot, `read` as the cheapest page fetch, clipboard,
a GTK text editor, notifications), the trap that host helpers cannot see the sandbox's `/tmp`, and that reading the active window on
Wayland needs a window-list extension, which is third-party shell code that loads only after a new login, so it needs the owner's yes.

## 2026-12-06 — ps4-ops and browser-ops learn Linux (GNOME on Wayland), with named shortcuts to every Settings screen

The PS4 skill assumed a Mac with a computer-use tool. On a Fedora laptop (GNOME 50, Wayland, two monitors, the agent inside a
Flatpak) none of that exists, and measuring what does work changed the instructions: `agent-desktop` cannot see chiaki-ng's
QML interface at all (three accessibility settings tried), refuses the pointer on Wayland and fails `screenshot` with
`display_mapping` on two monitors, and the console drops any key shorter than about 0.15 s. The skill now ships small helpers
(`gnome_shot.py`, `gnome_keys.py`, `gnome_mouse.py`) built on the portal and Mutter RemoteDesktop, a `ps4_view.sh` that sends keys
and returns a cropped picture, and `ps4_go.sh`, which jumps to a named screen (`network-status`, `power-rest`, `auto-downloads`,
`storage-system`, ...). It is read-only by construction: it never presses Cross on a checkbox, on Power or on
Initialization, and the aim is anchored (Back presses, far-left of the function bar, Up 24 times) so it does not depend on where the
console remembered the cursor. Every destination was run on a real console and its title checked on a contact sheet; the first pass lost keys at 0.35 s between presses, so the default is now 0.5 s. Two things are absent on purpose: Add Device (the console refuses it during Remote Play) and the System Software Update screen (a standing owner rule says the console is never updated). The skill also records the
Settings map of firmware 13.02 and why registration failed twice before working: the console answers it only while "Add Device" is on
screen. The pointer helper aims from the bottom-left corner on purpose, because the top-left is GNOME's hot corner. `browser-ops`
gets the root-free install of Node, `agent-browser` and `agent-desktop`, and the rule to run them on the host from a sandbox.
`tests/test_ps4_ops_scripts.py` replaces the key sender with a recorder, so the key sequences are tested without a display, and it
was checked to fail when a menu position is wrong.

## 2026-12-06 — an OpenCode delegation ladder with verification

When Claude Code credits run out the owner moves to OpenCode's free models, and those small models
sometimes report "done" without changing a file: in a benchmark one of the local ones claimed
completion with an empty diff. OpenCode V2 has no native fallback chain, so fallback and
verification have to live in the delegation layer. A task now goes down an ordered ladder of tiny
subagents (DeepSeek V4.1 Flash Free, Hy4 Flash Free, Haiku on the Claude plan, Haiku through
OpenCode Zen) and the orchestrator moves on when a launch fails, a run times out, or an attempt
fails twice. It never trusts a report of "done": it checks that `git diff --stat` touches the
expected files and runs the task's acceptance command itself, and a task without a runnable
acceptance check is not delegated at all. The two free rungs get only non-sensitive code, and the
order is followed by instruction, not enforced; `scripts/validate_repo.py` only holds the shape of
the ladder: every rung must be a subagent with a pinned `provider/model` (an empty model would
silently inherit the default), the provider must not be a local one (quoted or in any case), and
the policy file must exist and name each rung. `install.py` is unchanged; the README says how to
link `opencode/delegation-ladder.md` and `opencode/agents/`. The benchmark behind it is recorded
in `docs/decisions/0005-opencode-delegation-ladder.md`.

## 2026-12-04 — `ps4-ops`: see and drive a PS4 from the Mac

Getting a console's screen and controls into a Claude session took trial and error that is easy to
lose: the stream window cannot be captured or driven in the background, and key presses shorter than
about 0.15 s are silently dropped, so a first attempt looks like "nothing works". The new skill records
the working path (UDP 987 discovery, chiaki-ng registration with a PIN and a PSN sign-in done by the
user, full-screen control for the stream, `hold_key` for every key) and says which parts came from one
author's run rather than a repeatable check. It is public and holds no console, address or account
data. It looks by default and changes the console only when the user asks for that exact change.

## 2026-12-04 — one shared memory for Claude Code and OpenCode

Memory kept by one tool was invisible to the other, so switching when credits ran out meant
re-explaining things that only existed as memory. Claude Code already stores memory as markdown
under `~/.claude/projects/<dir>/memory/` (an index, `MEMORY.md`, plus one file per memory). Rather
than give OpenCode its own store, `opencode/claude-compat.md` now tells it to read and write that
same directory, with the same file format, index line and duplicate/stale rules, so there is one
source and both tools append to it. The directory name is derived from the working directory
(non-alphanumeric characters become `-`), and an existing matching directory is reused. The cost:
OpenCode follows the format by instruction, not by code, so a malformed memory is possible; the
rule to re-read a file before editing it is how two tools avoid overwriting each other.

## 2026-12-04 — make the config usable from OpenCode without a second copy

When Claude Code credits run out, the owner switches to OpenCode on a free model. OpenCode
reads `CLAUDE.md` and skills from `~/.claude`, but not agents or slash commands, and their
frontmatter (`tools: Read, Grep`, `model: sonnet`) is not valid OpenCode config, so linking
them would have been unreliable and converting them would have meant maintaining two versions.
Instead one small file, `opencode/claude-compat.md`, tells OpenCode to read the originals under
`~/.claude` and follow them as instructions, dropping the Claude-only fields. Checked by asking
OpenCode which files `/plan` leads it to: it read `commands/plan.md`, then `agents/planner.md`.
It is wired through `instructions` in `opencode.jsonc`, not a global `AGENTS.md`, because a
global `AGENTS.md` would stop OpenCode falling back to `~/.claude/CLAUDE.md`. The cost: agents
run as instructions in the main session rather than as real subagents, so read-only is by
compliance, not enforced. `install.py` is unchanged; the README says how to link the file.

## 2026-12-03 — ship `headset-connected.sh` with the Voice section

The Voice section of `CLAUDE.md` tells Claude to speak only when a headset is the default audio
output, and it decides that by running `~/.claude/scripts/headset-connected.sh`. That script
matches the output device's name against keywords (airpods, beats, bluetooth, headphone, headset,
earbuds), so a headset whose name has none of them reads as "not connected" and voice stays off.
The script lived on one machine only, so a fresh install would have pointed the rule at a file
that does not exist. The installer now links it from `scripts/`. It is macOS-only (it reads
`system_profiler`) and fails closed elsewhere: it prints "not connected" and exits 1, which
the rule treats as "do not use voice", so installing it on another system is harmless. An
existing real file at the destination is skipped; delete it or run once with `--force`.

## 2026-11-28 — `adguard-ops`: a passive look at AdGuard Home DNS traffic

Owners of a home AdGuard Home instance asked "which device queries what" and "why is DNS slow
or failing", and the answers were scattered across the web UI and hand-made API calls. The new
skill gives one read-only report and a fixed triage that fixes the cause at its source before
anything is blocked. It is deliberately narrow, because DNS logs show what people in a home visit
and a wrong block can break a device. The skill is public and holds no instance data; that lives in a
private vault. The limits and their reasons are item 14 of `docs/decisions/0004-tooling-choices.md`.

A follow-up the same day removes ways a run could mislead: an editor's byte order mark made a valid
config look broken; nothing said a password file was open to other users; a network failure passed
as an unreadable setting, so the report looked complete (it now exits 1); and a slow server could keep
paging for hours (a deadline is now checked between pages).

## 2026-11-11 — PR review reads a diff file and posts a notice when it cannot finish

On large or deletion-heavy PRs the review agents could not read the diff: they only have `Read` on the
workspace, a big `gh pr diff` result is spilled outside it, and subagents have no shell. The workflow now
writes `.review-diff.patch` and the changed-file list into the workspace first. A review that is still
incomplete after the one retry used to turn the job red with nothing posted, which was noise because the
next push gets a fresh review; it now posts a "not reviewed" notice and stays green (issue #29). Setup
errors and secret leaks still fail the job.

## 2026-11-10 — Corrections to the `/auto` docs after review

The review of the `auto` PR left three inaccuracies: `--repo` is required only for `start` and for
`resume` without `--state`; a stage that exits 0 with `AUTO-STAGE-RESULT: ok` as its last result is a success
even if its output also holds a limit-looking line; and the `--resume` step did not say where `--repo` comes
from. The `--help` text now shows `--repo` and says exit 3 also covers a refused resume. Two tests cover
`resume` without `--repo`. The task was first given to the bmax worker, which could not write under `.claude/`
(see issue 15), so it was done by hand.

## 2026-11-10 — Cheap non-severe findings may be fixed when the owner delegates the PR

`release-policy` always listed non-severe findings and asked before changing anything, which stalls a
PR the owner has handed over and is away from. It now allows one pass in the same PR for the findings
that are cheap, clearly right or in code already touched, and lists the rest with a reason; design
choices are never decided there and severe findings are unchanged. The exception does not apply under
`/auto` and does not widen the `github-ops` review loop's own precondition; interactive `/release`
without a delegation behaves as before.

## 2026-11-10 — The CEO agent and its phone calls are removed

Removed `claudio`, the `ceo-call` skill (script, shell guard, dialplan and tests) and every mention of
them outside the historical records (the changelog and the ADRs). The calls never became reliable: a locked iPhone suspends its softphone, and each fix needs a
public port a CGNAT connection cannot give or a monthly fee. A decision the council cannot resolve now
goes straight to the user with numbered options and, if they may be away, a push notification to the
Claude app. With the agent gone the repo has no hooks again. The decision and its reasons are item 12 of
`docs/decisions/0004-tooling-choices.md`; the old code stays in git history.

## 2026-11-10 — PR review ledger: a bot-written "justified" is not a justification

The review's carried ledger comes from the bot's own previous comment, so an injected diff could make the
agent write `justified` for a real finding and suppress it on later passes. The context step now shows such
entries as `unverified-claim: justified` and the prompt honours them only when a trusted author note backs
them. Found by the review of this PR; the ADR had listed it as an accepted limit.

## 2026-11-10 — PR review remembers what it already said (issue #11)

On PR #9 five reviews in a row raised new severe findings, many about code that had not
changed since the first one, and a justification in the PR was re-opened from another
angle. The review prompt is now short and structured (role, inputs, passes, checklist,
findings, rules, output). The first pass reads every changed file against a fixed
checklist with a "Checked, no finding" line per category; each finding has a stable id and
the comment carries a ledger before the `Result:` line (the stamped comment ends with a hidden marker) (open, fixed, justified, withdrawn). A new step
(`.github/scripts/review_context.py`) hands the agent the previous ledger, the commit that
review covered, the diff since then and the author's justifications (PR description, if its author is trusted, and
comments and review bodies from owner, members and collaborators); later passes review that diff and tag new
findings `introduced-by <sha>` or `pre-existing (missed earlier)`, and the gate logs how many
of the second kind a review has, so the convergence problem is measurable. The agent also
reads the repo's own CI results through `gh pr view --json statusCheckRollup`. Model and
effort are unchanged: a stronger first pass costs quota and is left to the owner (ADR 0002).

## 2026-11-10 — Autonomous mode that waits out usage limits

Added `/auto` and an `auto` skill so a task can run from an approved plan to an open PR
while the owner is away, including across the 5-hour and weekly usage limits. The council
(quick) chose a foreground supervisor script around the unmodified `claude -p` over a cron
or scheduled restart, because an unattended relaunch loop would drift toward the always-on
use the subscription-terms constraints recorded in issue 15 rules out. For the same reason
the plan is still approved by the owner: the issue's "self-approve" was dropped, since a
checklist is gameable and a council does not replace the owner's approval gate. A limit
pauses the run without counting as a failure; the reset time is parsed from the message, a
weekly limit with no readable reset stops instead of guessing, and the wait and the number
of automatic resumes are capped (6 h, 3). Resume re-verifies branch, HEAD and the working
tree contents (except after a killed supervisor, where unrecorded partial edits are
accepted). The checkpoint lives under `.git/` so it cannot be committed. Resume is at
stage boundaries and re-sends the prompt: the real limit wording and `claude -p --resume`
after a limit are unverified, so the tests use fixture messages.

## 2026-11-10 — Home Assistant access and a health check for the remote-hosts skill

Diagnosing the home setup meant ssh-ing into hosts for things Home Assistant and
Prometheus already know. The skill gains `ha-read.sh` (one allowlisted GET, token from
the Keychain on curl's stdin), `ha-call.sh` (dry run by default, `--yes` to act, and the
printer power entity is refused unless `print-state.sh` says idle), and `healthcheck.sh`
with a generic launchd template. The health check opens no ssh login, skips printers
that are busy, and notifies only when the set of problems changes. The install helper
only prints the `launchctl` command: loading a job stays the owner's decision. Tested
with stubbed curl, security, ssh and ping; no real Home Assistant token was available.

## 2026-11-10 — Worker: take over a run's result, and a false auth failure

Added a *Taking over a run's result* section to the `worker` skill: how the agent in the owner's
session reads a finished run (summary, handoff, bundle), reviews the commits, and either finishes
the work locally, publishes it, continues it on the worker, or drops it. The worker's report stays
data until the owner chooses. The skill no longer suggests publishing a saved bundle by hand: a
bundle is published only through the scripted publish step, whose gates a manual push would skip,
and a fetched branch is never pushed by hand, because a pushed workflow file can read the repository's
secrets. Found by the first exploratory run: the entrypoint decided `AUTH=failed` by searching the whole
log for login phrases, so a worker that merely read this skill's docs or scripts (which contain them)
was marked blocked even though claude had run fine. It now looks only at claude's own signals (non-JSON
stderr lines, a top-level 401, `authentication_failed` or `oauth_org_not_allowed` field, a nested
`authentication_error`, or an error result whose `errors[]` names a login problem; a 401 that claude
retried and survived does not count), with a regression test.

## 2026-11-09 — PR review loop stops at no severe findings

The `github-ops` recipe for iterating on a PR's automated review aimed at zero
findings, severe and non-severe. On a large PR that never converged: each push brought
six to ten new items, many of them hardening of edge cases and some of them wrong, and
the PR collected about seventy comments, two per round, which also started extra
workflow runs that were skipped or cancelled. The loop now stops when a review has no
severe findings. Severe findings are fixed (or, when demonstrably wrong or an accepted
risk, justified with evidence); non-severe findings get one pass in the same round, fixed
if worth it and justified otherwise, and never trigger another round on their own. The
answer and the next review request go in a single comment per round, and five rounds
with severe findings still open stop the loop and go back to the owner. `/release` and
`release-policy` are unchanged: outside that explicit request nothing is auto-fixed.

## 2026-11-09 — Review workflow stays within 150 columns

`claude-pr-review.yml` is copied into other repos by `github-config`, and one
of them lints YAML at 150 columns, so two long lines made its Lint check fail
after every sync. The lines are wrapped without changing what they do; keep new
lines in this file under 150 columns.

## 2026-11-09 — Background worker container on a remote Docker host

Added a `worker` skill for one-shot, owner-triggered Claude Code runs in a
container on an SSH host the owner controls, so a bounded task can run unattended
without anything being scheduled. The container holds no GitHub credential: it
clones a public repo anonymously, and the worker edits files on a new `worker/`
branch under a tool allowlist with no bare shell, no GitHub CLI, no git history
and no push. The entrypoint makes the commit itself, with a fixed author and
message, so the worker never controls commit metadata.

Publishing stays on the owner's machine. It verifies a bundle that holds only the
run's branch, scans that branch and the pull request text for credential-shaped
text, and pushes exactly that branch as a draft pull request. Keeping the token
out of the container means a misbehaving run cannot push or open pull requests.
`--issue` accepts only issues the owner authored, and issue text is quoted as
data, not instructions. The container's claude process runs with a scrubbed
environment. The residual risk is stated in the skill: an allowed test runner
executes code the worker wrote, so tasks must come only from owner-authored input.
The mechanisms are in the skill's SKILL.md. The decision record (ADR 0004, item 10) holds the
judgment calls: a container with no GitHub credential, publishing from the owner's machine,
the `.github/` refusal, the CI workflows a pushed branch starts, and the accepted test-runner risk.
The CI job that runs a branch's own scripts and tests (`docs-check`) now declares a read-only
token (`contents: read`), with a test, because a worker branch's code runs there as soon as
its draft pull request opens.
`validate_repo.py` now also rejects a mention of the `docs-check` job in shipped files.
Before committing, the entrypoint checks the staged changes against the login values (the value,
16-character windows of it, its base64 and hex forms), because the host scan matches only
literal token shapes.
The decision is recorded in `docs/decisions/0004-tooling-choices.md`, item 10.

## 2026-11-08 — PR review only posts finished reviews

The `claude-pr-review` workflow could post an interim message ("waiting for the
agents...") as the review and still pass, which a wait-for-zero-findings loop
reads as an empty review. The workflow now validates the message (a
`## Review of PR #<n>` first line and a `Result: ... findings (...)` last line
with consistent counts) in a tested script, retries the review once when it is
incomplete, and fails the job rather than posting it. The prompt states the
format explicitly. One-comment-per-PR editing and a higher effort level were
considered and left out; reasons are in `docs/decisions/0002-cost-and-quota.md`.
A separate check step validates the message and the posting step re-checks it.
The gate also refuses to post a review that contains a secret's value, and the
agent's file access is narrowed to `Read` inside the checked-out workspace, to
close a path by which an injected diff could have leaked a token into a
comment. The review job also runs with `--setting-sources user`, since the repo's own
`.claude/settings.json` grants would otherwise add to the workflow's tool list. The allow and deny lists and their limits are in the "Secret-leak
defence" section of `docs/decisions/0002-cost-and-quota.md`.
Only an incomplete result (exit 3 of the script) is retried; a crash or setup
error fails the job at once, and a run where the action itself failed is never
posted.
`github-ops` also tells the waiting recipe not to count a green run with a
status-only comment as zero findings.

## 2026-11-08 — remote-hosts: allow the user's read-only sudoers whitelist

The `remote-hosts` skill said to never run `sudo`, which left Claude unable to read root-only
state (firewall rules, root's crontab, `dmesg`) on the user's hosts. It now allows one
exception: a read-only whitelist the user sets up on their own hosts, run non-interactively with
exactly the listed arguments and under the same print-state and ask-before-change rules as
anything else. The host's sudoers file decides what may run, not the vault note, and an
open-ended entry is not used. A new rule says reading state never means printing secrets, and
that a whitelist does not waive it. The whitelist is described as a convenience list, not a
security boundary, because `docker` group membership is root-equivalent. The whitelist and the
host facts stay in the user's private vault.

## 2026-11-07 — Claudio, a CEO agent that phones the user

Added `claudio`, a CEO agent above the council, and a `ceo-call` skill, so a decision the council
cannot resolve reaches the user by phone instead of waiting in a terminal. It asks with text-to-
speech and takes a keypad answer, not spoken words, because speech recognition on telephone audio is
least reliable on exactly the short words (yes, no, numbers) that binding decisions depend on; a
choice counts only after a second key press confirms it. Night calls, a sleeping phone, retries and
abuse by a manipulated agent are handled by the skill's rules, and the agent's shell is limited by a
hook to the call script, since its briefs can quote untrusted text. `council-policy` and `/council`
now hand two named cases back to the user, by phone when this is set up (the chair
still issues its verdict; `council-policy` decides afterwards whether it goes back
to the user); install `claudio` and `ceo-call` at user scope, because a
project-level copy takes precedence and can change its hook. No instance data
enters this repo. Tracks #13. Why: `docs/decisions/0004-tooling-choices.md`, item 9.

## 2026-11-07 — Administer LAN devices over SSH

Added a `remote-hosts` skill so Claude can act as sysadmin for the user's own
machines without any instance data entering this public repo. Access goes
through named SSH aliases with key-only, non-interactive ssh, so a missing key
fails fast instead of hanging on a prompt Claude cannot answer. Work is
read-only by default, and device facts live in a separate private vault that
the skill points to. For 3D printers the first check is one HTTP request to
Moonraker, because heavy commands on a Pi-class host can disturb a running
print. `github-ops` also gains a recipe for waiting on a workflow run with
`gh run watch` instead of guessing with fixed sleeps. The design choices are
recorded in `docs/decisions/0004-tooling-choices.md`, items 6 and 7.

## 2026-11-01 — Browser automation via agent-browser

Replaced the `playwright-ops` skill with `browser-ops`, which drives the
`agent-browser` CLI through Bash instead of the Playwright MCP connector. Its
accessibility-tree snapshots with short refs are expected to cost fewer tokens
than Playwright's page snapshots (not yet measured), and a CLI needs no
connector configured. The guidance to run browser work in a subagent and prefer
text over screenshots is kept; a unique named session per task is added so
agents don't share one browser. The guide's `session id` example is not used
because it yields one id per worktree and relies on an exported variable that
doesn't survive between Bash calls.

## 2026-10-25 — Use codebase-memory-mcp graph-first

Added a `codebase-memory-ops` skill so exploration goes through the code graph
(search, snippets, callers, change impact) before whole-file reads, which is
faster and cheaper. It is a complement, not a replacement: the skill applies only
when the connector is present and falls back to `Read`/`Grep` otherwise, keeping
the shipped config portable. `planner`, `implementer` and `bug-hunter` get the
read-only graph tools and a one-line pointer; the read-only tools are
pre-allowed, while indexing, delete, ADR writes and trace ingestion stay behind
a prompt. The MCP was installed with `--skip-config`, so this repo
stays the single source of truth for skills, agents and hooks.

## 2026-10-25 — Harden what the council review flagged

The council's review of earlier decisions asked for three fixes, now made.
The PR review workflow skips drafts and cancels a superseded run on the same
PR, since every push used to start a run and post a comment; its concurrency
group is unique for comments that don't ask for a review, so they can't cancel
a real one. `install.py` writes `settings.json` atomically, keeps a `.bak`,
writes through a symlink, and refuses (touching nothing) a file that isn't
valid JSON or whose `permissions` has the wrong shape. The validator now checks
that `release.md` numbers its steps in the documented order, because with no
hooks that order is the whole gate. `bug-hunter` stays on Haiku at medium
effort: the council suggested Sonnet, declined to protect the subscription quota.

## 2026-10-25 — Consolidate decision records

Eleven decision records overlapped (0007 and 0011 told one story, as did
0008-0010) and cost tokens to read. They are now four topic records, and the council's own decision lives in the
pipeline one:
pipeline and agents, cost and quota, portable shipped config, and tooling
choices. Old numbers are gone; git history has the originals. Reviewing them
with the new council also produced the follow-ups listed at the end of each
record.

## 2026-10-25 — Add a decision council

Design choices had one proposer and no structured challenge. `/council` now
runs advisors with distinct lenses in parallel (two by default, five in full
mode) and a chair that issues the binding verdict, cheap models for the shallow lenses and Sonnet for the
ones that need depth. A quick council (3 calls) is the default so it fits
alongside normal work on a shared subscription; a full one (6) is for costly
decisions. The spawn-warning budget moved from 5 to 7 so a full council
doesn't trigger it. See `docs/decisions/0001-pipeline-and-agents.md`.

## 2026-10-17 — Make the PR review workflow actually post

Every review run failed with `Could not fetch an OIDC token`: without a
`github_token`, `claude-code-action` tries an OIDC exchange for the Claude
GitHub App token, which needs `id-token: write` and the app installed. The
workflow now passes `GITHUB_TOKEN`. Fixing that exposed more: the agent
needs the PR number (HEAD is detached) and an explicit tool allowlist, and
Haiku ended its run before posting unless told to wait. The review of this
very change flagged that letting the agent run `gh pr comment` plus read
`.git/config` was a secret-leak path via a prompt-injected diff, so the agent
now only returns the review as its final message and a workflow step posts
it; the comment trigger
is limited to owner/member/collaborator. The review no longer runs the test
suite (it executes untrusted code); `docs-check` still does, though advisory
(`continue-on-error`). Automatic runs skip fork PRs; the comment trigger
does not, and the review text can still be steered by the diff, so it is
advisory.

## 2026-10-17 — Price `claude-sonnet-5` and guard `pricing.json`

Added `claude-sonnet-5` ($2 input / $10 output per MTok) to
`config/pricing.json`. Without it, `session_cost.py` reported sessions on that
model as unpriced, because the lookup is an exact match and does not fall back
to `claude-sonnet-5-5`. The rates were checked against the official pricing
page the same day (the introductory price became the standard one), so
`_fetched_at` is accurate. Added tests that reject duplicate keys and
non-numeric or non-positive rates in the shipped file, since
`validate_repo.py` does not inspect its contents.

## 2026-10-17 — Automatic, per-PR review on Haiku 5.5 / low effort

`claude-pr-review.yml` now also triggers on `pull_request`
(`opened`/`synchronize`/`reopened`), not just on an `@claude review` comment,
and runs both `bug-hunter` and `documenter` via
`claude_args: '--model claude-haiku-5-5 --effort low'` to keep the per-run
cost low enough to justify firing on every push. Recorded in
`docs/decisions/0002-cost-and-quota.md`, which relaxes the earlier comment-only
trigger now that the cost per run is this low.

## 2026-10-17 — Initial scaffold

Bootstrapped the repo: global rules (`CLAUDE.md`), the planner / implementer /
bug-hunter / documenter / token-auditor agents, the `/plan`, `/release`, `/pr`
commands, eleven skills covering commit/PR flow, GitHub ops, testing,
release severity, token budgeting, session-cost reporting, four MCP
connectors, and Playwright. Added `scripts/session_cost.py` and
`scripts/validate_repo.py` with unit tests, pricing/budget config
placeholders, and an advisory `docs-check.yml` workflow. No hooks, no remote
resources created — see `docs/decisions/` for the judgment calls made along
the way.

## 2026-10-17 — GitHub PR review, templates, and real pricing

Added `.github/workflows/claude-pr-review.yml`, reusing `bug-hunter` for
GitHub PR review instead of a second agent — confirmed there's no required
agent name on GitHub's side, and that the action's OAuth-token auth bills
against a Claude subscription rather than per-token API, which shaped the
decision to gate the trigger behind a comment mention rather than every
push. Added `.github/pull_request_template.md` and
`.github/ISSUE_TEMPLATE/{bug_report,feature_request}.yml`, with
`commit-and-pr` and `github-ops` updated to fill them explicitly. Filled
`config/pricing.json` with real API list prices (previously `TODO`
placeholders). Added a sustainability review
(`docs/decisions/0002-cost-and-quota.md`) of the whole
pipeline's model routing against a Claude Pro subscription's shared usage
quota.

## 2026-10-17 — Make shipped config repo-agnostic; add the installer

Caught and fixed a foundational mistake: several agents/skills/commands
assumed dotclaude's own layout (`docs/plans/`, `docs/decisions/`,
`scripts/validate_repo.py`, a bare `scripts/session_cost.py`,
`config/budgets.json` relative to cwd, literal "this repo" phrasing) would
exist wherever this config gets installed — it won't, in any other project.
Rewrote `CLAUDE.md`, `planner`, `implementer`, `bug-hunter`, `documenter`,
`token-auditor`, `/plan`, `/release`, `commit-and-pr`, `github-ops`,
`token-budget`, `session-cost-report`, `testing-mindset`, `playwright-ops`,
and `mcp-docs-ops` to either reference the *installed* path or check the
current project's own convention with a generic fallback. Rewrote the two
GitHub issue form templates, which had been dotclaude-specific (an agent-name
dropdown, a dotclaude-rules checklist) despite being installed as the user's
personal default for every project.

Added `scripts/install.py` (symlink-by-default, `--copy`/`--dry-run`/
`--force`/`--uninstall`, user or project scope) as the actual mechanism that
performs the install this repo has always implied but never provided. Added
`config/pricing.json._fetched_at`/`_max_age_days` plus a staleness warning in
`session_cost.py`'s output, so pricing is treated as a time-limited cache
with a documented refresh procedure instead of a value that goes silently
stale. Added `check_shipped_files_are_repo_agnostic` to
`scripts/validate_repo.py` so this class of mistake fails CI going forward.
See `docs/decisions/0003-shipped-config-is-portable.md`.

## 2026-10-17 — Pushed to GitHub, installed, and made settings.json merge automatic

Pushed the initial commits to the (previously empty) `origin` remote and ran
the installer for real against this machine's actual `~/.claude/`. That run
surfaced exactly the risk `install.py` was designed to guard against: an
existing `~/.claude/settings.json` with unrelated `hooks` (a different tool
entirely) and a `model` set moments earlier via `/model` — both of which a
naive overwrite would have destroyed. Handling that one instance by hand and
documenting "merge manually next time" wasn't good enough — it's a
guarantee that would quietly lapse the next time this file needed to change.

Replaced the one-time manual merge with `merge_settings_json()`: every
`install.py` run (user scope) now unions `permissions.allow`/`deny`, adds
`statusLine`/`model` only if entirely absent, and never touches any other
key — on every run, not just the first, and reports `unchanged` when
there's nothing to do. `--uninstall` now explicitly leaves `settings.json`
alone rather than attempting to remove it. See
`docs/decisions/0003-shipped-config-is-portable.md`.
