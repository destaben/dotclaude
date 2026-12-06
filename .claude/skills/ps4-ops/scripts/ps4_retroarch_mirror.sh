#!/bin/sh
# ps4_retroarch_mirror.sh: RetroArch-only internet for a PS4 that stays WAN-blocked.
#
# The console cannot reach the internet (router rule), but RetroArch-PS4's Core Downloader and
# asset updater can use a LAN mirror. This script (1) fills a local mirror folder with the official
# cores index, core archives and frontend assets, and (2) points RetroArch's updater URLs at it.
# It never touches the router. Run it on the machine that serves the mirror (or any LAN box).
#
# Configuration (no addresses are stored here; set them in your shell or a private env file):
#   MIRROR_DIR       folder the web server serves (it gets cores/ and assets/ subfolders)
#   MIRROR_URL       URL the console uses for the mirror root, e.g. http://MIRROR_HOST:PORT
#   PS4_FTP          FTP base of GoldHEN, e.g. ftp://PS4_HOST:2121   (only for --cfg)
#
# Usage:
#   ps4_retroarch_mirror.sh fetch              download index, cores and assets into MIRROR_DIR
#   ps4_retroarch_mirror.sh cfg                set core_updater_* URLs in the console's retroarch.cfg
#                                              (quit RetroArch first: it rewrites the file on exit)
#
# Re-running is safe: existing files are skipped. Cores index is the file "cores/.index-extended".
set -eu
: "${MIRROR_DIR:?set MIRROR_DIR}"
case "${1:-}" in
  fetch)
    mkdir -p "$MIRROR_DIR/cores" "$MIRROR_DIR/assets"
    curl -sf -o "$MIRROR_DIR/cores/.index-extended" https://cores.prx0.com/.index-extended
    # column 3 is the archive name in .index-extended
    awk '{print $3}' "$MIRROR_DIR/cores/.index-extended" | while IFS= read -r f; do
      [ -f "$MIRROR_DIR/cores/$f" ] || curl -sf -o "$MIRROR_DIR/cores/$f" "https://cores.prx0.com/$f" || echo "FAIL $f"
    done
    for a in info assets cheats database-rdb database-cursors autoconfig overlays shaders_glsl glui_minimal_assets; do
      [ -f "$MIRROR_DIR/assets/$a.zip" ] || curl -sf -o "$MIRROR_DIR/assets/$a.zip" "https://buildbot.libretro.com/assets/frontend/$a.zip" || echo "FAIL $a"
    done
    echo "mirror ready in $MIRROR_DIR"
    ;;
  cfg)
    : "${MIRROR_URL:?set MIRROR_URL}"
    : "${PS4_FTP:?set PS4_FTP}"
    tmp=$(mktemp)
    curl -sS --ftp-pasv -o "$tmp" "$PS4_FTP/data/retroarch/retroarch.cfg"
    sed -i "s|^core_updater_buildbot_cores_url = .*|core_updater_buildbot_cores_url = \"$MIRROR_URL/cores\"|; s|^core_updater_buildbot_assets_url = .*|core_updater_buildbot_assets_url = \"$MIRROR_URL/assets\"|" "$tmp"
    curl -sS --ftp-pasv -T "$tmp" "$PS4_FTP/data/retroarch/retroarch.cfg"
    rm -f "$tmp"
    echo "cfg updated"
    ;;
  *)
    sed -n '2,20p' "$0"; exit 2 ;;
esac
