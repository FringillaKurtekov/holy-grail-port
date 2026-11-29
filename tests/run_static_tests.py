#!/usr/bin/env python3
"""Static checks for the HOLY GRAIL port. No handheld required."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = os.path.join(ROOT, "ports", "holygrail")
STAGE = os.environ.get("GRAIL_STAGE", os.path.join(ROOT, "local", "stage", "holygrail"))
PRIVATE = os.environ.get("GRAIL_PRIVATE", os.path.join(ROOT, "dist", "private", "holygrail-private.zip"))
PUBLIC = os.environ.get("GRAIL_PUBLIC", os.path.join(ROOT, "dist", "public", "holygrail.zip"))

results = []


def check(name, fn):
    try:
        detail = fn()
        results.append((True, name, detail or ""))
    except AssertionError as exc:
        results.append((False, name, str(exc)))
    except Exception as exc:  # noqa: BLE001
        results.append((False, name, "%s: %s" % (type(exc).__name__, exc)))


def read(path):
    with open(path, "rb") as f:
        return f.read()


def text(path):
    return read(path).decode("utf-8")


def test_launcher_syntax():
    launcher = read(os.path.join(PORT, "HOLY GRAIL for DUMMIES.sh"))
    out = subprocess.run(["bash", "-n"], input=launcher, capture_output=True)
    assert out.returncode == 0, out.stderr.decode("utf-8", "replace")
    assert b'gamedata/data/music/mus_menu.ogg' in launcher, \
        "launcher must validate the original streamed music source"
    assert b'cp -a "$music_file" "saves/data/music/$music_name"' in launcher, \
        "launcher must copy missing streamed music into GameMaker's save directory"
    return "bash syntax clean; runtime music path populated from user game files"


def test_json():
    for rel in ("port.json", os.path.join("holygrail", "gmloader.json")):
        json.loads(text(os.path.join(PORT, rel)))
    cfg = json.loads(text(os.path.join(PORT, "holygrail", "gmloader.json")))
    assert cfg["apk_path"] == "holygrail.port"
    assert cfg["save_dir"] == "saves"
    assert cfg["force_platform"] == "os_windows"
    assert cfg["disable_extensions"] is True, "Windows extensions must stay disabled"
    assert cfg["disable_texhack"] is False, "ASTC stubs need the texture hack enabled"
    assert cfg["plugins"] and cfg["plugins"][0]["path"].startswith("./libs.aarch64/")
    return "port.json + gmloader.json valid"


def test_xml():
    data = text(os.path.join(PORT, "gameinfo.xml"))
    import xml.etree.ElementTree as ET
    root = ET.fromstring(data)
    assert root.tag == "gameList"
    assert root.find("game/name") is not None
    return "gameinfo.xml parses"


def test_line_endings():
    bad = []
    for base, _, files in os.walk(PORT):
        for name in files:
            if name.endswith((".sh", ".gptk", ".json", ".xml", ".txt")):
                blob = read(os.path.join(base, name))
                if b"\r\n" in blob:
                    bad.append(name)
                if name.endswith(".sh") and not blob.startswith(b"#!"):
                    bad.append(name + " (no shebang)")
    assert not bad, "CRLF or missing shebang: %s" % bad
    return "LF only, shebang present"


def test_no_binaries_in_source():
    big = [name for base, _, files in os.walk(PORT) for name in files
           if os.path.getsize(os.path.join(base, name)) > 2 * 1024 * 1024]
    assert not big, "large files in source tree: %s" % big
    return "source tree has no large blobs"


def test_gptk():
    data = text(os.path.join(PORT, "holygrail", "holygrail.gptk"))
    lines = [ln for ln in data.splitlines() if ln and not ln.startswith("#")]
    for ln in lines:
        assert re.match(r"^[a-z0-9_]+ = .*$", ln), "bad gptk line: %r" % ln
    # The game reads the pad natively; do not map every button to a key.
    mapped = [ln.split("=")[0].strip() for ln in lines]
    assert mapped == ["back", "start"], "unexpected key mappings: %s" % mapped
    assert "back = enter" in lines, "Select should still send Enter for text prompts"
    assert "start = f10" in lines, \
        "Start must not inject gptokeyb's default Enter alongside native gamepad input"
    return "%d mapping(s): %s" % (len(mapped), mapped)


def test_display_letterbox_mask():
    source = text(os.path.join(ROOT, "scripts", "adapt.csx"))
    assert "EventSubtypeDraw.DrawGUIEnd" in source, \
        "mask must run after all Draw GUI handlers"
    assert "application_get_position()" in source, \
        "mask must follow the actual letterboxed application surface"
    assert "display_set_gui_maximise" not in source, \
        "letterbox mask must not alter the GUI transform"
    assert "_scale_x = (_app_pos[2] - _app_pos[0]) / _gui_w" in source and \
        "_scale_y = (_app_pos[3] - _app_pos[1]) / _gui_h" in source, \
        "mask coordinates must account for application-surface scaling"
    assert "if (_gui_top < 0) draw_rectangle" in source and \
        "if (_gui_bottom > _gui_h) draw_rectangle" in source, \
        "mask must cover both top and bottom letterbox bars"
    shell_patch = text(os.path.join(ROOT, "scripts", "remove_shell_extension.csx"))
    assert "Data.Code.Count != 2478" in shell_patch, \
        "extension-removal pass must accept the injected Draw GUI End event"
    return "full-display mask covers pixels outside the game surface"


def test_private_zip():
    if not os.path.isfile(PRIVATE):
        return "skipped (no private archive)"
    with zipfile.ZipFile(PRIVATE) as z:
        names = set(z.namelist())
        assert not [n for n in names if "\\" in n], "private ZIP uses non-portable backslash paths"
        assert z.testzip() is None
        required = {
            "HOLY GRAIL for DUMMIES.sh",
            "port.json",
            "gameinfo.xml",
            "holygrail/gmloader.json",
            "holygrail/gmloadernext.aarch64",
            "holygrail/holygrail.port",
            "holygrail/lib/arm64-v8a/libm.so",
            "holygrail/lib/arm64-v8a/libc++_shared.so",
            "holygrail/lib/arm64-v8a/libcompiler_rt.so",
            "holygrail/libs.aarch64/libgmlvideo-ffmpeg.so",
            "holygrail/saves/data/en.json",
            "holygrail/saves/data/ru.json",
            "holygrail/saves/data/music/mus_menu.ogg",
            "holygrail/saves/data/video/story_en.mp4",
            "holygrail/saves/data/video/story_ru.mp4",
            "holygrail/saves/textures/0.pvr",
            "holygrail/PRIVATE-MANIFEST.json",
        }
        assert required <= names, "missing: %s" % sorted(required - names)
        assert not [n for n in names if n.lower().endswith((".exe", ".dll"))], \
            "Windows binaries leaked into the package"
        assert not [n for n in names if n.lower().endswith((".sav", ".bak", ".new"))
                    or n.lower().endswith("/log.txt")], \
            "runtime saves, backups or logs leaked into the package"
        assert "holygrail/saves/data.win" not in names
    return "%d entries, layout ok" % len(names)


def test_port_archive():
    if not os.path.isfile(PRIVATE):
        return "skipped (no private archive)"
    with zipfile.ZipFile(PRIVATE) as outer:
        manifest = json.loads(outer.read("holygrail/PRIVATE-MANIFEST.json"))
        tmp = os.path.join(ROOT, "local", "test-port.port")
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        with outer.open("holygrail/holygrail.port") as src, open(tmp, "wb") as dst:
            shutil.copyfileobj(src, dst)
    with zipfile.ZipFile(tmp) as z:
        infos = {i.filename: i for i in z.infolist()}
        required = {"lib/arm64-v8a/libyoyo.so", "assets/game.droid",
                    "assets/options.ini", "assets/splash.png"}
        assert required <= set(infos), "missing .port entries: %s" % sorted(required - set(infos))
        for info in infos.values():
            assert info.compress_type == zipfile.ZIP_STORED, \
                "%s must be stored for mmap" % info.filename
        assert z.read("assets/game.droid")[:4] == b"FORM"
        assert b"[Windows]" in z.read("assets/options.ini")
        splash = z.read("assets/splash.png")
        assert splash.startswith(b"\x89PNG\r\n\x1a\n"), "splash is not PNG"
        import struct
        assert struct.unpack(">II", splash[16:24]) == (640, 480), \
            "splash must be 640x480 for the target screen"
        assert manifest.get("splash_sha256") == hashlib.sha256(splash).hexdigest(), \
            "splash hash mismatch"
        prefix = manifest.get("music_alias_prefix")
        if prefix:
            aliases = [n for n in infos if n.startswith(prefix + "/")]
            assert len(aliases) == manifest.get("music_aliases"), \
                "music alias count does not match manifest"
            assert prefix + "/mus_menu.ogg" in infos, "menu music alias missing"
        elif manifest.get("music_mode") == "portable-relative":
            entries = [n for n in infos if n.startswith("saves/data/music/")]
            assert len(entries) == manifest.get("music_entries"), \
                "relative music entry count does not match manifest"
            assert "saves/data/music/mus_menu.ogg" in infos, \
                "relative menu music entry missing"
            assert not [n for n in infos if n.startswith("/") and "/saves/data/music/" in n], \
                "portable mode must not retain install-path music aliases"
    return ".port has runner, FORM data, options.ini and %s stored entries" % len(infos)


def test_absolute_zip_writer():
    # The AAsset shim requires the leading slash to survive exactly in the
    # central directory; ZipFile.write() normalizes absolute paths away.
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import build_private

    with tempfile.TemporaryDirectory(prefix="grail-zip-test-") as td:
        src = os.path.join(td, "track.ogg")
        archive = os.path.join(td, "test.port")
        with open(src, "wb") as f:
            f.write(b"test-ogg-data")
        arcname = "/userdata/test/saves/data/music/track.ogg"
        build_private.write_store_zip(archive, [(arcname, src)])
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            assert z.namelist() == [arcname], "absolute zip path was normalized"
            assert z.read(arcname) == b"test-ogg-data"
            assert z.getinfo(arcname).compress_type == zipfile.ZIP_STORED
    return "absolute leading slash retained in stored ZIP entry"


def test_installable_port_package():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import build_port_release

    with tempfile.TemporaryDirectory(prefix="grail-port-release-test-") as td:
        utmt = os.path.join(td, "utmt")
        guest = os.path.join(td, "guest")
        notices = os.path.join(td, "notices")
        os.makedirs(utmt)
        os.makedirs(guest)
        os.makedirs(notices)
        with open(os.path.join(notices, "third-party.txt"), "w") as f:
            f.write("fixture license and notices")
        inputs = {}
        for name in ("runner", "libyoyo.so", "plugin", "astcenc", "zip"):
            path = os.path.join(td, name)
            with open(path, "wb") as f:
                payload = ("fixture-" + name).encode("ascii")
                if name == "runner":
                    payload += b"/saves/data/music/"
                f.write(payload)
            os.chmod(path, 0o755)
            inputs[name] = path
        apphost = os.path.join(utmt, "UndertaleModCli")
        with open(apphost, "wb") as f:
            f.write(b"fixture-utmt")
        os.chmod(apphost, 0o755)
        for name in build_port_release.GUEST_LIBS:
            with open(os.path.join(guest, name), "wb") as f:
                f.write(("fixture-" + name).encode("ascii"))
        sample_dir = os.path.join(utmt, "Scripts", "UTDR Scripts", "Borders")
        os.makedirs(sample_dir)
        with open(os.path.join(sample_dir, "sample.png"), "wb") as f:
            f.write(b"unneeded upstream sample asset")
        archive = build_port_release.build(argparse.Namespace(
            runner=inputs["runner"], libyoyo=inputs["libyoyo.so"],
            guest_libs=guest, video_plugin=inputs["plugin"], utmt_dir=utmt,
            astcenc=inputs["astcenc"], zip=inputs["zip"],
            notices_dir=notices, out=td,
            name="installable-port.zip"))
        with zipfile.ZipFile(archive) as z:
            names = set(z.namelist())
            assert "HOLY GRAIL for DUMMIES.sh" in names
            assert "holygrail/holygrail.port" not in names
            assert "holygrail/gamedata/README.txt" in names
            assert "holygrail/.first-run-required" in names
            assert "holygrail/first_run.sh" in names
            assert "holygrail/prepare_game.csx" in names
            assert "holygrail/SOURCE-CODE.txt" in names
            assert "holygrail/tools/utmt/UndertaleModCli" in names
            assert not any("/tools/utmt/Scripts/" in n for n in names), \
                "optional UTMT scripts/examples must not be redistributed"
            assert "holygrail/lib/arm64-v8a/libyoyo.so" in names
            assert "holygrail/options.ini" in names
            assert "holygrail/splash.png" in names
            assert "holygrail/holygrail/splash.png" not in names
            assert "holygrail/holygrail/licenses/third-party/third-party.txt" in names
            for notice in (
                    "Apache-2.0.txt",
                    "dotnet-runtime-10.0.15-THIRD-PARTY-NOTICES.TXT",
                    "FFmpeg.LICENSE",
                    "FFmpeg.README",
                    "Magick.NET-Q8-AnyCPU-NOTICE.txt",
                    "Managed-dependencies-NOTICE.txt",
                    "SDL_kitchensink-LICENSE.txt",
                    "SharpZipLib-LICENSE.txt",
                    "SOURCES.txt"):
                assert "holygrail/licenses/third-party/" + notice in names, \
                    "missing packaged third-party notice/source inventory: " + notice
            assert not any(n.lower().endswith(build_port_release.FORBIDDEN_SUFFIXES)
                           for n in names), "game payload included in installable port"
            assert z.testzip() is None
        with open(inputs["runner"], "wb") as f:
            f.write(b"fixture-runner-without-portable-music-patch")
        try:
            build_port_release.build(argparse.Namespace(
                runner=inputs["runner"], libyoyo=inputs["libyoyo.so"],
                guest_libs=guest, video_plugin=inputs["plugin"], utmt_dir=utmt,
                astcenc=inputs["astcenc"], zip=inputs["zip"],
                notices_dir=notices, out=td, name="bad-runner.zip"))
        except ValueError as exc:
            assert "portable-music AAsset patch" in str(exc)
        else:
            raise AssertionError("release builder accepted a runner without portable-music patch")
    return "installable port includes runtime/setup, expects user game files only"


def test_on_device_first_run_setup():
    first_run = os.path.join(PORT, "holygrail", "first_run.sh")
    prepare = os.path.join(PORT, "holygrail", "prepare_game.csx")
    launcher = text(os.path.join(PORT, "HOLY GRAIL for DUMMIES.sh"))
    csharp = text(prepare)
    assert "PATCHER_FILE=\"$GAMEDIR/first_run.sh\"" in launcher
    assert "GRAIL_PVR_DIR" in csharp and "GRAIL_ASTCENC" in csharp
    assert "GMImage.FromPng(CreateStubPng(i), false)" in csharp
    assert "0x03525650" in csharp and "0x1b" in csharp

    with tempfile.TemporaryDirectory(prefix="grail-first-run-test-") as td:
        game = os.path.join(td, "holygrail")
        source = os.path.join(game, "gamedata")
        data = os.path.join(source, "data")
        tools = os.path.join(game, "tools")
        os.makedirs(os.path.join(data, "video"))
        os.makedirs(os.path.join(data, "music"))
        os.makedirs(os.path.join(tools, "utmt"))
        for rel in ("en.json", "ru.json", "video/story_en.mp4", "video/story_ru.mp4",
                    "music/mus_menu.ogg"):
            path = os.path.join(data, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(b"fixture-game-file")
        data_win = os.path.join(source, "data.win")
        with open(data_win, "wb") as f:
            f.write(b"fixture-original-data")
        original = hashlib.sha256(open(data_win, "rb").read()).hexdigest()
        for path in (os.path.join(game, "options.ini"),
                     os.path.join(game, "splash.png"),
                     os.path.join(game, "gmloadernext.aarch64"),
                     os.path.join(game, "lib", "arm64-v8a", "libyoyo.so"),
                     os.path.join(game, "libs.aarch64", "libgmlvideo-ffmpeg.so"),
                     os.path.join(game, "lib", "arm64-v8a", "libm.so"),
                     os.path.join(game, "lib", "arm64-v8a", "libc++_shared.so"),
                     os.path.join(game, "lib", "arm64-v8a", "libcompiler_rt.so")):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(b"fixture-runtime")
        fake_utmt = os.path.join(tools, "utmt", "UndertaleModCli")
        with open(fake_utmt, "w") as f:
            f.write("#!/bin/sh\nwhile [ $# -gt 0 ]; do\n"
                    "  if [ \"$1\" = -o ]; then shift; out=$1; fi\n"
                    "  shift\ndone\nmkdir -p \"$GRAIL_PVR_DIR\"\n"
                    "echo texture > \"$GRAIL_PVR_DIR/0.pvr\"\n"
                    "echo game > \"$out\"\n")
        fake_astc = os.path.join(tools, "astcenc-neon")
        with open(fake_astc, "w") as f:
            f.write("#!/bin/sh\nexit 0\n")
        fake_zip = os.path.join(tools, "zip")
        with open(fake_zip, "w") as f:
            f.write("#!/bin/sh\necho archive > \"$4\"\n")
        for path in (fake_utmt, fake_astc, fake_zip):
            os.chmod(path, 0o755)
        result = subprocess.run(["bash", first_run], env=dict(os.environ,
            GRAIL_GAMEDIR=game, controlfolder=os.path.join(td, "PortMaster")),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert result.returncode == 0, result.stdout
        assert os.path.isfile(os.path.join(game, "holygrail.port"))
        assert os.path.isfile(os.path.join(game, ".setup-complete"))
        assert os.path.isfile(os.path.join(game, "saves", "textures", "0.pvr"))
        assert os.path.isfile(os.path.join(game, "saves", "data", "video", "story_en.mp4"))
        music_out = os.path.join(game, "saves", "data", "music")
        assert not [name for name in os.listdir(music_out)
                    if name.lower().endswith(".ogg")]
        assert hashlib.sha256(open(data_win, "rb").read()).hexdigest() == original, \
            "first-run preparation modified the user's original data.win"
        os.remove(os.path.join(game, ".setup-complete"))
        sentinel = os.path.join(game, "saves", "data", "keep-save.dat")
        with open(sentinel, "wb") as f:
            f.write(b"preserve-existing-user-data")
        retry = subprocess.run(["bash", first_run], env=dict(os.environ,
            GRAIL_GAMEDIR=game, controlfolder=os.path.join(td, "PortMaster")),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert retry.returncode != 0, "setup must refuse to replace existing saves/data"
        assert os.path.isfile(sentinel), "setup deleted existing user data"
    return "first-run flow prepares runtime output, preserves source game files, and is fixture-tested"


def test_portable_music_build_mode():
    source = text(os.path.join(ROOT, "scripts", "build_private.py"))
    patch = text(os.path.join(ROOT, "patches", "gmloader-aasset-portable-music.patch"))
    assert '"--portable-music"' in source, "builder has no portable music mode"
    assert '"saves/data/music/" + os.path.basename(path)' in source, \
        "portable mode must store relative music entries"
    assert '"music_mode"' in source and '"portable-relative"' in source
    assert '"/saves/data/music/"' in patch, "runner patch does not recognize absolute game paths"
    assert '"saves/data/music/"' in patch, "runner patch does not map to the relative ZIP path"
    assert "!strchr(music_path, '/')" in patch, "fallback must reject nested path suffixes"
    return "relative music packaging and path-scoped runner fallback are documented in source"


def test_splash_reproducible():
    if not os.path.isfile(PRIVATE):
        return "skipped (no private archive)"
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import make_splash

    with zipfile.ZipFile(PRIVATE) as outer, tempfile.TemporaryDirectory(
            prefix="grail-splash-test-") as td:
        with outer.open("holygrail/holygrail.port") as src:
            with zipfile.ZipFile(src) as inner:
                packaged = inner.read("assets/splash.png")
        generated_path = os.path.join(td, "splash.png")
        make_splash.generate(generated_path)
        with open(generated_path, "rb") as f:
            generated = f.read()
    assert packaged == generated, "packaged splash differs from deterministic generator"
    return "packaged 640x480 splash exactly matches the source generator"


def test_manifest_hashes():
    if not os.path.isfile(PRIVATE):
        return "skipped (no private archive)"
    with zipfile.ZipFile(PRIVATE) as z:
        manifest = json.loads(z.read("holygrail/PRIVATE-MANIFEST.json"))
        runner = hashlib.sha256(z.read("holygrail/gmloadernext.aarch64")).hexdigest()
        plugin = hashlib.sha256(z.read(
            "holygrail/libs.aarch64/libgmlvideo-ffmpeg.so")).hexdigest()
        guest_hashes = {
            name: hashlib.sha256(z.read("holygrail/lib/arm64-v8a/" + name)).hexdigest()
            for name in ("libm.so", "libc++_shared.so", "libcompiler_rt.so")
        }
    port_path = os.path.join(ROOT, "local", "test-port.port")
    if not os.path.isfile(port_path):
        os.makedirs(os.path.dirname(port_path), exist_ok=True)
        with zipfile.ZipFile(PRIVATE) as z, z.open("holygrail/holygrail.port") as src, \
                open(port_path, "wb") as dst:
            shutil.copyfileobj(src, dst)
    port_hash = hashlib.sha256()
    with open(port_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            port_hash.update(chunk)
    with zipfile.ZipFile(port_path) as inner:
        droid_blob = inner.read("assets/game.droid")
        libyoyo_blob = inner.read("lib/arm64-v8a/libyoyo.so")
        options_blob = inner.read("assets/options.ini")
        splash_blob = inner.read("assets/splash.png")
    assert manifest["runner_sha256"] == runner, "runner hash mismatch"
    assert manifest["port_sha256"] == port_hash.hexdigest(), \
        "port archive hash mismatch"
    assert manifest["game_droid_sha256"] == hashlib.sha256(droid_blob).hexdigest(), \
        "game.droid hash mismatch"
    assert manifest["libyoyo_sha256"] == hashlib.sha256(libyoyo_blob).hexdigest(), \
        "libyoyo hash mismatch"
    assert manifest["video_plugin_sha256"] == plugin, "video plugin hash mismatch"
    assert manifest["guest_libs"] == guest_hashes, "guest library hash mismatch"
    assert manifest["options_ini_sha256"] == hashlib.sha256(options_blob).hexdigest(), \
        "options.ini hash mismatch"
    assert manifest.get("splash_sha256") == hashlib.sha256(splash_blob).hexdigest(), \
        "splash hash mismatch"
    assert manifest["game_droid_size"] > 1000000
    return "manifest matches packaged runner, port, data and libyoyo"


def test_pvr_headers():
    tex_dir = os.path.join(STAGE, "holygrail", "saves", "textures")
    if not os.path.isdir(tex_dir):
        return "skipped (no staged textures)"
    import struct
    files = sorted(os.listdir(tex_dir))
    assert len(files) == 25, "expected 25 pages, got %d" % len(files)
    for name in files:
        with open(os.path.join(tex_dir, name), "rb") as f:
            head = f.read(52)
        version, flags, fmt = struct.unpack("<IIQ", head[:16])
        height, width = struct.unpack("<II", head[24:32])
        assert version == 0x03525650, name
        assert fmt in (0x1B, 0x1D, 0x1F), "%s is not ASTC (0x%x)" % (name, fmt)
        assert width >= 64 and height >= 64, name
    return "25 ASTC PVR files"


def test_public_zip():
    if not os.path.isfile(PUBLIC):
        return "skipped (no public archive)"
    with zipfile.ZipFile(PUBLIC) as z:
        names = z.namelist()
        assert z.testzip() is None
        assert not [n for n in names if "\\" in n], "public ZIP uses non-portable backslash paths"
        required = {"HOLY GRAIL for DUMMIES.sh", "port.json", "gameinfo.xml",
                    "holygrail/gmloader.json", "holygrail/holygrail.gptk",
                    "holygrail/INSTALL.txt", "holygrail/options.ini",
                    "holygrail/licenses/LICENSE.port-scripts.txt"}
        assert required <= set(names), "missing: %s" % sorted(required - set(names))
        assert set(names) == required, "public ZIP has files outside the allowlist"
        for info in z.infolist():
            assert info.file_size <= 2 * 1024 * 1024, "%s too large" % info.filename
            assert not info.filename.lower().endswith(
                (".exe", ".dll", ".so", ".aarch64", ".port", ".apk")), info.filename
    return "%d files, no binaries or game data" % len(names)


def test_docs():
    for rel in ("README.md", "README.ru.md", "tests/test-report.md",
                 "scripts/build_port_release.py",
                 "scripts/build_utmt_arm64.sh",
                 "docs/compatibility.md", "docs/legal.md", "docs/BUILDING.md",
                 "docs/BUILDING.ru.md", "docs/INSTALL.md", "docs/INSTALL.ru.md",
                 "docs/PUBLISHING.md",
                 "patches/README.md", "patches/COPYING.GPL-2.0"):
        path = os.path.join(ROOT, rel)
        assert os.path.isfile(path), "missing %s" % rel
        assert len(read(path)) > 400, "%s is too short" % rel
    return "EN/RU README, build/install guides, report, compatibility and legal docs present"


def main():
    tests = [
        ("launcher syntax", test_launcher_syntax),
        ("json", test_json),
        ("xml", test_xml),
        ("line endings", test_line_endings),
        ("no binaries in source", test_no_binaries_in_source),
        ("gptk", test_gptk),
        ("display letterbox mask", test_display_letterbox_mask),
        ("private zip", test_private_zip),
        ("port archive", test_port_archive),
        ("absolute zip writer", test_absolute_zip_writer),
        ("installable PortMaster package", test_installable_port_package),
        ("on-device first-run setup", test_on_device_first_run_setup),
        ("portable music mode", test_portable_music_build_mode),
        ("splash reproducibility", test_splash_reproducible),
        ("manifest", test_manifest_hashes),
        ("pvr headers", test_pvr_headers),
        ("public zip", test_public_zip),
        ("docs", test_docs),
    ]
    for name, fn in tests:
        check(name, fn)

    tmp_port = os.path.join(ROOT, "local", "test-port.port")
    if os.path.exists(tmp_port):
        os.remove(tmp_port)

    width = max(len(n) for _, n, _ in results)
    failed = 0
    for ok, name, detail in results:
        print(("PASS  " if ok else "FAIL  ") + name.ljust(width) + "  " + detail)
        failed += 0 if ok else 1
    print("\n%d/%d checks passed" % (len(results) - failed, len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
