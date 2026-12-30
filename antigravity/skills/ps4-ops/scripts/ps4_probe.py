#!/usr/bin/env python3
"""Touchpad probe/tap for chiaki-ng on GNOME Wayland, in one process.

chiaki-ng maps "mouse left button down + movement" to a PlayStation touchpad gesture, and a touchpad
click is a separate action (key T or any non-left mouse button). This script drives both through the
same Mutter RemoteDesktop session so the button stays held while the gesture is positioned, and can take
a screenshot with the portal *while still touching*, which is the only way to see where the console's
pointer really landed (the PS4 browser hides it shortly after the touch ends).

Usage (host):
  ps4_probe.py touch X Y OUT.png [hold_seconds]   pointer to X,Y, left down, tiny move, shoot, release
  ps4_probe.py tap X Y                            pointer to X,Y, left down, tiny move, T, left up
  ps4_probe.py key T                              press one key by sym name (t, o, return, ...)

X Y are in the portal screenshot grid (logical desktop pixels). GNOME_LEFT_MONITOR_H (default 1440) is
the height of the monitor that holds the bottom-left corner, as in gnome_mouse.py.
"""
import os, sys, time
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

H = int(os.environ.get("GNOME_LEFT_MONITOR_H", "1440"))
SYMS = {"up": 0xff52, "down": 0xff54, "left": 0xff51, "right": 0xff53,
        "return": 0xff0d, "back": 0xff08, "tab": 0xff09}
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
DEST, ROOT = "org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop"
SESS = "org.gnome.Mutter.RemoteDesktop.Session"


def call(path, iface, method, args=None, sig=None):
    return bus.call_sync(DEST, path, iface, method,
                         GLib.Variant(sig, args) if sig else None, None,
                         Gio.DBusCallFlags.NONE, 5000, None)


sess = call(ROOT, "org.gnome.Mutter.RemoteDesktop", "CreateSession").unpack()[0]


def rel(dx, dy):
    call(sess, SESS, "NotifyPointerMotionRelative", (float(dx), float(dy)), "(dd)")


def goto(X, Y):
    for _ in range(60):
        rel(-200, 200)
    time.sleep(0.1)
    rx, ry = X, Y - (H - 1)
    while rx or ry:
        sx = max(-100, min(100, rx)); sy = max(-100, min(100, ry))
        rel(sx, sy); rx -= sx; ry -= sy
        time.sleep(0.002)


def btn(b, down):
    call(sess, SESS, "NotifyPointerButton", (b, down), "(ib)")


def key(k, hold=0.22):
    sym = SYMS.get(k, ord(k) if len(k) == 1 else None)
    call(sess, SESS, "NotifyKeyboardKeysym", (sym, True), "(ub)")
    time.sleep(hold)
    call(sess, SESS, "NotifyKeyboardKeysym", (sym, False), "(ub)")


def shot(out, timeout=20):
    import json, shutil, urllib.parse
    sender = bus.get_unique_name().lstrip(":").replace(".", "_")
    token = "p" + str(os.getpid())
    req = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"
    loop = GLib.MainLoop()
    res = {"ok": False}

    def on_resp(conn, sn, path, iface, sig, params, data):
        code, r = params.unpack()
        if code == 0 and "uri" in r:
            src = urllib.parse.unquote(urllib.parse.urlparse(r["uri"]).path)
            shutil.copyfile(src, out)
            try:
                os.remove(src)
            except OSError:
                pass
            res["ok"] = True
        loop.quit()

    bus.signal_subscribe("org.freedesktop.portal.Desktop", "org.freedesktop.portal.Request",
                         "Response", req, None, Gio.DBusSignalFlags.NONE, on_resp, None)
    opts = {"handle_token": GLib.Variant("s", token), "interactive": GLib.Variant("b", False)}
    bus.call_sync("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
                  "org.freedesktop.portal.Screenshot", "Screenshot",
                  GLib.Variant("(sa{sv})", ("", opts)), None, Gio.DBusCallFlags.NONE, 5000, None)
    GLib.timeout_add_seconds(timeout, loop.quit)
    loop.run()
    print({"shot": out, "ok": res["ok"]})


cmd = sys.argv[1] if len(sys.argv) > 1 else ""
try:
    call(sess, SESS, "Start")
    if cmd == "touch":
        X, Y, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        hold = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
        goto(X, Y)
        btn(0x110, True)
        rel(3, 0); time.sleep(0.15); rel(-3, 0)
        time.sleep(0.4)
        shot(out)
        time.sleep(hold)
        btn(0x110, False)
    elif cmd == "tap":
        X, Y = int(sys.argv[2]), int(sys.argv[3])
        goto(X, Y)
        btn(0x110, True)
        rel(3, 0); time.sleep(0.12); rel(-3, 0)
        time.sleep(0.25)
        key("t")
        time.sleep(0.1)
        btn(0x110, False)
        print({"tap": [X, Y]})
    elif cmd == "key":
        key(sys.argv[2])
        print({"key": sys.argv[2]})
    else:
        print(__doc__); sys.exit(2)
finally:
    time.sleep(0.2)
    try:
        call(sess, SESS, "Stop")
    except Exception:
        pass
