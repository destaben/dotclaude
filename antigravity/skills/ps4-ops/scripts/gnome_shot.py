#!/usr/bin/env python3
"""Whole-desktop screenshot through the xdg-desktop-portal, for GNOME Wayland.

Used because `agent-desktop screenshot` refuses with display_mapping on this two-monitor layout.
Usage: python3 -I portal_shot.py OUTPUT.png [timeout_seconds]
Runs on the host (flatpak-spawn --host). The FIRST call shows a GNOME dialog asking the user to allow
screenshots: the user must answer it. Prints one JSON line: {"ok": true, "path": ...} or {"ok": false, "why": ...}.
"""
import json, os, shutil, sys, urllib.parse
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

out = sys.argv[1] if len(sys.argv) > 1 else None
timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 40
if not out:
    print(json.dumps({"ok": False, "why": "usage: portal_shot.py OUTPUT.png [timeout]"})); sys.exit(2)

bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
sender = bus.get_unique_name().lstrip(":").replace(".", "_")
token = "shot" + str(os.getpid())
req_path = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"
loop = GLib.MainLoop()
result = {"ok": False, "why": "no answer (the consent dialog may still be open)"}

def on_response(conn, sender_name, path, iface, signal, params, data):
    code, res = params.unpack()
    if code == 0 and "uri" in res:
        src = urllib.parse.unquote(urllib.parse.urlparse(res["uri"]).path)
        shutil.copyfile(src, out)
        os.chmod(out, 0o600)
        try:
            os.remove(src)
        except OSError:
            pass
        result.update(ok=True, path=out, why=None)
    else:
        result.update(ok=False, why="denied or cancelled by the user" if code == 1 else f"portal response code {code}")
    loop.quit()

bus.signal_subscribe("org.freedesktop.portal.Desktop", "org.freedesktop.portal.Request", "Response",
                     req_path, None, Gio.DBusSignalFlags.NONE, on_response, None)
opts = {"handle_token": GLib.Variant("s", token), "interactive": GLib.Variant("b", False)}
bus.call_sync("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
              "org.freedesktop.portal.Screenshot", "Screenshot",
              GLib.Variant("(sa{sv})", ("", opts)), None, Gio.DBusCallFlags.NONE, 5000, None)
GLib.timeout_add_seconds(timeout, loop.quit)
loop.run()
print(json.dumps(result))
sys.exit(0 if result["ok"] else 1)
