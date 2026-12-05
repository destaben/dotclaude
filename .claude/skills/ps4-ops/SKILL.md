---
name: ps4-ops
description: "See and drive a PlayStation 4 on the LAN from the Mac: discover it, register chiaki-ng Remote Play, view the screen and press buttons through computer use. Use when the user asks to look at, navigate or control their PS4 (menus, settings, a game), or to check what it shows."
---

# PS4: discover, register, view and drive over the LAN

Remote Play (chiaki-ng) streams the console's screen to the Mac, and computer use presses its keys.
This skill is public: it holds no addresses, MACs, account IDs, PINs or console names. Those live in the
user's private vault and in chiaki-ng's own local config. Read them from there; ask if the vault is unknown.

## Tool choice
A PS4 has no shell or API on the LAN; the path is chiaki-ng's stream plus computer use
(`mcp__computer-use__*`). Follow the `computer-use` skill's access flow: load the tools in one ToolSearch
call (`query: "computer-use"`, `max_results: 30`), then `request_access` for `chiaki-ng` with a
one-sentence reason. Prefer the background `app_*` tools; the stream is the exception (see "View and drive").

## What was verified (author's run: macOS, chiaki-ng 1.10.1, PS4 firmware 13.02, 2026-12-04)
These are one author's observations from a single run, not a check the repo can repeat. Re-check the
firmware and chiaki-ng version before relying on exact labels, menu positions or key timings.
- Discovery by UDP 987: works. Registration with a PIN and a PSN account ID: works. Streaming: works.
- Navigating menus, opening entries and going back with the keyboard: works (see "Keys").
- **Standby and wake: works, through chiaki-ng, not `playactor`.** In the stream, open the power
  menu (navigate right along the function bar to the power icon) and choose "Entrar en modo de
  reposo" / "Enter rest mode" (not "Salir de PS4" / "Shut down the PS4"). UDP discovery then answers
  `620 Server Standby` if "Stay Connected to the Internet" is on. To wake it, click the console's
  tile in chiaki-ng's main window while its state shows `standby`; it sends the wake request on its
  own, no extra command needed. The console answers discovery again within about 15-20 s, but the
  Remote Play session can sit on "Waiting for console..." for a further 30-60 s while the console
  finishes booting: that is normal, not a failure. Past about 90 s stuck there, quit chiaki-ng from
  its menu bar (as in "Keys") and reconnect by clicking the tile again once its state shows `ready`.
- **`playactor` standby/wake/login: blocked on this machine, do not pursue.** Every `playactor`
  command that needs device credentials (`login`, `standby`, start-app) re-execs itself with `sudo`
  on macOS and fails without a terminal, asking for the Mac's own password. Never supply it; that is
  always refused. Only its credential-free commands (`check`, `browse`) work as installed. Use the
  chiaki-ng path above for power control instead.
- Walking Settings read-only (Network status, Storage) over the stream: works.
- **Not verified:** `playactor` start-app, and any game.

## Before anything
- Tools: chiaki-ng (GitHub releases of `streetpea/chiaki-ng`; compare the download against the
  SHA-256 published with that release, and if no hash is published, stop and ask the user) and
  optionally `playactor` from npm. For npm, pin the exact version and skip lifecycle scripts:
  `npm install --ignore-scripts --prefix <dir> playactor@<exact version>`. A folder is not a sandbox;
  `--ignore-scripts` is the protection. Downloading either needs the user's explicit yes.
- Remote Play is LAN-only here. Never expose it to the Internet.
- Never ask for, type or store the user's PSN password. The sign-in is the user's, in their own browser.
- **The PSN redirect URL is a secret too:** it carries a one-use sign-in code. Never echo, log, store
  or paste it into chat or a file; discard it once the account ID is fetched.

## Discover (read-only, no account)
Broadcast `SRCH * HTTP/1.1\ndevice-discovery-protocol-version:00020020\n` to UDP port 987. `200 Ok`
means on, `620 Server Standby` means rest mode; the reply also gives the console name and
`system-version` (hex: `13020001` is firmware 13.02). A complete one-shot, run with Python in isolated
mode:

