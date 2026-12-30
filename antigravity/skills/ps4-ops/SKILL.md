---
name: ps4-ops
description: "See and drive a PlayStation 4 on the LAN from a Mac (computer use) or a Linux GNOME/Wayland PC (bundled scripts): discover it, register chiaki-ng Remote Play, view the screen, press buttons, and jump straight to Settings screens by name (network, power, automatic downloads, storage, Remote Play PIN). Use when the user asks to look at, navigate or control their PS4 (menus, settings, a game), or to check what it shows."
---

# PS4: discover, register, view and drive over the LAN

Remote Play (chiaki-ng) streams the console's screen to the Mac, and computer use presses its keys.
This skill is public: it holds no addresses, MACs, account IDs, PINs or console names. Those live in the
user's private vault and in chiaki-ng's own local config. Read them from there; ask if the vault is unknown.

## Tool choice
**On Linux (GNOME/Wayland) there is no computer-use tool: go to "Linux (GNOME on Wayland)" and "Settings map" below.**
A PS4 has no shell or API on the LAN; the path is chiaki-ng's stream plus computer use
(`mcp__computer-use__*`). Follow the `computer-use` skill's access flow: load the tools in one ToolSearch
call (`query: "computer-use"`, `max_results: 30`), then `request_access` for `chiaki-ng` with a
one-sentence reason. Prefer the background `app_*` tools; the stream is the exception (see "View and drive").

