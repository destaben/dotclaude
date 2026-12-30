# FileZilla for the PS4 (GoldHEN FTP), how to use it

Verified 2026-12-06 on Fedora 44, FileZilla 3.x (Flatpak `org.filezillaproject.Filezilla`), console firmware 13.02.

## Before you connect
- GoldHEN must be loaded (the console's own browser runs the WebKitty host). Check it with the FTP port open
  (2121). If it is closed, reload the browser on the console first. Auto-activation after clearing site data is in
  `SKILL.md` ("WebKitty auto-jailbreak").
- The server is plain FTP, anonymous login, passive mode. It does not support FTP over TLS, so FileZilla shows
  an "Insecure FTP connection" warning on every connect. That is expected: the traffic stays on your LAN.

## Connect
1. Open FileZilla. The site "PS4 (GoldHEN FTP)" is already in the Site Manager (File > Site Manager, or Ctrl+S).
2. Select it and press **Connect**. Host = the console's LAN address (see the private vault), port `2121`, user `anonymous`, empty password.
3. In the warning, tick "Always allow insecure plain FTP for this server" if you do not want it again, then OK.
4. The right pane shows the console's real filesystem root (`/`). Write only under `/data/`, `/user/` or
   `/mnt/usb`. Never upload to `/` itself.

## What goes where
| Content | Remote folder | Notes |
|---|---|---|
| Homebrew `.pkg` | `/data/pkg/` | Then install from Settings > ★ GoldHEN ★ > Debug Settings > Package Installer. |
| Dolphin (GameCube/Wii) games | `/data/DolphinPS4/games/` | Open Dolphin and press Square to refresh the library. |
| RetroArch cores | `/data/retroarch/cores/` | `.prx` files. Add the matching `.info` to `/data/retroarch/info/`. |
| RetroArch ROMs | `/data/retroarch/roms/<system>/` | Use Load Content > `/data` > `retroarch` > `roms`. |
| GoldHEN plugins and config | `/data/GoldHEN/` | Edit `plugins.ini` and `config.ini` only with a backup first. |

## Rules
- Upload only files you have the right to use. The catalog (`reference/catalog.json`) lists only free-licence files
  with a published SHA-256; `scripts/ps4_catalog.py install ID` does the verification and the upload.
- Before overwriting a remote file, download it first (right-click > Download) so you can restore it.
- Never install a package you have not checked against a published SHA-256
  (`scripts/ps4_install_pkg.sh` does that for you).
- Never click any "Update" prompt on the console. The standing rule is that the console is not updated.

## Known quirks seen on this console
- File names with non-ASCII characters are refused ("Server does not support non-ASCII characters").
- RetroArch's file browser hides files whose extension the loaded core does not declare. Turn off
  Settings > User Interface > File Browser > Filter Unknown Extensions (already off on this console), or use
  a name with the core's extension (for example `.exe`, not `.ps-exe`).
