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
- **Not verified:** `playactor` wake, standby and start-app (only its `check` was run), and any
  game. Say so instead of assuming they work.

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
- Click the console tile to start the stream. Frames lag one to three seconds: wait after each key
  before a screenshot.
- **Keys (chiaki-ng defaults):** arrows move; **Return is Cross (select)**; **BackSpace is Circle
  (back)**. A key press shorter than about 0.15 s is lost, so use `hold_key` with 0.15 to 0.25 s for
  every key, including arrows after the first.
- Back out to the home screen with BackSpace and leave the console where you found it.

## Rules
- Look, do not change. Do not toggle a setting, start a download, sign in or out, or open
  Initialization, network or system-software-update screens unless the user asked for that exact change.
- A screenshot of the console may show the user's name, friends and purchases: do not copy it into a
  repository or an issue.
- Report what was verified and what was not.
