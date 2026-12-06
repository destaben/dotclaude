#!/usr/bin/env python3
"""Add or refresh the auto-jailbreak autostart block in a self-hosted WebKitty index.html.

Why: WebKitty stores its "Auto Jailbreak" checkbox in localStorage under the key `autoJb`, read by
storage.getBoolean(). Its default is off, so a fresh browser never auto-starts. This block sets
`autoJb=1` exactly once (marker `ps4ops_autojb_v1`); after that the checkbox on the console is the only
switch, and the block never overrides it again. `?manual=1` skips, `?auto=1` forces.

Idempotent: a file that already has the current block is left unchanged. Makes a `.bak` copy first.

Usage:  ps4_autojb_patch.py PATH/TO/index.html
Only the `</body>` closing tag must exist (WebKitty's index.html has one).
"""
import pathlib
import shutil
import sys

BLOCK = """    <!-- ps4-ops autostart: WebKitty auto-jailbreak on load. Forces autoJb=1 ONCE (marker ps4ops_autojb_v1); after that the console checkbox "Auto Jailbreak" is the only switch. ?manual=1 skips, ?auto=1 forces. -->
    <script>
    (function () {
      try {
        var q = new URLSearchParams(window.location.search);
        if (q.get("manual") === "1") { localStorage.setItem("autoJb", "0"); return; }
        if (q.get("auto") === "1" || localStorage.getItem("ps4ops_autojb_v1") === null) {
          localStorage.setItem("autoJb", "1");
          localStorage.setItem("ps4ops_autojb_v1", "1");
        }
      } catch (e) {}
    })();
    </script>
"""
START = "    <!-- ps4-ops autostart"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = pathlib.Path(sys.argv[1])
    text = path.read_text(encoding="utf-8")
    if BLOCK in text:
        print("already current:", path)
        return 0
    if "</body>" not in text:
        print("no </body> in", path, file=sys.stderr)
        return 1
    if START in text:  # replace an older block in place
        start = text.index(START)
        end = text.index("</script>", start) + len("</script>\n")
        text = text[:start] + BLOCK + text[end:]
    else:
        text = text.replace("</body>", BLOCK + "</body>", 1)
    shutil.copyfile(path, str(path) + ".bak")
    path.write_text(text, encoding="utf-8")
    print("patched:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
