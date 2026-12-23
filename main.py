#!/usr/bin/env python3
"""Original picture: a cheerful corgi astronaut slurping ramen in zero gravity.

Drawn entirely with Pillow primitives at 2x supersampling, then downscaled
to the required 1024x1024 PNG at output/entry.png (relative to this file,
and also mirrored to /output/entry.png when that directory is writable).
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersample factor; all coordinates below are in 1024-space
W = 1024

# palette
INK = (43, 32, 54)
WALL_TOP = (38, 52, 92)
WALL_BOT = (24, 30, 62)
METAL = (176, 190, 214)
METAL_D = (110, 126, 158)
SPACE = (10, 16, 44)
EARTH = (42, 128, 220)
EARTH_L = (96, 186, 245)
LAND = (74, 190, 120)
LAND_D = (46, 150, 96)
ORANGE = (232, 138, 54)
ORANGE_D = (198, 102, 34)
CREAM = (255, 243, 222)
WHITE = (250, 251, 255)
SUIT_SH = (206, 216, 236)
RED = (222, 62, 58)
RED_D = (178, 38, 44)
NOODLE = (255, 205, 92)
NOODLE_D = (238, 166, 52)
PINK = (255, 150, 160)


def P(x, y):
    return (x * S, y * S)


def box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def ell(d, cx, cy, rx, ry, **kw):
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), **kw)


def circ(d, cx, cy, r, **kw):
    ell(d, cx, cy, r, r, **kw)


def line(d, pts, fill, width, joint="curve"):
    d.line([P(x, y) for x, y in pts], fill=fill, width=int(width * S), joint=joint)
    for x, y in (pts[0], pts[-1]):
        circ(d, x, y, width / 2, fill=fill)


def poly(d, pts, **kw):
    d.polygon([P(x, y) for x, y in pts], **kw)


def rrect(d, x0, y0, x1, y1, r, **kw):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=r * S, **kw)


def rot_pts(cx, cy, pts, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def rot_ell(d, cx, cy, rx, ry, deg, **kw):
    pts = [(rx * math.cos(t), ry * math.sin(t))
           for t in [i * math.tau / 72 for i in range(72)]]
    poly(d, rot_pts(cx, cy, pts, deg), **kw)


def rot_rrect(d, cx, cy, w, h, r, deg, **kw):
    # rounded rectangle as a sampled polygon, rotated about (cx, cy)
    pts = []
    for ccx, ccy, a0 in ((w/2-r, -h/2+r, -90), (w/2-r, h/2-r, 0),
                         (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180)):
        for i in range(13):
            a = math.radians(a0 + i * 90 / 12)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    poly(d, rot_pts(cx, cy, pts, deg), **kw)


def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                    u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    return pts


def wave(x0, y0, x1, y1, amp, waves, phase=0.0, n=60):
    pts = []
    dx, dy = x1 - x0, y1 - y0
    ln = max(math.hypot(dx, dy), 1)
    nx, ny = -dy / ln, dx / ln
    for i in range(n + 1):
        t = i / n
        off = amp * math.sin(phase + t * waves * math.tau) * math.sin(math.pi * min(t * 1.15, 1))
        pts.append((x0 + dx * t + nx * off, y0 + dy * t + ny * off))
    return pts


def blob(d, cx, cy, r, seed, **kw):
    rnd = random.Random(seed)
    pts = []
    for i in range(28):
        a = i * math.tau / 28
        rr = r * (0.72 + 0.38 * rnd.random())
        pts.append((cx + rr * math.cos(a) * 1.25, cy + rr * math.sin(a) * 0.8))
    # smooth by midpoint subdivision
    for _ in range(2):
        pts = [p for pair in zip(pts, pts[1:] + pts[:1])
               for p in (pair[0], ((pair[0][0]+pair[1][0])/2, (pair[0][1]+pair[1][1])/2))]
    poly(d, pts, **kw)


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, int(size * S))
    return ImageFont.load_default()


def text(d, cx, cy, s, size, fill):
    f = font(size)
    bb = d.textbbox((0, 0), s, font=f)
    d.text(P(cx - (bb[2]-bb[0]) / S / 2, cy - (bb[3]-bb[1]) / S / 2 - bb[1] / S),
           s, font=f, fill=fill)


def main():
    img = Image.new("RGB", (W * S, W * S), WALL_BOT)
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(7)

    # ---- cabin wall: vertical gradient, panels, rivets, soft light ----
    for y in range(W):
        t = y / W
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        d.line([0, y * S, W * S, y * S], fill=c, width=S)
    for x in (86, 938):
        line(d, [(x, 0), (x, W)], (255, 255, 255, 26), 3)
    for y in (120, 900):
        line(d, [(0, y), (W, y)], (255, 255, 255, 18), 3)
    for x in range(60, W, 128):
        for y in (60, 964):
            circ(d, x, y, 7, fill=METAL_D)
            circ(d, x - 2, y - 2, 2.5, fill=(220, 230, 248))
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    ell(gd, 430, 470, 560, 520, fill=(255, 205, 140, 52))
    img = Image.alpha_composite(img.convert("RGBA"),
                                glow.filter(ImageFilter.GaussianBlur(90 * S)))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- big round window with Earth ----
    wx, wy, wr = 648, 428, 348
    circ(d, wx, wy, wr + 16, fill=(18, 22, 48, 120))          # drop shadow
    circ(d, wx, wy, wr, fill=METAL)
    circ(d, wx, wy, wr - 26, fill=METAL_D)
    circ(d, wx, wy, wr - 44, fill=SPACE)
    for i in range(16):                                        # bolts
        a = i * math.tau / 16
        bx, by = wx + (wr - 13) * math.cos(a), wy + (wr - 13) * math.sin(a)
        circ(d, bx, by, 9, fill=(228, 236, 250))
        circ(d, bx, by, 4, fill=METAL_D)

    win = Image.new("RGBA", img.size, (0, 0, 0, 0))
    wd = ImageDraw.Draw(win)
    for _ in range(150):                                       # stars
        a, rr = rnd.random() * math.tau, (wr - 60) * math.sqrt(rnd.random())
        sx, sy = wx + rr * math.cos(a), wy + rr * math.sin(a)
        r = rnd.choice((1.6, 2.2, 3.0, 4.0))
        circ(wd, sx, sy, r, fill=(255, 255, 255, rnd.randint(120, 255)))
    # Earth: large sphere low in the window, lit from upper left
    ex, ey, er = 730, 640, 308
    circ(wd, ex, ey, er + 14, fill=(110, 200, 255, 90))        # atmosphere
    circ(wd, ex, ey, er, fill=EARTH)
    blob(wd, 600, 520, 92, 11, fill=LAND)
    blob(wd, 820, 470, 74, 23, fill=LAND)
    blob(wd, 690, 700, 104, 37, fill=LAND_D)
    blob(wd, 905, 660, 66, 41, fill=LAND)
    blob(wd, 545, 690, 52, 53, fill=LAND_D)
    for cx, cy, rx in ((580, 470, 86), (790, 560, 104), (660, 640, 78),
                       (880, 760, 92), (520, 610, 60), (760, 410, 64)):
        ell(wd, cx, cy, rx, rx * 0.30, fill=(255, 255, 255, 235))
        ell(wd, cx + rx * 0.4, cy + 12, rx * 0.7, rx * 0.24, fill=(255, 255, 255, 205))
    ell(wd, ex - 150, ey - 190, 150, 62, fill=EARTH_L)               # sunlit limb
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse(box(wx - wr + 44, wy - wr + 44,
                                      wx + wr - 44, wy + wr - 44), fill=255)
    img.paste(Image.alpha_composite(img, win), (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.arc(box(wx - wr + 44, wy - wr + 44, wx + wr - 44, wy + wr - 44),
          start=118, end=232, fill=(190, 225, 255, 160), width=7 * S)

    # ---- floating props behind the corgi ----
    # stray noodle orbiting like a tiny ring, top left
    ring = [(168 + 92 * math.cos(a), 196 + 30 * math.sin(a))
            for a in [i * math.tau / 60 for i in range(60)]]
    line(d, ring + [ring[0]], NOODLE_D, 9)
    line(d, ring + [ring[0]], NOODLE, 5)
    # halved egg drifting
    rot_ell(d, 150, 392, 46, 58, -24, fill=WHITE, outline=INK, width=5 * S)
    rot_ell(d, 150, 392, 24, 30, -24, fill=(255, 176, 44))
    circ(d, 141, 380, 7, fill=(255, 214, 120))
    # narutomaki slice drifting
    circ(d, 918, 150, 40, fill=WHITE, outline=INK, width=5 * S)
    spiral = [(918 + (4 + 26 * t) * math.cos(t * 4.4 * math.pi),
               150 + (4 + 26 * t) * math.sin(t * 4.4 * math.pi))
              for t in [i / 50 for i in range(51)]]
    line(d, spiral, PINK, 8)

    # ================= corgi =================
    # backpack peeking behind the suit
    rot_rrect(d, 268, 640, 150, 240, 44, 14, fill=(240, 116, 52),
              outline=INK, width=6 * S)
    rot_rrect(d, 268, 596, 104, 74, 22, 14, fill=(255, 176, 92))
    circ(d, 238, 700, 17, fill=(84, 200, 220), outline=INK, width=4 * S)

    # tail nub wagging out of the suit
    rot_ell(d, 282, 782, 62, 42, -32, fill=ORANGE, outline=INK, width=6 * S)
    rot_ell(d, 248, 800, 30, 24, -32, fill=CREAM)

    # splayed little legs in suit trousers + orange boots
    for cx, cy, deg in ((372, 856, 38), (540, 872, -30)):
        rot_rrect(d, cx, cy, 104, 150, 46, deg, fill=WHITE, outline=INK, width=6 * S)
        bx = cx + 74 * math.sin(math.radians(deg)) * (1 if deg > 0 else -1) * -1
        rot_ell(d, cx - 58 * math.sin(math.radians(deg)), cy + 76, 58, 36, deg,
                fill=(240, 116, 52), outline=INK, width=6 * S)
        rot_ell(d, cx - 58 * math.sin(math.radians(deg)), cy + 88, 58, 18, deg,
                fill=(198, 82, 34))

    # torso: plump white suit tilted as he floats
    rot_ell(d, 452, 668, 196, 178, -12, fill=WHITE, outline=INK, width=7 * S)
    rot_ell(d, 348, 756, 92, 84, -12, fill=SUIT_SH)            # soft shading
    rot_ell(d, 452, 668, 196, 178, -12, outline=INK, width=7 * S)
    # belly patch + belt
    rot_ell(d, 478, 734, 100, 86, -12, fill=(255, 248, 236))
    belt = rot_pts(452, 668, [(-176, 118), (176, 118), (158, 152), (-158, 152)], -12)
    poly(d, belt, fill=(240, 116, 52))
    rot_ell(d, 452, 668, 196, 178, -12, outline=INK, width=7 * S)
    circ(d, 492, 802, 20, fill=(255, 205, 92), outline=INK, width=5 * S)
    # chest control panel
    rot_rrect(d, 452, 672, 116, 88, 20, -12, fill=(52, 72, 120),
              outline=INK, width=5 * S)
    for bx, by, c in ((422, 652, RED), (458, 644, (84, 220, 140)),
                      (494, 638, (255, 205, 92))):
        circ(d, bx, by, 13, fill=c, outline=INK, width=3 * S)
    line(d, rot_pts(452, 672, [(-36, 26), (36, 26)], -12), (150, 220, 255), 9)
    # paw-print mission patch on the backpack
    circ(d, 240, 642, 30, fill=(52, 128, 220), outline=WHITE, width=5 * S)
    ell(d, 240, 652, 13, 10, fill=WHITE)
    for dx, dy in ((-18, -10), (-6, -18), (6, -18), (18, -10)):
        ell(d, 240 + dx, 642 + dy, 6.5, 8.5, fill=WHITE)

    # left arm reaching along the belly to steady the cup
    line(d, bez((322, 676), (320, 786), (440, 848), (562, 824)), INK, 62)
    line(d, bez((322, 676), (320, 786), (440, 848), (562, 824)), WHITE, 48)

    # ---- head inside the helmet ----
    hx, hy = 418, 392
    # big upright corgi ears
    for sgn, tipx in ((-1, 322), (1, 516)):
        ear = [(hx + sgn * 112, hy - 58), (tipx, hy - 204), (hx + sgn * 30, hy - 124)]
        poly(d, ear, fill=ORANGE, outline=INK, width=7 * S)
        inner = [(hx + sgn * 90, hy - 80), (hx + sgn * 96, hy - 168),
                 (hx + sgn * 44, hy - 118)]
        poly(d, inner, fill=PINK)
    # head
    ell(d, hx, hy, 168, 148, fill=ORANGE, outline=INK, width=7 * S)
    ell(d, hx - 118, hy + 66, 62, 56, fill=ORANGE)             # cheek fluff
    ell(d, hx + 118, hy + 66, 62, 56, fill=ORANGE)
    # white blaze + muzzle
    poly(d, [(hx - 16, hy - 148), (hx + 24, hy - 148), (hx + 58, hy - 30),
             (hx + 66, hy + 40), (hx + 30, hy + 128), (hx - 34, hy + 128),
             (hx - 62, hy + 30), (hx - 48, hy - 40)],
         fill=CREAM)
    ell(d, hx + 8, hy + 82, 96, 66, fill=CREAM)
    # rosy cheeks
    ell(d, hx - 116, hy + 58, 34, 20, fill=(248, 148, 128))
    ell(d, hx + 128, hy + 52, 34, 20, fill=(248, 148, 128))
    # happy raised brows
    line(d, bez((hx - 108, hy - 74), (hx - 82, hy - 96), (hx - 46, hy - 96),
                (hx - 30, hy - 76)), INK, 10)
    line(d, bez((hx + 48, hy - 80), (hx + 76, hy - 102), (hx + 112, hy - 98),
                (hx + 126, hy - 74)), INK, 10)
    # eyes glancing sideways at the noodles (the comedy)
    for exx in (hx - 70, hx + 84):
        ell(d, exx, hy - 26, 30, 38, fill=WHITE, outline=INK, width=5 * S)
        circ(d, exx + 13, hy - 16, 17, fill=INK)
        circ(d, exx + 19, hy - 24, 6, fill=WHITE)
        circ(d, exx + 6, hy - 6, 3.5, fill=WHITE)
    # nose
    ell(d, hx + 10, hy + 52, 34, 24, fill=INK)
    ell(d, hx - 2, hy + 44, 12, 7, fill=(255, 255, 255, 200))
    # open slurping mouth, noodle entering the corner
    ell(d, hx + 34, hy + 112, 46, 34, fill=(120, 36, 48), outline=INK, width=5 * S)
    ell(d, hx + 30, hy + 128, 30, 16, fill=(255, 120, 140))   # tongue
    line(d, bez((hx - 52, hy + 92), (hx - 26, hy + 118), (hx - 2, hy + 120),
                (hx + 8, hy + 104)), INK, 8)

    # helmet: glass bubble + rim + collar. The glass goes on its own layer
    # and is alpha-composited, so the face stays clearly visible through it.
    glass = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd2 = ImageDraw.Draw(glass)
    circ(gd2, hx + 6, hy - 8, 222, fill=(170, 220, 255, 30))
    line(gd2, bez((hx - 152, hy - 152), (hx - 200, hy - 60), (hx - 196, hy + 30),
                  (hx - 160, hy + 98)), (255, 255, 255, 150), 16)  # glass shine
    circ(gd2, hx - 170, hy - 130, 11, fill=(255, 255, 255, 190))
    img = Image.alpha_composite(img, glass)
    d = ImageDraw.Draw(img, "RGBA")
    d.arc(box(hx + 6 - 222, hy - 8 - 222, hx + 6 + 222, hy - 8 + 222),
          start=96, end=300, fill=(240, 248, 255), width=13 * S)
    d.arc(box(hx + 6 - 222, hy - 8 - 222, hx + 6 + 222, hy - 8 + 222),
          start=300, end=96, fill=(190, 208, 234), width=13 * S)
    d.arc(box(hx + 6 - 222, hy - 8 - 222, hx + 6 + 222, hy - 8 + 222),
          start=0, end=360, fill=INK, width=4 * S)
    rot_rrect(d, hx + 6, hy + 198, 262, 54, 27, -6, fill=METAL,
              outline=INK, width=6 * S)                        # collar ring
    circ(d, hx - 112, hy + 190, 13, fill=RED, outline=INK, width=4 * S)
    circ(d, hx + 122, hy + 180, 13, fill=(84, 220, 140), outline=INK, width=4 * S)

    # ---- ramen cup, tilted, escaping broth ----
    cx, cy = 700, 756
    cup = [(cx - 132, cy - 96), (cx + 132, cy - 118), (cx + 96, cy + 128),
           (cx - 88, cy + 142)]
    poly(d, cup, fill=RED, outline=INK, width=7 * S)
    poly(d, [(cx - 132, cy - 96), (cx - 40, cy - 104), (cx - 30, cy + 140),
             (cx - 88, cy + 142)], fill=RED_D)                 # shading
    # label band
    poly(d, [(cx - 122, cy - 6), (cx + 124, cy - 28), (cx + 114, cy + 52),
             (cx - 112, cy + 72)], fill=CREAM)
    text(d, cx + 22, cy + 20, "RAMEN", 48, RED_D)
    # broth surface + noodle mound
    ell(d, cx, cy - 106, 134, 40, fill=(255, 176, 84), outline=INK, width=6 * S)
    ell(d, cx - 6, cy - 112, 108, 30, fill=(255, 198, 110))
    for i, ph in enumerate((0.0, 1.4, 2.8)):
        line(d, wave(cx - 96, cy - 118 + i * 13, cx + 96, cy - 126 + i * 13,
                     9, 3, ph), NOODLE_D, 10)
        line(d, wave(cx - 96, cy - 118 + i * 13, cx + 96, cy - 126 + i * 13,
                     9, 3, ph), NOODLE, 6)
    # narutomaki + spring onion on top
    circ(d, cx - 74, cy - 122, 24, fill=WHITE, outline=INK, width=4 * S)
    line(d, [(cx - 74 + (3 + 15 * t) * math.cos(t * 4 * math.pi),
              cy - 122 + (3 + 15 * t) * math.sin(t * 4 * math.pi))
             for t in [i / 40 for i in range(41)]], PINK, 6)
    for ox, oy in ((58, -128), (86, -112), (34, -106)):
        circ(d, cx + ox, cy + oy, 10, fill=(84, 200, 110), outline=INK, width=3 * S)
        circ(d, cx + ox, cy + oy, 4.5, fill=(220, 255, 220))

    # paw steadying the cup
    rot_ell(d, 572, 834, 52, 42, -18, fill=ORANGE, outline=INK, width=6 * S)
    for dx in (-24, 0, 24):
        line(d, [(572 + dx, 806), (576 + dx, 828)], INK, 6)

    # ---- right arm + chopsticks lifting a noodle bundle ----
    line(d, bez((596, 624), (682, 592), (714, 526), (700, 462)), INK, 60)
    line(d, bez((596, 624), (682, 592), (714, 526), (700, 462)), WHITE, 46)
    # noodles: from cup up to the chopstick tips, then one strand to the mouth
    tip = (618, 420)
    for i, ph in enumerate((0.0, 1.1, 2.2, 3.3)):
        pts = wave(cx - 30 + i * 22, cy - 130, tip[0] + i * 7, tip[1] + 26,
                   17, 2.4, ph)
        line(d, pts, NOODLE_D, 11)
        line(d, pts, NOODLE, 7)
    # dangling loops below the bundle
    for i, ph in enumerate((0.5, 2.0)):
        pts = wave(tip[0] + 6 + i * 16, tip[1] + 30, tip[0] + 40 + i * 22,
                   tip[1] + 138, 15, 1.6, ph)
        line(d, pts, NOODLE_D, 10)
        line(d, pts, NOODLE, 6)
    # the slurp strand: bundle -> mouth corner
    slurp = bez((tip[0] - 4, tip[1] + 16), (560, 470), (512, 496),
                (hx + 66, hy + 104))
    line(d, slurp, NOODLE_D, 12)
    line(d, slurp, NOODLE, 8)
    # chopsticks over the noodles, paw gripping them
    line(d, [(744, 454), (600, 398)], (146, 92, 44), 15)
    line(d, [(750, 420), (622, 382)], (172, 112, 56), 15)
    line(d, [(744, 454), (600, 398)], (196, 140, 80), 6)
    rot_ell(d, 700, 458, 52, 44, 24, fill=ORANGE, outline=INK, width=6 * S)
    for dx, dy in ((-24, -18), (2, -26), (26, -16)):
        line(d, [(700 + dx, 458 + dy), (706 + dx, 458 + dy + 24)], INK, 6)

    # ---- zero-gravity comedy: escaping droplets + noodle heart ----
    for x, y, r in ((806, 596, 15), (856, 520, 11), (770, 500, 9),
                    (884, 640, 13), (238, 540, 10), (196, 640, 13),
                    (820, 300, 10), (120, 800, 12)):
        circ(d, x, y, r, fill=(255, 190, 96, 235), outline=INK, width=3 * S)
        circ(d, x - r * 0.35, y - r * 0.35, r * 0.32, fill=(255, 240, 210))
    heart = []
    for i in range(81):
        t = i / 80 * math.tau
        hx_ = 16 * math.sin(t) ** 3
        hy_ = (13 * math.cos(t) - 5 * math.cos(2 * t)
               - 2 * math.cos(3 * t) - math.cos(4 * t))
        heart.append((150 + hx_ * 3.4, 700 - hy_ * 3.4))
    line(d, heart, NOODLE_D, 10)
    line(d, heart, NOODLE, 6)
    # sparkle stars in the cabin
    for x, y, r in ((108, 116, 20), (922, 858, 24), (864, 928, 16), (96, 918, 17)):
        poly(d, [(x, y - r), (x + r * 0.26, y - r * 0.26), (x + r, y),
                 (x + r * 0.26, y + r * 0.26), (x, y + r),
                 (x - r * 0.26, y + r * 0.26), (x - r, y),
                 (x - r * 0.26, y - r * 0.26)], fill=(255, 226, 140))

    # warm vignette
    vig = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse(box(-260, -260, W + 260, W + 260), outline=(8, 8, 30, 150), width=190 * S)
    img = Image.alpha_composite(img, vig.filter(ImageFilter.GaussianBlur(70 * S)))

    out = img.convert("RGB").resize((W, W), Image.LANCZOS)
    here = os.path.dirname(os.path.abspath(__file__))
    paths = [os.path.join(here, "output", "entry.png")]
    if os.path.isdir("/output") or os.access("/", os.W_OK):
        paths.append("/output/entry.png")
    for path in paths:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            out.save(path, "PNG", optimize=True)
            print("wrote", path, os.path.getsize(path), "bytes")
        except OSError as exc:
            print("skip", path, exc)


if __name__ == "__main__":
    main()
