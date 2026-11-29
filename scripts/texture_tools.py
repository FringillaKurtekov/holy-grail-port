#!/usr/bin/env python3
"""Helper for externalising GameMaker texture pages as ASTC 4x4 PVR files.

Used by build_private.py; can also be run directly:

  python3 scripts/texture_tools.py pvr --png-dir <dir> --out-dir <dir> --astcenc <bin>
  python3 scripts/texture_tools.py stubs --out-dir <dir> --count 25
"""
import argparse
import os
import struct
import subprocess
import sys
import tempfile
import zlib

PVR_MAGIC = 0x03525650
PVR_FORMAT_ASTC = {"4x4": 0x1B, "5x5": 0x1D, "6x6": 0x1F}


def png_chunk(kind, payload):
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_stub(path, index):
    """2x1 RGBA PNG: first pixel 0xFFBEADDE, second pixel carries the page id."""
    raw = bytes([0, 0xDE, 0xAD, 0xBE, 0xFF,
                 (index & 0xFF), ((index >> 8) & 0xFF), ((index >> 16) & 0xFF), 0xFF])
    ihdr = struct.pack(">IIBBBBB", 2, 1, 8, 6, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) +
            png_chunk(b"IDAT", zlib.compress(raw, 9)) + png_chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)


def read_astc_payload(path):
    """Strip astcenc's 16-byte image header (magic, block x/y/z, dims)."""
    with open(path, "rb") as f:
        blob = f.read()
    if len(blob) < 16 or blob[:4] != b"\x13\xab\xa1\x5c":
        raise ValueError("Unexpected ASTC file: %s" % path)
    return blob[16:]


def write_pvr(path, width, height, payload, block="4x4"):
    if block not in PVR_FORMAT_ASTC:
        raise ValueError("Unsupported ASTC block size: %s" % block)
    header = struct.pack("<IIQIIIIIIIII",
                         PVR_MAGIC, 0, PVR_FORMAT_ASTC[block], 0, 0,
                         height, width, 1, 1, 1, 1, 0)
    assert len(header) == 52, len(header)
    with open(path, "wb") as f:
        f.write(header)
        f.write(payload)


def cmd_pvr(args):
    pngs = sorted((n for n in os.listdir(args.png_dir) if n.endswith(".png")),
                  key=lambda n: int(n[:-4]))
    if not pngs:
        sys.exit("No PNG pages in %s" % args.png_dir)
    os.makedirs(args.out_dir, exist_ok=True)
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name in pngs:
            index = int(name[:-4])
            src = os.path.join(args.png_dir, name)
            dst = os.path.join(tmp, "%d.astc" % index)
            cmd = [args.astcenc, "-cl", src, dst, args.block, args.quality, "-silent"]
            subprocess.run(cmd, check=True)
            payload = read_astc_payload(dst)
            with open(src, "rb") as f:
                head = f.read(24)
            width, height = struct.unpack(">II", head[16:24])
            out = os.path.join(args.out_dir, "%d.pvr" % index)
            write_pvr(out, width, height, payload, args.block)
            total += len(payload)
            print("%d: %dx%d -> %d bytes ASTC" % (index, width, height, len(payload)))
    print("texture payload total: %.1f MiB" % (total / 1048576.0))


def cmd_stubs(args):
    os.makedirs(args.out_dir, exist_ok=True)
    for index in range(args.count):
        write_stub(os.path.join(args.out_dir, "%d.png" % index), index)
    print("wrote %d stubs to %s" % (args.count, args.out_dir))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pvr")
    p.add_argument("--png-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--astcenc", required=True)
    p.add_argument("--block", default="4x4", choices=sorted(PVR_FORMAT_ASTC))
    p.add_argument("--quality", default="-medium")
    p.set_defaults(func=cmd_pvr)
    s = sub.add_parser("stubs")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--count", type=int, required=True)
    s.set_defaults(func=cmd_stubs)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
