#!/usr/bin/env python3
"""Assemble the installable PortMaster ZIP (runtime/tools, but no game data)."""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT_SRC = os.path.join(ROOT, "ports", "holygrail")
GUEST_LIBS = ("libm.so", "libc++_shared.so", "libcompiler_rt.so")
FORBIDDEN_SUFFIXES = (".win", ".droid", ".port", ".ogg", ".mp4", ".pvr", ".sav")
NOTICE_SUFFIXES = (".txt", ".md", ".license", ".notice", ".readme", ".copying")
MAX_FILE_SIZE = 512 * 1024 * 1024


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_file(path, label, executable=False):
    path = os.path.abspath(path)
    if not os.path.isfile(path) or os.path.islink(path):
        raise ValueError("%s must be a regular file: %s" % (label, path))
    if os.path.getsize(path) <= 0 or os.path.getsize(path) > MAX_FILE_SIZE:
        raise ValueError("%s has an invalid size: %s" % (label, path))
    if executable and not os.access(path, os.X_OK):
        raise ValueError("%s is not executable: %s" % (label, path))
    return path


def require_portable_music_runner(path):
    with open(path, "rb") as runner:
        content = runner.read()
    if b"/saves/data/music/" not in content:
        raise ValueError(
            "GMLoaderNext runner lacks the portable-music AAsset patch; "
            "apply gmloader-aasset-portable-music.patch after the streams patch"
        )


def tree_manifest(directory):
    result = {}
    for base, dirs, files in os.walk(directory, followlinks=False):
        if any(os.path.islink(os.path.join(base, name)) for name in dirs):
            raise ValueError("symlink directory is not allowed in the port package")
        for filename in files:
            path = os.path.join(base, filename)
            if os.path.islink(path):
                raise ValueError("symlink file is not allowed: %s" % path)
            rel = os.path.relpath(path, directory).replace(os.sep, "/")
            if rel.lower().endswith(FORBIDDEN_SUFFIXES):
                raise ValueError("refusing to package game-specific file: %s" % rel)
            result[rel] = {"size": os.path.getsize(path), "sha256": sha256(path)}
    return result


