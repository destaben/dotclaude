"""Behaviour tests for the Linux helpers of the ps4-ops skill.

No console, no display and no D-Bus: the key sender and the picture step are replaced by recorders, so the
tests check *which keys would be sent*, which is the part that can hurt a real console.
"""
import os
import py_compile
import re
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / ".claude" / "skills" / "ps4-ops" / "scripts"
GO = SCRIPTS / "ps4_go.sh"


def run_go(dest, tmp):
    """Run ps4_go.sh DEST with recorders; return (returncode, list of key tokens in the order sent)."""
    log = Path(tmp) / "keys.log"
    log.write_text("")
    keys = Path(tmp) / "fake_keys.sh"
    keys.write_text('#!/bin/sh\nfor k in "$@"; do echo "$k" >> "%s"; done\n' % log)
    keys.chmod(keys.stat().st_mode | stat.S_IXUSR)
    view = Path(tmp) / "fake_view.sh"
    view.write_text("#!/bin/sh\necho VIEW\n")
    view.chmod(view.stat().st_mode | stat.S_IXUSR)
    env = dict(os.environ, PS4_KEYS_CMD=str(keys), PS4_VIEW_CMD=str(view))
    r = subprocess.run(["sh", str(GO), dest], capture_output=True, text=True, env=env, timeout=30)
    return r.returncode, log.read_text().split()


def expand(tokens):
    out = []
    for t in tokens:
        if t.startswith("sleep:"):
            continue
        if "*" in t:
            k, n = t.split("*", 1)
            out += [k] * int(n)
        else:
            out.append(t)
    return out


def listed_destinations():
    text = subprocess.run(["sh", str(GO), "--list"], capture_output=True, text=True, timeout=10).stdout
    names = []
    for line in text.splitlines():
        head = line.split("  ")[0].strip()
        if head and not head.startswith(("NOT provided", "the matching")):
            names += [n.strip() for n in head.split("|")]
    return [n for n in names if re.fullmatch(r"[a-z-]+", n)]


class Syntax(unittest.TestCase):
    def test_python_helpers_compile(self):
        for name in ("gnome_keys.py", "gnome_mouse.py", "gnome_shot.py"):
            with tempfile.TemporaryDirectory() as t:
                py_compile.compile(str(SCRIPTS / name), cfile=str(Path(t) / "x.pyc"), doraise=True)

    def test_shell_helpers_parse(self):
        for name in ("ps4_go.sh", "ps4_view.sh"):
            self.assertEqual(subprocess.run(["sh", "-n", str(SCRIPTS / name)]).returncode, 0, name)


class SafetyContract(unittest.TestCase):
    def test_list_is_read_only_and_documents_the_dangers(self):
        out = subprocess.run(["sh", str(GO), "--list"], capture_output=True, text=True, timeout=10).stdout
        self.assertIn("NOT provided on purpose", out)
        self.assertIn("CHECKBOX", out)           # Network's first row must be flagged

    def test_every_listed_destination_is_known_and_never_sends_escape(self):
        names = listed_destinations()
        self.assertGreater(len(names), 20)
        for name in names:
            with tempfile.TemporaryDirectory() as t:
                rc, toks = run_go(name, t)
                self.assertEqual(rc, 0, f"{name}: unknown destination")
                self.assertNotIn("escape", toks, name)
                self.assertTrue(toks, f"{name}: sent no keys")

    def test_unknown_destination_fails_before_any_key(self):
        with tempfile.TemporaryDirectory() as t:
            rc, toks = run_go("initialization", t)       # deliberately not provided
            self.assertEqual(rc, 2)
            self.assertEqual(toks, [])

    def test_system_update_screen_is_refused(self):
        # Standing owner rule: the console is never updated. The shortcut does not exist, so no key is ever sent.
        with tempfile.TemporaryDirectory() as t:
            rc, toks = run_go("update", t)
            self.assertEqual(rc, 2)
            self.assertEqual(toks, [])
        self.assertNotIn("update  ", subprocess.run(["sh", str(GO), "--list"], capture_output=True, text=True).stdout.replace("\n", "  "))

    def test_settings_entries_use_the_verified_position(self):
        # Settings list positions verified on firmware 13.02: Network 7, Power Save 21, System 22, Storage 10.
        for dest, pos in (("network", 7), ("power", 21), ("system", 22), ("storage", 10), ("datetime", 19)):
            with tempfile.TemporaryDirectory() as t:
                _, toks = run_go(dest, t)
                seq = expand(toks)
                i = len(seq) - 1 - seq[::-1].index("up")      # last Up of the "go to the top" run
                downs = 0
                for k in seq[i + 1:]:
                    if k == "down":
                        downs += 1
                    else:
                        break
                self.assertEqual(downs, pos - 1, dest)

    def test_network_never_presses_cross_on_its_checkbox_row(self):
        # Network's cursor starts on "Connect to the Internet" (a checkbox). Plain `network` must stop after entering it.
        with tempfile.TemporaryDirectory() as t:
            _, toks = run_go("network", t)
            seq = expand(toks)
            last_cross = len(seq) - 1 - seq[::-1].index("return")
            self.assertEqual(seq[last_cross + 1:], [], "plain `network` must stop right after entering the menu")
        # network-status: Cross only after exactly 4 Downs inside Network (row 5)
        with tempfile.TemporaryDirectory() as t:
            _, toks = run_go("network-status", t)
            seq = expand(toks)
            crosses = [i for i, k in enumerate(seq) if k == "return"]
            self.assertEqual(seq[crosses[-2] + 1:crosses[-1]], ["down"] * 4)

    def test_the_function_bar_never_reaches_power(self):
        # Settings is 8 steps right of the leftmost bar item and Power is the 9th: no destination may go further.
        for name in listed_destinations():
            with tempfile.TemporaryDirectory() as t:
                _, toks = run_go(name, t)
                seq = expand(toks)
                run = best = 0
                for k in seq:
                    run = run + 1 if k == "right" else 0
                    best = max(best, run)
                self.assertLessEqual(best, 8, name)


def _has_gi():
    return subprocess.run(["python3", "-I", "-c", "import gi"], capture_output=True).returncode == 0


@unittest.skipUnless(_has_gi(), "needs PyGObject (gi), present on a GNOME desktop")
class KeysRefuseEscape(unittest.TestCase):
    def test_gnome_keys_refuses_escape_before_touching_dbus(self):
        r = subprocess.run(["python3", "-I", str(SCRIPTS / "gnome_keys.py"), "escape"], capture_output=True, text=True, timeout=10)
        self.assertEqual(r.returncode, 2)

if __name__ == "__main__":
    unittest.main()
