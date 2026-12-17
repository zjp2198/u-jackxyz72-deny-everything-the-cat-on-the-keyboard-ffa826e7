#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard entry.

Draws one 1024x1024 picture with the standard library only: a
huge orange cat sitting on a foreground keyboard, one paw planted
flat on the keys, the other raised palm-out in denial, wide
innocent sideways eyes -- while the glowing monitor behind it
shows gibberish with IT WASNT ME typed into the middle of it by
the very paw doing the denying. Deterministic, no assets.
"""
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2  # supersample, box-downsampled for smooth edges
IW, IH = W * SS, H * SS
buf = bytearray(IW * IH * 3)

INK = (62, 34, 14)
ORANGE = (255, 166, 52)
ORANGE_D = (222, 112, 24)
CREAM = (255, 244, 222)
PINK = (248, 140, 156)
WHITE = (255, 255, 255)


def span(y, x0, x1, c):
    # Fill every supersampled row of this logical row, or the
    # box downsample averages in untouched black rows.
    y0 = int(round(y * SS))
    x0 = max(0, int(round(x0 * SS)))
    x1 = min(IW - 1, int(round(x1 * SS)))
    if x1 < x0:
        return
    row = bytes(c) * (x1 - x0 + 1)
    for yy in range(y0, y0 + SS):
        if 0 <= yy < IH:
            i = (yy * IW + x0) * 3
            buf[i:i + len(row)] = row


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0), int(y1) + 1):
        span(y, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * (1 - t * t) ** 0.5
        span(yy, cx - dx, cx + dx, c)


def polygon(pts, c):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            span(yy, a, b, c)


def line(x0, y0, x1, y1, w, c):
    steps = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) / 3))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, w / 2, c)


def polyline(pts, w, c):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], w, c)


def outlined_ellipse(cx, cy, rx, ry, fill, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, fill)


FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    ";": "00000 00110 00110 00000 00110 00110 01000",
    ",": "00000 00000 00000 00000 00110 00110 01000",
    ".": "00000 00000 00000 00000 00000 00110 00110",
    "/": "00001 00010 00010 00100 01000 01000 10000",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(x, y, s, scale, c):
    for ch in s:
        glyph = FONT[ch].split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale - 1,
                         y + (gy + 1) * scale - 1, c)
        x += 6 * scale


def draw():
    # Room: dark teal, lighter pool of screen glow top right.
    for y in range(H):
        t = y / H
        span(y, 0, W - 1, (int(30 - 12 * t), int(82 - 30 * t),
                           int(96 - 34 * t)))
    ellipse(790, 250, 420, 320, (48, 120, 122))
    ellipse(790, 250, 320, 240, (66, 146, 140))

    # Monitor top right, clear of the cat: gibberish lines with
    # the denial typed big into the middle of them.
    rect(548, 42, 990, 462, INK)
    rect(562, 56, 976, 448, (232, 250, 214))
    rect(735, 462, 809, 512, INK)          # stand
    rect(665, 510, 879, 530, INK)
    green = (24, 96, 44)
    text(678, 82, "ASDFJKL;AS", 4, green)
    text(678, 126, "QWERTYUIOP", 4, green)
    text(678, 182, "WASNT", 9, (190, 30, 42))
    text(678, 262, "ME!", 9, (190, 30, 42))
    text(678, 352, "ZXCVBNM,./", 4, green)
    text(678, 396, ";;;;LLLLKK", 4, green)
    rect(928, 396, 952, 424, green)        # cursor block

    # Body (keyboard is drawn over its base, in the foreground).
    outlined_ellipse(360, 760, 300, 225, ORANGE, 8)
    ellipse(360, 810, 185, 145, CREAM)

    # Ears (cat shifted left so the screen text stays clear).
    for sgn in (-1, 1):
        cx = 360 + sgn * 205
        polygon([(cx - 95, 300), (cx + sgn * 30, 95),
                 (cx + 105, 265)], INK)
        polygon([(cx - 78, 288), (cx + sgn * 26, 122),
                 (cx + 86, 258)], ORANGE)
        polygon([(cx - 42, 272), (cx + sgn * 20, 165),
                 (cx + 50, 250)], PINK)

    # Head.
    outlined_ellipse(360, 445, 300, 262, ORANGE, 8)
    for dx in (-90, 0, 90):                # forehead stripes
        line(360 + dx, 205, 360 + dx, 268, 26, ORANGE_D)
    for sgn in (-1, 1):                    # cheek stripes
        line(360 + sgn * 262, 470, 360 + sgn * 200, 490, 22,
             ORANGE_D)
        line(360 + sgn * 252, 535, 360 + sgn * 195, 545, 22,
             ORANGE_D)

    # Muzzle, nose, pressed-flat denying mouth.
    ellipse(360, 575, 158, 100, CREAM)
    polygon([(328, 528), (392, 528), (360, 566)], (232, 84, 104))
    polyline([(360, 566), (360, 592)], 8, INK)
    polyline([(305, 612), (360, 598), (415, 612)], 10, INK)

    # Huge innocent eyes, pupils slid up and away from screen.
    for cx in (242, 478):
        outlined_ellipse(cx, 420, 74, 92, WHITE, 7)
        ellipse(cx - 36, 382, 36, 48, (32, 24, 20))
        ellipse(cx - 49, 360, 14, 18, WHITE)
        ellipse(cx - 24, 404, 7, 9, WHITE)
        # Raised brow, high and arched.
        polyline([(cx - 72, 288), (cx - 20, 256), (cx + 48, 278)],
                 15, INK)
    ellipse(175, 545, 52, 30, (252, 182, 152))   # blush
    ellipse(545, 545, 52, 30, (252, 182, 152))

    # Whiskers.
    for sgn in (-1, 1):
        for dy, tilt in ((-28, -18), (0, 0), (28, 20)):
            line(360 + sgn * 130, 560 + dy,
                 360 + sgn * 320, 560 + dy + tilt, 7, WHITE)

    # Raised paw, palm out: "stop -- wasn't me."
    line(590, 720, 730, 565, 92, INK)
    line(590, 720, 730, 565, 74, ORANGE)
    outlined_ellipse(752, 512, 82, 96, CREAM, 8)
    ellipse(752, 542, 40, 34, PINK)              # main pad
    for dx, dy in ((-52, 459), (-18, 439), (18, 439), (52, 459)):
        ellipse(752 + dx, dy, 17, 23, PINK)      # toe beans

    # Keyboard in the foreground, cat sitting on it: bold
    # trapezoid across the bottom with chunky keys.
    polygon([(96, 786), (928, 786), (1004, 1024), (20, 1024)], INK)
    polygon([(114, 800), (910, 800), (980, 1024), (44, 1024)],
            (56, 70, 92))
    rows = [(820, 36), (872, 44), (934, 54)]
    for ri, (ry, kh) in enumerate(rows):
        inset = 132 - ri * 28
        kw = (1024 - 2 * inset) / 10
        for ki in range(10):
            kx = inset + ki * kw
            pressed = (ri == 1 and ki in (3, 4)) or \
                      (ri == 0 and ki == 8)
            rect(kx + 5, ry, kx + kw - 5, ry + kh,
                 (248, 128, 84) if pressed else (214, 226, 238))
    rect(300, 968, 690, 1020, (214, 226, 238))   # spacebar

    # Tail curling over the keys, tip resting on Enter (right).
    polyline([(640, 830), (800, 855), (892, 895)], 48, INK)
    polyline([(640, 830), (800, 855), (892, 895)], 36, ORANGE)
    line(812, 858, 838, 872, 38, ORANGE_D)
    ellipse(902, 900, 34, 26, ORANGE)

    # Planted paw flat on the keys, toes spread, keys pressed.
    line(275, 790, 400, 900, 96, INK)
    line(275, 790, 400, 900, 78, ORANGE)
    outlined_ellipse(432, 928, 108, 62, CREAM, 8)
    for dx in (-66, -22, 22, 66):
        line(432 + dx, 898, 432 + dx, 938, 9, INK)
    # Other foot resting on the keys at left.
    outlined_ellipse(192, 945, 88, 52, CREAM, 8)
    for dx in (-44, 0, 44):
        line(192 + dx, 920, 192 + dx, 954, 9, INK)


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * IW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            n = SS * SS
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    # Gate self-check: 1024x1024 PNG, at most 1 MiB.
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (1024, 1024)
    assert len(data) <= 1048576
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
