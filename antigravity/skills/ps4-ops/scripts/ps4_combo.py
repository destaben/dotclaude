#!/usr/bin/env python3
"""Chiaki-ng controller combo + dpad-touch driver (keyboard only, GNOME Wayland host).

Why: on this setup mouse events do not reach chiaki-ng's touchpad handler, but keyboard events do.
chiaki-ng maps the DS4 touchpad to the dpad when "dpad touch emulation" is active: L1+R1+Dpad Up toggles
it (keys 2 + 3 + Up by default), then a dpad direction moves the touch point and T sends the touchpad
click. That is a complete, keyboard-only way to drive the console's virtual mouse.

Usage:
  ps4_combo.py toggle            enter/leave dpad touch emulation
  ps4_combo.py hold KEY SECS     hold one key (up/down/left/right/...) for SECS seconds
  ps4_combo.py click             press T (touchpad click)
  ps4_combo.py keys k1 k2 ...    same key vocabulary as gnome_keys.py
"""
import sys, time
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

SYMS = {"up": 0xff52, "down": 0xff54, "left": 0xff51, "right": 0xff53,
        "return": 0xff0d, "back": 0xff08, "tab": 0xff09}
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
D, R = "org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop"
S = "org.gnome.Mutter.RemoteDesktop.Session"


def call(p, i, m, a=None, s=None):
    return bus.call_sync(D, p, i, m, GLib.Variant(s, a) if s else None, None,
                         Gio.DBusCallFlags.NONE, 5000, None)


sess = call(R, "org.gnome.Mutter.RemoteDesktop", "CreateSession").unpack()[0]


def kd(k):
    call(sess, S, "NotifyKeyboardKeysym", (SYMS.get(k, ord(k) if len(k) == 1 else 0), True), "(ub)")


def ku(k):
    call(sess, S, "NotifyKeyboardKeysym", (SYMS.get(k, ord(k) if len(k) == 1 else 0), False), "(ub)")


def tap(k, hold=0.22):
    kd(k); time.sleep(hold); ku(k)


cmd = sys.argv[1] if len(sys.argv) > 1 else ""
try:
    call(sess, S, "Start")
    if cmd == "toggle":
        # L1 (2) + R1 (3) + Dpad Up held together
        for k in ("2", "3", "up"):
            kd(k)
        time.sleep(0.25)
        for k in ("2", "3", "up"):
            ku(k)
        print({"toggle": "dpad-touch"})
    elif cmd == "hold":
        k, secs = sys.argv[2], float(sys.argv[3])
        kd(k); time.sleep(secs); ku(k)
        print({"hold": k, "secs": secs})
    elif cmd == "click":
        tap("t"); print({"click": "t"})
    elif cmd == "keys":
        for k in sys.argv[2:]:
            if "*" in k:
                a, n = k.split("*")
                for _ in range(int(n)):
                    tap(a)
            elif k.startswith("sleep:"):
                time.sleep(float(k[6:]))
            else:
                tap(k)
        print({"keys": sys.argv[2:]})
    else:
        print(__doc__); sys.exit(2)
finally:
    try:
        call(sess, S, "Stop")
    except Exception:
        pass
