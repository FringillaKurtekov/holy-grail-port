#!/usr/bin/env python3
"""Generate an original 640x480 loader splash for the private port package.

This intentionally uses only the Python standard library: the splash is a
small custom pixel-art title card, not an extracted game asset.
"""
import argparse
import math
import os
import random
import struct
import zlib

WIDTH, HEIGHT = 640, 480

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
}


class Canvas:
    def __init__(self):
        self.pixels = bytearray(WIDTH * HEIGHT * 4)
        for y in range(HEIGHT):
            t = y / (HEIGHT - 1)
            for x in range(WIDTH):
                glow = max(0.0, 1.0 - math.sqrt(((x - 320) / 390) ** 2 +
                                               ((y - 220) / 330) ** 2))
                r = int(8 + 17 * t + 18 * glow)
                g = int(9 + 4 * t + 4 * glow)
                b = int(28 + 21 * t + 28 * glow)
                self.set(x, y, (r, g, b, 255))

    def set(self, x, y, color):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            i = (y * WIDTH + x) * 4
            self.pixels[i:i + 4] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(max(0, y), min(HEIGHT, y + h)):
            start = (yy * WIDTH + max(0, x)) * 4
            end = (yy * WIDTH + min(WIDTH, x + w)) * 4
            self.pixels[start:end] = bytes(color) * max(0, (end - start) // 4)

    def line(self, x0, y0, x1, y1, color, thickness=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0 - thickness // 2, y0 - thickness // 2,
                      thickness, thickness, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, radius, color, filled=False):
        r2 = radius * radius
        inner = max(0, radius - 1) ** 2
        for y in range(max(0, cy - radius), min(HEIGHT, cy + radius + 1)):
            for x in range(max(0, cx - radius), min(WIDTH, cx + radius + 1)):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if d <= r2 and (filled or d >= inner):
                    self.set(x, y, color)

    def text(self, text, y, scale, color, shadow=(7, 5, 20, 255)):
        width = (len(text) * 6 - 1) * scale
        x0 = (WIDTH - width) // 2
        self._text(text, x0 + 2, y + 3, scale, shadow)
        self._text(text, x0, y, scale, color)

    def _text(self, text, x0, y0, scale, color):
        for index, char in enumerate(text):
            glyph = FONT.get(char)
            if glyph is None:
                continue
            x = x0 + index * 6 * scale
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.rect(x + col * scale, y0 + row * scale,
                                  scale, scale, color)


def png_chunk(kind, payload):
    block = kind + payload
    return struct.pack(">I", len(payload)) + block + struct.pack(">I", zlib.crc32(block) & 0xffffffff)


def generate(output):
    c = Canvas()
    random.seed(4435720)

    # Sparse stars and tiny diamond glints; keep the title area uncluttered.
    for _ in range(70):
        x, y = random.randrange(35, WIDTH - 35), random.randrange(35, HEIGHT - 35)
        if 110 < y < 320 and 100 < x < 540:
            continue
        color = (95, 115, 173, 255) if random.randrange(3) else (225, 177, 91, 255)
        c.set(x, y, color)
        if random.randrange(5) == 0:
            c.rect(x - 2, y, 5, 1, color)
            c.rect(x, y - 2, 1, 5, color)

    gold = (232, 184, 92, 255)
    pale_gold = (255, 222, 145, 255)
    violet = (154, 142, 216, 255)
    cyan = (106, 205, 224, 255)

    # Fine double frame with clipped pixel-art corners.
    c.line(34, 35, 605, 35, (73, 65, 112, 255))
    c.line(34, 444, 605, 444, (73, 65, 112, 255))
    c.line(34, 35, 34, 72, (73, 65, 112, 255))
    c.line(605, 35, 605, 72, (73, 65, 112, 255))
    c.line(34, 407, 34, 444, (73, 65, 112, 255))
    c.line(605, 407, 605, 444, (73, 65, 112, 255))
    for x in (34, 605):
        for y in (35, 444):
            c.circle(x, y, 3, gold, True)

    # Original stylized grail icon with a soft halo.
    c.circle(320, 91, 42, (54, 50, 102, 255))
    c.circle(320, 91, 38, (28, 23, 62, 255))
    c.line(300, 67, 304, 88, gold, 3)
    c.line(304, 88, 314, 96, gold, 3)
    c.line(340, 67, 336, 88, gold, 3)
    c.line(336, 88, 326, 96, gold, 3)
    c.line(300, 67, 340, 67, pale_gold, 3)
    c.line(314, 96, 326, 96, pale_gold, 3)
    c.line(320, 96, 320, 111, gold, 3)
    c.line(309, 112, 331, 112, pale_gold, 3)
    c.line(304, 118, 336, 118, gold, 4)
    c.circle(320, 78, 4, cyan, True)

    c.text("HOLY GRAIL", 153, 8, pale_gold, (66, 37, 73, 255))
    c.line(151, 220, 489, 220, gold, 2)
    c.circle(145, 220, 3, cyan, True)
    c.circle(495, 220, 3, cyan, True)
    c.text("FOR DUMMIES", 238, 5, (231, 223, 255, 255), (58, 43, 91, 255))

    c.line(194, 299, 446, 299, (93, 78, 139, 255))
    c.text("PORTMASTER EDITION", 317, 2, cyan, (15, 23, 52, 255))
    c.text("PLEASE WAIT", 360, 3, pale_gold, (41, 29, 59, 255))
    c.text("RG40XX H", 417, 2, violet, (15, 19, 44, 255))

    raw = bytearray()
    stride = WIDTH * 4
    for y in range(HEIGHT):
        raw.append(0)  # PNG filter: None
        raw.extend(c.pixels[y * stride:(y + 1) * stride])
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 6, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header) +
            png_chunk(b"IDAT", zlib.compress(raw, 9)) + png_chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "wb") as f:
        f.write(data)
    print("Generated %dx%d loader splash: %s (%d bytes)" %
          (WIDTH, HEIGHT, output, len(data)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="PNG output path")
    generate(parser.parse_args().output)


if __name__ == "__main__":
    main()
