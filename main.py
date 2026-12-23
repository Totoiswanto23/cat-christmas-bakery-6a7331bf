#!/usr/bin/env python3
"""Midnight at the closed bakery.

A ginger cat in a tilted chef hat and a holly apron runs the whole
Christmas bakery alone after closing: one paw piping icing onto a
gingerbread house, the other pressed to its mouth in a guilty "shh",
eyes sliding toward the locked door with its CLOSED sign. Ovens glow,
flour dusts the counter, and tiny paw prints give the secret away.
Pure standard library; renders a 1024x1024 PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""

import binascii
import math
import os
import struct
import sys
import zlib

SIZE = 1024
LIMIT = 1_048_576

# palette: cold night outside, warm bakery inside
NIGHT = (24, 38, 66)
WALL_TOP = (44, 74, 78)
WALL_BOT = (84, 96, 82)
WOOD = (122, 76, 44)
WOOD_D = (92, 54, 30)
WOOD_L = (158, 104, 60)
CREAM = (250, 238, 210)
FLOUR = (255, 252, 244)
GINGER = (238, 146, 58)
GINGER_D = (198, 102, 34)
FUR_LIGHT = (255, 228, 190)
PINK = (240, 140, 150)
INK = (40, 30, 28)
RED = (178, 44, 48)
RED_D = (140, 30, 38)
GREEN = (46, 116, 66)
GREEN_D = (32, 86, 48)
GOLD = (246, 196, 74)
OVEN_GLOW = (255, 166, 52)
OVEN_HOT = (255, 214, 110)
BREAD = (214, 150, 76)
BREAD_D = (172, 108, 48)
COOKIE = (186, 118, 62)
ICING = (255, 248, 238)
GLASS = (170, 210, 220)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Picture:
    def __init__(self):
        self.px = bytearray(SIZE * SIZE * 3)

    def put(self, x, y, col, alpha=1.0):
        x, y = int(x), int(y)
        if 0 <= x < SIZE and 0 <= y < SIZE:
            i = (y * SIZE + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(col)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - alpha)
                                         + col[k] * alpha)

    def box(self, x0, y0, x1, y1, col, alpha=1.0):
        for y in range(max(0, int(y0)), min(SIZE, int(y1))):
            for x in range(max(0, int(x0)), min(SIZE, int(x1))):
                self.put(x, y, col, alpha)

    def oval(self, cx, cy, rx, ry, col, alpha=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) <= 1:
                half = rx * math.sqrt(1 - t * t)
                self.box(cx - half, y, cx + half + 1, y + 1, col, alpha)

    def disc(self, cx, cy, r, col, alpha=1.0):
        self.oval(cx, cy, r, r, col, alpha)

    def rbox(self, x0, y0, x1, y1, r, col, alpha=1.0):
        self.box(x0 + r, y0, x1 - r, y1, col, alpha)
        self.box(x0, y0 + r, x1, y1 - r, col, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                        (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, col, alpha)

    def poly(self, pts, col, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            hits = []
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if (ay <= y < by) or (by <= y < ay):
                    hits.append(ax + (y - ay) * (bx - ax) / (by - ay))
            hits.sort()
            for a, b in zip(hits[::2], hits[1::2]):
                self.box(a, y, b + 1, y + 1, col, alpha)

    def stroke(self, x1, y1, x2, y2, w, col, alpha=1.0):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
        for s in range(steps + 1):
            t = s / steps
            self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2,
                      col, alpha)

    def path(self, pts, w, col, alpha=1.0):
        for a, b in zip(pts, pts[1:]):
            self.stroke(a[0], a[1], b[0], b[1], w, col, alpha)

    def ring(self, cx, cy, rx, ry, w, col, alpha=1.0):
        for deg in range(0, 360, 2):
            a = math.radians(deg)
            self.disc(cx + rx * math.cos(a), cy + ry * math.sin(a),
                      w / 2, col, alpha)


FONT = {
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
}


def lettering(p, text, x, y, scale, col):
    for ch in text:
        glyph = FONT[ch]
        for row, line in enumerate(glyph):
            for c, bit in enumerate(line):
                if bit == "1":
                    p.box(x + c * scale, y + row * scale,
                          x + (c + 1) * scale, y + (row + 1) * scale, col)
        x += 6 * scale


def paw(p, cx, cy, s, col, alpha=1.0):
    p.oval(cx, cy, 13 * s, 10 * s, col, alpha)
    for dx, dy in ((-15, -11), (-5, -15), (5, -15), (15, -11)):
        p.disc(cx + dx * s, cy + dy * s, 5.5 * s, col, alpha)


def gingerbread_man(p, cx, cy, s):
    p.disc(cx, cy - 26 * s, 13 * s, COOKIE)
    p.rbox(cx - 11 * s, cy - 14 * s, cx + 11 * s, cy + 22 * s, 9 * s, COOKIE)
    p.stroke(cx - 10 * s, cy - 6 * s, cx - 28 * s, cy + 6 * s, 11 * s, COOKIE)
    p.stroke(cx + 10 * s, cy - 6 * s, cx + 28 * s, cy + 6 * s, 11 * s, COOKIE)
    p.stroke(cx - 6 * s, cy + 20 * s, cx - 14 * s, cy + 42 * s, 11 * s, COOKIE)
    p.stroke(cx + 6 * s, cy + 20 * s, cx + 14 * s, cy + 42 * s, 11 * s, COOKIE)
    p.disc(cx - 5 * s, cy - 29 * s, 2.4 * s, ICING)
    p.disc(cx + 5 * s, cy - 29 * s, 2.4 * s, ICING)
    for dy in (-4, 6, 16):
        p.disc(cx, cy + dy * s, 3 * s, RED)


def scene():
    p = Picture()
    # wall gradient + warm glow in the middle of the room
    for y in range(SIZE):
        p.box(0, y, SIZE, y + 1, mix(WALL_TOP, WALL_BOT, y / SIZE))
    for r in range(560, 60, -40):
        p.disc(500, 470, r, (255, 196, 110), alpha=0.055)

    # ---- arched window, left: midnight, moon, snow ----
    p.rbox(52, 92, 262, 470, 90, WOOD_D)
    p.rbox(70, 110, 244, 452, 78, NIGHT)
    p.disc(196, 168, 30, (250, 240, 200))
    p.disc(182, 158, 26, NIGHT)
    for x, y in [(100, 150), (130, 220), (215, 260), (95, 300), (160, 330),
                 (120, 400), (220, 380), (85, 200), (205, 130)]:
        p.disc(x, y, 4, FLOUR)
    p.oval(157, 470, 120, 42, FLOUR)                 # snow on the sill
    p.box(150, 110, 164, 452, WOOD_D)
    p.box(70, 268, 244, 282, WOOD_D)
    # tiny Christmas tree silhouetted outside
    for i, (w, y) in enumerate([(64, 430), (50, 386), (36, 344)]):
        p.poly([(105 - w, y), (105 + w, y), (105, y - 66)], GREEN_D)
    for x, y in [(88, 400), (122, 378), (100, 340), (115, 420)]:
        p.disc(x, y, 5, GOLD)

    # ---- door, right: locked, CLOSED sign, nobody allowed in ----
    p.rbox(796, 84, 978, 660, 14, WOOD_D)
    p.rbox(812, 100, 962, 644, 10, (104, 62, 38))
    p.rbox(834, 124, 940, 330, 8, NIGHT)             # dark door glass
    for x, y in [(860, 160), (910, 210), (875, 270), (925, 150)]:
        p.disc(x, y, 3.5, FLOUR)
    p.box(834, 330, 940, 344, WOOD_D)
    p.rbox(834, 380, 940, 610, 8, (92, 52, 32))
    # hanging sign
    p.stroke(862, 344, 848, 392, 5, INK)
    p.stroke(912, 344, 926, 392, 5, INK)
    p.rbox(820, 390, 954, 470, 10, CREAM)
    p.rbox(820, 390, 954, 470, 10, RED_D, alpha=0.0)
    lettering(p, "CLOSED", 836, 412, 3, RED_D)
    p.disc(942, 520, 13, GOLD)                       # knob
    p.rbox(928, 548, 956, 584, 6, GOLD)              # padlock body
    p.ring(942, 548, 11, 13, 6, (150, 150, 158))
    p.disc(942, 564, 5, INK)

    # wreath on the wall between window and door
    p.ring(700, 168, 58, 58, 30, GREEN)
    p.ring(700, 168, 58, 58, 14, GREEN_D)
    for deg in range(0, 360, 36):
        a = math.radians(deg)
        p.disc(700 + 58 * math.cos(a), 168 + 58 * math.sin(a), 7, RED)
    p.poly([(700, 232), (664, 262), (700, 252)], RED)
    p.poly([(700, 232), (736, 262), (700, 252)], RED)
    p.disc(700, 234, 10, RED_D)

    # clock showing midnight
    p.disc(372, 150, 52, WOOD_D)
    p.disc(372, 150, 44, CREAM)
    for deg in range(0, 360, 30):
        a = math.radians(deg)
        p.disc(372 + 36 * math.sin(a), 150 - 36 * math.cos(a), 3.5, INK)
    p.stroke(372, 150, 372, 118, 7, INK)             # both hands on twelve
    p.stroke(372, 150, 378, 122, 5, RED)
    p.disc(372, 150, 6, INK)

    # garland + string lights across the top
    for sag in range(3):
        x0 = sag * 360 - 20
        pts = [(x0 + i * 18, 26 + 46 * math.sin(math.pi * i / 20))
               for i in range(21)]
        p.path(pts, 9, GREEN_D)
        for i in range(1, 20, 2):
            x, y = pts[i]
            bulb = [RED, GOLD, (110, 200, 140), (240, 150, 90)][i % 4]
            p.disc(x, y + 12, 17, bulb, alpha=0.35)
            p.disc(x, y + 12, 8, bulb)

    # ---- brick oven, left, roaring away ----
    p.rbox(36, 470, 330, 742, 18, (140, 84, 62))
    for row in range(6):
        y = 486 + row * 44
        p.box(36, y, 330, y + 5, (112, 62, 44))
        for x in range(70 + (row % 2) * 40, 330, 84):
            p.box(x, y, x + 5, y + 44, (112, 62, 44))
    p.rbox(76, 520, 290, 700, 80, (70, 36, 24))      # oven mouth
    p.oval(183, 668, 96, 62, OVEN_GLOW)
    p.oval(183, 676, 66, 42, OVEN_HOT)
    for x, h in [(120, 70), (160, 96), (205, 82), (245, 58)]:
        p.poly([(x - 20, 690), (x + 20, 690), (x, 690 - h)], OVEN_GLOW)
        p.poly([(x - 10, 690), (x + 10, 690), (x, 690 - h * 0.62)],
               OVEN_HOT)
    p.box(92, 618, 274, 632, (60, 48, 44))           # tray inside
    for x in (126, 168, 210, 248):
        p.oval(x, 612, 20, 13, BREAD)
    p.rbox(36, 470, 330, 500, 12, WOOD_D)            # mantel
    for x in (80, 140, 286):                         # candles on mantel
        p.box(x - 7, 428, x + 7, 472, CREAM)
        p.disc(x, 418, 16, GOLD, alpha=0.4)
        p.oval(x, 420, 6, 11, OVEN_HOT)

    # ---- shelves, right of the cat: jars, loaves, cupcakes ----
    for sy in (470,):
        p.box(640, sy, 786, sy + 14, WOOD)
        p.box(640, sy + 14, 786, sy + 20, WOOD_D)
    for x, col in [(668, RED), (706, GOLD), (744, GREEN)]:
        p.rbox(x - 15, 414, x + 15, 470, 6, GLASS, alpha=0.75)
        p.oval(x, 452, 12, 15, col)
        p.box(x - 16, 406, x + 16, 416, WOOD_D)

    # ================= THE CAT, in charge =================
    cx = 478
    # tail curling out from behind the counter, tip up like a question
    p.path([(cx + 150, 760), (cx + 235, 720), (cx + 258, 610),
            (cx + 222, 528)], 46, GINGER)
    for x, y in [(cx + 248, 660), (cx + 240, 578)]:
        p.stroke(x - 16, y, x + 16, y - 8, 13, GINGER_D)
    p.disc(cx + 222, 522, 24, FUR_LIGHT)

    # body in a red apron
    p.oval(cx, 700, 168, 190, GINGER)
    p.poly([(cx - 118, 600), (cx + 118, 600), (cx + 150, 852),
            (cx - 150, 852)], RED)
    p.poly([(cx - 118, 600), (cx + 118, 600), (cx + 126, 660),
            (cx - 126, 660)], RED_D)
    p.stroke(cx - 92, 604, cx - 40, 520, 16, RED_D)  # apron straps
    p.stroke(cx + 92, 604, cx + 40, 520, 16, RED_D)
    p.rbox(cx - 52, 700, cx + 52, 764, 12, RED_D)    # pocket
    paw(p, cx, 734, 0.9, CREAM)                      # paw-print pocket
    # holly sprig pinned to the apron
    for dx, dy in [(-16, 0), (16, 0), (0, -14)]:
        p.oval(cx - 96 + dx, 640 + dy, 17, 9, GREEN)
    for dx, dy in [(-6, 8), (7, 10), (0, 18)]:
        p.disc(cx - 96 + dx, 640 + dy, 7, RED)
    # flour smears on the apron
    for x, y, r in [(cx + 70, 710, 26), (cx - 60, 820, 20), (cx + 30, 640, 15)]:
        p.oval(x, y, r, r * 0.6, FLOUR, alpha=0.8)

    # left arm: piping icing onto the gingerbread house (drawn later)
    p.path([(cx - 140, 640), (cx - 168, 700), (cx - 128, 612)], 52, GINGER)
    # right arm bent up: paw pressed to mouth, "shh"
    p.path([(cx + 140, 640), (cx + 214, 690), (cx + 128, 560)], 52, GINGER)
    for x, y in [(cx - 162, 678), (cx + 196, 668)]:
        p.stroke(x - 20, y, x + 20, y + 10, 13, GINGER_D)

    # ears poking out beside the chef hat
    p.poly([(cx - 128, 372), (cx - 142, 238), (cx - 38, 306)], GINGER)
    p.poly([(cx + 128, 372), (cx + 142, 238), (cx + 38, 306)], GINGER)
    p.poly([(cx - 112, 344), (cx - 118, 272), (cx - 60, 312)], PINK)
    p.poly([(cx + 112, 344), (cx + 118, 272), (cx + 60, 312)], PINK)

    # head
    p.oval(cx, 420, 152, 138, GINGER)
    p.oval(cx, 486, 92, 62, FUR_LIGHT)               # muzzle
    for x in (cx - 52, cx, cx + 52):                 # forehead stripes
        p.stroke(x, 300, x, 342, 14, GINGER_D)
    for sx in (-1, 1):
        p.stroke(cx + sx * 118, 430, cx + sx * 148, 438, 12, GINGER_D)
        p.stroke(cx + sx * 114, 472, cx + sx * 142, 478, 12, GINGER_D)
    # eyes slid sideways toward the locked door: caught in the act
    for ex in (cx - 58, cx + 58):
        p.oval(ex, 416, 30, 36, (255, 255, 255))
        p.disc(ex + 15, 410, 15, INK)
        p.disc(ex + 10, 404, 5, (255, 255, 255))
    p.path([(cx - 92, 362), (cx - 58, 350), (cx - 24, 360)], 9, GINGER_D)
    p.path([(cx + 24, 360), (cx + 58, 350), (cx + 92, 362)], 9, GINGER_D)
    p.poly([(cx - 15, 466), (cx + 15, 466), (cx, 484)], PINK)   # nose
    p.disc(cx - 34, 458, 13, FLOUR, alpha=0.9)       # flour on the cheek
    p.oval(cx - 104, 478, 26, 15, PINK, alpha=0.75)  # blush
    p.oval(cx + 104, 478, 26, 15, PINK, alpha=0.75)
    for sx in (-1, 1):                               # whiskers
        for dy, tilt in ((-12, -14), (2, 0), (16, 14)):
            p.stroke(cx + sx * 66, 478 + dy, cx + sx * 176,
                     478 + dy + tilt, 5, INK)

    # chef hat, tilted, with a sprig of holly
    p.oval(cx - 8, 268, 118, 62, FLOUR)
    p.disc(cx - 78, 238, 52, FLOUR)
    p.disc(cx + 4, 214, 62, FLOUR)
    p.disc(cx + 78, 240, 50, FLOUR)
    p.oval(cx - 8, 268, 118, 62, (226, 220, 204), alpha=0.35)
    p.rbox(cx - 108, 282, cx + 92, 330, 12, FLOUR)
    p.box(cx - 108, 316, cx + 92, 330, (220, 212, 196))
    p.oval(cx + 96, 262, 20, 10, GREEN)
    p.disc(cx + 104, 276, 8, RED)
    p.disc(cx + 90, 280, 7, RED)

    # the "shh" paw over the mouth, flour-dusted
    p.oval(cx + 52, 512, 40, 50, GINGER)
    p.oval(cx + 52, 512, 40, 50, FLOUR, alpha=0.25)
    for dx in (-22, 0, 22):
        p.stroke(cx + 52 + dx, 478, cx + 52 + dx, 512, 6, GINGER_D)
    p.disc(cx + 34, 492, 11, FLOUR, alpha=0.9)

    # ================= counter =================
    p.box(0, 800, SIZE, SIZE, WOOD)
    for x in range(60, SIZE, 128):
        p.box(x, 800, x + 6, SIZE, WOOD_D)
    p.box(0, 800, SIZE, 818, WOOD_L)
    p.box(0, 780, SIZE, 802, WOOD_D)                 # counter top edge
    # flour dusted all over the counter top
    for x, rx in [(150, 150), (420, 190), (700, 170), (920, 110)]:
        p.oval(x, 792, rx, 16, FLOUR, alpha=0.92)
    paw(p, 196, 790, 0.8, (206, 188, 164))
    paw(p, 640, 794, 0.8, (206, 188, 164))
    paw(p, 872, 790, 0.7, (206, 188, 164))

    # gingerbread house under construction, icing being piped
    hx, hy = 280, 786
    p.rbox(hx - 86, hy - 104, hx + 86, hy, 8, COOKIE)
    p.poly([(hx - 104, hy - 100), (hx + 104, hy - 100), (hx, hy - 188)],
           (160, 96, 50))
    p.path([(hx - 104, hy - 100), (hx, hy - 188), (hx + 104, hy - 100)],
           13, ICING)
    for x in range(hx - 84, hx + 90, 28):            # icing scallops
        p.disc(x, hy - 96 + abs(x - hx) * 0.0, 8, ICING)
    p.rbox(hx - 26, hy - 72, hx + 26, hy, 20, (140, 80, 42))   # door
    p.disc(hx + 14, hy - 36, 5, GOLD)
    for wx in (hx - 58, hx + 58):
        p.rbox(wx - 17, hy - 82, wx + 17, hy - 48, 6, OVEN_HOT)
        p.box(wx - 2, hy - 82, wx + 2, hy - 48, COOKIE)
        p.box(wx - 17, hy - 67, wx + 17, hy - 63, COOKIE)
    for x, col in [(hx - 70, RED), (hx - 35, GOLD), (hx, GREEN),
                   (hx + 35, RED), (hx + 70, GOLD)]:
        p.disc(x, hy - 112, 8, col)                  # gumdrops on the roof
    # piping bag in the left paw, icing strand to the roof peak
    p.poly([(hx + 42, hy - 176), (cx - 52, 548), (cx - 38, 648)], CREAM)
    p.poly([(cx - 52, 548), (cx - 38, 648), (cx - 96, 600)], RED)
    p.disc(cx - 128, 612, 29, GINGER)
    p.stroke(hx + 42, hy - 176, hx + 8, hy - 188, 7, ICING)
    p.disc(hx + 4, hy - 188, 10, ICING)

    # tray of gingerbread men, fresh out
    p.rbox(560, 756, 806, 788, 10, (96, 96, 104))
    gingerbread_man(p, 622, 716, 0.85)
    gingerbread_man(p, 700, 710, 0.95)
    gingerbread_man(p, 772, 718, 0.8)
    for x in (586, 660, 738):
        p.oval(x, 770, 20, 6, FLOUR, alpha=0.45)

    # mixing bowl + rolling pin + flour sack on the counter
    p.oval(896, 748, 62, 20, (70, 110, 140))
    p.poly([(834, 748), (958, 748), (928, 796), (864, 796)], (70, 110, 140))
    p.oval(896, 744, 52, 14, (246, 226, 180))        # dough
    p.stroke(922, 742, 972, 690, 13, WOOD_L)         # spoon
    p.oval(978, 684, 14, 18, WOOD_L)
    p.rbox(404, 752, 540, 780, 14, WOOD_L)           # rolling pin
    p.box(376, 760, 406, 772, WOOD_D)
    p.box(538, 760, 568, 772, WOOD_D)
    p.oval(472, 762, 52, 8, FLOUR, alpha=0.45)
    p.poly([(58, 796), (74, 700), (150, 700), (166, 796)], (222, 204, 172))
    p.oval(112, 702, 42, 16, FLOUR)                  # flour heaped in sack
    paw(p, 112, 752, 1.0, (170, 140, 104))

    # glass display front built into the counter, full of cakes nobody
    # is supposed to be baking at midnight
    p.rbox(64, 838, 960, 976, 16, WOOD_D)
    p.rbox(82, 854, 942, 960, 12, (38, 62, 66))
    p.box(82, 908, 942, 916, WOOD_L)
    for x, col in [(150, PINK), (250, CREAM), (350, (150, 200, 150)),
                   (450, (240, 190, 120)), (550, PINK), (650, CREAM),
                   (750, (170, 160, 220)), (850, (240, 190, 120))]:
        p.poly([(x - 26, 906), (x + 26, 906), (x + 18, 876), (x - 18, 876)],
               RED_D)
        p.disc(x, 870, 24, col)
        p.disc(x, 850, 9, RED)
    for x in (170, 320, 470, 620, 770, 880):         # loaves below
        p.oval(x, 938, 52, 22, BREAD)
        for dx in (-24, 0, 24):
            p.stroke(x + dx - 8, 926, x + dx + 2, 938, 6, BREAD_D)
    p.poly([(120, 960), (300, 854), (380, 854), (200, 960)], GLASS,
           alpha=0.16)                              # glass shine
    p.poly([(560, 960), (700, 854), (750, 854), (610, 960)], GLASS,
           alpha=0.12)
    return p


def to_png(pic):
    rows = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        rows.append(0)
        rows += pic.px[y * stride:(y + 1) * stride]

    def chunk(tag, body):
        return (struct.pack(">I", len(body)) + tag + body
                + struct.pack(">I", binascii.crc32(tag + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(rows), 9))
            + chunk(b"IEND", b""))


def main():
    data = to_png(scene())
    if len(data) > LIMIT:
        raise ValueError("entry.png would exceed 1 MiB")
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "entry.png"), "wb") as fh:
        fh.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
