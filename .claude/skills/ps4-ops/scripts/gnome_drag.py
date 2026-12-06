#!/usr/bin/env python3
"""Drag with the left button held through Mutter RemoteDesktop (GNOME Wayland), for chiaki-ng touchpad
emulation. In chiaki-ng, "mouse left button + movement" = touchpad gesture, and the touchpad click is a
separate action (key T or right button).

Usage (run on the host: flatpak-spawn --host python3 -I gnome_drag.py DX DY):
  DX DY   relative motion in host logical pixels while the left button is held
  Env GNOME_LEFT_MONITOR_H (default 1440) as in gnome_mouse.py for the initial clamp.

The stream itself is not touched: chiaki-ng maps host pixels to touchpad coordinates, so DX DY is in the
same grid as the portal screenshot.
"""
import os, sys, time
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

if len(sys.argv) < 3:
    print("usage: gnome_drag.py DX DY"); sys.exit(2)
DX, DY = int(sys.argv[1]), int(sys.argv[2])
H = int(os.environ.get("GNOME_LEFT_MONITOR_H", "1440"))
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
DEST, ROOT = "org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop"


def call(path, iface, method, args=None, sig=None):
    return bus.call_sync(DEST, path, iface, method,
                         GLib.Variant(sig, args) if sig else None, None,
                         Gio.DBusCallFlags.NONE, 5000, None)


sess = call(ROOT, "org.gnome.Mutter.RemoteDesktop", "CreateSession").unpack()[0]
S = "org.gnome.Mutter.RemoteDesktop.Session"
try:
    call(sess, S, "Start")
    def rel(dx, dy):
        call(sess, S, "NotifyPointerMotionRelative", (float(dx), float(dy)), "(dd)")
    # clamp the pointer to the bottom-left corner so the drag starts from a known spot is NOT needed here:
    # chiaki uses the motion deltas, so just move relative to where the pointer already is.
    call(sess, S, "NotifyPointerButton", (0x110, True), "(ib)")
    time.sleep(0.08)
    rx, ry = DX, DY
    while rx or ry:
        sx = max(-40, min(40, rx)); sy = max(-40, min(40, ry))
        rel(sx, sy); rx -= sx; ry -= sy
        time.sleep(0.01)
    time.sleep(0.15)
    call(sess, S, "NotifyPointerButton", (0x110, False), "(ib)")
    time.sleep(0.1)
    print({"ok": True, "drag": [DX, DY]})
finally:
    try:
        call(sess, S, "Stop")
    except Exception:
        pass
