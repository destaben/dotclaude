#!/bin/sh
# ps4_install_pkg.sh PKG_FILE EXPECTED_SHA256
#
# Uploads a homebrew .pkg to a jailbroken PS4 over GoldHEN's FTP server, after checking the file's SHA-256
# against the value the developer published. It does NOT install the package: installing is a console step
# (Settings > Debug Settings > Game > Package Installer, pick the package). Run it with GoldHEN loaded.
#
# Config (no addresses in this file; set them in your shell):
#   PS4_FTP   FTP base of GoldHEN, e.g. ftp://PS4_HOST:2121    (anonymous login, passive mode)
#   PS4_PKG_DIR  remote folder, default /data/pkg (writable; GoldHEN's FTP root is the real filesystem)
#
# Exit codes: 0 uploaded and size-checked, 1 hash mismatch or upload failure, 2 usage / missing config.
set -eu
[ $# -eq 2 ] || { sed -n '2,12p' "$0"; exit 2; }
: "${PS4_FTP:?set PS4_FTP, e.g. ftp://PS4_HOST:2121}"
pkg=$1; want=$(printf '%s' "$2" | tr 'A-F' 'a-f')
dir=${PS4_PKG_DIR:-/data/pkg}

got=$(sha256sum "$pkg" | cut -d' ' -f1)
if [ "$got" != "$want" ]; then
  echo "SHA-256 mismatch: got $got, expected $want" >&2; exit 1
fi
echo "sha256 ok: $(basename "$pkg")"

name=$(basename "$pkg")
curl -sS --ftp-pasv --ftp-create-dirs -T "$pkg" "$PS4_FTP$dir/$name"
remote=$(curl -s "$PS4_FTP$dir/" | awk -v n="$name" '$NF==n {print $5}')
size=$(stat -c %s "$pkg")
if [ "$remote" != "$size" ]; then
  echo "size mismatch on the console: local $size, remote ${remote:-none}" >&2; exit 1
fi
echo "uploaded to $dir/$name ($size bytes). Next: Settings > Debug Settings > Game > Package Installer."
