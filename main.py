#!/usr/bin/env python3
"""Snowman on his first beach job: a flat-illustration PNG, stdlib only.

Draws a brave melting snowman ice-cream seller on a sunny beach into a
1024x1024 RGB framebuffer with span-based primitives, then writes a PNG
using only zlib + struct.
"""

import math
import os
import struct
import zlib

W = H = 1024
fb = bytearray(W * H * 3)

# ---------------------------------------------------------------- helpers

def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else int(v)


def mix(c1, c2, t):
    return tuple(clamp(a + (b - a) * t) for a, b in zip(c1, c2))


def span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    fb[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(H, y1 + 1)):
        span(y, x0, x1, color)


def grad_rect(x0, y0, x1, y1, top, bottom):
    rows = max(1, y1 - y0)
    for y in range(max(0, y0), min(H, y1 + 1)):
        span(y, x0, x1, mix(top, bottom, (y - y0) / rows))


def ellipse(cx, cy, rx, ry, color):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        t = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
        span(y, cx - dx, cx + dx, color)


def shaded_ellipse(cx, cy, rx, ry, left, right, segs=18):
    """Ellipse with a smooth left-to-right colour ramp (cheap shading)."""
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        t = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
        x0, x1 = cx - dx, cx + dx
        width = max(1, x1 - x0)
        for s in range(segs):
            a = x0 + width * s // segs
            b = x0 + width * (s + 1) // segs
            span(y, a, b, mix(left, right, (s + 0.5) / segs))


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        nodes = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, int(nodes[i]), int(nodes[i + 1]), color)


def thick_line(x0, y0, x1, y1, r, color):
    dist = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(dist + 1):
        t = i / dist
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, color)


def arc(cx, cy, rx, ry, a0, a1, r, color):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)), r, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def outline_ellipse(cx, cy, rx, ry, color, width=6):
    ellipse(cx, cy, rx, ry, color)
    return rx - width, ry - width


# tiny 5x7 bitmap font, authored for the cart sign
FONT = {
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    " ": ["00000"] * 7,
}


def draw_text(x, y, text, scale, color):
    for ch in text:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(x + col_i * scale, y + row_i * scale,
                         x + col_i * scale + scale - 1,
                         y + row_i * scale + scale - 1, color)
        x += 6 * scale


# ---------------------------------------------------------------- palette
INK = (23, 54, 74)          # deep teal outline
SKY_TOP = (64, 170, 235)
SKY_BOT = (190, 238, 250)
SEA_TOP = (20, 165, 190)
SEA_BOT = (90, 215, 205)
SAND_TOP = (252, 226, 160)
SAND_BOT = (240, 190, 110)
SNOW_L = (205, 232, 248)    # shaded side
SNOW_R = (255, 255, 255)    # sunlit side
MELT = (165, 220, 245)
RED = (232, 62, 78)
CREAM = (255, 246, 226)
PINK = (255, 130, 170)
MINT = (130, 230, 180)
CHOC = (120, 72, 45)
BROWN = (110, 70, 40)
ORANGE = (245, 130, 32)
YELLOW = (255, 205, 40)
GREEN = (34, 150, 90)
DARK_GREEN = (22, 110, 70)


