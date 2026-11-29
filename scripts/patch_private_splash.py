#!/usr/bin/env python3
"""Add/update the custom loader splash in an already-built private package.

This is a migration helper for packages made before build_private.py bundled
assets/splash.png. It only accepts the owner's private archive and never
extracts or publishes game content.
"""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
import zipfile

import make_splash


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def copy_member(src_zip, dst_zip, info):
    with src_zip.open(info, "r") as src, dst_zip.open(
            info, "w", force_zip64=True) as dst:
        shutil.copyfileobj(src, dst)


def patch(input_path, output_path, splash_path):
    input_path = os.path.abspath(input_path)
    output_path = os.path.abspath(output_path)
    with tempfile.TemporaryDirectory(prefix="grail-splash-") as td:
        if splash_path is None:
            splash_path = os.path.join(td, "splash.png")
            make_splash.generate(splash_path)
        else:
            splash_path = os.path.abspath(splash_path)
        splash_hash = sha256_file(splash_path)
        splash_size = os.path.getsize(splash_path)
        inner_path = os.path.join(td, "holygrail.port")

        with zipfile.ZipFile(input_path, "r") as outer:
            if "holygrail/holygrail.port" not in outer.namelist():
                raise ValueError("Input is not a HOLY GRAIL private package")
            manifest = json.loads(outer.read("holygrail/PRIVATE-MANIFEST.json"))
            if not isinstance(manifest, dict) or manifest.get("private") is not True:
                raise ValueError("Refusing to patch an archive not marked private")
            with outer.open("holygrail/holygrail.port") as src, open(inner_path, "wb") as dst:
                shutil.copyfileobj(src, dst)

        patched_inner = os.path.join(td, "holygrail.patched.port")
        with zipfile.ZipFile(inner_path, "r") as src_zip, \
                zipfile.ZipFile(patched_inner, "w", zipfile.ZIP_STORED,
                                allowZip64=True) as dst_zip:
            if src_zip.testzip() is not None:
                raise ValueError("Input .port archive failed CRC validation")
            for info in src_zip.infolist():
                if info.filename != "assets/splash.png":
                    copy_member(src_zip, dst_zip, info)
            splash_info = zipfile.ZipInfo("assets/splash.png", (1980, 1, 1, 0, 0, 0))
            splash_info.compress_type = zipfile.ZIP_STORED
            splash_info.external_attr = 0o644 << 16
            with open(splash_path, "rb") as src, dst_zip.open(
                    splash_info, "w", force_zip64=True) as dst:
                shutil.copyfileobj(src, dst)

        with zipfile.ZipFile(patched_inner, "r") as check:
            if check.testzip() is not None:
                raise ValueError("Patched .port failed CRC validation")
            if check.namelist().count("assets/splash.png") != 1:
                raise ValueError("Expected exactly one splash asset")
            if check.read("assets/splash.png")[:8] != b"\x89PNG\r\n\x1a\n":
                raise ValueError("Splash asset is not a PNG")

        manifest["port_sha256"] = sha256_file(patched_inner)
        manifest["port_size"] = os.path.getsize(patched_inner)
        manifest["splash_sha256"] = splash_hash
        manifest["splash_size"] = splash_size

        out_dir = os.path.dirname(output_path)
        os.makedirs(out_dir, exist_ok=True)
        fd, tmp_output = tempfile.mkstemp(prefix=".grail-private-", suffix=".zip",
                                          dir=out_dir)
        os.close(fd)
        try:
            with zipfile.ZipFile(input_path, "r") as src_zip, \
                    zipfile.ZipFile(tmp_output, "w", zipfile.ZIP_DEFLATED,
                                    allowZip64=True, compresslevel=1) as dst_zip:
                for info in src_zip.infolist():
                    if info.filename in ("holygrail/holygrail.port",
                                         "holygrail/PRIVATE-MANIFEST.json"):
                        continue
                    copy_member(src_zip, dst_zip, info)
                dst_zip.write(patched_inner, "holygrail/holygrail.port")
                dst_zip.writestr("holygrail/PRIVATE-MANIFEST.json",
                                 json.dumps(manifest, indent=2).encode("utf-8"),
                                 compress_type=zipfile.ZIP_DEFLATED)

            with zipfile.ZipFile(tmp_output, "r") as check:
                if check.testzip() is not None:
                    raise ValueError("Output private ZIP failed CRC validation")
                with check.open("holygrail/holygrail.port") as port_file:
                    with zipfile.ZipFile(port_file) as inner_check:
                        if inner_check.testzip() is not None:
                            raise ValueError("Output .port failed CRC validation")
                        if "assets/splash.png" not in inner_check.namelist():
                            raise ValueError("Output is missing assets/splash.png")
            os.replace(tmp_output, output_path)
        finally:
            if os.path.exists(tmp_output):
                os.remove(tmp_output)

    print("Updated private package:", output_path)
    print("splash_sha256:", splash_hash)
    print("port_sha256:", manifest["port_sha256"])
    print("package_sha256:", sha256_file(output_path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="existing private package ZIP")
    parser.add_argument("output", help="new/updated private package ZIP")
    parser.add_argument("--splash", help="use a supplied PNG; default generates the project splash")
    args = parser.parse_args()
    patch(args.input, args.output, args.splash)


if __name__ == "__main__":
    main()
