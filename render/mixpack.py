"""Turn the layer renders of one view (scene_*.py --mix) into the files the mix-and-match pages load.

    python render/mixpack.py <view folder> <out folder> [--check name,name,...]
    python render/mixpack.py --strips <folder that holds v00, v01, ...> <out folder> [--only name,name,...] [--check name,... --frame n]

The view folder holds base.png and, for each layer, <name>.png, <name>.aux.png and <name>.json. Written out:

    base.jpg        the room with every slot empty
    <sheet>.jpg     the layers of one slot, one under the other: each layer's crop of the picture, its pieces in the room
    <sheet>.png     the same crops as data. Red: how much of the pixel the pieces cover. Green: their distance from
                    the camera, 1 (near) to 255 (far). Blue: the shadow they throw on the room, 255 for none, at a
                    quarter of the size in the crop's top left corner.
    layers.json     {"size": [w, h], "layers": {name: [x, y, w, h]}, "in": {name: [sheet, y in the sheet]}}

--strips packs the views of a walkaround. base.<g>.jpg holds five views side by side. Each layer is four files,
since an artifact holds 512 files at most: <name>.<g>.webp, nine views side by side, the pieces in colour with
their cover as the picture's transparency (kept exactly; only the colour is compressed), and <name>.png, every
view in a grid at half the size: green is the distance, blue the shadow at a quarter of the size in each cell's
top left corner. layers.json gives each layer's cell size and its crop in every view.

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


def pooled(a, n, how):
    """a in n by n blocks, each block reduced by `how` (np.min, np.mean); the last blocks are filled out with the edge."""
    h, w = a.shape
    a = np.pad(a, ((0, -h % n), (0, -w % n)), mode="edge")
    return how(how(a.reshape(a.shape[0] // n, n, a.shape[1] // n, n), 3), 1)


def encode(col, data):
    """A layer's two crops as they are stored. Colour: black wherever the pieces are not, which costs nothing in a
    JPEG. Data: red is the cover as it is; green the distance, the same in each 2 by 2 block (the nearest of
    the block); blue is 255 except in the top left corner, which holds the shadow at a quarter of the size."""
    alpha, depth, shade = data[..., 0].astype(np.float64), data[..., 1].astype(np.float64), data[..., 2].astype(np.float64)
    h, w = alpha.shape
    near = blur((alpha > 0).astype(np.float64), 3.0) > 0.005
    colour = (np.asarray(col) * near[..., None]).astype(np.uint8)
    d = np.repeat(np.repeat(pooled(np.where(alpha > 0, depth, 255), 2, np.min), 2, 0), 2, 1)[:h, :w]
    q = np.round(pooled(blur(shade, 1.0), 4, np.mean) / 2) * 2
    q[q >= 254] = 255
    blue = np.full((h, w), 255.0)
    blue[:q.shape[0], :q.shape[1]] = q
    return Image.fromarray(colour, "RGB"), Image.fromarray(np.stack([alpha, d, blue], axis=-1).astype(np.uint8), "RGB")


def shade_of(data):
    """The shadow of a stored data crop at full size: the quarter-size corner of the blue channel, stretched smoothly."""
    h, w = data.shape[:2]
    qh, qw = -(-h // 4), -(-w // 4)
    q = data[:qh, :qw, 2].astype(np.float64)
    v = np.clip((np.arange(h) + 0.5) / 4 - 0.5, 0, qh - 1)
    u = np.clip((np.arange(w) + 0.5) / 4 - 0.5, 0, qw - 1)
    j0, i0 = np.floor(v).astype(int), np.floor(u).astype(int)
    j1, i1 = np.minimum(j0 + 1, qh - 1), np.minimum(i0 + 1, qw - 1)
    fy, fx = (v - j0)[:, None], (u - i0)[None, :]
    return (q[j0][:, i0] * (1 - fx) + q[j0][:, i1] * fx) * (1 - fy) + (q[j1][:, i0] * (1 - fx) + q[j1][:, i1] * fx) * fy


def read_view(view):
    """The base picture of one view and its layers: {name: (rect, colour image, data array)}."""
    base = Image.open(os.path.join(view, "base.png")).convert("RGB")
    W, H = base.size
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
        layers[name] = ([x0, y0, x1 - x0, y1 - y0], col, data)
    return base, layers


def sheets(layers, most=18):
    """Which sheet each layer goes in, and how far down it: {name: [sheet, y]}, and each sheet's size. The layers of
    one slot share a sheet (sofa-1 ... sofa-5 are in sheet "sofa"); a slot with more than `most` gets several."""
    groups = {}
    for name in sorted(layers):
        groups.setdefault(name.split("-")[0], []).append(name)
    where, sizes = {}, {}
    for slot, names in groups.items():
        n = -(-len(names) // most)
        per = -(-len(names) // n)
        for k in range(n):
            sheet, y = slot if n == 1 else "%s.%d" % (slot, k + 1), 0
            for name in names[k * per:(k + 1) * per]:
                where[name] = [sheet, y]
                y += -(-layers[name][0][3] // 16) * 16              # on a 16 pixel grid, so JPEG blocks do not straddle two layers
            sizes[sheet] = (-(-max(layers[m][0][2] for m in names[k * per:(k + 1) * per]) // 16) * 16, y)
    return where, sizes


def pack(view, out):
    """One view: a still."""
    os.makedirs(out, exist_ok=True)
    base, layers = read_view(view)
    base.save(os.path.join(out, "base.jpg"), quality=90)
    where, sizes = sheets(layers)
    for sheet, size in sizes.items():
        col = Image.new("RGB", size)
        data = Image.new("RGB", size, (0, 255, 255))
        for name, (s, y) in where.items():
            if s == sheet:
                c, d = encode(layers[name][1], layers[name][2])
                col.paste(c, (0, y))
                data.paste(d, (0, y))
        col.save(os.path.join(out, sheet + ".jpg"), quality=90)
        data.save(os.path.join(out, sheet + ".png"), optimize=True)
    with open(os.path.join(out, "layers.json"), "w") as f:
        json.dump({"size": list(base.size), "layers": {name: v[0] for name, v in layers.items()}, "in": where}, f, separators=(",", ":"))
    return list(layers)


def aux_cell(data):
    """A layer's distance and shadow as the walkaround stores them, at half the size. Green: the distance, the
    nearest of each 2 by 2 block. Blue: 255, except the top left corner, which holds the shadow at a quarter of the
    full size."""
    alpha, depth, shade = data[..., 0].astype(np.float64), data[..., 1].astype(np.float64), data[..., 2].astype(np.float64)
    d = pooled(np.where(alpha > 0, depth, 255), 2, np.min)
    q = np.round(pooled(blur(shade, 1.0), 4, np.mean) / 2) * 2
    q[q >= 254] = 255
    blue = np.full(d.shape, 255.0)
    blue[:q.shape[0], :q.shape[1]] = q
    return Image.fromarray(np.stack([np.zeros_like(d), d, blue], axis=-1).astype(np.uint8), "RGB")


def pack_strips(views, out, per=9, base_per=5, aux_cols=5, only=None):
    """A walkaround: the views v00, v01, ... of one room (see app/mix.js, sheet). `only` packs just those layers'
    picture files (layers.json always lists every layer that is complete)."""
    os.makedirs(out, exist_ok=True)
    got = [read_view(v) for v in views]
    W, H = got[0][0].size
    names = [n for n in got[0][1] if all(n in layers for _, layers in got)]       # only the layers every view has
    cells = {n: [max(layers[n][0][2] for _, layers in got), max(layers[n][0][3] for _, layers in got)] for n in names}
    for g in range(0, len(got), base_per):
        group = got[g:g + base_per]
        strip = Image.new("RGB", (W * len(group), H))
        for i, (base, _) in enumerate(group):
            strip.paste(base, (i * W, 0))
        strip.save(os.path.join(out, "base.%d.jpg" % (g // base_per)), quality=88)
    for n in names:
        if only is not None and n not in only:
            continue
        cw, ch = cells[n]
        hw, hh = -(-cw // 2), -(-ch // 2)
        aux = Image.new("RGB", (hw * aux_cols, hh * -(-len(got) // aux_cols)), (0, 255, 255))
        for g in range(0, len(got), per):
            group = got[g:g + per]
            col = Image.new("RGBA", (cw * len(group), ch), (0, 0, 0, 0))
            for i, (_, layers) in enumerate(group):
                rgb, data = layers[n][1], layers[n][2]
                cell = Image.fromarray(np.dstack([np.asarray(rgb), data[..., 0]]), "RGBA")
                col.paste(cell, (i * cw, 0))
                k = g + i
                aux.paste(aux_cell(data), ((k % aux_cols) * hw, (k // aux_cols) * hh))
            col.save(os.path.join(out, "%s.%d.webp" % (n, g // per)), quality=88, method=4, alpha_quality=100)
        aux.save(os.path.join(out, "%s.png" % n), optimize=True)
    with open(os.path.join(out, "layers.json"), "w") as f:
        json.dump({"v": 2, "size": [W, H], "frames": len(got), "per": per, "base_per": base_per, "aux_cols": aux_cols,
                   "layers": {n: {"cell": cells[n], "at": [layers[n][0] for _, layers in got]} for n in names}}, f, separators=(",", ":"))
    return names


def compose_strip(out, names, frame):
    """The picture the walkaround makes of one view from these layers (see app/mix.js, sheet and compose)."""
    with open(os.path.join(out, "layers.json")) as f:
        info = json.load(f)
    W, H = info["size"]
    bp, per, ac = info["base_per"], info["per"], info["aux_cols"]
    room = np.asarray(Image.open(os.path.join(out, "base.%d.jpg" % (frame // bp))).convert("RGB")).astype(np.float64)[:, (frame % bp) * W:(frame % bp + 1) * W].copy()
    got = []
    for name in names:
        L = info["layers"][name]
        (cw, ch), (x, y, w, h) = L["cell"], L["at"][frame]
        hw, hh = -(-cw // 2), -(-ch // 2)
        rgba = np.asarray(Image.open(os.path.join(out, "%s.%d.webp" % (name, frame // per))).convert("RGBA")).astype(np.float64)[:h, (frame % per) * cw:(frame % per) * cw + w]
        aux = np.asarray(Image.open(os.path.join(out, name + ".png")).convert("RGB")).astype(np.float64)
        aux = aux[(frame // ac) * hh:(frame // ac) * hh + -(-h // 2), (frame % ac) * hw:(frame % ac) * hw + -(-w // 2)]
        a = rgba[..., 3]
        d = np.repeat(np.repeat(aux[..., 1], 2, 0), 2, 1)[:h, :w]
        data = np.stack([a, d, np.full((h, w), 255.0)], axis=-1)
        qh, qw = -(-h // 4), -(-w // 4)
        data[:qh, :qw, 2] = aux[:qh, :qw, 2]
        room[y:y + h, x:x + w] *= shade_of(data)[..., None] / 255.0
        got.append((float(np.median(d[a > 128])) if (a > 128).any() else 255.0, x, y, w, h, rgba[..., :3], data))
    return overlay(room, got, W, H)


def overlay(room, got, W, H):
    """The pieces laid over the darkened room, farthest first, pixel by pixel."""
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


def compose(out, names):
    """The picture the page makes from these layers (see app/mix.js, which does the same sums)."""
    with open(os.path.join(out, "layers.json")) as f:
        info = json.load(f)
    W, H = info["size"]
    room = np.asarray(Image.open(os.path.join(out, "base.jpg")).convert("RGB")).astype(np.float64)
    got = []
    for name in names:
        x, y, w, h = info["layers"][name]
        sheet, sy = info["in"][name]
        col = np.asarray(Image.open(os.path.join(out, sheet + ".jpg")).convert("RGB")).astype(np.float64)[sy:sy + h, :w]
        data = np.asarray(Image.open(os.path.join(out, sheet + ".png")).convert("RGB")).astype(np.float64)[sy:sy + h, :w]
        room[y:y + h, x:x + w] *= shade_of(data)[..., None] / 255.0
        got.append((float(np.median(data[..., 1][data[..., 0] > 128])) if (data[..., 0] > 128).any() else 255.0, x, y, w, h, col, data))
    return overlay(room, got, W, H)


if __name__ == "__main__":
    if sys.argv[1] == "--strips":
        views = sorted(glob.glob(os.path.join(sys.argv[2], "v[0-9][0-9]")))
        only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
        print(len(pack_strips(views, sys.argv[3], only=only)), "layers of", len(views), "views packed into", sys.argv[3])
        if "--check" in sys.argv:
            names, frame = sys.argv[sys.argv.index("--check") + 1].split(","), int(sys.argv[sys.argv.index("--frame") + 1]) if "--frame" in sys.argv else 0
            compose_strip(sys.argv[3], names, frame).save(os.path.join(sys.argv[3], "check.jpg"), quality=92)
        sys.exit()
    view, out = sys.argv[1], sys.argv[2]
    names = pack(view, out)
    print(len(names), "layers packed into", out)
    if "--check" in sys.argv:
        compose(out, sys.argv[sys.argv.index("--check") + 1].split(",")).save(os.path.join(out, "check.jpg"), quality=92)
