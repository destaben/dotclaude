#!/usr/bin/env python3
"""Hold several chiaki-ng keys at once, through Mutter RemoteDesktop (GNOME/Wayland host).

Why: a few console actions need keys held together (e.g. Escape held 0.5 s is the PS button, which opens
the Quick Menu; Up/Down/Return are single taps). ps4_combo.py taps keys one after another; this holds a
set at the same time for SECS seconds.

Usage (run on the host, e.g. through `flatpak-spawn --host`):
  ps4_chord.py SECS KEY [KEY...]     KEY uses the names of gnome_keys.py: up down left right return back tab escape,
                                     or one character (2 = L1, 3 = R1, 5 = L3, 6 = R3, o = Options, f = Share, t = touchpad)
Examples:
  ps4_chord.py 0.5 escape            PS button (opens the Quick Menu)
  ps4_chord.py 0.22 return           Cross
"""
import sys
import time

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

SYMS = {"up": 0xff52, "down": 0xff54, "left": 0xff51, "right": 0xff53,
        "return": 0xff0d, "back": 0xff08, "tab": 0xff09, "escape": 0xff1b,
        "square": ord("\\")}  # DualShock Square = Key_Backslash in chiaki-ng's default mapping


def sym(key):
    return SYMS.get(key, ord(key) if len(key) == 1 else 0)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    secs, keys = float(sys.argv[1]), sys.argv[2:]
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    dest, root = "org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop"
    sess_if = "org.gnome.Mutter.RemoteDesktop.Session"

    def call(path, iface, method, args=None, sig=None):
        return bus.call_sync(dest, path, iface, method, GLib.Variant(sig, args) if sig else None,
                             None, Gio.DBusCallFlags.NONE, 5000, None)

    sess = call(root, "org.gnome.Mutter.RemoteDesktop", "CreateSession").unpack()[0]
    try:
        call(sess, sess_if, "Start")
        for k in keys:
            call(sess, sess_if, "NotifyKeyboardKeysym", (sym(k), True), "(ub)")
        time.sleep(secs)
        for k in keys:
            call(sess, sess_if, "NotifyKeyboardKeysym", (sym(k), False), "(ub)")
        print({"chord": keys, "secs": secs})
    finally:
        try:
            call(sess, sess_if, "Stop")
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
