#!/usr/bin/env python3
"""Hold-press keys through Mutter RemoteDesktop (GNOME Wayland). Run on the host.
Usage: keys.py KEY [KEY...]   KEY in: up down left right return(=Cross) back(=BackSpace=Circle) or one ASCII char
Each key is held 0.22 s (chiaki-ng drops shorter presses) with GAP (env, default 0.5 s) between keys. Tokens: key*N repeats, sleep:N waits. Refuses 'escape'."""
import sys, time
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

SYMS = {"up": 0xff52, "down": 0xff54, "left": 0xff51, "right": 0xff53, "return": 0xff0d, "back": 0xff08, "tab": 0xff09}
import os
GAP = float(os.environ.get("GAP", "0.5"))
keys = []
for t in sys.argv[1:]:
    if "*" in t:
        k, n = t.split("*", 1); keys += [k] * int(n)
    elif t.startswith("sleep:"):
        keys.append(t)
    else:
        keys.append(t)
if not keys or "escape" in keys:
    print("usage: keys.py KEY...  (escape is refused)"); sys.exit(2)
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
D, R = "org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop"
def call(p, i, m, a=None, s=None):
    return bus.call_sync(D, p, i, m, GLib.Variant(s, a) if s else None, None, Gio.DBusCallFlags.NONE, 5000, None)
sess = call(R, "org.gnome.Mutter.RemoteDesktop", "CreateSession").unpack()[0]
S = "org.gnome.Mutter.RemoteDesktop.Session"
try:
    call(sess, S, "Start")
    for k in keys:
        if k.startswith("sleep:"):
            time.sleep(float(k[6:])); continue
        sym = SYMS.get(k) or (ord(k) if len(k) == 1 else None)
        if sym is None:
            print("unknown key", k); continue
        call(sess, S, "NotifyKeyboardKeysym", (sym, True), "(ub)")
        time.sleep(0.22)
        call(sess, S, "NotifyKeyboardKeysym", (sym, False), "(ub)")
        time.sleep(GAP)
    print("ok", keys)
finally:
    try: call(sess, S, "Stop")
    except Exception: pass
