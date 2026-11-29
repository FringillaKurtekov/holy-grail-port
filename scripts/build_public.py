#!/usr/bin/env python3
"""Build the sanitised, source-only public ZIP.

The result can be shared: it contains no game data, no GameMaker runtime and
no prebuilt binaries. It cannot launch on its own; scripts/build_private.py
creates the private test package from the user's own files.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT_SRC = os.path.join(ROOT, "ports", "holygrail")
MAX_PUBLIC_BYTES = 2 * 1024 * 1024
PUBLIC_FILES = {
    "HOLY GRAIL for DUMMIES.sh",
    "gameinfo.xml",
    "port.json",
    "holygrail/INSTALL.txt",
    "holygrail/gmloader.json",
    "holygrail/holygrail.gptk",
    "holygrail/licenses/LICENSE.port-scripts.txt",
    "holygrail/options.ini",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "dist", "public"))
    ap.add_argument("--name", default="holygrail.zip")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    archive = os.path.join(args.out, args.name)

    entries = []
    discovered = set()
    for base, _, files in os.walk(PORT_SRC):
        for name in files:
            full = os.path.join(base, name)
            rel = os.path.relpath(full, PORT_SRC).replace(os.sep, "/")
            if os.path.islink(full):
                sys.exit("Refusing to publish symlink %s." % rel)
            discovered.add(rel)
            size = os.path.getsize(full)
            if size > MAX_PUBLIC_BYTES:
                sys.exit("Refusing to publish %s (%d bytes): looks like game data "
                         "or a binary." % (rel, size))
            if name.lower().endswith((".exe", ".dll", ".so", ".aarch64", ".port",
                                      ".apk", ".win", ".droid")):
                sys.exit("Refusing to publish %s: binary/game file." % rel)
            entries.append((rel, full))
    unexpected = discovered - PUBLIC_FILES
    missing = PUBLIC_FILES - discovered
    if unexpected or missing:
        sys.exit("Public source allowlist mismatch; refusing to publish. "
                 "Unexpected: %s; missing: %s" %
                 (sorted(unexpected), sorted(missing)))
    if not entries:
        sys.exit("Nothing to package.")

    fd, temporary = tempfile.mkstemp(prefix=".holygrail-public-", suffix=".zip",
                                     dir=os.path.abspath(args.out))
    os.close(fd)
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
            for rel, full in sorted(entries):
                z.write(full, rel)
        os.replace(temporary, archive)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)

    digest_state = hashlib.sha256()
    with open(archive, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest_state.update(chunk)
    digest = digest_state.hexdigest()
    print("Public archive:", archive)
    print("files:", len(entries))
    print("size:", os.path.getsize(archive))
    print("sha256:", digest)
    print(json.dumps({"archive": os.path.basename(archive),
                      "sha256": digest,
                      "files": [rel for rel, _ in sorted(entries)]}, indent=2))


if __name__ == "__main__":
    main()
