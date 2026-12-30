# PS4 homebrew, stores and common configs (firmware 13.02, GoldHEN 2.4b18.x)

Researched 2026-12-06. Sources are linked where they were read; nothing here was installed beyond what the
ps4-ops notes already record. Read it before recommending an app.

## 1. Is there a Vita-style store with direct game access?

No, not in the official PS4 software. The PS4 Store only sells and downloads titles, and games still need to be
installed to internal storage (or PS4-formatted extended storage) before they run. Network storage cannot run a game.
Two things fill the gap on a jailbroken console:

- **Homebrew stores** download `.pkg` files and install them. Examples found on 2026-12-06:
  - **Brewology PS4 store** (store.brewology.com/ps4): mirrors apps, games, emulators and payloads, with a
    "remote package install" link per app. It lists 169 homebrew packages.
  - **FPKGi+** (jw-notes, v01.06, 2026-12-01): browses and installs homebrew from the console with a download queue.
    Needs GoldHEN 2.3+ for USB installs; ships only a list of open-source homebrew.
  - **SSPI** (Xyhlo, 5.11.7): searches package sources and downloads through a debrid service (Real-Debrid,
    TorBox, AllDebrid, Premiumize) that needs the owner's own account. Needs GoldHEN; firmware 6.72+.
  - **PS4 Homebrew Store / PKG-Zone**: the classic store, installed via `pkg-zone.com/install` in the browser.
  - **Orbit Store 0.2.0** (2026-11-23): TV app and browser version; tested on 12.00.
- **Itemzflow** (LightningMods, GPL-3.0) is the closest to the Vita/PS5 "library" feel: a launcher with cover art,
  sorting by name / last played / date installed, external-storage management, a file manager, FTP, cheat
  management and hardware status. It is a game manager, not a store. The Brewology store lists it as an app.

On this console, the owner's setup already has a PS4 Store tile and the RetroArch tile; no store is installed yet.

## 2. Homebrew worth having (short list, with the reason)

