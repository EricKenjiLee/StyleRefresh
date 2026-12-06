"""Turn the layer renders of one view (scene_*.py --mix) into the files the mix-and-match pages load.

    python render/mixpack.py <view folder> <out folder> [--check name,name,...]

The view folder holds base.png and, for each layer, <name>.png, <name>.aux.png and <name>.json. Written out:

    base.jpg        the room with every slot empty
    <name>.jpg      the layer's crop of the picture: its pieces in the room
    <name>.png      the same crop as data. Red: how much of the pixel the pieces cover. Green: their distance from
                    the camera, 1 (near) to 255 (far). Blue: the shadow they throw on the room, 255 for none.
    layers.json     {"size": [w, h], "layers": {name: [x, y, w, h]}}

The page draws base.jpg, darkens it by the blue channel of every layer in use, then lays the pieces over it from
the farthest to the nearest, pixel by pixel. compose() below does the same and is what --check writes (check.jpg),
so a set of layers can be compared with a whole render of the same pieces.

Needs numpy and Pillow.
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image


def blur(a, sigma):
    """Gaussian blur of a 2D float array, edges repeated."""
    r = max(1, int(sigma * 3))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        pad = [(r, r) if i == axis else (0, 0) for i in (0, 1)]
        p = np.pad(a, pad, mode="edge")
        out = np.zeros_like(a)
        n = a.shape[axis]
        for i, w in enumerate(k):
            out += w * (p[i:i + n] if axis == 0 else p[:, i:i + n])
        a = out
    return a


def lum(rgb):
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def shadow(layer, base, alpha, at_edge):
    """How much darker the room is with the pieces in it, 0 to 1, where the pieces themselves are not in the way.
    Under the pieces it is filled in from around them. It fades to 1 at the sides of the crop that are not the
    sides of the picture, so no seam shows."""
    ratio = (blur(lum(layer), 1.0) + 2.0) / (blur(lum(base), 1.0) + 2.0)
    s = np.clip((ratio - 0.02) / 0.96, 0.0, 1.0)             # two renders of the same wall differ by a percent or two of noise
    clear = (blur(alpha, 1.5) < 0.004).astype(np.float64)    # pixels the pieces do not touch
    filled = clear.copy()
    for sigma in (2, 4, 8, 16, 32):
        den = blur(clear, sigma)
        num = blur(s * clear, sigma)
        take = (filled == 0) & (den > 0.02)
        s[take] = num[take] / den[take]
        filled[take] = 1
    s[filled == 0] = 1.0
    h, w = s.shape
    fade = np.ones((h, w))
    ramp = 24
    yy, xx = np.arange(h)[:, None], np.arange(w)[None, :]
    left, top, right, bottom = at_edge
    if not left:
        fade = np.minimum(fade, xx / ramp)
    if not right:
        fade = np.minimum(fade, (w - 1 - xx) / ramp)
    if not top:
        fade = np.minimum(fade, yy / ramp)
    if not bottom:
        fade = np.minimum(fade, (h - 1 - yy) / ramp)
    return 1.0 - (1.0 - s) * np.clip(fade, 0.0, 1.0)


def pack(view, out):
    os.makedirs(out, exist_ok=True)
    base = Image.open(os.path.join(view, "base.png")).convert("RGB")
    W, H = base.size
    base.save(os.path.join(out, "base.jpg"), quality=90)
    basef = np.asarray(base).astype(np.float64)
    layers = {}
    for meta in sorted(glob.glob(os.path.join(view, "*.json"))):
        if os.path.basename(meta) == "layers.json":
            continue
        with open(meta) as f:
            m = json.load(f)
        name, (x0, y0, x1, y1) = m["name"], m["rect"]
        col = Image.open(os.path.join(view, name + ".png")).convert("RGB")
        aux = np.asarray(Image.open(os.path.join(view, name + ".aux.png")).convert("RGBA")).astype(np.float64)
        if col.size != (x1 - x0, y1 - y0) or m["size"] != [W, H]:
            raise SystemExit("%s: crop is %s, expected %s" % (name, col.size, (x1 - x0, y1 - y0)))
        alpha = aux[..., 3] / 255.0
        depth = np.where(alpha > 0, np.clip(np.round(aux[..., 0]), 1, 255), 255)
        s = shadow(np.asarray(col).astype(np.float64), basef[y0:y1, x0:x1], alpha, (x0 == 0, y0 == 0, x1 == W, y1 == H))
        data = np.stack([np.round(alpha * 255), depth, np.round(s * 255)], axis=-1).astype(np.uint8)
        col.save(os.path.join(out, name + ".jpg"), quality=90)
        Image.fromarray(data, "RGB").save(os.path.join(out, name + ".png"), optimize=True)
        layers[name] = [x0, y0, x1 - x0, y1 - y0]
    with open(os.path.join(out, "layers.json"), "w") as f:
        json.dump({"size": [W, H], "layers": layers}, f, separators=(",", ":"))
    return layers


def compose(out, names):
    """The picture the page makes from these layers (see app/mix.js, which does the same sums)."""
    with open(os.path.join(out, "layers.json")) as f:
        info = json.load(f)
    W, H = info["size"]
    room = np.asarray(Image.open(os.path.join(out, "base.jpg")).convert("RGB")).astype(np.float64)
    got = []
    for name in names:
        x, y, w, h = info["layers"][name]
        col = np.asarray(Image.open(os.path.join(out, name + ".jpg")).convert("RGB")).astype(np.float64)
        data = np.asarray(Image.open(os.path.join(out, name + ".png")).convert("RGB")).astype(np.float64)
        room[y:y + h, x:x + w] *= data[..., 2:3] / 255.0
        got.append((float(np.median(data[..., 1][data[..., 0] > 128])) if (data[..., 0] > 128).any() else 255.0, x, y, w, h, col, data))
    pieces = np.zeros((H, W, 3))
    cover = np.zeros((H, W))
    nearest = np.full((H, W), 256.0)
    for _, x, y, w, h, col, data in sorted(got, key=lambda g: -g[0]):      # farthest first
        a, d = data[..., 0] / 255.0, data[..., 1]
        P, C, Z = pieces[y:y + h, x:x + w], cover[y:y + h, x:x + w], nearest[y:y + h, x:x + w]
        front = (d <= Z)[..., None]
        over = col * a[..., None] + P * (1 - a[..., None])                  # this layer in front of what is there
        under = P + col * ((1 - C) * a)[..., None]                          # or behind it
        P[...] = np.where(front, over, under)
        C[...] = np.where(front[..., 0], a + C * (1 - a), C + (1 - C) * a)
        Z[...] = np.where((a > 0.5) & front[..., 0], d, Z)
    return Image.fromarray(np.clip(pieces + room * (1 - cover[..., None]), 0, 255).round().astype(np.uint8), "RGB")


if __name__ == "__main__":
    view, out = sys.argv[1], sys.argv[2]
    names = pack(view, out)
    print(len(names), "layers packed into", out)
    if "--check" in sys.argv:
        compose(out, sys.argv[sys.argv.index("--check") + 1].split(",")).save(os.path.join(out, "check.jpg"), quality=92)