```bash
python3 -I - <<'PY'
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
s.settimeout(3)
s.sendto(b"SRCH * HTTP/1.1\r\ndevice-discovery-protocol-version:00020020\r\n\r\n",
         ("255.255.255.255", 987))
try:
    while True:
        data, addr = s.recvfrom(2048)
        print(addr[0], data.decode(errors="replace").strip())
except socket.timeout:
    print("no reply: console off, on another subnet, or Remote Play disabled")
PY
```

## Register chiaki-ng (the user must be present)
1. The user opens the console's Settings, Remote Play connection settings, Add device. It shows an
   8-digit PIN that expires in a few minutes: work fast.
2. In chiaki-ng, answer **No** to "connect to PSN" and to the Steam shortcut dialogs.
3. Open the console tile, choose the firmware option (13.02 is "PS4 Firmware >= 8.0"), type the PIN.
4. The PSN account ID: **PSN Login** opens a Sony login URL. The user signs in and, on the resulting
   (blank or error) page, copies the full URL from the address bar and pastes it **straight into
   chiaki-ng's "Redirect URL" field themselves** — not into chat. If the field is out of reach, the
   agent may type it, but must not repeat, log or store it afterwards. Then **Get Account ID** and
   **Register**. The code in that URL is one-use.
5. A successful registration shows `Regist successfully received response`. The tile then says
   `registered`.

