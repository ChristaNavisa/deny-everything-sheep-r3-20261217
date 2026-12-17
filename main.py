"""Editorial cartoon: a proud retriever, a burst sofa cushion, and sheep.

Pure standard library. Draws one 1024x1024 PNG to /output/entry.png
(falls back to ./entry.png when /output is not writable).
"""
import math
import os
import struct
import zlib

W = H = 1024
INK = (38, 34, 48)
WALL = (247, 233, 206)
FLOOR = (196, 141, 92)
FLOOR_LINE = (168, 116, 72)
TEAL = (24, 116, 120)
TEAL_DARK = (16, 88, 94)
TEAL_LIGHT = (44, 146, 148)
LINING = (214, 96, 58)
CRATER = (52, 44, 66)
GOLD = (232, 164, 66)
GOLD_DARK = (190, 118, 40)
CREAM = (252, 240, 214)
WHITE = (255, 253, 248)
RED = (204, 48, 52)
PINK = (240, 150, 140)

px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        base = y * W * 3
        for x in range(max(0, x0), min(W, x1)):
            i = base + x * 3
            px[i:i + 3] = bytes(c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(int(cx - dx), y, int(cx + dx) + 1, y + 1, c)


def outlined_ellipse(cx, cy, rx, ry, c, w=7):
    ellipse(cx, cy, rx + w, ry + w, INK)
    ellipse(cx, cy, rx, ry, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def thick_line(x0, y0, x1, y1, w, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for s in range(steps + 1):
        t = s / steps
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), w, c)


def polygon(points, c, outline=0):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(int(nodes[i]), y, int(nodes[i + 1]) + 1, y + 1, c)
    if outline:
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            thick_line(x0, y0, x1, y1, outline, INK)


def rounded_rect(x0, y0, x1, y1, r, c, outline=0):
    if outline:
        rounded_rect(x0 - outline, y0 - outline, x1 + outline, y1 + outline,
                     r + outline, INK)
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = 60
    prev = None
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        p = (int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def text(s, cx, y, scale, c):
    width = len(s) * 6 * scale - scale
    x = cx - width // 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale, y + (row + 1) * scale, c)
        x += 6 * scale


def sheep(cx, cy, s, flip=1, legs=True):
    """One cushion-fluff sheep: cloud body, dark face, ears, stick legs."""
    if legs:
        for dx in (-38, -14, 22, 44):
            thick_line(int(cx + dx * s), int(cy + 34 * s),
                       int(cx + dx * s), int(cy + 78 * s), max(3, int(5 * s)), INK)
    bumps = [(-52, 6, 34), (-26, -22, 40), (8, -30, 44), (40, -16, 38),
             (56, 12, 30), (24, 22, 38), (-18, 26, 40), (-48, 26, 30)]
    for dx, dy, r in bumps:
        circle(int(cx + dx * s), int(cy + dy * s), int(r * s) + 6, INK)
    for dx, dy, r in bumps:
        circle(int(cx + dx * s), int(cy + dy * s), int(r * s), WHITE)
    fx = int(cx + flip * 58 * s)
    fy = int(cy - 6 * s)
    ellipse(fx - int(flip * 30 * s), fy - int(12 * s), int(13 * s), int(8 * s), INK)
    ellipse(fx + int(flip * 30 * s), fy - int(12 * s), int(13 * s), int(8 * s), INK)
    outlined_ellipse(fx, fy, int(27 * s), int(34 * s), INK, 0)
    circle(fx - int(flip * 8 * s), fy - int(8 * s), max(3, int(6 * s)), WHITE)
    circle(fx + int(flip * 12 * s), fy - int(8 * s), max(3, int(6 * s)), WHITE)
    circle(fx - int(flip * 10 * s), fy - int(8 * s), max(2, int(3 * s)), INK)
    circle(fx + int(flip * 10 * s), fy - int(8 * s), max(2, int(3 * s)), INK)
    arc(fx, fy + int(8 * s), int(11 * s), int(8 * s), 0.3, 2.6,
        max(2, int(3 * s)), WHITE)
    circle(int(cx - flip * 6 * s), int(cy - 52 * s), int(17 * s), WHITE)


def draw():
    rect(0, 0, W, H, WALL)
    # picture frame, knocked crooked by the blast
    polygon([(120, 70), (330, 46), (348, 196), (138, 220)], TEAL_DARK, 6)
    polygon([(142, 92), (312, 72), (326, 176), (156, 196)], CREAM)
    circle(235, 128, 34, GOLD)
    polygon([(156, 196), (230, 128), (280, 168), (326, 176)], TEAL_LIGHT)
    # floor
    rect(0, 812, W, 924, FLOOR)
    for y in (848, 884):
        rect(0, y, W, y + 5, FLOOR_LINE)
    thick_line(0, 812, W, 812, 5, INK)

    # sofa back and cushions
    rounded_rect(96, 292, 928, 660, 46, TEAL, 8)
    for x0 in (126, 382, 638):
        rounded_rect(x0, 322, x0 + 236, 610, 34, TEAL_LIGHT, 6)
    # seat base
    rounded_rect(96, 606, 928, 812, 30, TEAL_DARK, 8)
    rounded_rect(150, 626, 380, 742, 26, TEAL, 6)
    rounded_rect(644, 626, 874, 742, 26, TEAL, 6)
    # arms
    rounded_rect(52, 470, 196, 812, 52, TEAL, 8)
    rounded_rect(828, 470, 972, 812, 52, TEAL, 8)
    ellipse(124, 500, 66, 40, TEAL_LIGHT)
    ellipse(900, 500, 66, 40, TEAL_LIGHT)
    for x in (150, 838):
        rect(x, 812, x + 34, 852, INK)

    # exploded centre cushion: dark crater, torn lining flaps, burst seam
    outlined_ellipse(512, 706, 312, 104, CRATER, 8)
    outlined_ellipse(512, 700, 268, 80, LINING, 0)
    outlined_ellipse(512, 706, 214, 58, CRATER, 0)
    for pts in ([(252, 660), (158, 592), (300, 724)],
                [(772, 660), (868, 590), (724, 724)],
                [(372, 782), (306, 856), (470, 796)],
                [(652, 782), (720, 858), (556, 796)]):
        polygon(pts, LINING, 6)
    # burst seam zigzagging across the seat front
    seam = [(196, 768), (268, 736), (340, 772), (412, 738), (512, 776),
            (612, 738), (684, 772), (756, 736), (828, 768)]
    for (x0, y0), (x1, y1) in zip(seam, seam[1:]):
        thick_line(x0, y0, x1, y1, 6, INK)
        thick_line(x0, y0 - 9, x1, y1 - 9, 3, CREAM)
    for x, y in ((318, 640), (706, 636), (420, 786), (612, 786)):
        thick_line(x, y, x + 26, y + 14, 4, CREAM)
        thick_line(x + 26, y + 14, x + 48, y - 4, 4, CREAM)

    # loose fluff drifts spilling out of the crater, either side
    for cx, cy in ((348, 738), (676, 738)):
        for dx, dy, r in ((-56, 10, 34), (-18, -16, 42), (26, -10, 38),
                          (58, 14, 30), (0, 20, 40)):
            circle(cx + dx, cy + dy, r + 6, INK)
        for dx, dy, r in ((-56, 10, 34), (-18, -16, 42), (26, -10, 38),
                          (58, 14, 30), (0, 20, 40)):
            circle(cx + dx, cy + dy, r, WHITE)

    # sheep on the seat, flanking the shepherd
    sheep(258, 648, 0.92, flip=-1, legs=False)
    sheep(768, 648, 0.92, flip=1, legs=False)

    # ---- the retriever, sitting proudly in the crater ----
    # tail thumping the wreckage
    arc(660, 742, 120, 62, -0.4, 1.5, 26, GOLD_DARK)
    arc(660, 742, 120, 62, -0.4, 1.5, 17, GOLD)
    # haunches and chest
    outlined_ellipse(512, 726, 178, 118, GOLD, 8)
    outlined_ellipse(512, 592, 138, 152, GOLD, 8)
    outlined_ellipse(512, 624, 88, 116, CREAM, 0)
    # front legs and paws
    for x in (438, 552):
        rounded_rect(x, 648, x + 52, 806, 24, GOLD, 7)
        outlined_ellipse(x + 26, 812, 42, 24, CREAM, 6)
        thick_line(x + 12, 800, x + 12, 820, 4, INK)
        thick_line(x + 40, 800, x + 40, 820, 4, INK)
    # shepherd crook held in the right paw
    thick_line(652, 792, 724, 330, 11, (120, 76, 40))
    arc(688, 318, 40, 44, -1.7, 1.9, 11, (120, 76, 40))
    outlined_ellipse(672, 648, 38, 30, GOLD, 6)
    thick_line(656, 632, 656, 662, 4, INK)
    thick_line(682, 630, 682, 664, 4, INK)
    # ears first, then the great calm head
    outlined_ellipse(378, 448, 58, 118, GOLD_DARK, 8)
    outlined_ellipse(646, 448, 58, 118, GOLD_DARK, 8)
    outlined_ellipse(512, 408, 152, 138, GOLD, 8)
    ellipse(512, 330, 96, 52, (244, 190, 96))
    # muzzle, nose, smug mouth
    outlined_ellipse(512, 486, 88, 62, CREAM, 6)
    outlined_ellipse(512, 456, 34, 24, INK, 0)
    ellipse(500, 448, 11, 7, (120, 116, 132))
    thick_line(512, 478, 512, 502, 5, INK)
    arc(512, 492, 52, 30, 0.25, 2.9, 6, INK)
    # half-lidded eyes, glancing sideways at nobody in particular
    for cx in (448, 576):
        outlined_ellipse(cx, 404, 30, 22, WHITE, 6)
        circle(cx - 12, 408, 11, INK)
        circle(cx - 16, 404, 4, WHITE)
        rect(cx - 32, 376, cx + 32, 396, GOLD)
        thick_line(cx - 32, 396, cx + 32, 390, 7, INK)
    thick_line(414, 356, 476, 346, 8, GOLD_DARK)
    thick_line(548, 342, 612, 354, 8, GOLD_DARK)
    ellipse(408, 470, 26, 15, PINK)
    ellipse(616, 470, 26, 15, PINK)
    # red bandana: the uniform of a shepherd
    polygon([(428, 528), (596, 528), (512, 640)], RED, 7)
    circle(512, 566, 13, WHITE)
    circle(474, 548, 9, WHITE)
    circle(550, 548, 9, WHITE)

    # sheep on the floor, grazing the evidence
    sheep(196, 842, 0.86, flip=1)
    sheep(838, 846, 0.9, flip=-1)
    sheep(392, 878, 0.62, flip=1)
    sheep(648, 882, 0.58, flip=-1)
    # stray fluff still in the air
    for x, y, r in ((210, 300, 20), (806, 268, 24), (700, 160, 16),
                    (300, 190, 14), (880, 420, 18), (150, 430, 16),
                    (612, 96, 14), (420, 120, 12)):
        circle(x, y, r + 5, INK)
        circle(x, y, r, WHITE)
        circle(x + r, y + 6, int(r * 0.7) + 5, INK)
        circle(x + r, y + 6, int(r * 0.7), WHITE)

    # caption band: the denial itself
    rect(0, 924, W, H, INK)
    text("I HAVE ALWAYS KEPT SHEEP.", 512, 952, 6, CREAM)


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as f:
            f.write(data)
    except OSError:
        with open("entry.png", "wb") as f:
            f.write(data)


if __name__ == "__main__":
    main()
