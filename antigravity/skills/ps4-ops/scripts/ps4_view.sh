#!/bin/sh
# ps4_view.sh [KEY...]  (Linux, GNOME on Wayland, HOST shell: from a sandbox run it as
# `flatpak-spawn --host sh <path>/ps4_view.sh ...`)
# Sends keys to the focused chiaki-ng stream, waits, then saves a screenshot of the stream area to
# $PS4_OUT/view.png (about 1000x560) so you can read it. With no keys it only takes the screenshot.
#
# Keys (see gnome_keys.py): up down left right, return = Cross, back = BackSpace = Circle,
# key*N repeats, sleep:N waits N s. "escape" is refused on purpose.
#
# Environment:
#   PS4_OUT   output folder (default ~/.cache/ps4-ops)
#   PS4_CROP  WxH+X+Y of the chiaki-ng stream inside the full desktop screenshot. Default 2520x1420+430+0 is
#             for one 3440x1440 monitor with the stream centred; run once with no keys, open $PS4_OUT/full.png
#             and set it to the stream's rectangle. A wrong crop only costs a bad picture, never a wrong key.
#   GAP       seconds between keys (default 0.5; at 0.35 a long run of Downs lost keys in a full verification pass)
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${PS4_OUT:-$HOME/.cache/ps4-ops}
CROP=${PS4_CROP:-2520x1420+430+0}
mkdir -p "$OUT"
if [ $# -gt 0 ]; then
  GAP=${GAP:-0.5} python3 -I "$HERE/gnome_keys.py" "$@" >/dev/null || echo "keys failed" >&2
fi
sleep 1
python3 -I "$HERE/gnome_shot.py" "$OUT/full.png" 30 >/dev/null || { echo "screenshot failed" >&2; exit 1; }
magick "$OUT/full.png" -crop "$CROP" +repage -resize 40% "$OUT/view.png" && echo "view: $OUT/view.png"
