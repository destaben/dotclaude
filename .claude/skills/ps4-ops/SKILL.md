---
name: ps4-ops
description: See and drive a PlayStation 4 on the LAN from the Mac: discover it, register chiaki-ng Remote Play, view the screen and press buttons through computer use. Use when the user asks to look at, navigate or control their PS4 (menus, settings, a game), or to check what it shows.
---

# PS4: discover, register, view and drive over the LAN

Remote Play (chiaki-ng) streams the console's screen to the Mac, and computer use presses its keys.
This skill is public: it holds no addresses, MACs, account IDs, PINs or console names. Those live in the
user's private vault and in chiaki-ng's own local config. Read them from there; ask if the vault is unknown.

## What was verified (macOS, chiaki-ng 1.10.1, PS4 firmware 13.02, 2026-12-04)
- Discovery by UDP 987: works. Registration with a PIN and a PSN account ID: works. Streaming: works.
- Navigating menus, opening entries and going back with the keyboard: works (see "Keys").
- **Standby and wake: works, through chiaki-ng, not `playactor`.** In the stream, open the power
  menu (navigate right along the function bar to the power icon) and choose "Entrar en modo de
  reposo" / "Enter rest mode" (not "Salir de PS4" / "Shut down the PS4"). UDP discovery then answers
  `620 Server Standby` if "Stay Connected to the Internet" is on. To wake it, click the console's
  tile in chiaki-ng's main window while its state shows `standby`; it sends the wake request on its
  own, no extra command needed. The console answers discovery again within about 15-20 s, but the
  Remote Play session can sit on "Waiting for console..." for a further 30-60 s while the console
  finishes booting: that is normal, not a failure. Past about 90 s stuck there, cancel (Escape, needs
  full-screen control) and reconnect by clicking the tile again once its state shows `ready`.
- **`playactor` standby/wake/login: blocked on this machine, do not pursue.** Every `playactor`
  command that needs device credentials (`login`, `standby`, start-app) re-execs itself with `sudo`
  on macOS and fails without a terminal, asking for the Mac's own password. Never supply it; that is
  always refused. Only its credential-free commands (`check`, `browse`) work as installed. Use the
  chiaki-ng path above for power control instead.
- Walking Settings read-only (Network status, Storage) over the stream: works.
- **Not verified:** `playactor` start-app, and any game.

## Before anything
- Tools: chiaki-ng (GitHub releases of `streetpea/chiaki-ng`; check the published SHA-256, the app is
  Developer ID signed and notarized) and optionally `playactor` from npm in an isolated folder.
  Downloading either needs the user's explicit yes.
- Remote Play is LAN-only here. Never expose it to the Internet.
- Never ask for, type or store the user's PSN password. The sign-in is the user's, in their own browser.

## Discover (read-only, no account)
Broadcast `SRCH * HTTP/1.1\ndevice-discovery-protocol-version:00020020\n` to UDP port 987 and read the
reply: `200 Ok` means on, `620 Server Standby` means rest mode. The reply gives the console name and
`system-version` (hex: `13020001` is firmware 13.02). Run Python with `-I`.

## Register chiaki-ng (the user must be present)
1. The user opens the console's Settings, Remote Play connection settings, Add device. It shows an
   8-digit PIN that expires in a few minutes: work fast.
2. In chiaki-ng, answer **No** to "connect to PSN" and to the Steam shortcut dialogs.
3. Open the console tile, choose the firmware option (13.02 is "PS4 Firmware >= 8.0"), type the PIN.
4. The PSN account ID: **PSN Login** copies a Sony login URL. The user pastes it in their browser,
   signs in, and copies the full URL of the resulting (blank or error) page and sends it. Type that
   URL into "Redirect URL", then **Get Account ID** and **Register**. The code in that URL is one-use.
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
   last one is Power**: count carefully, and take a screenshot to read the label before every
   Return. In the first walk-through seven presses from Notifications overshot onto Power; Left fixed
   it. Never press Return while Power is selected.
2. In Settings, **Network** then **View connection status** shows the connection type, the Wi-Fi band
   in use, signal level, address settings, IP, gateway and DNS. Do not open "Configure Internet
   connection", "Test Internet connection" or anything that changes an address.
3. **Storage**, then **System Storage**, lists applications, captures, saved data and **free space**
   (the first screen shows "free / total" in a way that is easy to misread; the second screen, with the
   categories, states the free space plainly).
4. The stock Settings list has no entry for SMB, NFS, FTP or any other network share: a console without
   a homebrew enabler cannot read a library on the LAN by itself. Reading one needs software on the
   console that is outside this skill (see the homebrew notes in the user's private vault).
5. Leave through BackSpace until the function bar, press Down to return to the game row, and close
   chiaki-ng as described above.

## Rules
- Look, do not change. Do not toggle a setting, start a download, sign in or out, or open
  Initialization, network or system-software-update screens unless the user asked for that exact change.
- A screenshot of the console may show the user's name, friends and purchases: do not copy it into a
  repository or an issue.
- Report what was verified and what was not.
