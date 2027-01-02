"""Put the corner bench's sets of chairs together and pack them for the pages (after scene_seated.py --sets).

    python render/cornerpack.py still <sets folder> <out.jpg>
    python render/cornerpack.py views <sets folder> <turn folder> <out folder> <table>

The first set of chairs was rendered whole and the others only in the part of the picture that chairs can change. Here
each of those is laid into the first, with its edges faded so that no seam shows. `still` stacks the six pictures in one
file, for Room drafts. `views` writes the walkaround's files: <out folder>/set-<table>-<chairs>.<g>.webp with nine views to
a picture, three to a row, and adds them to layers.json. Both print how much the two renders differ along the edge of
the patch, which should be about the noise of a render (a level or two of 255).

Needs numpy and Pillow.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

FADE = 14


def joined(base, crop, rect):
    """The crop laid into the base picture at rect, and how far apart the two are along the crop's edges."""
    W, H = base.size
    x0, y0, x1, y1 = rect
    a, b = np.asarray(base).astype(np.float32), np.asarray(crop.convert("RGB")).astype(np.float32)
    if b.shape[:2] != (y1 - y0, x1 - x0):
        raise SystemExit("the crop is %s, expected %s" % (crop.size, (x1 - x0, y1 - y0)))
    h, w = b.shape[:2]
    xx, yy = np.arange(w)[None, :], np.arange(h)[:, None]
    m = np.ones((h, w), np.float32)
    for inside, d in ((x0 > 0, xx), (x1 < W, w - 1 - xx), (y0 > 0, yy), (y1 < H, h - 1 - yy)):
        if inside:                                   # an edge along the side of the picture needs no fade
            m = np.minimum(m, (d + 0.5) / FADE)
    old = a[y0:y1, x0:x1].copy()
    ring = m < 1
    gap = float(np.abs(old[ring] - b[ring]).mean()) if ring.any() else 0.0
    a[y0:y1, x0:x1] = old * (1 - m[..., None]) + b * m[..., None]
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)), gap


def main():
    kind, folder = sys.argv[1:3]
    with open(os.path.join(folder, "rects.json")) as f:
        rects = json.load(f)
    if kind == "still":
        base = Image.open(os.path.join(folder, "still-1.png")).convert("RGB")
        w, h = base.size
        out, gaps = Image.new("RGB", (w, h * 6)), []
        out.paste(base, (0, 0))
        for c in range(2, 7):
            im, gap = joined(base, Image.open(os.path.join(folder, "still-%d.png" % c)), rects["still"])
            out.paste(im, (0, h * (c - 1)))
            gaps.append(gap)
        out.save(sys.argv[3], quality=88)
        print(sys.argv[3], out.size, "edges differ by", [round(g, 1) for g in gaps])
        return
    turn, dest, table = sys.argv[3:6]
    os.makedirs(dest, exist_ok=True)
    names = sorted(k for k in rects if k.startswith("v"))
    bases = [Image.open(os.path.join(turn, "e%s.jpg" % k[1:])).convert("RGB") for k in names]
    w, h = bases[0].size
    path = os.path.join(dest, "layers.json")
    meta = json.load(open(path)) if os.path.exists(path) else {"size": [w, h], "frames": len(names), "layers": {}}
    for c in range(1, 7):
        worst = 0.0
        for g in range(0, len(names), 9):
            part = names[g:g + 9]
            sheet = Image.new("RGB", (w * 3, h * (-(-len(part) // 3))))
            for i, k in enumerate(part):
                im = bases[g + i]
                if c > 1:
                    im, gap = joined(im, Image.open(os.path.join(folder, "%s-%d.png" % (k, c))), rects[k])
                    worst = max(worst, gap)
                sheet.paste(im, (i % 3 * w, i // 3 * h))
            sheet.save(os.path.join(dest, "set-%s-%d.%d.webp" % (table, c, g // 9)), quality=86, method=4)
        meta["layers"]["set-%s-%d" % (table, c)] = 1
        print("table", table, "chairs", c, len(names), "views, edges differ by at most %.1f" % worst, flush=True)
    with open(path, "w") as f:
        json.dump(meta, f)


if __name__ == "__main__":
    main()
