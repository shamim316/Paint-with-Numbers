#!/usr/bin/env python3
"""Generate flat, poster-style source illustrations of world landmarks.

These are original procedural drawings (layered flat-color polygons) used as
input for generate.py. Replace any file in pipeline/sources/ with your own
flat-style illustration (same filename) to use different art.

Usage: python3 make_sources.py [landmark-id ...]
"""

import math
import os

from PIL import Image, ImageDraw

W, H = 1200, 1500
OUT_DIR = os.path.join(os.path.dirname(__file__), "sources")


def canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), "#ffffff")
    return img, ImageDraw.Draw(img)


def sky(d: ImageDraw.ImageDraw, colors: list[str], horizon: float) -> None:
    """Horizontal sky bands from top down to the horizon line."""
    hpx = int(H * horizon)
    n = len(colors)
    for i, c in enumerate(colors):
        d.rectangle([0, hpx * i // n, W, hpx * (i + 1) // n], fill=c)


def sun(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: str = "#ffd98a") -> None:
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


def cloud(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, color: str = "#f6f2ea") -> None:
    for dx, dy, rr in [(-1.1, 0.15, 0.55), (0, -0.2, 0.75), (1.0, 0.1, 0.6), (0, 0.3, 1.5)]:
        r = rr * s
        x, y = cx + dx * s, cy + dy * s
        if rr == 1.5:  # flat base
            d.ellipse([x - r, y - 0.45 * s, x + r, y + 0.45 * s], fill=color)
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def quad_curve(p0, p1, p2, n=16):
    """Sample a quadratic bezier."""
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    return pts


def onion_dome(d, cx, base_y, rw, rh, color):
    """Onion dome: bulb sampled from beziers + pointed tip."""
    tip = (cx, base_y - rh)
    left = quad_curve((cx - rw, base_y - rh * 0.42), (cx - rw * 1.12, base_y - rh * 0.78), tip)
    right = quad_curve(tip, (cx + rw * 1.12, base_y - rh * 0.78), (cx + rw, base_y - rh * 0.42))
    bottom_l = quad_curve((cx - rw * 0.62, base_y), (cx - rw * 1.02, base_y - rh * 0.12), (cx - rw, base_y - rh * 0.42))
    bottom_r = quad_curve((cx + rw, base_y - rh * 0.42), (cx + rw * 1.02, base_y - rh * 0.12), (cx + rw * 0.62, base_y))
    d.polygon(bottom_l + left + right + bottom_r, fill=color)


def arch_opening(d, cx, top_y, bottom_y, w, color):
    """Pointed/rounded arch opening (door/window)."""
    r = w / 2
    d.rectangle([cx - r, top_y + r, cx + r, bottom_y], fill=color)
    d.pieslice([cx - r, top_y, cx + r, top_y + 2 * r], 180, 360, fill=color)


# ---------------------------------------------------------------- landmarks

def eiffel_tower():
    img, d = canvas()
    sky(d, ["#aee1f5", "#c5eaf7", "#e2f4fa"], 0.82)
    sun(d, 950, 220, 95)
    cloud(d, 230, 300, 75)
    cloud(d, 820, 480, 55)
    # park ground
    d.rectangle([0, H * 0.82, W, H], fill="#9fce7e")
    d.rectangle([0, H * 0.90, W, H], fill="#8bbf6b")
    # distant trees
    for cx, s in [(110, 70), (250, 55), (1010, 65), (1130, 50)]:
        d.ellipse([cx - s, H * 0.82 - 1.6 * s, cx + s, H * 0.82 + 0.2 * s], fill="#6faa54")
        d.rectangle([cx - 9, H * 0.82, cx + 9, H * 0.86], fill="#7a5a3c")
    iron, iron_dark = "#7a5546", "#5d4034"
    cx, base = W / 2, H * 0.86
    # curved legs via bezier outlines
    outer_l = quad_curve((cx - 340, base), (cx - 120, H * 0.44), (cx - 34, H * 0.17))
    outer_r = quad_curve((cx + 34, H * 0.17), (cx + 120, H * 0.44), (cx + 340, base))
    d.polygon(outer_l + outer_r, fill=iron)
    # arch cutout between the legs (sky shows through)
    arch = quad_curve((cx - 205, base), (cx, H * 0.60), (cx + 205, base))
    d.polygon(arch, fill="#9fce7e")
    # platforms
    d.rectangle([cx - 250, H * 0.575, cx + 250, H * 0.605], fill=iron_dark)
    d.rectangle([cx - 140, H * 0.415, cx + 140, H * 0.44], fill=iron_dark)
    d.rectangle([cx - 58, H * 0.185, cx + 58, H * 0.205], fill=iron_dark)
    # top spire
    d.polygon([(cx - 26, H * 0.185), (cx + 26, H * 0.185), (cx + 10, H * 0.10), (cx - 10, H * 0.10)], fill=iron)
    d.rectangle([cx - 5, H * 0.055, cx + 5, H * 0.10], fill=iron_dark)
    return img


def big_ben():
    img, d = canvas()
    sky(d, ["#f7c58f", "#f9d7a8", "#fbe7c4"], 0.84)  # golden-hour London
    sun(d, 260, 300, 105, "#ffe9b0")
    cloud(d, 880, 260, 70, "#fdf3df")
    cloud(d, 640, 460, 50, "#fdf3df")
    # Thames + embankment
    d.rectangle([0, H * 0.84, W, H], fill="#6b93b4")
    d.rectangle([0, H * 0.955, W, H], fill="#5a80a0")
    stone, stone_dark, roof = "#c9a86a", "#a9884e", "#6d7f6b"
    ground = H * 0.84
    # parliament wing
    d.rectangle([70, H * 0.62, 760, ground], fill=stone)
    d.rectangle([70, H * 0.60, 760, H * 0.62], fill=stone_dark)
    for i in range(9):  # windows
        x = 120 + i * 72
        arch_opening(d, x, H * 0.66, H * 0.74, 34, stone_dark)
        arch_opening(d, x, H * 0.76, ground - 18, 34, stone_dark)
    # small pinnacles on the wing
    for i in range(5):
        x = 130 + i * 150
        d.polygon([(x - 16, H * 0.60), (x + 16, H * 0.60), (x, H * 0.545)], fill=stone_dark)
    # clock tower
    tx, tw = 900, 200
    d.rectangle([tx - tw / 2, H * 0.30, tx + tw / 2, ground], fill=stone)
    d.rectangle([tx - tw / 2 - 14, H * 0.285, tx + tw / 2 + 14, H * 0.315], fill=stone_dark)
    # belfry + spire
    d.rectangle([tx - tw / 2 + 10, H * 0.235, tx + tw / 2 - 10, H * 0.285], fill=stone_dark)
    d.polygon([(tx - tw / 2 - 6, H * 0.235), (tx + tw / 2 + 6, H * 0.235), (tx, H * 0.115)], fill=roof)
    d.rectangle([tx - 6, H * 0.075, tx + 6, H * 0.115], fill=stone_dark)
    # clock face
    cy = H * 0.375
    d.ellipse([tx - 82, cy - 82, tx + 82, cy + 82], fill=stone_dark)
    d.ellipse([tx - 66, cy - 66, tx + 66, cy + 66], fill="#f5efdc")
    d.polygon([(tx - 7, cy), (tx + 7, cy), (tx, cy - 48)], fill="#3d3a33")
    d.polygon([(tx, cy - 7), (tx, cy + 7), (tx + 36, cy + 14)], fill="#3d3a33")
    # tower windows
    for i in range(3):
        y = H * (0.50 + i * 0.10)
        arch_opening(d, tx, y, y + H * 0.055, 42, stone_dark)
    return img


def taj_mahal():
    img, d = canvas()
    sky(d, ["#f6b8c8", "#f9cdd6", "#fbdfe0"], 0.78)  # dawn pink
    sun(d, 600, 250, 110, "#ffe8c9")
    cloud(d, 220, 380, 60, "#fdeef0")
    cloud(d, 990, 320, 65, "#fdeef0")
    # garden + reflecting pool
    d.rectangle([0, H * 0.78, W, H], fill="#8fbf7a")
    d.rectangle([W / 2 - 110, H * 0.83, W / 2 + 110, H], fill="#7fb3c9")
    marble, shade, accent = "#f3ece0", "#d8cdb9", "#c98f6b"
    plinth_y, cx = H * 0.78, W / 2
    # plinth
    d.rectangle([120, H * 0.745, W - 120, plinth_y], fill="#e8dfcf")
    # minarets
    for mx in [170, 370, W - 370, W - 170]:
        d.polygon([(mx - 22, H * 0.745), (mx + 22, H * 0.745), (mx + 15, H * 0.42), (mx - 15, H * 0.42)], fill=marble)
        for fy in [0.65, 0.53]:
            d.rectangle([mx - 26, H * fy, mx + 26, H * fy + 12], fill=shade)
        d.ellipse([mx - 20, H * 0.385, mx + 20, H * 0.425], fill=shade)
    # main block
    d.rectangle([cx - 260, H * 0.545, cx + 260, H * 0.745], fill=marble)
    # side arches
    for ax in [cx - 190, cx + 190]:
        arch_opening(d, ax, H * 0.585, H * 0.655, 76, shade)
        arch_opening(d, ax, H * 0.672, H * 0.742, 76, shade)
    # central iwan
    d.rectangle([cx - 105, H * 0.50, cx + 105, H * 0.745], fill=marble)
    d.rectangle([cx - 105, H * 0.50, cx + 105, H * 0.52], fill=shade)
    arch_opening(d, cx, H * 0.545, H * 0.742, 130, shade)
    arch_opening(d, cx, H * 0.575, H * 0.742, 96, "#b7a98f")
    # small domes flanking the main dome
    for sx in [cx - 190, cx + 190]:
        onion_dome(d, sx, H * 0.545, 52, 84, marble)
    # main dome on drum
    d.rectangle([cx - 92, H * 0.475, cx + 92, H * 0.50], fill=shade)
    onion_dome(d, cx, H * 0.475, 118, 205, marble)
    d.rectangle([cx - 4, H * 0.245, cx + 4, H * 0.275], fill=accent)
    d.ellipse([cx - 9, H * 0.228, cx + 9, H * 0.250], fill=accent)
    return img


def sydney_opera_house():
    img, d = canvas()
    sky(d, ["#7fc4e8", "#a3d6ef", "#c8e8f6"], 0.72)
    sun(d, 230, 250, 100)
    cloud(d, 900, 300, 70)
    cloud(d, 620, 180, 50)
    # harbour
    d.rectangle([0, H * 0.72, W, H], fill="#3f7fae")
    d.rectangle([0, H * 0.88, W, H], fill="#356d97")
    shell, shell_shade = "#f7f4ec", "#d9d3c4"
    base_y = H * 0.72
    # podium
    d.rectangle([90, base_y - 26, W - 90, base_y + 40], fill="#c9b797")
    # three pairs of pointed sails, growing toward the right
    sails = [
        (250, 0.62, 150),
        (520, 0.52, 200),
        (830, 0.44, 250),
    ]
    for cx, top_f, spread in sails:
        top = H * top_f
        y0 = base_y - 26
        # back (shaded) sail: smaller, peak shifted left
        b_peak = (cx - spread * 0.05, top + 60)
        back = quad_curve((cx - spread * 0.62, y0), (cx - spread * 0.42, top + 90), b_peak)
        d.polygon(back + [(cx + spread * 0.18, y0)], fill=shell_shade)
        # front sail: concave leading edge rising to a sharp peak, straight drop
        f_peak = (cx + spread * 0.38, top)
        front = quad_curve((cx - spread * 0.34, y0), (cx - spread * 0.02, top + 30), f_peak)
        d.polygon(front + [(cx + spread * 0.58, y0)], fill=shell)
    # ferry
    d.rectangle([180, H * 0.80, 360, H * 0.835], fill="#f0e9d8")
    d.rectangle([220, H * 0.775, 320, H * 0.80], fill="#4a7a5c")
    return img


def golden_gate_bridge():
    img, d = canvas()
    sky(d, ["#ffd9a0", "#ffe4b8", "#fceccd"], 0.66)  # sunset fog
    sun(d, 600, 300, 120, "#ffca7a")
    # bay + fog bank
    d.rectangle([0, H * 0.66, W, H], fill="#4e7d9e")
    d.rectangle([0, H * 0.87, W, H], fill="#42708f")
    cloud(d, 200, H * 0.70, 90, "#f3e3cd")
    cloud(d, 1020, H * 0.72, 80, "#f3e3cd")
    red, red_dark = "#c8502e", "#a03e23"
    deck_y = H * 0.62
    # hills at both ends
    d.polygon([(0, H * 0.66), (0, H * 0.52), (150, H * 0.56), (250, H * 0.66)], fill="#8a9a5b")
    d.polygon([(W, H * 0.66), (W, H * 0.50), (1040, H * 0.55), (950, H * 0.66)], fill="#8a9a5b")
    # towers
    for tx in [340, 860]:
        d.rectangle([tx - 26, H * 0.24, tx + 26, H * 0.72], fill=red)
        for fy in [0.30, 0.40, 0.50]:  # cross braces
            d.rectangle([tx - 40, H * fy, tx + 40, H * fy + 20], fill=red_dark)
    # main cables (thick bezier strokes as polygons) + suspenders hanging from them
    def cable_y(p0, p1, p2, x):
        # solve t for x on the quadratic (x is monotonic here), return y
        lo, hi = 0.0, 1.0
        for _ in range(24):
            t = (lo + hi) / 2
            xt = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
            lo, hi = (t, hi) if xt < x else (lo, t)
        t = (lo + hi) / 2
        return (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]

    spans = [
        ((0, H * 0.30), (170, deck_y - 40), (340, H * 0.24)),
        ((340, H * 0.24), (600, deck_y + 20), (860, H * 0.24)),
        ((860, H * 0.24), (1030, deck_y - 40), (W, H * 0.30)),
    ]
    for p0, p1, p2 in spans:
        for x in range(int(p0[0]) + 40, int(p2[0]) - 20, 62):
            d.rectangle([x - 4, cable_y(p0, p1, p2, x), x + 4, deck_y], fill=red)
    for p0, p1, p2 in spans:
        top = quad_curve(p0, p1, p2, 24)
        bot = [(x, y + 14) for x, y in reversed(top)]
        d.polygon(top + bot, fill=red_dark)
    # deck
    d.rectangle([0, deck_y, W, deck_y + 34], fill=red)
    d.rectangle([0, deck_y + 34, W, deck_y + 48], fill=red_dark)
    # sailboat
    d.polygon([(560, H * 0.83), (700, H * 0.83), (670, H * 0.86), (590, H * 0.86)], fill="#f0e9d8")
    d.polygon([(628, H * 0.83), (628, H * 0.73), (688, H * 0.815)], fill="#f7f2e4")
    return img


def statue_of_liberty():
    img, d = canvas()
    sky(d, ["#8fb8dd", "#aecbe6", "#cfe0f0"], 0.80)
    sun(d, 950, 230, 95, "#f8e3a9")
    cloud(d, 260, 330, 70)
    cloud(d, 760, 200, 50)
    # harbor + island
    d.rectangle([0, H * 0.80, W, H], fill="#4a7a9b")
    d.polygon([(180, H * 0.86), (W - 180, H * 0.86), (W - 120, H), (120, H)], fill="#79a86a")
    green, green_dark, stone = "#5f9b8c", "#4a7f72", "#b9a184"
    cx = W / 2
    # pedestal
    d.polygon([(cx - 190, H * 0.86), (cx + 190, H * 0.86), (cx + 150, H * 0.76), (cx - 150, H * 0.76)], fill=stone)
    d.rectangle([cx - 120, H * 0.62, cx + 120, H * 0.76], fill="#a68e71")
    d.rectangle([cx - 138, H * 0.60, cx + 138, H * 0.62], fill=stone)
    # robe (body)
    d.polygon([(cx - 108, H * 0.60), (cx + 108, H * 0.60), (cx + 66, H * 0.335), (cx - 52, H * 0.335)], fill=green)
    # left arm holding tablet
    d.polygon([(cx - 52, H * 0.40), (cx - 118, H * 0.44), (cx - 122, H * 0.395), (cx - 56, H * 0.365)], fill=green)
    d.polygon([(cx - 148, H * 0.345), (cx - 104, H * 0.335), (cx - 96, H * 0.435), (cx - 140, H * 0.445)], fill=green_dark)  # tablet
    # torch arm raised
    d.polygon([(cx + 34, H * 0.345), (cx + 78, H * 0.335), (cx + 108, H * 0.20), (cx + 76, H * 0.195)], fill=green)
    d.rectangle([cx + 80, H * 0.155, cx + 104, H * 0.20], fill=green_dark)   # torch grip
    d.polygon([(cx + 70, H * 0.155), (cx + 114, H * 0.155), (cx + 92, H * 0.095)], fill="#f2b23e")  # flame
    # head + crown: band above the face, 7 spikes fanning out
    hy = H * 0.295
    d.ellipse([cx - 32, hy - 36, cx + 32, hy + 36], fill=green)
    d.polygon([(cx - 36, hy - 12), (cx + 36, hy - 12), (cx + 28, hy - 42), (cx - 28, hy - 42)], fill=green_dark)
    for i in range(7):  # crown rays fan from the band
        a = math.pi * (1 - (0.2 + 0.6 * i / 6))  # from ~144deg down to ~36deg
        bx, by = cx + 30 * math.cos(a), hy - 34 - 6 * math.sin(a)
        tipx, tipy = cx + 78 * math.cos(a), hy - 34 - 52 * math.sin(a)
        px, py = 8 * math.sin(a), 8 * math.cos(a)  # perpendicular half-width
        d.polygon([(bx - px, by + py), (bx + px, by - py), (tipx, tipy)], fill=green_dark)
    return img


def pyramids_of_giza():
    img, d = canvas()
    sky(d, ["#f9c46f", "#fbd48d", "#fce4ae"], 0.70)
    sun(d, 330, 260, 130, "#fff0bd")
    # desert
    d.rectangle([0, H * 0.70, W, H], fill="#e8c07c")
    d.polygon([(0, H * 0.86), (W, H * 0.80), (W, H), (0, H)], fill="#d9ad64")
    lit, dark = "#d9a558", "#b07f3e"
    def pyramid(cx, base_y, half, height):
        apex = (cx + half * 0.18, base_y - height)
        d.polygon([(cx - half, base_y), apex, (cx + half * 0.30, base_y)], fill=lit)
        d.polygon([(cx + half * 0.30, base_y), apex, (cx + half, base_y)], fill=dark)
    pyramid(880, H * 0.72, 300, 430)   # Khufu
    pyramid(430, H * 0.74, 250, 350)   # Khafre
    pyramid(130, H * 0.76, 150, 190)   # Menkaure
    # palms
    for px in [1000, 1080]:
        d.rectangle([px - 7, H * 0.76, px + 7, H * 0.86], fill="#7a5a3c")
        for a in range(6):
            ang = math.pi * (0.15 + 0.7 * a / 5)
            d.ellipse([px + 55 * math.cos(ang) - 34, H * 0.755 - 45 * math.sin(ang) - 14,
                       px + 55 * math.cos(ang) + 34, H * 0.755 - 45 * math.sin(ang) + 14], fill="#6faa54")
    # camel silhouette
    d.polygon([(220, H * 0.90), (250, H * 0.865), (285, H * 0.875), (320, H * 0.86), (350, H * 0.90),
               (340, H * 0.90), (335, H * 0.955), (322, H * 0.955), (318, H * 0.905),
               (255, H * 0.905), (250, H * 0.955), (237, H * 0.955), (232, H * 0.90)], fill="#8a6a44")
    return img


def christ_the_redeemer():
    img, d = canvas()
    sky(d, ["#8ecfe3", "#aadcec", "#cdebf3"], 0.74)
    sun(d, 950, 240, 100)
    cloud(d, 250, 320, 70)
    cloud(d, 700, 420, 55)
    # sea + city hint
    d.rectangle([0, H * 0.74, W, H], fill="#4b88a8")
    # Sugarloaf in the distance
    dome = quad_curve((760, H * 0.74), (830, H * 0.44), (900, H * 0.74))
    d.polygon(dome, fill="#7fa06a")
    # Corcovado mountain
    d.polygon([(0, H), (0, H * 0.72), (240, H * 0.52), (470, H * 0.45), (640, H * 0.55), (700, H), ], fill="#5c8a4e")
    d.polygon([(120, H), (300, H * 0.60), (520, H * 0.52), (620, H), ], fill="#4d7841")
    stone = "#e9e4d8"
    cx, top = 420, H * 0.13
    # pedestal on the peak
    d.rectangle([cx - 60, H * 0.415, cx + 60, H * 0.47], fill="#cfc7b4")
    # robe
    d.polygon([(cx - 62, H * 0.415), (cx + 62, H * 0.415), (cx + 34, H * 0.225), (cx - 34, H * 0.225)], fill=stone)
    # outstretched arms
    d.rectangle([cx - 250, H * 0.235, cx + 250, H * 0.268], fill=stone)
    d.rectangle([cx - 250, H * 0.235, cx - 218, H * 0.29], fill=stone)  # hand drops
    d.rectangle([cx + 218, H * 0.235, cx + 250, H * 0.29], fill=stone)
    # head
    d.ellipse([cx - 22, top + 40, cx + 22, top + 92], fill=stone)
    d.rectangle([cx - 12, top + 88, cx + 12, H * 0.225], fill=stone)
    return img


def duomo_milano():
    img, d = canvas()
    sky(d, ["#b9d7ee", "#cee3f3", "#e2eff8"], 0.83)
    sun(d, 220, 240, 95, "#fbe6ae")
    cloud(d, 890, 280, 70)
    cloud(d, 620, 430, 50)
    # piazza
    d.rectangle([0, H * 0.83, W, H], fill="#d8cdbb")
    d.rectangle([0, H * 0.93, W, H], fill="#c5b8a2")
    marble, shade, gold = "#efe7da", "#cbbfa9", "#e0a83f"
    cx, base = W / 2, H * 0.83
    # stepped gothic facade: five bays
    bays = [(500, 0.42), (390, 0.36), (250, 0.30)]  # (half-width, top fraction)
    for half, top_f in bays:
        top = H * top_f
        d.rectangle([cx - half, top, cx + half, base], fill=marble)
        d.polygon([(cx - half, top), (cx + half, top), (cx, top - 130)], fill=marble)
        d.line([(cx - half, top), (cx, top - 130), (cx + half, top)], fill=shade, width=14)
    # portals + rose window
    arch_opening(d, cx, H * 0.62, base - 14, 150, shade)
    arch_opening(d, cx, H * 0.655, base - 14, 108, "#a99a80")
    for ax in [cx - 300, cx + 300]:
        arch_opening(d, ax, H * 0.66, base - 14, 96, shade)
    for ax in [cx - 440, cx + 440]:
        arch_opening(d, ax, H * 0.70, base - 14, 72, shade)
    d.ellipse([cx - 72, H * 0.435, cx + 72, H * 0.435 + 144], fill=shade)
    d.ellipse([cx - 50, H * 0.45, cx + 50, H * 0.45 + 100], fill="#f5efe3")
    d.ellipse([cx - 18, H * 0.472, cx + 18, H * 0.472 + 36], fill=shade)
    # forest of spires
    for i in range(11):
        x = cx - 500 + i * 100
        h_f = 0.20 if i in (0, 10) else (0.17 if i % 2 else 0.14)
        top_f = [0.42, 0.42, 0.36, 0.36, 0.30, 0.30, 0.30, 0.36, 0.36, 0.42, 0.42][i]
        ytop = H * top_f - (130 if abs(i - 5) <= (0 if top_f == 0.30 else 10) else 0)
        d.polygon([(x - 20, H * top_f), (x + 20, H * top_f), (x, H * (top_f - h_f))], fill=shade)
    # central spire with the Madonnina
    d.polygon([(cx - 26, H * 0.30), (cx + 26, H * 0.30), (cx, H * 0.115)], fill=shade)
    d.ellipse([cx - 12, H * 0.085, cx + 12, H * 0.115], fill=gold)
    return img


LANDMARKS = {
    "eiffel-tower": eiffel_tower,
    "big-ben": big_ben,
    "taj-mahal": taj_mahal,
    "sydney-opera-house": sydney_opera_house,
    "golden-gate-bridge": golden_gate_bridge,
    "statue-of-liberty": statue_of_liberty,
    "pyramids-of-giza": pyramids_of_giza,
    "christ-the-redeemer": christ_the_redeemer,
    "duomo-milano": duomo_milano,
}


def main(only: list[str]) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, fn in LANDMARKS.items():
        if only and name not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, f"{name}.png")
        img.save(path)
        print(f"wrote {path}")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