def draw_scene():
    # sky, sea, sand
    grad_rect(0, 0, W - 1, 505, SKY_TOP, SKY_BOT)
    grad_rect(0, 500, W - 1, 675, SEA_TOP, SEA_BOT)
    grad_rect(0, 668, W - 1, H - 1, SAND_TOP, SAND_BOT)

    # sun with rays, top right
    sx, sy = 858, 148
    for k in range(12):
        a = k * math.pi / 6
        thick_line(int(sx + 108 * math.cos(a)), int(sy + 108 * math.sin(a)),
                   int(sx + 152 * math.cos(a)), int(sy + 152 * math.sin(a)),
                   9, (255, 190, 45))
    circle(sx, sy, 96, YELLOW)
    circle(sx, sy, 82, (255, 222, 90))
    circle(sx - 26, sy - 8, 9, INK)          # sun face, cheerful
    circle(sx + 26, sy - 8, 9, INK)
    arc(sx, sy + 12, 34, 24, 0.15 * math.pi, 0.85 * math.pi, 6, INK)
    ellipse(sx - 48, sy + 16, 15, 9, (255, 170, 90))
    ellipse(sx + 48, sy + 16, 15, 9, (255, 170, 90))

    # clouds
    for cx, cy, s in ((170, 120, 1.0), (480, 82, 0.75), (660, 205, 0.6)):
        for dx, dy, rx, ry in ((-70, 12, 70, 30), (0, -12, 85, 42),
                               (75, 14, 65, 28)):
            ellipse(int(cx + dx * s), int(cy + dy * s),
                    int(rx * s), int(ry * s), (255, 255, 255))

    # seagulls
    for gx, gy, s in ((300, 210, 26), (395, 165, 20), (565, 255, 22)):
        arc(gx - s, gy, s, int(s * 0.55), math.pi * 1.05, math.pi * 1.95, 4, INK)
        arc(gx + s, gy, s, int(s * 0.55), math.pi * 1.05, math.pi * 1.95, 4, INK)

    # sea sparkle / foam lines
    seed = 1234567
    def rnd(n):
        nonlocal seed
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        return seed % n
    for _ in range(46):
        y = 522 + rnd(138)
        x = rnd(950)
        ln = 26 + rnd(60)
        span(y, x, x + ln, (220, 250, 248))
        span(y + 1, x + 6, x + ln - 6, (200, 244, 240))
    # foam edge where sea meets sand
    for x in range(0, W, 8):
        y = 668 + int(7 * math.sin(x / 55.0))
        ellipse(x, y, 26, 9, (255, 255, 250))
    # sand speckles
    for _ in range(260):
        x, y = rnd(W), 700 + rnd(310)
        rect(x, y, x + 3, y + 2, (222, 170, 95))

    # palm tree tucked into the far-left edge so it never fights the
    # snowman's waving arm for the same patch of sky
    thick_line(6, 706, 34, 470, 16, BROWN)
    thick_line(34, 470, 56, 318, 13, BROWN)
    for ang, ln in ((-2.9, 150), (-2.4, 175), (-1.85, 180),
                    (-1.3, 185), (-0.75, 175), (-0.25, 145)):
        x1 = int(56 + ln * math.cos(ang))
        y1 = int(318 + ln * math.sin(ang) * 0.72 + 52)
        mx = int(56 + ln * 0.55 * math.cos(ang))
        my = int(318 + ln * 0.55 * math.sin(ang) * 0.72 - 36)
        thick_line(56, 318, mx, my, 11, GREEN)
        thick_line(mx, my, x1, y1, 8, DARK_GREEN)
    circle(42, 336, 16, BROWN)
    circle(74, 340, 14, (90, 56, 32))