## Linux (GNOME on Wayland): the same job without computer use
Verified 2026-12-06 on Fedora 44, GNOME on Wayland, chiaki-ng 1.10.1 (Flatpak), PS4 firmware 13.02. If the
session is on a Mac, ignore this section. Everything here runs on the **host**: from a sandboxed agent
(OpenCode's Flatpak) prefix commands with `flatpak-spawn --host`.

What works, what does not, and why (measured, not guessed):
- **`agent-desktop` cannot read chiaki-ng's buttons.** Its UI is QML inside a Flatpak and publishes no accessibility tree
  (tried `QT_ACCESSIBILITY=1`, `QT_LINUX_ACCESSIBILITY_ALWAYS_ON=1` and `--talk-name=org.a11y.Bus`: still absent from
  `list-apps`). It does work for GTK apps. Do not spend time on it for chiaki-ng, and the stream is video anyway.
- **Keys:** `agent-desktop press` goes through Mutter and works in GTK apps, but a key shorter than about 0.15 s is lost by the
  console and by chiaki-ng. Use `scripts/gnome_keys.py`, which holds each key 0.22 s (Mutter RemoteDesktop, no consent dialog;
  GNOME shows its orange remote-control indicator while it runs).
- **Pointer:** `agent-desktop` refuses it on Wayland. `scripts/gnome_mouse.py X Y [click|rclick]` moves relatively from the
  bottom-left corner of the left monitor, **not the top-left, which is GNOME's hot corner and opens the Activities overview**.
  Set `GNOME_LEFT_MONITOR_H` to that monitor's height (default 1440).
- **Screenshots:** `agent-desktop screenshot` fails with `display_mapping` on a two-monitor layout. `scripts/gnome_shot.py OUT.png`
  asks the portal for the whole desktop. The first call shows a GNOME dialog ("Allow applications to take screenshots?")
  that only the person can answer; answer Allow once. Never loop on it while the dialog is open.
- **Focus:** you cannot read which window is active (`GetWindows` is denied). Give chiaki-ng the focus with one mouse click on
  an empty part of its window, and check with a screenshot before any key that matters. If the agent's own window had the
  focus, keys would land in its prompt box.
- **chiaki-ng window opens cut off** (a narrow window sized from the portrait monitor). Harmless: use the keyboard, or click
  what is visible. "Add Manual Host" is partly hidden; the console's own tile is enough.
- Never send **Escape** to the stream (it reaches the console, see "View and drive") and never close the stream with
  `agent-desktop close-app` (Wayland has no polite close: it needs `--force`, which kills the process).

Helpers in `scripts/` (all take no personal data; see each file's header):
| File | Purpose |
|------|---------|
| `gnome_shot.py OUT.png` | whole-desktop screenshot through the portal |
| `gnome_mouse.py X Y [click\|rclick]` | aim and click without the hot corner |
| `gnome_keys.py KEY...` | held key presses: `up down left right return back`, `key*N`, `sleep:N` |
| `ps4_view.sh [KEY...]` | send keys, then save a cropped picture of the stream to `$PS4_OUT/view.png` |
| `ps4_go.sh DEST` | jump to a named console screen (`--list` prints them), read-only |
| `ps4_chord.py SECS KEY...` | hold several keys at once (Escape held 0.5 s = PS button / Quick Menu) |
| `ps4_combo.py` | dpad-touch emulation (L1+R1+Up toggles it) and touchpad click, keyboard only |
| `ps4_probe.py`, `gnome_drag.py` | measure the touchpad/cursor; drag helper |
| `ps4_retroarch_mirror.sh fetch\|cfg` | RetroArch-only internet: LAN mirror of the core/asset updater, URLs set in `retroarch.cfg` (env vars, no addresses here) |
| `ps4_autojb_patch.py INDEX.html` | autostart block for a self-hosted WebKitty page (sets its auto-JB checkbox once) |

Verified 2026-12-06 on the owner's console (firmware 13.02): GoldHEN loads from WebKitty; RetroArch-PS4 v0.1.8 (1.22.2)
runs the gpSP core with a GBA test ROM; the Core Downloader lists cores from the LAN mirror; closing RetroArch from the
console gives CE-34878-0 (documented, harmless). Rest mode silences the LAN (no UDP 987 reply, no ping).

Calibrate `PS4_CROP` once: run `ps4_view.sh` with no keys, look at `$PS4_OUT/full.png` and set `PS4_CROP=WxH+X+Y` to the
stream's rectangle. Keep `GAP` at 0.5 s or more between keys: at 0.35 s a long run of Downs lost keys (Network opened "Settings", Sound opened "Devices") and
the same destinations were right at 0.5 s.

Start the stream on Linux: click the console's tile (a single click opened it here), wait about 12 s, screenshot. If the console
is not registered, the same click shows "Registration Type": answer **No** (manual PIN); **Yes** tries PSN automatic registration.

### Registering over Linux (what failed first and why)
1. Account ID without pasting a secret URL into chat: `flatpak run --command=psn-account-id io.github.streetpea.Chiaki4deck`
   in the person's own terminal. They sign in with their browser and paste the redirect URL **into that terminal**; it prints
   the Account ID (short base64, ends in `=`, safe to share). The `code=` in the redirect URL is single use and secret.
2. **Open "Add Device" on the console itself, not through the stream**: during Remote Play the console refuses it ("No se puede utilizar esta
   función durante el Uso a distancia"), so `ps4_go.sh` has no such destination and the person presses the buttons. **The console only answers registration while "Add Device" is open on screen**, and it closes by itself after a few minutes.
   Symptom: `Regist timed out waiting for search response` / the console shows CE-35398-8. A PIN that arrives late fails the
   same way. Do it in this order, fast: PIN on screen → check `python3 -I` UDP probe to port 9295 answers → type the PIN →
   Register. Two earlier attempts here failed on a screen that had already closed, not on the PIN.
3. The registration is LAN only. It needs no internet on the console, so a router block that cuts the console from the
   internet does not stop it.

## Settings map (firmware 13.02, Spanish UI, verified 2026-12-06)
Settings list, top to bottom (no wrap; press Up 24 times to reach the top, then Down N-1):
1 Guía del usuario · 2 Datos del dispositivo/Salud y seguridad · 3 Accesibilidad · 4 Gestión de cuentas ·
5 Control paterno · 6 Ajustes de acceso · **7 Red** · 8 Notificaciones · 9 Dispositivos · **10 Almacenamiento** · 11 Temas ·
12 Gestión de datos guardados · 13 Sonido y pantalla · **14 Actualización del software del sistema** · 15 Uso compartido y
transmisiones · 16 Ajustes de conexión de la aplicación móvil · **17 Uso a distancia** · 18 Reproducción de vídeo ·
**19 Fecha y hora** · 20 Idioma · **21 Ahorro de energía** · **22 Sistema** · 23 Inicialización.
With GoldHEN loaded an extra "★ GoldHEN ★" entry sits **first**, so every index below shifts by one: count it.

| Where | What is there | Careful |
|-------|---------------|---------|
| Red (7) | 1 Conectarse a Internet · 2 Configurar conexión · 3 Probar conexión · 4 Estado de los servicios PSN · 5 Ver estado de conexión (IP, banda, señal, DNS, MAC) | the cursor starts on item 1, a **checkbox**: a stray Cross turns the console's internet off |
| Almacenamiento (10) → Almacenamiento del sistema | apps, captures, saved data, themes and **Espacio libre** | the first screen's "x GB / total" is easy to misread; read the second |
| Fecha y hora (19) | date/time, time zone, automatic DST, formats | |
| Uso a distancia (17) | 1 Activar (checkbox) · 2 PS Vita (checkbox) · 3 **Añadir dispositivo** (shows the PIN) · 4 Historial | Add Device is refused while a Remote Play stream is open: open it on the console itself |
| Ahorro de energía (21) | 1 Hora para apagar · 2 **Funciones disponibles en modo de reposo** · 3 Apagado de mandos | |
| ... > funciones en reposo | USB power · **Mantenerse conectado a Internet** · **Habilitar encendido de PS4 desde la red** · Mantener aplicación suspendida | rest mode and wake-over-LAN depend on these |
| Sistema (22) | 1 Información del sistema (firmware, IP, MACs) · 2 **Descargas automáticas** · voz · límite de contenido · HDMI link · HDCP · informes de errores · copia de seguridad · transferir datos | |
| ... > Descargas automáticas | Contenido destacado · **Archivos de actualización del software del sistema** (+ Permitir reinicio, greyed once the parent is off) · **Archivos de actualización de la aplicación** | all four are checkboxes; "Permitir reinicio" cannot be selected when the system one is off, so Down from the system row lands on it, one more Down reaches the app row |
| Actualización del software (14) | the manual update screen | never press Cross there: it starts an update |
| Inicialización (23) | reset options | never open from automation |

Home screen: the **function bar** opens with Up. Left to right: PlayStation Plus, Notifications, Events, Calendar, Messages,
Party, Profile, Trophies, **Settings (9th)**, **Power (10th, last)**. Never press Cross on Power. The app row starts with
PlayStation Store, then What's New, Web browser, **RetroArchV (4th)**, then games and media apps. Cross on a tile launches it.

`scripts/ps4_go.sh --list` has one destination per row above. Every destination was run against the real console and its
picture checked on 2026-12-06. Counts that look odd (`back*6`, `left*10 right*8`) exist so the path never depends on where the
console remembered the cursor.

Reference pictures: the owner keeps a picture of every screen in their private vault, named after the `ps4_go.sh` destination, so "where is X"
can be answered by opening that file before touching the console (ask the person for the vault path; the pictures are never part of the skill).

**Focus check:** keys go to whichever window is active, not to chiaki-ng. If the person may have clicked elsewhere, a run of Back presses
can land in their terminal. Look at the last picture first, and after each run confirm the console really moved; if the screen did not
change, stop and say so instead of sending more.

Mistake worth remembering: from "System storage" (second screen) **two** Back presses reach Settings, three leave to the home
screen, and the rest of a longer key sequence then runs on the home screen. Count the screens or anchor with `ps4_go.sh`.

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

## Measured on the console, 2026-12-06 (firmware 13.02): gotchas
- **Quick Menu:** Escape held 0.5 s is the PS button (chiaki-ng maps PS to Escape). It remembers its last cursor, so take a
  screenshot before each Return. Its "Alimentación" submenu has Salir de PS4, Cambiar usuario, Entrar en modo de reposo,
  Apagar PS4 and Reiniciar PS4, in that order. Reiniciar and Apagar are one step apart from Entrar: confirm the highlight.
- **Closing a game or homebrew from the Quick Menu** ("Cerrar aplicación" > Aceptar) shows CE-34878-0. The console returns
  to the XMB; RetroArch-PS4's own notes document it.
- **Homebrew without GoldHEN** shows a padlock on its XMB tile and fails with "No se puede utilizar el contenido".
- **WebKitty auto-jailbreak** runs only on a fresh page load with its stored `autoJb` set. After a reboot or a stale page,
  clear the browser's site data first (browser Options > Ajustes > Borrar datos del sitio web); then reopen the browser from
  the XMB. GoldHEN's FTP came up about 60 s later with no click.
- **Browser Options** is the "O" key; Atrás (Circle) from the first page leaves the browser to the XMB, so a second Atrás
  can close the XMB's own option menu instead. Count the screens before pressing.
- **Package Installer:** it sits under ★ GoldHEN ★ > Debug Settings (first item), not in the main Settings list. Its source
  is `/data/pkg/`, so `ps4_install_pkg.sh` uploads there.
- **Settings list ends with Inicialización**: never press Return there. The function bar's Settings icon (briefcase) is six
  steps right of Notificaciones.
- **Rest mode is silent on the LAN** (no ping, port 9295 closed); the router's ARP entry goes STALE. A wake packet over Wi-Fi
  is not heard. Details and the untested Ethernet/Wake-on-LAN option are in `reference/homebrew-and-configs.md` (section 5).

## Rules
- **Router rules for the console (`block_ps4_out`, `block_ps4_in`): always ask the owner before turning either one off OR on, every
  single time**, even if an earlier turn or an earlier session approved it. Approval does not carry over. Say which rule, the exact
  command and its undo, take a backup first, wait for an explicit yes, then verify afterwards that the state held (nft rule count,
  `uci get ... enabled` again after about 45 s). Never delete the rules, only set `enabled`. Owner rule, 2026-12-06.
- **NEVER update the console's system software, under any circumstances, even if the user asks for it in the moment.** The owner
  set this rule on 2026-12-06: firmware 13.02 cannot be downgraded and an update would end the exploit path for good. Do not start,
  confirm, download or install a system update from any screen (Settings > System Software Update, a "Software updates are
  ready" prompt, Safe Mode, USB update, Automatic downloads boxes, a game that demands one). Do not tick the two update boxes in
  Settings > System > Automatic downloads. If asked, refuse, quote this rule, and tell the owner to do it by hand on the console if they
  really want it; changing this rule needs an edit of this file by the owner, not a chat message. If an update prompt appears, back out
  with Circle ("Cancelar"/"No") and report it.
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
