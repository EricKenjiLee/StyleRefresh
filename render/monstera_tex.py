"""Paint leaf textures for a Monstera deliciosa 'Albo Variegata'.

    python render/monstera_tex.py <asset dir>

Writes <asset dir>/monstera/leaf<k>_color.png, _alpha.png and _bump.png for a
few leaf variants. Each leaf is a heart-shaped blade with splits cut in from
the margin, holes beside the midrib, and white sectors that follow the veins.

Leaf space: x across the blade, y along the midrib. The petiole attaches at
(0, -5) and the tip is at (0, 17). The texture covers x in [-17, 17] and
y in [-14.5, 19.5]; scene_real.py relies on these numbers.
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE, SS = 1024, 2            # output size and supersampling factor
SPAN, X0, Y0 = 34.0, -17.0, -14.5
VEIN_SLOPE = 0.62             # lateral veins run outward and toward the tip at about this slope


def to_px(x, y, s):
    return ((x - X0) / SPAN * s, (1 - (y - Y0) / SPAN) * s)


def outline(n=400):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3 * 0.92
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((x, y))
    return pts


def smooth_noise(rng, rows, cols, shape):
    """Random values on a coarse grid, blown up smoothly to shape (h, w), in 0..1."""
    grid = (rng.random((rows, cols)) * 255).astype(np.uint8)
    img = Image.fromarray(grid).resize((shape[1], shape[0]), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255


def leaf(seed, white_left, white_right, split_chance, out_prefix):
    rnd = random.Random(seed)
    rng = np.random.default_rng(seed)
    S = SIZE * SS
    k = S / SPAN                                    # pixels per leaf unit
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    d.polygon([to_px(x, y, S) for x, y in outline()], fill=255)

    veins = []                                      # (side, base y, angle)
    for side in (-1, 1):
        for j in range(9):
            yb = -4.2 + j * 2.0 + rnd.uniform(-0.2, 0.2)
            ang = math.radians(-22 + j * 9.5 + rnd.uniform(-3, 3))
            veins.append((side, yb, ang))
            # the split sits between this vein and the next one
            sy, sa = yb + 1.0, ang + math.radians(4.75)
            dx, dy = side * math.cos(sa), math.sin(sa)
            nx, ny = -dy, dx
            if rnd.random() < split_chance:
                d0, w0, w1 = rnd.uniform(2.6, 3.8), 0.8, rnd.uniform(2.0, 3.0)
                p = lambda dist, off: to_px(dx * dist + nx * off, sy + dy * dist + ny * off, S)
                d.polygon([p(d0, -w0 / 2), p(30, -w1 / 2), p(30, w1 / 2), p(d0, w0 / 2)], fill=0)
                cx, cy = to_px(dx * d0, sy + dy * d0, S)
                r = w0 / 2 * k
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)
            if 0 < j < 8 and rnd.random() < 0.5:      # a hole close to the midrib
                dist, a, b = rnd.uniform(1.2, 1.6), rnd.uniform(0.5, 0.8), rnd.uniform(0.25, 0.36)
                ring = []
                for i in range(24):
                    t = 2 * math.pi * i / 24
                    ex, ey = a * math.cos(t), b * math.sin(t)
                    ring.append(to_px(dx * (dist + ex) + nx * ey, sy + dy * (dist + ex) + ny * ey, S))
                d.polygon(ring, fill=0)

    # leaf-space coordinates of every pixel
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32)
    lx = xs / S * SPAN + X0
    ly = (1 - ys / S) * SPAN + Y0
    ax = np.abs(lx)
    chev = ly - VEIN_SLOPE * ax                     # constant along a lateral vein
    row = np.clip(((chev + 26) / 46 * (S - 1)).astype(np.int32), 0, S - 1)
    colm = np.clip((ax / 17 * (S - 1)).astype(np.int32), 0, S - 1)

    white = np.zeros((S, S), dtype=bool)
    for side, share in ((-1, white_left), (1, white_right)):
        sectors = smooth_noise(rng, 16, 2, (S, S))[row, colm]      # whole wedges between veins
        streaks = smooth_noise(rng, 70, 4, (S, S))[row, colm]     # thin streaks along the veins
        flecks = smooth_noise(rng, 260, 60, (S, S))[row, colm]
        w = (sectors > 1 - share) | (streaks > 1 - share * 0.45)
        w &= ~((flecks > 0.80) & (sectors < 1 - share + 0.12))     # green flecks at the sector edges
        white |= w & ((lx < 0) if side < 0 else (lx >= 0))

    tone = smooth_noise(rng, 9, 9, (S, S))
    green = np.stack([34 + 14 * tone, 78 + 22 * tone, 40 + 12 * tone], axis=-1)
    cream = np.stack([238 + 6 * tone, 236 + 6 * tone, 216 + 10 * tone], axis=-1)
    color = np.where(white[..., None], cream, green)
    quilt = 0.5 + 0.5 * np.cos(2 * math.pi * (chev + 4.2) / 2.0)   # lamina swells between veins
    color = color * (0.93 + 0.07 * quilt[..., None])
    color_img = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")
    bump = Image.fromarray((quilt * 90 + 70).astype(np.uint8), "L")

    cd, bd = ImageDraw.Draw(color_img, "RGBA"), ImageDraw.Draw(bump)
    for side, yb, ang in veins:
        a, b = to_px(0, yb, S), to_px(side * math.cos(ang) * 22, yb + math.sin(ang) * 22, S)
        cd.line([a, b], fill=(150, 182, 110, 150), width=max(2, int(0.13 * k)))
        bd.line([a, b], fill=215, width=max(2, int(0.16 * k)))
    a, b = to_px(0, -5, S), to_px(0, 17, S)
    cd.line([a, b], fill=(172, 196, 124, 235), width=int(0.34 * k))
    bd.line([a, b], fill=255, width=int(0.4 * k))

    final = (SIZE, SIZE)
    color_img.resize(final, Image.LANCZOS).save(out_prefix + "_color.png")
    mask.resize(final, Image.LANCZOS).save(out_prefix + "_alpha.png")
    bump.filter(ImageFilter.GaussianBlur(SS * 1.5)).resize(final, Image.LANCZOS).save(out_prefix + "_bump.png")


# (seed, share of white on the left half, on the right half, chance of each split)
VARIANTS = [(3, 0.55, 0.10, 0.9), (8, 0.18, 0.34, 0.9), (15, 0.06, 0.66, 0.85), (21, 0.30, 0.26, 0.6), (30, 0.44, 0.04, 0.9)]


def main(root):
    out = os.path.join(os.path.abspath(root), "monstera")
    os.makedirs(out, exist_ok=True)
    for i, (seed, wl, wr, split) in enumerate(VARIANTS):
        leaf(seed, wl, wr, split, os.path.join(out, "leaf%d" % i))
    print("wrote", len(VARIANTS), "leaf textures to", out)


if __name__ == "__main__":
    main(sys.argv[1])