def draw_cart():
    # soft shadow
    ellipse(782, 928, 205, 34, (214, 162, 92))
    # umbrella pole behind cart
    thick_line(782, 640, 782, 330, 8, INK)
    # striped canopy: pie wedges
    cx, cy, rx, ry = 782, 352, 252, 128
    for k in range(10):
        a0 = math.pi + k * math.pi / 10
        a1 = math.pi + (k + 1) * math.pi / 10
        pts = [(cx, cy)]
        for i in range(7):
            a = a0 + (a1 - a0) * i / 6
            pts.append((int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a))))
        polygon(pts, RED if k % 2 == 0 else CREAM)
    # scalloped rim
    for k in range(10):
        a = math.pi + (k + 0.5) * math.pi / 10
        circle(int(cx + rx * math.cos(a)), int(cy + 4), 17,
               RED if k % 2 == 0 else CREAM)
    circle(cx, cy - ry - 6, 13, YELLOW)

    # cart body
    rounded_rect(640, 618, 928, 628, 5, INK)
    rounded_rect(646, 624, 922, 848, 18, INK)
    rounded_rect(654, 632, 914, 840, 14, CREAM)
    # pink/white stripes on lower body
    for i, x in enumerate(range(654, 914, 37)):
        if i % 2 == 0:
            rect(x, 742, min(x + 36, 914), 836, (255, 205, 220))
    rect(654, 736, 914, 744, RED)
    # glass display with scoops inside
    rounded_rect(668, 648, 900, 728, 10, INK)
    rounded_rect(674, 654, 894, 722, 8, (200, 240, 248))
    for i, col in enumerate((PINK, MINT, (255, 230, 130), CHOC, (170, 200, 255))):
        x = 706 + i * 42
        ellipse(x, 706, 24, 15, col)
        circle(x, 690, 15, col)
    span(668, 690, 850, (255, 255, 255))
    span(669, 690, 850, (255, 255, 255))

    # FIRST DAY sign
    rounded_rect(688, 758, 880, 822, 10, INK)
    rounded_rect(694, 764, 874, 816, 8, (255, 255, 255))
    draw_text(706, 778, "FIRST DAY", 3, RED)

    # handle + wheels
    thick_line(922, 690, 972, 660, 8, INK)
    for wx in (700, 868):
        circle(wx, 878, 44, INK)
        circle(wx, 878, 33, (90, 90, 100))
        circle(wx, 878, 12, YELLOW)
        for k in range(4):
            a = k * math.pi / 4
            thick_line(int(wx - 28 * math.cos(a)), int(878 - 28 * math.sin(a)),
                       int(wx + 28 * math.cos(a)), int(878 + 28 * math.sin(a)),
                       4, (200, 205, 215))
    thick_line(700, 848, 700, 878, 8, INK)
    thick_line(868, 848, 868, 878, 8, INK)


