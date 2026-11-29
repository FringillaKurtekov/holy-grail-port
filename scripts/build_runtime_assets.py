#!/usr/bin/env python3
"""Build a game-data-free runtime bundle for a GitHub Release.

This packages only explicitly selected runtime binaries and their notices.
It does not build or include Steam game data, UndertaleModCli, or astcenc.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUEST_LIBS = ("libm.so", "libc++_shared.so", "libcompiler_rt.so")
MAX_ASSET_SIZE = 256 * 1024 * 1024


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def checked_file(path, label):
    path = os.path.abspath(path)
    if not os.path.isfile(path) or os.path.islink(path):
        raise ValueError("%s is missing or not a regular file: %s" % (label, path))
    size = os.path.getsize(path)
    if size <= 0 or size > MAX_ASSET_SIZE:
        raise ValueError("%s has an implausible size (%d bytes): %s" % (label, size, path))
    return path


def create_archive(args):
    runner = checked_file(args.runner, "GMLoaderNext runner")
    libyoyo = checked_file(args.libyoyo, "GameMaker ARM64 runtime")
    video = checked_file(args.video_plugin, "FFmpeg video plugin")
    ffmpeg_license = checked_file(args.ffmpeg_license, "FFmpeg license text")
    ffmpeg_readme = checked_file(args.ffmpeg_readme, "FFmpeg build notice")
    guest = {}
    for name in GUEST_LIBS:
        guest[name] = checked_file(os.path.join(args.guest_libs, name), name)

    files = {
        "runtime/gmloadernext.aarch64": runner,
        "runtime/lib/arm64-v8a/libyoyo.so": libyoyo,
        "runtime/libs.aarch64/libgmlvideo-ffmpeg.so": video,
        "licenses/GMLoaderNext-GPL-2.0.txt": os.path.join(ROOT, "patches", "COPYING.GPL-2.0"),
        "licenses/FFmpeg.LICENSE": ffmpeg_license,
        "licenses/FFmpeg.README": ffmpeg_readme,
    }
    for name, path in guest.items():
        files["runtime/lib/arm64-v8a/" + name] = path
    for archive_path, path in files.items():
        checked_file(path, archive_path)

    manifest = {
        "kind": "runtime-assets-only",
        "contains_game_data": False,
        "target": "aarch64 PortMaster / GameMaker 2024.14.x",
        "files": {name: {"size": os.path.getsize(path), "sha256": digest(path)}
                  for name, path in sorted(files.items())},
        "sources": {
            "gmloader_next": "https://github.com/JeodC/gmloader-next/tree/02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c",
            "ffmpeg": "https://ffmpeg.org/releases/ffmpeg-4.4.5.tar.xz",
            "gamemaker_runtime_terms": "https://gamemaker.io/en/legal/gamemaker-runtime-licence-professional",
        },
    }
    readme = """HOLY GRAIL for DUMMIES — runtime assets\n\nThis bundle contains runtime components only; it is not a playable port and\ncontains no Steam game data. Use it with this repository's local build script\nand your own game installation. See docs/BUILDING.md and docs/legal.md.\n\nThe GameMaker runtime is included inside the port runtime bundle following the\nGameMaker/PortMaster packaging convention. This notice is not a grant of rights\nbeyond the applicable GameMaker terms.\n\nFFmpeg is statically linked into the video plugin. See licenses/FFmpeg.README\nand licenses/FFmpeg.LICENSE for its version and license information. The exact\nsource and build recipe must correspond to the distributed plugin.\n\nThe GMLoaderNext source and GPL-2.0 license are identified in the manifest and\nlicenses directory. Guest Android libraries retain their respective notices;\nconsult the pinned GMLoaderNext source and upstream notices.\n"""

    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    archive_path = os.path.join(out_dir, args.name)
    fd, temporary = tempfile.mkstemp(prefix=".runtime-assets-", suffix=".zip", dir=out_dir)
    os.close(fd)
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
            for name, path in sorted(files.items()):
                z.write(path, name)
            z.writestr("README.txt", readme)
            z.writestr("RUNTIME-MANIFEST.json", json.dumps(manifest, indent=2) + "\n")
        with zipfile.ZipFile(temporary) as z:
            names = set(z.namelist())
            forbidden = (".port", ".droid", ".win", ".ogg", ".mp4", ".pvr")
            if any(name.lower().endswith(forbidden) for name in names):
                raise ValueError("refusing to emit game data or a runnable port archive")
            if z.testzip() is not None:
                raise ValueError("generated archive failed ZIP integrity check")
        os.replace(temporary, archive_path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
    print("Runtime assets:", archive_path)
    print("files:", len(files) + 2)
    print("sha256:", digest(archive_path))
    return archive_path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runner", required=True, help="ARM64 gmloadernext.aarch64")
    ap.add_argument("--libyoyo", required=True, help="ARM64 libyoyo.so extracted from a 2024.14.x wrapper")
    ap.add_argument("--guest-libs", required=True, help="directory with the three ARM64 guest libraries")
    ap.add_argument("--video-plugin", required=True, help="libgmlvideo-ffmpeg.so")
    ap.add_argument("--ffmpeg-license", required=True, help="matching FFmpeg license text")
    ap.add_argument("--ffmpeg-readme", required=True, help="matching FFmpeg build/version notice")
    ap.add_argument("--out", default=os.path.join(ROOT, "dist", "runtime"))
    ap.add_argument("--name", default="holygrail-runtime-assets.zip")
    args = ap.parse_args()
    try:
        create_archive(args)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit("Cannot build runtime asset bundle: %s" % exc)


if __name__ == "__main__":
    main()
