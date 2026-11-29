#!/usr/bin/env python3
"""Compile a regression harness from an external GMLoaderNext checkout.

Uses its actual AAsset functions and libzip, not a model of the implementation.
Native: --cxx g++ (requires libzip headers/library).
Cross: --cxx <cross-g++> --libzip-objects <loader>/build/aarch64-linux-gnu/libzip
Copy OUTPUT and OUTPUT.zip to the target and run: OUTPUT OUTPUT.zip
"""
import argparse
from pathlib import Path
import re
import subprocess
import zipfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path, help="GMLoaderNext source root")
    ap.add_argument("--cxx", default="g++")
    ap.add_argument("--libzip-objects", type=Path)
    ap.add_argument("--source-file", type=Path, help="override shim for before/after tests")
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    source = (args.source_file or args.source / "thunks/zlib/zlib.cpp").read_text()
    source = source.split("DynLibFunction symtable_zlib[]")[0]
    source = re.sub(r'^#include "[^"]+"\n', '', source, flags=re.M)
    prelude = '''#include <string>
#include <cstdarg>
#define ABI_ATTR
static struct { std::string apk_path; } gmloader_config;
static void fatal_error(const char *fmt, ...) {
    va_list ap; va_start(ap, fmt); vfprintf(stderr, fmt, ap); va_end(ap);
}
#define warning fatal_error
'''
    # stdio must precede the logging stub.
    cpp = args.output.with_suffix(".cpp")
    cpp.write_text('#include <stdio.h>\n' + prelude + source + '\n' +
                   Path(__file__).with_name("aasset_streams.cpp").read_text())
    cmd = [args.cxx, "-std=c++17", "-O2", "-pthread", "-static-libstdc++",
           str(cpp), "-o", str(args.output)]
    if args.libzip_objects:
        cmd += ["-I" + str(args.source / "3rdparty/libzip/lib")]
        cmd += [str(p) for p in sorted(args.libzip_objects.glob("*.o"))]
        cmd += ["-lz"]
    else:
        cmd += ["-lzip", "-lz"]
    subprocess.run(cmd, check=True)
    with zipfile.ZipFile(str(args.output) + ".zip", "w", zipfile.ZIP_STORED) as z:
        for entry in range(4):
            z.writestr("assets/stream%d" % entry, bytes(
                (pos * 37 + (pos >> 8) * 13 + entry * 71) & 255
                for pos in range(65536)))
        z.writestr("saves/data/music/portable.ogg", bytes(
            (pos * 19 + 7) & 255 for pos in range(1024)))
    print("Built", args.output, "and fixture ZIP")


if __name__ == "__main__":
    main()
