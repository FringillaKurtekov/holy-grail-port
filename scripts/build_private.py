#!/usr/bin/env python3
"""Build a PRIVATE, local test installation for HOLY GRAIL for DUMMIES.

Everything this script consumes is either owned by the user or a publicly
available build tool:

  * the Steam installation of the game (Windows build 26355069);
  * an Android GameMaker runner wrapper (libyoyo.so, runtime 2024.14.1);
  * UndertaleModCli (UndertaleModTool) to adapt the data file;
  * astcenc (ARM, Apache-2.0) to compress texture pages for a 1 GB device.

The script never downloads the game and must not be used to publish game
data, the runner, or the resulting archive.

Usage (Linux/WSL):

  python3 scripts/build_private.py \
      --game "/path/to/HOLY GRAIL for DUMMIES" \
      --utmt "/path/to/UndertaleModCli" \
      --wrapper "/path/to/2024.14.1-runner.apk" \
      --runner "local/bin/gmloadernext.aarch64" \
      --guest-libs "/path/to/gmloader-next/lib/arm64-v8a" \
      --video-plugin "local/bin/libgmlvideo-ffmpeg.so" \
      --astcenc "/path/to/astcenc"
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texture_tools
import make_splash

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT_SRC = os.path.join(ROOT, "ports", "holygrail")
DATA_WIN_SHA256 = "7e263f0f334ab15777ee5a2cb9338bb106642b47f8f6419afb32fe2b96785a48"
EXTERNAL_DIRS = ("data",)
REQUIRED_EXTERNAL = ("data/en.json", "data/ru.json",
                     "data/video/story_en.mp4", "data/video/story_ru.mp4")
GUEST_LIBS = ("libm.so", "libc++_shared.so", "libcompiler_rt.so")
OPTIONS_INI = os.path.join(PORT_SRC, "holygrail", "options.ini")
SHELL_PATCH = os.path.join(ROOT, "scripts", "remove_shell_extension.csx")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, env=None):
    print("+", " ".join(cmd))
    merged = dict(os.environ)
    merged.setdefault("DOTNET_SYSTEM_GLOBALIZATION_INVARIANT", "1")
    if env:
        merged.update(env)
    subprocess.run(cmd, check=True, env=merged)


def utmt(utmt_bin, args, extra_env=None):
    run([utmt_bin] + args, env=extra_env)


def write_store_zip(zip_path, entries):
    """Store entries uncompressed; the loader mmaps assets/game.droid.

    Python's ZipFile.write() strips a leading slash from arcname.  Android's
    AAssetManager resolves the game's absolute save paths by looking for that
    exact absolute name in the APK/port zip, so those few entries must be
    written through a ZipInfo object instead.
    """
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        for arcname, src in entries:
            # ZIP member names are POSIX paths even when the build host is
            # Windows; ntpath.isabs('/userdata/...') is False.
            if arcname.startswith("/"):
                info = zipfile.ZipInfo(arcname, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_STORED
                info.external_attr = 0o644 << 16
                with open(src, "rb") as fsrc, z.open(info, "w", force_zip64=True) as fdst:
                    shutil.copyfileobj(fsrc, fdst)
            else:
                z.write(src, arcname)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True, help="Steam game folder (read only)")
    ap.add_argument("--utmt", required=True, help="path to UndertaleModCli executable")
    runtime_input = ap.add_mutually_exclusive_group(required=True)
    runtime_input.add_argument("--wrapper", help="APK containing 2024.14.1 libyoyo.so")
    runtime_input.add_argument("--libyoyo", help="standalone ARM64 libyoyo.so from a runtime Release bundle")
    ap.add_argument("--runner", required=True, help="gmloadernext.aarch64")
    ap.add_argument("--video-plugin", required=True, help="libgmlvideo-ffmpeg.so")
    ap.add_argument("--guest-libs", default=os.path.join(ROOT, "local", "guest-libs"),
                    help="directory with libm.so, libc++_shared.so, libcompiler_rt.so "
                         "(GMLoaderNext lib/arm64-v8a)")
    ap.add_argument("--astcenc", required=True, help="astcenc binary (host build)")
    ap.add_argument("--device-gamedir", default="/userdata/roms/ports/holygrail",
                    help="final install path, used for the absolute music aliases")
    ap.add_argument("--portable-music", action="store_true",
                    help="store music at a relative path; requires GMLoaderNext built with "
                         "patches/gmloader-aasset-portable-music.patch")
    ap.add_argument("--no-music-aliases", action="store_true",
                    help="skip absolute-path music aliases (music will be silent on this runner)")
    ap.add_argument("--astc-block", default="4x4", choices=["4x4", "5x5", "6x6"],
                    help="ASTC block size; 6x6 halves texture RAM at lower quality")
    ap.add_argument("--quality", default="-medium", help="astcenc quality preset")
    ap.add_argument("--out", default=os.path.join(ROOT, "dist", "private"))
    ap.add_argument("--stage", default=os.path.join(ROOT, "local", "stage-built"),
                    help="new staging directory (must not already exist)")
    args = ap.parse_args()

    for label, path in (("runner", args.runner), ("video plugin", args.video_plugin),
                        ("astcenc", args.astcenc),
                        ("options.ini", OPTIONS_INI), ("shell patch", SHELL_PATCH)):
        if not os.path.isfile(path):
            sys.exit("Missing %s: %s" % (label, path))
    runtime_file = args.wrapper or args.libyoyo
    if not os.path.isfile(runtime_file):
        sys.exit("GameMaker runtime input not found: %s" % runtime_file)
    if not os.path.isfile(args.utmt):
        sys.exit("UndertaleModCli not found: %s" % args.utmt)
    for name in GUEST_LIBS:
        path = os.path.join(args.guest_libs, name)
        if not os.path.isfile(path):
            sys.exit("Missing guest library: %s (use --guest-libs)" % path)

    game = os.path.abspath(args.game)
    data_win = os.path.join(game, "data.win")
    if not os.path.isfile(data_win):
        sys.exit("This does not look like the Steam install: data.win not found.")
    digest = sha256(data_win)
    if digest != DATA_WIN_SHA256:
        print("WARNING: data.win differs from checked build 26355069. The patch "
              "was only validated against %s." % DATA_WIN_SHA256)
    for rel in REQUIRED_EXTERNAL:
        if not os.path.isfile(os.path.join(game, rel)):
            sys.exit("Required external game file is missing: %s" % rel)

    stage = os.path.abspath(args.stage)
    if os.path.exists(stage):
        sys.exit("Refusing to replace existing stage directory: %s. "
                 "Choose a new --stage path; move or back up existing files first." % stage)
    os.makedirs(os.path.dirname(stage), exist_ok=True)
    os.makedirs(args.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="grail-build-")
    adapted = os.path.join(tmp, "adapted.win")
    tex_png = os.path.join(tmp, "textures-png")
    tex_pvr = os.path.join(tmp, "textures-pvr")
    stubs = os.path.join(tmp, "stubs")
    game_droid_raw = os.path.join(tmp, "game.droid")
    game_droid = os.path.join(tmp, "game-final.droid")
    splash_png = os.path.join(tmp, "splash.png")
    make_splash.generate(splash_png)

    # 1. Handheld display patch.
    utmt(args.utmt, ["load", data_win, "-s",
                     os.path.join(ROOT, "scripts", "adapt.csx"), "-o", adapted])

    # 2. Export texture pages, compress them, and leave 2x1 stubs in the data.
    os.makedirs(tex_png)
    utmt(args.utmt, ["load", adapted, "-s",
                     os.path.join(ROOT, "scripts", "export_textures.csx"),
                     "-o", os.path.join(tmp, "export-pass.win")],
         {"GRAIL_TEXTURE_DIR": tex_png})
    texture_tools.cmd_pvr(argparse.Namespace(png_dir=tex_png, out_dir=tex_pvr,
                                             astcenc=args.astcenc, block=args.astc_block,
                                             quality=args.quality))
    texture_tools.cmd_stubs(argparse.Namespace(out_dir=stubs, count=len(os.listdir(tex_png))))
    utmt(args.utmt, ["load", adapted, "-s",
                     os.path.join(ROOT, "scripts", "stub_textures.csx"),
                     "-o", game_droid_raw], {"GRAIL_STUB_DIR": stubs})

    # 2b. Remove the Windows-only execute_shell_simple extension. GMLoaderNext
    # resolves extension declarations at load time even if the GML never calls
    # them, and this one has no Android implementation.
    utmt(args.utmt, ["load", game_droid_raw, "-s", SHELL_PATCH, "-o", game_droid])

    # 3. Wrap the runner and data the way an APK would.
    work = os.path.join(tmp, "port")
    libdir = os.path.join(work, "lib", "arm64-v8a")
    os.makedirs(libdir)
    libyoyo = os.path.join(libdir, "libyoyo.so")
    if args.libyoyo:
        shutil.copy2(args.libyoyo, libyoyo)
    else:
        with zipfile.ZipFile(args.wrapper) as z:
            names = [n for n in z.namelist()
                     if n.endswith("/lib/arm64-v8a/libyoyo.so") or
                     n == "lib/arm64-v8a/libyoyo.so"]
            if not names:
                sys.exit("Wrapper APK has no ARM64 libyoyo.so")
            with z.open(names[0]) as src, open(libyoyo, "wb") as dst:
                shutil.copyfileobj(src, dst)
    music_dir = os.path.join(game, "data", "music")
    music_files = sorted(glob.glob(os.path.join(music_dir, "*.ogg")))
    if not music_files:
        sys.exit("No music/*.ogg found under %s" % music_dir)
    alias_prefix = None
    if not args.portable_music:
        alias_prefix = args.device_gamedir.rstrip("/") + "/saves/data/music"
        if not alias_prefix.startswith("/"):
            sys.exit("--device-gamedir must be an absolute install path")

    port_entries = [
        ("lib/arm64-v8a/libyoyo.so", libyoyo),
        ("assets/game.droid", game_droid),
        ("assets/options.ini", OPTIONS_INI),
        ("assets/splash.png", splash_png),
    ]
    if args.portable_music and not args.no_music_aliases:
        # The matching loader patch maps GameMaker's absolute music request to
        # this single relative path, independent of the firmware install root.
        port_entries += [("saves/data/music/" + os.path.basename(path), path)
                         for path in music_files]
    elif not args.no_music_aliases:
        # The runner's AAsset shim only reads inside the .port archive.  The
        # game asks for absolute "<save_dir>/data/music/<name>.ogg" paths, so
        # mirror each external OGG under that exact absolute name.  This is
        # device-path specific and is why the private package declares its
        # install directory.
        port_entries += [(alias_prefix + "/" + os.path.basename(path), path)
                         for path in music_files]
    port_archive = os.path.join(work, "holygrail.port")
    write_store_zip(port_archive, port_entries)

    # 4. Lay out a ports directory.
    # PortMaster layout: launcher/metadata at the ports root, one game folder
    # named "holygrail" next to them.  Do not create a nested
    # holygrail/holygrail tree.
    dest = stage
    shutil.copytree(PORT_SRC, dest)
    gamedir = os.path.join(dest, "holygrail")
    shutil.copy2(port_archive, gamedir)
    os.makedirs(os.path.join(gamedir, "libs.aarch64"), exist_ok=True)
    shutil.copy2(args.runner, os.path.join(gamedir, "gmloadernext.aarch64"))
    shutil.copy2(args.video_plugin,
                 os.path.join(gamedir, "libs.aarch64", "libgmlvideo-ffmpeg.so"))
    guest_dir = os.path.join(gamedir, "lib", "arm64-v8a")
    os.makedirs(guest_dir, exist_ok=True)
    for name in GUEST_LIBS:
        shutil.copy2(os.path.join(args.guest_libs, name),
                     os.path.join(guest_dir, name))
    saves = os.path.join(gamedir, "saves")
    os.makedirs(saves, exist_ok=True)
    shutil.copytree(os.path.join(game, "data"), os.path.join(saves, "data"))
    shutil.copytree(tex_pvr, os.path.join(saves, "textures"))

    manifest = {
        "private": True,
        "warning": "Contains purchased game data and a proprietary GameMaker runner. Never publish.",
        "source_build": 26355069,
        "data_win_sha256": digest,
        "game_droid_sha256": sha256(game_droid),
        "game_droid_size": os.path.getsize(game_droid),
        "game_droid_unpatched_sha256": sha256(game_droid_raw),
        "port_sha256": sha256(port_archive),
        "port_size": os.path.getsize(port_archive),
        "options_ini_sha256": sha256(OPTIONS_INI),
        "splash_sha256": sha256(splash_png),
        "splash_size": os.path.getsize(splash_png),
        "runner_sha256": sha256(args.runner),
        "runner_size": os.path.getsize(args.runner),
        "video_plugin_sha256": sha256(args.video_plugin),
        "libyoyo_sha256": sha256(libyoyo),
        "guest_libs": {name: sha256(os.path.join(args.guest_libs, name))
                       for name in GUEST_LIBS},
        "music_aliases": 0 if args.no_music_aliases or args.portable_music else len(music_files),
        "music_alias_prefix": alias_prefix,
        "music_entries": len(music_files) if args.portable_music and not args.no_music_aliases else 0,
        "music_mode": "disabled" if args.no_music_aliases else
                      "portable-relative" if args.portable_music else "absolute-path-aliases",
        "launcher_xdg_runtime_dir": "/var/run",
        "hardware_test_reference": "RG40XX H / KNULLI reference install passed boot, video, gameplay, audio, saves and clean exit on 2026-11-14; this newly built package must still be tested on its target device",
        "texture_pages": len(os.listdir(tex_pvr)),
        "texture_format": "ASTC %s in PVR container" % args.astc_block,
    }
    with open(os.path.join(gamedir, "PRIVATE-MANIFEST.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    archive = os.path.join(args.out, "holygrail-private.zip")
    fd, archive_tmp = tempfile.mkstemp(prefix=".holygrail-private-", suffix=".zip",
                                       dir=os.path.abspath(args.out))
    os.close(fd)
    try:
        with zipfile.ZipFile(archive_tmp, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
            for base, _, files in os.walk(dest):
                for name in files:
                    full = os.path.join(base, name)
                    arcname = os.path.relpath(full, dest).replace(os.sep, "/")
                    z.write(full, arcname)
        os.replace(archive_tmp, archive)
    finally:
        if os.path.exists(archive_tmp):
            os.remove(archive_tmp)
    shutil.rmtree(tmp)
    print("\nPrivate archive:", archive)
    print("Staged ports tree:", stage)
    print("Extract the archive INTO the ports folder.")
    print("It contains purchased game data: keep it private.")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
