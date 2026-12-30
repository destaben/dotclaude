#!/usr/bin/env python3
"""Move the pointer to absolute logical coordinates and optionally click, via Mutter RemoteDesktop (GNOME Wayland).

Usage (run on the host: flatpak-spawn --host python3 -I mouse.py X Y [click])
  X Y    target in logical desktop pixels (same grid as the portal screenshot, origin top-left)
  click|rclick  optional: left / right click at the target

How it aims: RemoteDesktop without a ScreenCast stream only gives RELATIVE motion, so the script first
pushes the pointer far into the bottom-left corner of the left monitor (the compositor clamps it); set GNOME_LEFT_MONITOR_H to that monitor's height, then moves right/down
by exactly (X, Y). Steps are small so nothing is lost. Same mechanism agent-desktop uses for keys; no
consent dialog, GNOME shows its orange "remote control" indicator while the session lives.
"""
import os, sys, time
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

if len(sys.argv) < 3:
    print("usage: mouse.py X Y [click]"); sys.exit(2)
X, Y = int(sys.argv[1]), int(sys.argv[2])
MODE = sys.argv[3] if len(sys.argv) > 3 else ""
CLICK = MODE in ("click", "rclick")
BTN = 0x111 if MODE == "rclick" else 0x110

# Height in pixels of the monitor that holds the bottom-left corner of the desktop (default 1440).
H = int(os.environ.get("GNOME_LEFT_MONITOR_H", "1440"))
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
DEST, ROOT = "org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop"

def call(path, iface, method, args=None, sig=None):
    return bus.call_sync(DEST, path, iface, method,
                         GLib.Variant(sig, args) if sig else None, None, Gio.DBusCallFlags.NONE, 5000, None)

sess = call(ROOT, "org.gnome.Mutter.RemoteDesktop", "CreateSession").unpack()[0]
S = "org.gnome.Mutter.RemoteDesktop.Session"
try:
    call(sess, S, "Start")
    def rel(dx, dy):
        call(sess, S, "NotifyPointerMotionRelative", (float(dx), float(dy)), "(dd)")
    # clamp to the BOTTOM-left corner of the left monitor (0, 1439). Not the top-left: that is GNOME's hot
    # corner and would open the Activities overview.
    for _ in range(60):
        rel(-200, 200)
    time.sleep(0.1)
    # walk to the target in steps of at most 100 px (origin of the grid is the top-left of the desktop)
    rx, ry = X, Y - (H - 1)
    while rx or ry:
        sx = max(-100, min(100, rx)); sy = max(-100, min(100, ry))
        rel(sx, sy); rx -= sx; ry -= sy
        time.sleep(0.002)
    time.sleep(0.15)
    if CLICK:
        call(sess, S, "NotifyPointerButton", (BTN, True), "(ib)")
        time.sleep(0.06)
        call(sess, S, "NotifyPointerButton", (BTN, False), "(ib)")
        time.sleep(0.1)
    print({"ok": True, "x": X, "y": Y, "click": CLICK})
finally:
    try:
        call(sess, S, "Stop")
    except Exception:
        pass
