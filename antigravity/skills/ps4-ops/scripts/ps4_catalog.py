#!/usr/bin/env python3
"""Fetch, verify and place free homebrew/freeware game files on a jailbroken PS4 (RetroArch / DolphinPS4 folders).

Catalog = a JSON list in reference/catalog.json. Each entry:
  {"id": "...", "system": "gba|psx|gc|wii", "title": "...", "license": "SPDX or text",
   "url": "https://...", "sha256": "<64 hex>", "size": <bytes>, "source": "repo or project URL",
   "member": "optional path inside a zip", "dest": "/data/retroarch/roms/gba/" }

Rules: only entries with a license and a SHA-256 are accepted. Nothing is downloaded from a URL without
a published digest; a mismatch aborts that entry. Downloads land in a per-run staging folder outside
the repository; the repository stores only the catalog.

Usage:
  ps4_catalog.py list                       print the catalog
  ps4_catalog.py fetch ID [ID...]           download + verify into the staging folder (no console)
  ps4_catalog.py install ID [ID...]         fetch, then upload to the console over FTP (needs PS4_FTP)

Config: PS4_FTP (e.g. ftp://PS4_HOST:2121), CATALOG_STAGE (default ~/ps4-staging/catalog).
Exit codes: 0 ok, 1 verification/upload failure, 2 usage or missing config.
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import urllib.request
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
CATALOG = HERE.parent / "reference" / "catalog.json"
STAGE = pathlib.Path(os.environ.get("CATALOG_STAGE", pathlib.Path.home() / "ps4-staging" / "catalog"))


def load():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    for e in data:
        for key in ("id", "system", "title", "license", "url", "sha256", "dest"):
            if not e.get(key):
                raise SystemExit(f"catalog entry {e.get('id', '?')} lacks {key}")
        if len(e["sha256"]) != 64:
            raise SystemExit(f"catalog entry {e['id']}: sha256 must be 64 hex chars")
    return {e["id"]: e for e in data}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(entry):
    STAGE.mkdir(parents=True, exist_ok=True)
    name = entry["url"].rsplit("/", 1)[-1]
    raw = STAGE / f"{entry['id']}-{name}"
    if not raw.exists():
        req = urllib.request.Request(entry["url"], headers={"User-Agent": "ps4-ops-catalog"})
        with urllib.request.urlopen(req, timeout=300) as r, open(raw, "wb") as out:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
    got = sha256_of(raw)
    if got != entry["sha256"].lower():
        raw.unlink()
        raise SystemExit(f"{entry['id']}: sha256 mismatch (got {got})")
    if raw.suffix.lower() == ".zip" and entry.get("member"):
        out = STAGE / f"{entry['id']}-{pathlib.Path(entry['member']).name}"
        with zipfile.ZipFile(raw) as z:
            with z.open(entry["member"]) as src, open(out, "wb") as dst:
                dst.write(src.read())
        return out
    return raw


def upload(path, entry):
    ftp = os.environ.get("PS4_FTP")
    if not ftp:
        raise SystemExit("set PS4_FTP, e.g. ftp://PS4_HOST:2121")
    remote = entry["dest"].rstrip("/") + "/" + path.name
    subprocess.run(["curl", "-sS", "--ftp-pasv", "--ftp-create-dirs", "-T", str(path),
                    f"{ftp}{remote}"], check=True)
    listing = subprocess.run(["curl", "-s", f"{ftp}{entry['dest'].rstrip('/')}/"],
                             capture_output=True, text=True).stdout
    size = path.stat().st_size
    if not any(line.split()[-1:] == [path.name] and line.split()[4] == str(size) for line in listing.splitlines()
               if len(line.split()) >= 5):
        raise SystemExit(f"{entry['id']}: size check failed on the console")
    print(f"uploaded {path.name} -> {remote} ({size} bytes)")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, ids = argv[1], argv[2:]
    catalog = load()
    if cmd == "list":
        for e in catalog.values():
            print(f"{e['id']:28} {e['system']:5} {e['license']:12} {e['title']}")
        return 0
    if cmd not in ("fetch", "install") or not ids:
        print(__doc__)
        return 2
    for i in ids:
        if i not in catalog:
            print(f"unknown id: {i}", file=sys.stderr)
            return 2
        entry = catalog[i]
        path = fetch(entry)
        print(f"verified {entry['id']}: {path}")
        if cmd == "install":
            upload(path, entry)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