def draw_snowman():
    cx = 372
    # melt puddle (under everything of his)
    ellipse(cx + 6, 958, 292, 56, INK)
    shaded_ellipse(cx + 6, 954, 284, 51, (140, 205, 240), (205, 240, 252))
    ellipse(cx - 90, 940, 105, 17, (240, 252, 255))
    ellipse(cx + 150, 968, 70, 12, (240, 252, 255))
    for dx, dy, r in ((-300, 930, 15), (310, 942, 18), (-238, 986, 12),
                      (252, 990, 13)):
        ellipse(cx + dx, dy, r + 12, r - 3, MELT)

    # stick arms first (behind body): left arm waves, right arm holds cone up
    thick_line(cx - 128, 618, cx - 232, 500, 10, BROWN)
    thick_line(cx - 232, 500, cx - 252, 420, 8, BROWN)
    thick_line(cx - 252, 420, cx - 292, 384, 6, BROWN)   # twig fingers
    thick_line(cx - 252, 420, cx - 250, 368, 6, BROWN)
    thick_line(cx - 252, 420, cx - 214, 380, 6, BROWN)
    thick_line(cx + 128, 612, cx + 238, 520, 10, BROWN)
    thick_line(cx + 238, 520, cx + 262, 452, 8, BROWN)

    # body: three melting balls, each with ink rim then shaded snow
    for bx, by, rx, ry in ((cx, 806, 198, 168), (cx, 612, 152, 142),
                           (cx, 432, 122, 116)):
        ellipse(bx, by, rx, ry, INK)
        shaded_ellipse(bx, by, rx - 7, ry - 7, SNOW_L, SNOW_R)
    # one cheek sagging lower than the other, kept inside the head's
    # silhouette so it reads as melting, not as an ear
    ellipse(cx + 78, 492, 34, 44, INK)
    shaded_ellipse(cx + 76, 490, 28, 38, SNOW_L, SNOW_R)

    # melt drips running down face and body
    for dx, y0, ln, wdt in ((-78, 452, 74, 13), (58, 470, 96, 15),
                            (-120, 640, 88, 14), (96, 668, 70, 12),
                            (-40, 760, 92, 15)):
        rounded_rect(cx + dx - wdt // 2, y0, cx + dx + wdt // 2, y0 + ln,
                     wdt // 2, MELT)
        circle(cx + dx, y0 + ln, wdt // 2 + 3, MELT)
    # sweat drops flying off his head
    for dx, dy in ((-158, 352), (-182, 412), (160, 330), (186, 398)):
        ellipse(cx + dx, dy, 11, 17, (90, 190, 240))
        circle(cx + dx - 3, dy - 5, 4, (230, 250, 255))

    # vendor apron over belly, with neck straps so it reads as clothing
    thick_line(cx - 74, 612, cx - 38, 552, 6, (240, 110, 135))
    thick_line(cx + 74, 612, cx + 38, 552, 6, (240, 110, 135))
    polygon([(cx - 94, 600), (cx + 94, 600), (cx + 126, 850),
             (cx + 104, 884), (cx - 104, 884), (cx - 126, 850)], INK)
    polygon([(cx - 86, 608), (cx + 86, 608), (cx + 118, 846),
             (cx + 98, 876), (cx - 98, 876), (cx - 118, 846)],
            (255, 255, 255))
    for i in range(6):  # apron stripes following the apron slope
        x = cx - 86 + i * 30
        bot_x = cx - 112 + i * 38
        if i % 2 == 0:
            polygon([(x, 608), (x + 28, 608), (bot_x + 36, 866),
                     (bot_x, 866)], (255, 205, 220))
    rect(cx - 86, 600, cx + 86, 622, RED)               # apron bib band
    # waist tie ends dangling at his left side
    thick_line(cx - 112, 706, cx - 146, 748, 7, RED)
    thick_line(cx - 112, 706, cx - 128, 756, 7, (190, 35, 55))
    rounded_rect(cx - 52, 768, cx + 52, 846, 10, INK)   # pocket
    rounded_rect(cx - 46, 774, cx + 46, 840, 8, (255, 240, 245))
    # little cone emblem on pocket
    polygon([(cx - 16, 806), (cx + 16, 806), (cx, 836)], (222, 170, 95))
    circle(cx, 796, 17, PINK)

    # bow tie at the neck
    polygon([(cx - 7, 538), (cx - 54, 516), (cx - 54, 560)], RED)
    polygon([(cx + 7, 538), (cx + 54, 516), (cx + 54, 560)], RED)
    circle(cx, 538, 13, (190, 35, 55))

    # face: brave grin, one eye squeezed shut against the sun
    circle(cx - 44, 414, 11, INK)
    circle(cx - 40, 410, 4, (255, 255, 255))
    arc(cx + 46, 420, 17, 12, math.pi * 1.08, math.pi * 1.92, 6, INK)
    thick_line(cx - 66, 386, cx - 24, 378, 7, INK)      # determined brows
    thick_line(cx + 24, 378, cx + 68, 388, 7, INK)
    ellipse(cx - 80, 468, 24, 14, (255, 170, 185))      # rosy cheeks
    ellipse(cx + 82, 472, 24, 14, (255, 170, 185))
    # carrot nose pointing right, tip drooping below the base centre
    polygon([(cx - 6, 422), (cx + 102, 462), (cx + 4, 472)], INK)
    polygon([(cx - 1, 429), (cx + 92, 460), (cx + 5, 465)], ORANGE)
    thick_line(cx + 26, 438, cx + 30, 458, 4, (200, 95, 20))
    # big brave grin with teeth
    arc(cx - 6, 462, 52, 40, math.pi * 0.12, math.pi * 0.78, 8, INK)
    polygon([(cx - 44, 486), (cx + 30, 490), (cx + 18, 514), (cx - 30, 512)],
            (255, 255, 255))
    thick_line(cx - 44, 486, cx - 30, 512, 4, INK)
    thick_line(cx + 30, 490, cx + 18, 514, 4, INK)
    thick_line(cx - 30, 512, cx + 18, 514, 4, INK)
    thick_line(cx - 7, 488, cx - 6, 513, 3, INK)

    # paper vendor hat, tilted, already wilting
    polygon([(cx - 96, 356), (cx + 104, 330), (cx + 88, 272),
             (cx - 70, 292)], INK)
    polygon([(cx - 88, 350), (cx + 96, 325), (cx + 81, 279),
             (cx - 63, 298)], (255, 255, 255))
    for i in range(4):
        x0 = cx - 70 + i * 44
        polygon([(x0, 344 - i * 5), (x0 + 22, 341 - i * 5),
                 (x0 + 14, 290 - i * 5), (x0 - 6, 293 - i * 5)], RED)
    thick_line(cx - 96, 356, cx + 104, 330, 9, RED)     # hat band

    # triple-scoop cone held high in right twig hand
    hx, hy = cx + 262, 452
    polygon([(hx - 42, hy - 6), (hx + 42, hy - 6), (hx, hy + 122)], INK)
    polygon([(hx - 35, hy - 2), (hx + 35, hy - 2), (hx, hy + 112)],
             (232, 180, 100))
    for t in (0.25, 0.5, 0.75):                          # waffle crosshatch
        y = int(hy + 112 * t)
        half = int(35 * (1 - t))
        thick_line(hx - half, y, hx + half, y, 3, (190, 130, 60))
    thick_line(hx - 24, hy + 4, hx + 8, hy + 84, 3, (190, 130, 60))
    thick_line(hx + 24, hy + 4, hx - 8, hy + 84, 3, (190, 130, 60))
    # scoops, bottom to top, each dripping a little
    for sy_, r, col, dark in ((hy - 34, 42, CHOC, (95, 55, 34)),
                              (hy - 96, 40, MINT, (90, 200, 150)),
                              (hy - 156, 38, PINK, (240, 100, 145))):
        circle(hx, sy_, r + 5, INK)
        shaded_ellipse(hx, sy_, r, r, dark, col)
        for dx in (-r + 12, 0, r - 12):
            rounded_rect(hx + dx - 6, sy_ + r - 14, hx + dx + 6,
                         sy_ + r + 12, 6, col)
    circle(hx, hy - 202, 14, RED)                        # cherry on top
    arc(hx + 4, hy - 216, 12, 10, math.pi * 1.1, math.pi * 1.9, 4, DARK_GREEN)
    # twig fingers gripping the cone
    thick_line(hx - 36, hy + 24, hx + 32, hy + 14, 7, BROWN)
    thick_line(hx - 30, hy + 46, hx + 26, hy + 38, 7, BROWN)


def draw_props():
    # beach ball, bottom left
    bx, by, r = 128, 918, 58
    circle(bx, by, r + 5, INK)
    circle(bx, by, r, (255, 255, 255))
    for k, col in enumerate((RED, YELLOW, (60, 150, 240))):
        a0 = -math.pi / 2 + k * 2 * math.pi / 3
        pts = [(bx, by)]
        for i in range(9):
            a = a0 + (2 * math.pi / 3) * i / 8
            pts.append((int(bx + r * math.cos(a)), int(by + r * math.sin(a))))
        polygon(pts, col)
    circle(bx, by, 13, (255, 255, 255))
    # starfish
    sx, sy = 238, 982
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = 38 if k % 2 == 0 else 17
        pts.append((int(sx + rr * math.cos(a)), int(sy + rr * math.sin(a))))
    polygon(pts, ORANGE)
    circle(sx, sy, 6, (255, 200, 120))
    # bucket and spade near the puddle
    polygon([(884, 946), (952, 946), (942, 1010), (894, 1010)], INK)
    polygon([(890, 952), (946, 952), (937, 1004), (899, 1004)], (60, 150, 240))
    arc(918, 946, 30, 22, math.pi, 2 * math.pi, 5, INK)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += fb[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_scene()
    draw_cart()
    draw_snowman()
    draw_props()
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png("/output/entry.png")
        print("wrote /output/entry.png", size, "bytes")
    except OSError:
        size = write_png("entry.png")
        print("wrote entry.png", size, "bytes")


if __name__ == "__main__":
    main()
