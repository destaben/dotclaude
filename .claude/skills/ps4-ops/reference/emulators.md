# Emulators on the PS4: what exists, what was tested, what is blocked (2026-12-06)

## Cores in RetroArch-PS4 (mirror index, 114 entries)

Only what the Core Downloader lists. Checked against `cores.prx0.com/.index-extended`.

| System | Core on the mirror | Status |
|---|---|---|
| GBA | `gpsp_libretro`, `mednafen_gba_libretro`, `gambatte` (GB/GBC only) | gpSP tested with a GBA test ROM: "Hello world!" |
| PS1 | `pcsx_rearmed_libretro`, `mednafen_psx_hw_libretro` | Cores load ("PCSX-ReARMed r26" footer). The side-loaded `.exe` does not show in RetroArch's file browser (see Blockers). Not played yet. |
| PS2 | none | not on the mirror; see the standalone option below |
| Wii / GameCube | none | not on the mirror; see DolphinPS4 below |

The mirror is a snapshot: a core missing from `.index-extended` is not served. Re-run `ps4_retroarch_mirror.sh fetch`
to refresh it.

## Standalone emulators (not RetroArch)

- **DolphinPS4 v04.20** (`iHaiDeeZ/DolphinPS4`, pkg, 206 897 152 bytes, SHA-256 `32512864…92e0ec`, checked against the
  GitHub asset digest). GameCube and Wii. Installed (`/user/app/DLPH00010`). Tested: the GameCube test `.dol` runs
  (the test screen with the FPS counter appears) and the Wii test `.dol` runs ("Wii version" on screen). Library
  path: `/data/DolphinPS4/games/`; press Square to refresh the library.
- **PS4SX2** (`iHaiDeeZ/PS4SX2`), a PCSX2 port for PS2. The README names `IV0000-PCSX00002_00-PCSX2PS4.pkg`, but the repo
  publishes no release asset: the pkg has to be built from source (`ps4/build-ps4.sh package`). It also needs the owner's
  own PS2 BIOS (`/data/PCSX2/bios/`) and the owner's own games. Blocked on those inputs; nothing from the owner yet.
- **Itemzflow** (`LightningMods/Itemzflow`): the repository publishes no pkg (the releases have no assets). Install needs a
  build or the developer's distribution. Not installed.
- **Remote Package Installer NextGen** (`AldySan/ps4_remote_pkg_installer_nextgen`): listed by Brewology; not fetched yet.

## Test content (free, public)

- PS1: `SpuTest.ps-exe` from `jdperos/PSXSpuTest` v0.1 (zip, 331 599 bytes). A side-loaded PS-X EXE, not a disc image.
  Uploaded to `/data/retroarch/roms/psx/SpuTest.ps-exe`.
- GameCube: `GC-Controller-Test.dol` from `corenting/GC-Controller-Test` v1.2 (`gc-1-2.zip`). Uploaded to
  `/data/retroarch/roms/gc/`.
- Wii: `boot.dol` from the same release (`wii-1-2.zip`). Uploaded to `/data/retroarch/roms/wii/` as
  `GC-Controller-Test-wii-boot.dol`.

## Blockers today

- The Linux desktop that drives the stream is locked (GNOME). Mutter answers `Session creation inhibited`, so no keys can
  be sent until the owner unlocks it. Navigation to RetroArch, Package Installer and the tests needs that unlock.
- PS2 needs the owner's BIOS and games; nothing can be tested without them.
- The Brewology store returns 403 to the sandbox; packages are fetched from their GitHub releases instead.
- PS1 side-load: RetroArch's file browser hides files whose extension is not in the loaded core's list. The test file
  was first named `SpuTest.ps-exe` (extension `ps-exe`, not `exe`), and the `.exe` copy still does not show, even in
  `roms/` and under File Browser, while the core is loaded. The core `.info` files for both PS1 cores were uploaded.
  Next step: turn off the browser's extension filter in RetroArch's settings, or use a disc image (`.cue`/`.bin`).
- Itemzflow: not installed (no published pkg).
- Square key: chiaki's Square is Key_Backslash; `ps4_chord.py` accepts `square`.