## View and drive: needs full-screen control
- The stream window is not capturable or controllable in the background: `app_screenshot` returns a
  stale frame and `app_key` is ignored. Ask for full-screen control for this step only, say why, and
  release it when done. Full-screen control may hide other windows (it hid the user's Chrome): tell them.
- Start the stream: a mouse click on the console tile in chiaki-ng only selected it on this setup
  (2026-12-04); **Return** with the tile selected started the stream within about 10 s. Frames lag one
  to three seconds: wait after each key before a screenshot.
- **Keys (chiaki-ng defaults):** arrows move; **Return is Cross (select)**; **BackSpace is Circle
  (back)**. A key press shorter than about 0.15 s is lost, so use `hold_key` with 0.15 to 0.25 s for
  every key, including arrows after the first.
- Back out to the home screen with BackSpace and leave the console where you found it.
- **Do not close the stream with Escape**: inside the stream the key reached the console and moved
  the home-screen cursor onto a game tile (nothing was started; Left put it back, and Return on a game
  tile would have launched it). Close the session with the menu bar instead, which works in the
  background: `app_menu` path `["chiaki-ng", "Quit chiaki-ng"]`. Check that discovery still answers `200 Ok`
  afterwards.

## Look around the console's settings (read-only walk-through, firmware 13.02, Spanish UI)
Use this to answer "how is it connected and how much room does it have", for example before planning
installs from a library on the LAN. All of it only reads.
1. From the home screen press **Up** once: the function bar appears (notifications, friends, events,
   messages, party, profile, trophies, **Settings** (toolbox), power). Move **Right** along it; the
   label of the selected icon shows under it. **Settings is the second icon from the right and the
   last one is Power**: do not count presses, take a screenshot and read the label before every
   Return. Never press Return while Power is selected.
2. In Settings, **Network** then **View connection status** shows the connection type, the Wi-Fi band
   in use, signal level, address settings, IP, gateway and DNS. Do not open "Configure Internet
   connection", "Test Internet connection" or anything that changes an address.
3. **Storage**, then **System Storage**, lists applications, captures, saved data and **free space**
   (the first screen shows "free / total" in a way that is easy to misread; the second screen, with the
   categories, states the free space plainly).
4. The stock Settings list has no entry for SMB, NFS, FTP or any other network share: a console without
   a homebrew enabler cannot read a library on the LAN by itself. With GoldHEN loaded, it adds its own
   FTP/PayLoader servers (see the next section) — still not a stock-Settings entry.
5. Leave through BackSpace until the function bar, press Down to return to the game row, and close
   chiaki-ng as described above.

## GoldHEN: homebrew enabler and its FTP server
The owner loads GoldHEN themselves each cold boot, through a browser exploit they host and open
on their own (not this skill's job to fetch or host that). Once loaded, a yellow "GOLDHEN" badge
replaces the normal icon in the home screen's notification row.

GoldHEN's own menu lives **inside the system Settings app**, first entry "★ GoldHEN ★" — not the
Cheat Menu (long-press Share, which only shows per-game cheats and has no other tabs).

- Path to the FTP toggle: Settings > ★ GoldHEN ★ > **Servers Settings** > **Enable FTP Server**
  (checkbox, toggled with Cross). The same screen also has Enable PayLoader Server (ELF/BIN over
  TCP/HTTP POST, port 9090) and KLog Server.
- **The toggle is written to `config.ini` on console storage (`[FTPServer]` `Enabled = 1`), so it
  should survive a reboot — only GoldHEN's own *loading* is lost on reboot, not its settings.** Not
  yet confirmed across a real reboot (2026-12-04): the claim comes from reading `config.ini` right
  after toggling, not from a live reboot. Once on, it should come back up already enabled the next
  time GoldHEN loads; check with a `LIST` instead of assuming it.
- The FTP server (GoldHEN v2.2 as last seen) takes **anonymous login, no password**, and its root is
  the **real PS4 filesystem root** — not sandboxed to a safe subfolder. Always target a path under
  `/data/`, `/user/` or `/mnt/usb` (if a drive is mounted); never write loose files at the bare root.
  `/data/GoldHEN/` holds GoldHEN's own `config.ini`, `plugins/`, `cheats/`, `stats/`.
- Passive mode only: this server's `EPSV` answers `502 Command not implemented`; curl falls back to
  `PASV` on its own, but any other raw FTP client needs its own passive-mode option.
- Host and port: read from the owner's private vault (`hosts/ps4.md`), never hardcoded here.

### Basic FTP commands (curl, no extra client needed)
**Read before writing:** the server's root is the real filesystem and these commands have no undo.
Write, overwrite, delete or rename only the exact path the user named, confirm that path back to them,
and `LIST` the directory first. Before overwriting or deleting, `RETR` the existing file to a local
backup and say where it is. If any of that is unclear, stop and ask.

With `$HOST` and `$PORT` read from the vault:
- **List a directory:** `curl -s ftp://$HOST:$PORT/data/`
- **Download a file:** `curl -s -o local-name ftp://$HOST:$PORT/data/remote-name`
- **Upload a file:** `curl -sS --ftp-pasv -T local-file ftp://$HOST:$PORT/data/remote-name` — the
  owner's vault has a ready wrapper, `ps4-ftp-send.sh <local-file> [remote-path]`, aliased `ps4send`.
- **Create a directory:** `curl -s -Q "MKD /data/newdir" ftp://$HOST:$PORT/`
- **Delete a file:** `curl -s -Q "DELE /data/name" ftp://$HOST:$PORT/`
- **Delete an empty directory:** `curl -s -Q "RMD /data/dir" ftp://$HOST:$PORT/`
- **Rename or move** (also how to "edit" a name — there is no in-place content edit over FTP: download,
  change it locally, re-upload to the same path to overwrite): `curl -s -Q "RNFR /data/old" -Q "RNTO /data/new" ftp://$HOST:$PORT/`

## Rules
- Look by default. Change the console only when the user asked for that exact change: registration,
  standby/wake, quitting the stream, the FTP toggle, or a file operation they named. Never toggle a
  setting, start a download, sign in or out, or open Initialization, network or system-software-update
  screens on your own.
- Treat the PSN redirect URL and its one-use code as a secret: never log, store or paste it.
- File writes: only the exact path the user named, after `LIST` and a local `RETR` backup, with the
  path confirmed.
- A screenshot of the console may show the user's name, friends and purchases: do not copy it into a
  repository or an issue.
- Report what was verified and what was not.