| Need | App | Why this one |
|---|---|---|
| Install packages without a USB stick | **FPKGi+** (or Brewology store) | Actively maintained (v01.06, 2026-12-01); queue and background downloads. |
| Library and launcher | **Itemzflow** | Main UI replacement; cover art, search, cheats per game. |
| Install from a PC | **Remote Package Installer** (GoldHEN's BinLoader or port 12800) | Lets the owner send a `.pkg` link from the PC; no USB needed. |
| Files on the console | **PS4 Xplorer** or **PS MTP Explorer** (2026-11-21) | File manager over USB/FTP; MTP Explorer is the newer one. |
| Stream the PS4 screen to a PC | **chiaki-ng** (already used) | Remote Play from the PC; no homebrew needed on the console. |
| Media | **Jellyfin for PS4** (jw-notes, 2026-12-01) or **Playfin** / **Switchfin** | Plays the owner's own media server (NAS / bmax) without the PS4 store. |
| Emulators beyond RetroArch | **DuckStation** (2026-11-21), **PCPS4** (2026-11-30), **DolphinPS4** | Only if the RetroArch cores are not enough. DolphinPS4 has the most users. |

Caution: several of these are pre-release or alpha (PCPS4, HYPNOTIC, Chordwave, some payloads). Pick stable
releases; check the store's SHA-256 for each `.pkg`.

## 3. GoldHEN configuration people actually change

Source: `GoldHEN/GoldHEN_Plugins_Repository` README and ConsoleMods "Using Cheats Patches and Plugins" (GoldHEN 2.3+).

- **`/data/GoldHEN/plugins.ini`**: a `[default]` section for every title plus `[CUSAxxxxx]` sections for one title.
  Prefer per-title sections; the owner's file already has `game_patch.prx` and `no_share_watermark.prx` under `[default]`.
  Put `afr.prx` and similar under the title's section, not under `[default]`.
- **Plugins folder**: `/data/GoldHEN/plugins/` holds the `.prx` files. The owner has the 10 official 1.188 plugins.
- **Cheats**: `/data/GoldHEN/cheats/` by file type; patches in `/data/GoldHEN/patches/xml/` named `<TITLEID>.xml`.
- **Settings in `config.ini`**: `[FTPServer] Enabled`, `[PluginLoader] PluginLoader_Enabled`, `[Cheat] Menu_Enabled`.
  The owner's current `config.ini` has FTP on, BinLoader off.
- **Payloads**: BinLoader takes a `.bin` on port 9090; elfldr takes an `.elf` on 9021 (both documented by Brewology).
- **Autorun**: GoldHEN 2.4b18.10+ can run payloads from the Payloader screen at boot; it does not replace the browser entry.
- **Updates**: GoldHEN blocks system updates only after it has loaded once (per the X-F1REBALL host notes). Keep the
  owner's standing rule: the console is never updated by the agent.

## 4. RetroArch configuration people actually change (PS4 port RetroArchV 0.1.8, RetroArch 1.22.2)

Sources: `orbis-ports/RetroArch` release notes; libretro Quick Menu and Input docs.

- **Core downloader**: Online Updater → "Update Core Info Files" first, or the downloader shows `.prx` names only.
  The owner's mirror now serves the index (see `ps4_retroarch_mirror.sh`).
- **Menu toggle**: the default is F1 (a keyboard key). The PS4 port's `retroarch.cfg` has
  `input_menu_toggle_gamepad_combo = "4"`, which libretro documents as **Start + Select**. Start is Options and Select
  is Share on a DualShock, and the console intercepts Share, so use Options on a pad. Check with a real pad before relying on it.
- **Quit**: use Quit RetroArch from the menu. Closing from the console (PS button → Close Application) gives CE-34878-0
  (documented by the port; harmless).
- **Save folders**: Settings → Directory, then Settings → Saving: "Sort Saves Into Folders By Core Name" and a SaveRAM
  autosave interval (10 s is the common choice, per the beginner guides).
- **Menu swap**: Settings → Input → Menu Controls → swap OK/Cancel, so Cross confirms on a PS4 pad.
- **Shaders / Run-Ahead**: beginners' guides say keep shaders off on the console at first; the PS4 build uses Vulkan
  via RADV, so heavy shaders cost frames. Test one game first.
- **Do not share `retroarch.cfg` between devices**: video driver, resolution and bindings are device-specific.
- **GBA**: gpSP (`gpsp_libretro`) runs the owner's test ROM; Beetle GBA (`mednafen_gba`) is the other option; Gambatte
  is Game Boy only.

## 5. Wake from rest mode (not solved here)

Measured on the owner's console (2026-12-06):

- After "Entrar en modo de reposo" the console stops answering on the LAN: no reply to UDP 987 discovery (after a
  short window it answers `HTTP/1.1 620 Server Standby` once), no ping, Remote Play port 9295 closed.
- The router's ARP entry for the console's Wi-Fi MAC is `STALE`, so the Wi-Fi link drops in rest despite the
  "Stay connected to the Internet" setting.
- chiaki-ng's wake packet (`WAKEUP * HTTP/1.1`, `user-credential` decimal, port 987) needs the console to hear
  UDP on Wi-Fi. With Wi-Fi down it cannot reach the console.
- `chiaki-cli wakeup` rejects the stored key from argv; the wake packet built by hand was not heard either.
- The console's second MAC (LAN cable, listed in the owner's private vault) is the one that would receive a Wake-on-LAN packet over
  Ethernet. This is the next thing to test: connect the cable, enter rest, send a WoL magic packet to that MAC.
  Confirm with the owner before changing the cable setup.

## Sources (read on 2026-12-06)

- Brewology PS4 store (store.brewology.com/ps4/, /apps, /emulators, /games, /new), FPKGi+ page and changelog.
- orbis-ports/RetroArch releases (v0.1.8 notes); libretro Quick Menu and Input docs.
- GoldHEN/GoldHEN_Plugins_Repository README; ConsoleMods wiki (Using Cheats Patches and Plugins; Homebrew Store).
- X-F1REBALL-X/ps4jb README (firmware table, DNS notes); eddieygaming/ps4aio README (CSSFontFace auto-jailbreak).
- LightningMods/Itemzflow README; SSPI guide (Xyhlo.github.io/SSPI) and repository README.
