#!/usr/bin/env python3
"""Cutest Dog Picture Showdown - make.fun entry.

Draws one AI-generated cute dog portrait (a golden retriever puppy in
warm sunset light, wearing a little red bandana) and writes it to
/output/entry.png as a 1024x1024 PNG.

Pure Python standard library only (zlib + struct for the PNG encoder).
Fully deterministic: no randomness without a fixed seed, no network,
no files read, no clock. Running the program twice produces byte-identical
output.

Usage: python3 main.py
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
OUT = os.environ.get("OUTPUT_PATH", "/output/entry.png")

# ---------------------------------------------------------------- canvas

buf = bytearray(W * H * 3)


def _off(x, y):
    return (y * W + x) * 3


def set_px(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        o = _off(x, y)
        buf[o] = rgb[0]
        buf[o + 1] = rgb[1]
        buf[o + 2] = rgb[2]


def blend_px(x, y, rgb, a):
    """Blend rgb over the pixel at (x, y) with coverage a in [0, 1]."""
    if a <= 0.0 or not (0 <= x < W and 0 <= y < H):
        return
    o = _off(x, y)
    if a >= 1.0:
        buf[o] = rgb[0]
        buf[o + 1] = rgb[1]
        buf[o + 2] = rgb[2]
        return
    ia = 1.0 - a
    buf[o] = int(rgb[0] * a + buf[o] * ia + 0.5)
    buf[o + 1] = int(rgb[1] * a + buf[o + 1] * ia + 0.5)
    buf[o + 2] = int(rgb[2] * a + buf[o + 2] * ia + 0.5)


def fill_row(y, x0, x1, rgb):
    """Fast solid horizontal span (clipped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    o = _off(x0, y)
    n = x1 - x0 + 1
    buf[o:o + n * 3] = bytes(rgb) * n


def lerp(c1, c2, t):
    return (int(c1[0] + (c2[0] - c1[0]) * t + 0.5),
            int(c1[1] + (c2[1] - c1[1]) * t + 0.5),
            int(c1[2] + (c2[2] - c1[2]) * t + 0.5))


# ---------------------------------------------------------------- shapes

def disc(cx, cy, r, rgb, alpha=1.0, feather=1.5):
    """Filled circle with a soft (feathered) edge."""
    r2 = r * r
    x0 = max(0, int(cx - r - feather - 1))
    x1 = min(W - 1, int(cx + r + feather + 1))
    y0 = max(0, int(cy - r - feather - 1))
    y1 = min(H - 1, int(cy + r + feather + 1))
    for y in range(y0, y1 + 1):
        dy = y - cy
        dy2 = dy * dy
        if dy2 > (r + feather) ** 2:
            continue
        half = math.sqrt(max(0.0, r2 - dy2))
        xa = int(math.ceil(cx - half))
        xb = int(math.floor(cx + half))
        fill_row(y, xa, xb, rgb) if alpha >= 1.0 else None
        if alpha < 1.0:
            for x in range(xa, xb + 1):
                blend_px(x, y, rgb, alpha)
        # feather the rim
        for x in range(max(x0, xa - 2), xa):
            d = math.hypot(x - cx, dy)
            if d <= r + feather:
                blend_px(x, y, rgb, alpha * (1.0 - (d - r) / feather))
        for x in range(xb + 1, min(x1, xb + 3)):
            d = math.hypot(x - cx, dy)
            if d <= r + feather:
                blend_px(x, y, rgb, alpha * (1.0 - (d - r) / feather))


def ellipse(cx, cy, rx, ry, rgb, alpha=1.0, feather=1.5, rot=0.0):
    """Filled ellipse, optionally rotated (degrees), soft edge."""
    th = math.radians(rot)
    co, si = math.cos(th), math.sin(th)
    x0 = max(0, int(cx - max(rx, ry) - feather - 2))
    x1 = min(W - 1, int(cx + max(rx, ry) + feather + 2))
    y0 = max(0, int(cy - max(rx, ry) - feather - 2))
    y1 = min(H - 1, int(cy + max(rx, ry) + feather + 2))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx, dy = x - cx, y - cy
            # rotate point back into ellipse frame
            u = (dx * co + dy * si) / rx
            v = (-dx * si + dy * co) / ry
            d = math.hypot(u, v)
            if d <= 1.0:
                if alpha >= 1.0:
                    set_px(x, y, rgb)
                else:
                    blend_px(x, y, rgb, alpha)
            elif d <= 1.0 + feather / max(rx, ry):
                blend_px(x, y, rgb, alpha * (1.0 - (d - 1.0) * max(rx, ry) / feather))


def poly(points, rgb, alpha=1.0):
    """Filled polygon (even-odd scanline), crisp edge."""
    ys = [p[1] for p in points]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa, xb = int(math.ceil(xs[i])), int(math.floor(xs[i + 1]))
            if alpha >= 1.0:
                fill_row(y, xa, xb, rgb)
            else:
                for x in range(xa, xb + 1):
                    blend_px(x, y, rgb, alpha)


def stroke_line(x1, y1, x2, y2, width, rgb, alpha=1.0):
    """Thick soft line as a chain of discs."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(1.0, width * 0.4)) + 1)
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2.0, rgb, alpha)


def arc(cx, cy, r, a0, a1, width, rgb, alpha=1.0):
    """Thick arc (angles in degrees) as a chain of discs."""
    span = abs(a1 - a0)
    steps = max(4, int(span * r / max(1.0, width * 0.5) / 6) + 1)
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        disc(cx + r * math.cos(a), cy + r * math.sin(a), width / 2.0, rgb, alpha)


def radial_glow(cx, cy, r, rgb, peak_alpha):
    """Soft radial glow fading to transparent at radius r."""
    x0 = max(0, int(cx - r))
    x1 = min(W - 1, int(cx + r))
    y0 = max(0, int(cy - r))
    y1 = min(H - 1, int(cy + r))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = math.hypot(x - cx, y - cy) / r
            if d < 1.0:
                a = peak_alpha * (1.0 - d) * (1.0 - d)
                blend_px(x, y, rgb, a)


# ---------------------------------------------------------------- palette

SKY_TOP = (255, 196, 128)
SKY_MID = (255, 226, 178)
SKY_BOT = (255, 244, 222)
SUN = (255, 186, 96)
FUR = (236, 176, 88)
FUR_DARK = (199, 128, 47)
FUR_DEEP = (172, 104, 36)
FUR_LIGHT = (248, 208, 138)
CREAM = (250, 224, 170)
CREAM_LIGHT = (253, 238, 205)
DARK = (56, 36, 22)
NOSE = (48, 30, 20)
PINK = (238, 128, 126)
TONGUE = (232, 118, 122)
BANDANA = (226, 84, 68)
BANDANA_DARK = (198, 62, 50)
WHITE = (255, 255, 255)

rng = random.Random(20261130)

# ---------------------------------------------------------------- background

# Warm sunset gradient sky.
for y in range(H):
    t = y / (H - 1)
    if t < 0.55:
        c = lerp(SKY_TOP, SKY_MID, t / 0.55)
    else:
        c = lerp(SKY_MID, SKY_BOT, (t - 0.55) / 0.45)
    fill_row(y, 0, W - 1, c)

# Sun glow, upper right behind the head.
radial_glow(716, 238, 330, SUN, 0.55)
disc(716, 238, 92, (255, 214, 140), alpha=0.85, feather=6)
disc(716, 238, 66, (255, 228, 170), alpha=0.9, feather=4)

# Soft bokeh dots, deterministic.
for (bx, by, br, ba) in [
        (150, 190, 26, 0.20), (880, 420, 34, 0.16), (120, 560, 18, 0.22),
        (905, 150, 20, 0.20), (240, 330, 12, 0.24), (820, 640, 15, 0.18),
        (60, 830, 22, 0.15), (965, 830, 26, 0.14), (420, 120, 14, 0.20),
        (180, 760, 10, 0.20)]:
    disc(bx, by, br, (255, 240, 200), alpha=ba, feather=br * 0.5)

# Warm ground band.
ellipse(512, 1120, 760, 190, (244, 212, 158), alpha=0.75, feather=8)
# Soft shadow under the dog.
ellipse(512, 968, 330, 46, (190, 130, 70), alpha=0.28, feather=10)

# ---------------------------------------------------------------- dog body

# Fluffy chest: big rounded body, then scalloped fur edge.
ellipse(512, 940, 330, 330, FUR, feather=2)
# Scallop tufts along the body outline.
for ang in range(200, 341, 12):
    a = math.radians(ang)
    tx = 512 + 318 * math.cos(a)
    ty = 940 + 318 * math.sin(a) * 0.96
    disc(tx, ty, 26, FUR, feather=2)
# Chest blaze (lighter cream centre).
ellipse(512, 880, 190, 210, CREAM, alpha=0.95, feather=6)
ellipse(512, 900, 130, 165, CREAM_LIGHT, alpha=0.9, feather=6)

# ---------------------------------------------------------------- ears (behind head)

ellipse(296, 540, 92, 178, FUR_DARK, feather=2, rot=24)
ellipse(728, 540, 92, 178, FUR_DARK, feather=2, rot=-24)
ellipse(306, 560, 58, 132, FUR_DEEP, alpha=0.85, feather=3, rot=24)
ellipse(718, 560, 58, 132, FUR_DEEP, alpha=0.85, feather=3, rot=-24)
# Ear fur tufts at the tips.
for (ex, ey) in [(232, 690), (258, 706), (792, 690), (766, 706)]:
    disc(ex, ey, 20, FUR_DARK, feather=2)

# ---------------------------------------------------------------- head

ellipse(512, 470, 252, 236, FUR, feather=2)
# Forehead tuft: three soft spikes on top.
for (tx, ty, tr) in [(452, 252, 34), (512, 232, 40), (572, 252, 34)]:
    disc(tx, ty, tr, FUR, feather=2)
disc(512, 246, 30, FUR_LIGHT, alpha=0.7, feather=3)
# Cheek fluff.
for (fx, fy) in [(292, 560), (732, 560), (312, 600), (712, 600)]:
    disc(fx, fy, 26, FUR, feather=2)

# Muzzle / chin: cream patch.
ellipse(512, 596, 168, 118, CREAM, feather=4)
ellipse(512, 640, 118, 74, CREAM_LIGHT, alpha=0.9, feather=4)

# Blush.
disc(352, 566, 34, (244, 150, 120), alpha=0.30, feather=10)
disc(672, 566, 34, (244, 150, 120), alpha=0.30, feather=10)

# ---------------------------------------------------------------- eyes

for ex in (408, 616):
    # Subtle warm rim light around the eye.
    disc(ex, 468, 44, FUR_LIGHT, alpha=0.30, feather=4)
    disc(ex, 470, 42, DARK, feather=1.5)
    # Sparkle highlights: big catchlight + tiny secondary.
    disc(ex - 13, 454, 14, WHITE, feather=2)
    disc(ex + 13, 486, 6, WHITE, alpha=0.9, feather=1.5)
# Happy eyebrows (raised, light golden arcs).
arc(408, 452, 58, 205, 335, 10, FUR_LIGHT, alpha=0.85)
arc(616, 452, 58, 205, 335, 10, FUR_LIGHT, alpha=0.85)

# ---------------------------------------------------------------- nose, mouth, tongue

# Nose: soft rounded shape.
ellipse(512, 580, 46, 32, NOSE, feather=2)
disc(496, 568, 10, (120, 90, 70), alpha=0.8, feather=2)  # nose shine
# Nostrils.
disc(478, 588, 7, (20, 12, 8), feather=1.5)
disc(546, 588, 7, (20, 12, 8), feather=1.5)

# Smile: two arcs meeting under the nose, with a little tongue peeking out.
arc(478, 600, 42, 15, 105, 9, DARK)
arc(546, 600, 42, 75, 165, 9, DARK)
# Tongue.
ellipse(512, 668, 40, 52, TONGUE, feather=3)
ellipse(512, 668, 26, 34, (240, 140, 142), alpha=0.8, feather=3)
stroke_line(512, 640, 512, 700, 4, (200, 90, 95), alpha=0.7)

# ---------------------------------------------------------------- fur texture strokes

# Short lighter strokes around the head rim for a fluffy feel.
# (Screen coords: angle 90 deg is the bottom of the head, where the
# muzzle sits, so strokes skip the 35-145 deg arc.)
for _ in range(160):
    ang = rng.uniform(0, 2 * math.pi)
    deg = math.degrees(ang) % 360
    if 35 < deg < 145:
        continue
    rad = rng.uniform(0.90, 1.0)
    cx = 512 + 252 * rad * math.cos(ang)
    cy = 470 + 236 * rad * math.sin(ang) * 0.98
    ln = rng.uniform(9, 18)
    a2 = ang + math.pi / 2 + rng.uniform(-0.4, 0.4)
    col = FUR_LIGHT if rng.random() < 0.7 else FUR_DARK
    stroke_line(cx, cy, cx + ln * math.cos(a2), cy + ln * math.sin(a2),
                3.5, col, alpha=0.4)
for _ in range(90):
    # Chest strokes only on the upper sides (angles 200-340 deg in
    # screen coords, i.e. the visible top half of the chest).
    ang = math.radians(rng.uniform(205, 335))
    cx = 512 + 300 * math.cos(ang) * rng.uniform(0.75, 1.0)
    cy = 940 + 300 * math.sin(ang) * rng.uniform(0.75, 1.0)
    ln = rng.uniform(10, 20)
    a2 = ang + math.pi / 2 + rng.uniform(-0.4, 0.4)
    col = FUR_LIGHT if rng.random() < 0.7 else FUR_DARK
    stroke_line(cx, cy, cx + ln * math.cos(a2), cy + ln * math.sin(a2),
                3.5, col, alpha=0.4)


# ---------------------------------------------------------------- bandana

# Red bandana folded across the neck, knot on the dog's left.
poly([(330, 688), (694, 688), (512, 856)], BANDANA)
poly([(330, 688), (694, 688), (512, 742)], BANDANA_DARK, alpha=0.55)
# Polka dots on the bandana.
for (dx, dy, dr) in [(430, 730, 9), (594, 730, 9), (512, 772, 10),
                     (470, 716, 7), (554, 716, 7), (512, 712, 7)]:
    disc(dx, dy, dr, WHITE, alpha=0.92, feather=1.5)
# Knot + tails at the side.
disc(700, 700, 22, BANDANA_DARK, feather=2)
poly([(706, 712), (742, 756), (716, 766), (694, 726)], BANDANA_DARK)
poly([(712, 716), (758, 700), (748, 730), (716, 734)], BANDANA)

# ---------------------------------------------------------------- paws

for px in (414, 610):
    ellipse(px, 962, 96, 66, CREAM, feather=3)
    ellipse(px, 950, 78, 50, CREAM_LIGHT, alpha=0.9, feather=3)
    # Toe lines.
    for dx in (-30, 0, 30):
        arc(px + dx, 1000, 26, 250, 290, 5, (214, 170, 110), alpha=0.8)

# ---------------------------------------------------------------- butterfly + petals

# A small orange butterfly fluttering by the ear - a fresh, playful touch.
# Upper wings, lower wings, slim body, antennae.
ellipse(826, 298, 24, 16, (240, 150, 60), feather=2, rot=-30)
ellipse(884, 298, 24, 16, (240, 150, 60), feather=2, rot=30)
ellipse(834, 330, 17, 11, (244, 170, 80), feather=2, rot=25)
ellipse(876, 330, 17, 11, (244, 170, 80), feather=2, rot=-25)
ellipse(855, 316, 3, 13, DARK, feather=1.5)

# Drifting petals.
for (px, py, pr, pa) in [(180, 420, 12, 0.5), (920, 520, 10, 0.45),
                         (130, 700, 9, 0.4)]:
    ellipse(px, py, pr, pr * 0.6, (255, 190, 170), alpha=pa, feather=2, rot=35)

# ---------------------------------------------------------------- vignette

# Soft warm vignette: darken only near the four corners.
for cx, cy in [(0, 0), (W, 0), (0, H), (W, H)]:
    r = 480
    x0 = max(0, cx - r)
    x1 = min(W - 1, cx + r)
    y0 = max(0, cy - r)
    y1 = min(H - 1, cy + r)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = math.hypot(x - cx, y - cy) / r
            if d < 1.0:
                blend_px(x, y, (120, 70, 30), 0.08 * (1.0 - d))

# ---------------------------------------------------------------- PNG encode

def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    n = write_png(OUT)
    print(f"wrote {OUT}: {W}x{H}, {n} bytes")