def build(args):
    runner = require_file(args.runner, "GMLoaderNext runner", True)
    require_portable_music_runner(runner)
    libyoyo = require_file(args.libyoyo, "GameMaker ARM64 runtime")
    video = require_file(args.video_plugin, "FFmpeg video plugin")
    astcenc = require_file(args.astcenc, "ARM64 NEON astcenc", True)
    zipbin = require_file(args.zip, "ARM64 zip utility", True)
    utmt_dir = os.path.abspath(args.utmt_dir)
    utmt = os.path.join(utmt_dir, "UndertaleModCli")
    require_file(utmt, "self-contained ARM64 UndertaleModCli", True)
    guest = {name: require_file(os.path.join(args.guest_libs, name), name)
             for name in GUEST_LIBS}
    notices_dir = os.path.abspath(args.notices_dir)
    if not os.path.isdir(notices_dir):
        raise ValueError("third-party notice directory not found: %s" % notices_dir)
    notice_files = []
    for base, dirs, files in os.walk(notices_dir, followlinks=False):
        if any(os.path.islink(os.path.join(base, name)) for name in dirs):
            raise ValueError("notice directory contains a symlink")
        for filename in files:
            source = require_file(os.path.join(base, filename), "third-party notice")
            rel = os.path.relpath(source, notices_dir)
            lower_name = filename.lower()
            if (rel.lower().endswith(FORBIDDEN_SUFFIXES) or
                    not lower_name.endswith(NOTICE_SUFFIXES) and
                    not lower_name.startswith(("license", "copying", "notice", "readme"))):
                raise ValueError("not a text notice file: %s" % rel)
            notice_files.append((source, rel))
    if not notice_files:
        raise ValueError("at least one third-party license/notice file is required")

    output_dir = os.path.abspath(args.out)
    os.makedirs(output_dir, exist_ok=True)
    stage = tempfile.mkdtemp(prefix="grail-port-release-")
    try:
        shutil.copytree(PORT_SRC, stage, dirs_exist_ok=True)
        game_dir = os.path.join(stage, "holygrail")
        open(os.path.join(game_dir, ".first-run-required"), "w").close()
        for name, path in (("gmloadernext.aarch64", runner),):
            shutil.copy2(path, os.path.join(game_dir, name))
        runtime_dir = os.path.join(game_dir, "lib", "arm64-v8a")
        os.makedirs(runtime_dir, exist_ok=True)
        shutil.copy2(libyoyo, os.path.join(runtime_dir, "libyoyo.so"))
        for name, path in guest.items():
            shutil.copy2(path, os.path.join(runtime_dir, name))
        plugin_dir = os.path.join(game_dir, "libs.aarch64")
        os.makedirs(plugin_dir, exist_ok=True)
        shutil.copy2(video, os.path.join(plugin_dir, "libgmlvideo-ffmpeg.so"))
        tools = os.path.join(game_dir, "tools")
        os.makedirs(os.path.join(tools, "utmt"), exist_ok=True)
        for base, dirs, files in os.walk(utmt_dir, followlinks=False):
            # UTMT's optional script bundle includes unrelated game-specific
            # examples/assets (including Deltarune material). This port invokes
            # only its own prepare_game.csx, so do not redistribute those files.
            dirs[:] = [name for name in dirs if name != "Scripts"]
            if any(os.path.islink(os.path.join(base, name)) for name in dirs):
                raise ValueError("UTMT directory contains a symlink directory")
            for filename in files:
                source = os.path.join(base, filename)
                if os.path.islink(source):
                    raise ValueError("UTMT directory contains a symlink: %s" % source)
                rel = os.path.relpath(source, utmt_dir)
                target = os.path.join(tools, "utmt", rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copy2(source, target)
        shutil.copy2(astcenc, os.path.join(tools, "astcenc-neon"))
        shutil.copy2(zipbin, os.path.join(tools, "zip"))
        notices = os.path.join(game_dir, "holygrail", "licenses", "third-party")
        for source, rel in notice_files:
            target = os.path.join(notices, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(source, target)
        os.chmod(os.path.join(game_dir, "first_run.sh"), 0o755)

        # Generated project-authored art; does not include game assets.
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import make_splash
        make_splash.generate(os.path.join(game_dir, "splash.png"))

        manifest = {
            "kind": "portmaster-files-needed-package",
            "contains_game_data": False,
            "target": "aarch64 PortMaster / GameMaker 2024.14.x",
            "runtime_setup": "first-run-on-device",
            "files": tree_manifest(stage),
        }
        with open(os.path.join(game_dir, "RELEASE-MANIFEST.json"), "w") as dest:
            json.dump(manifest, dest, indent=2)
            dest.write("\n")

        archive = os.path.join(output_dir, args.name)
        fd, temp_archive = tempfile.mkstemp(prefix=".grail-release-", suffix=".zip",
                                            dir=output_dir)
        os.close(fd)
        try:
            with zipfile.ZipFile(temp_archive, "w", zipfile.ZIP_DEFLATED,
                                 allowZip64=True) as out:
                for base, _, files in os.walk(stage):
                    for filename in files:
                        path = os.path.join(base, filename)
                        arcname = os.path.relpath(path, stage).replace(os.sep, "/")
                        out.write(path, arcname)
            with zipfile.ZipFile(temp_archive) as check:
                if check.testzip() is not None:
                    raise ValueError("output ZIP failed its CRC check")
                if any(name.lower().endswith(FORBIDDEN_SUFFIXES)
                       for name in check.namelist()):
                    raise ValueError("game data was included in the output ZIP")
            os.replace(temp_archive, archive)
        finally:
            if os.path.exists(temp_archive):
                os.remove(temp_archive)
        print("PortMaster package:", archive)
        print("sha256:", sha256(archive))
        return archive
    finally:
        shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runner", required=True)
    parser.add_argument("--libyoyo", required=True)
    parser.add_argument("--guest-libs", required=True)
    parser.add_argument("--video-plugin", required=True)
    parser.add_argument("--utmt-dir", required=True,
                        help="directory with self-contained ARM64 UndertaleModCli files")
    parser.add_argument("--astcenc", required=True, help="ARM64 NEON astcenc binary")
    parser.add_argument("--zip", required=True, help="ARM64 Info-ZIP zip binary")
    parser.add_argument("--notices-dir", required=True,
                        help="directory with applicable upstream license/notice files")
    parser.add_argument("--out", default=os.path.join(ROOT, "dist", "release"))
    parser.add_argument("--name", default="holygrail.zip")
    args = parser.parse_args()
    try:
        build(args)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit("Cannot build PortMaster package: %s" % exc)


if __name__ == "__main__":
    main()
