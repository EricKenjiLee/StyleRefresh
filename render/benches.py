"""Corner dining benches for the dining room: an L of upholstered seats with a back along two walls.

Four of them, chosen with --pick bench=1 to 4 in scene_dining.py:

    1  Article's Rosin in Welsh green on smoked oak         two pieces, 74.75 x 56.75 x 32 in
    2  Castlery's Elliot in cream on blonde oak             two pieces, 77.2 x 54.7 x 31.7 in
    3  Wade Logan's Chesnee in beige, buttoned              three pieces; no size was found, so it is judged from the photo
    4  George Oliver's Nalaya in olive chenille on oak      two pieces, 74.4 x 52.8 x 32.7 in; no photo could be opened, so
                                                            only its size, legs and fabric follow the listing

They are modelled here from store photos and listed sizes, so they are likenesses, not the products. The corner of the
room is the origin: the long side runs along the back wall toward +x, the short side along the left wall toward -y.
Every cushion and back is one closed mesh made by `pad`, a rounded block whose face can be domed and buttoned, which
`along` then lays along a path so that a back can turn the corner in one piece.
"""
import math

from scene_real import IN, M, R, Vector, bmesh, bpy, box, col, finish, pbr
import pieces as P

_B = {}


def cloth(name, tint, tile, fleck, nor=1.3, sheen=0.3):
    """A woven upholstery cloth: the linen scan in one colour, broken up by short lighter and darker threads that run
    along the seat. fleck is how strong they are."""
    m = pbr(name, "rough_linen", tile, tint=tint, nor=nor, rough=0.95, sheen=sheen)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    src = p.inputs["Base Color"].links[0].from_socket
    tc, mp, hsv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeHueSaturation")
    mp.inputs["Scale"].default_value = (150, 400, 1)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.0, 3.0
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 0.28, 0.72
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 1 - fleck, 1 + fleck
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs[0], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], hsv.inputs["Value"])
    nt.links.new(src, hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], p.inputs["Base Color"])
    return m


def mats():
    if not _B:
        for name, kw in {"smoked": dict(value=0.47, sat=0.98), "blonde": dict(value=1.04, sat=0.98), "oak": dict(value=0.74, sat=1.0)}.items():
            _B[name] = pbr("bench " + name, "oak_veneer_01", 0.9, nor=0.6, **kw)
            _B[name + "_obj"] = pbr("bench " + name + " legs", "oak_veneer_01", 0.9, coords="Object", nor=0.6, **kw)
        _B["walnut"], _B["walnut_obj"] = M["walnut"], M["walnut_obj"]
        _B["welsh"] = cloth("welsh green weave", "#65725f", 0.16, 0.10, nor=0.9, sheen=0.2)
        _B["cream"] = cloth("cream chenille", "#dcd5c5", 0.13, 0.09)
        _B["beige"] = cloth("beige weave", "#b3a48e", 0.14, 0.20)
        _B["olive"] = cloth("olive chenille", "#575a35", 0.12, 0.22, nor=1.5)
    return _B


# ---------------------------------------------------------------- geometry
def _steps(length, edge, mid):
    """Positions along a side: close together within `edge` of both ends, about `mid` apart between."""
    k = 9
    a = [edge * (1 - math.cos(math.pi / 2 * i / k)) for i in range(k + 1)]
    n = max(1, round((length - 2 * edge) / mid))
    body = [edge + (length - 2 * edge) * i / n for i in range(1, n)]
    return [v - length / 2 for v in a + body + [length - v for v in reversed(a)]]


def _round(p, w, h, t, r, corners):
    """Move a point of a w x t x h block onto the same block with its edges rounded to r and its four corners, seen
    from the front, rounded to corners = (top left, top right, bottom left, bottom right)."""
    x, y, z = p
    big = max(r, corners[(0 if z > 0 else 2) + (1 if x > 0 else 0)])
    ix, iz = w / 2 - big, h / 2 - big
    cx, cz = min(max(x, -ix), ix), min(max(z, -iz), iz)
    dx, dz = x - cx, z - cz
    d = math.hypot(dx, dz)
    if d > big - r:
        dx, dz = dx / d * (big - r), dz / d * (big - r)
    q = Vector((cx + dx, min(max(y, -t / 2 + r), t / 2 - r), cz + dz))
    v = Vector(p) - q
    return q + v.normalized() * r


def pad(name, w, h, t, mat, to, edge=0.03, corners=(0, 0, 0, 0), crown=0.0, reach=0.12, buttons=(), pull=0.034, fold=0.007, mid=0.022, seams=(), lines=()):
    """An upholstered block, w wide (x), h high (z) and t thick, its face toward -y. crown is how far the face swells
    in the middle, reach how far in from the edge it gets there. buttons are (x, z) points pulled in by `pull`, with a
    soft fold from each to the one below it. to(x, y, z) takes a point of the block to where it goes in the room.
    seams are insets from the edge of the face at which a line of stitching runs round it, lines are the x at which one
    runs from top to bottom. Returns the objects."""
    def shape(p):
        q = _round(p, w, h, t, edge, corners)
        x, z = q.x, q.z
        f = max(0.0, min(1.0, -q.y / (t / 2)))
        if f:
            ease = lambda a: math.sin(math.pi / 2 * max(0.0, min(1.0, a / reach)))
            out = crown * ease(w / 2 - abs(x)) * ease(h / 2 - abs(z))
            for bx, bz in buttons:
                d = math.hypot(x - bx, z - bz)
                out -= pull * (0.6 * math.exp(-(d / 0.062) ** 2) + 0.4 * math.exp(-(d / 0.02) ** 2))
                for cx, cz in buttons:
                    if cx == bx and cz < bz and cz <= z <= bz:
                        out -= fold * math.exp(-((x - bx) / 0.012) ** 2)
            q.y -= out * f
        return Vector(to(x, q.y, z))

    fine = min(mid, 0.009) if buttons else mid
    near = max(edge, *corners) * 1.4
    X, Z, Y = _steps(w, near, fine), _steps(h, near, fine), _steps(t, edge * 1.4 if t > 2.9 * edge else t / 3, mid)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for U, V, at, map_uv in (
            (X, Z, lambda u, v: (u, -t / 2, v), lambda u, v: (u, v)), (X, Z, lambda u, v: (u, t / 2, v), lambda u, v: (u + 3, v)),
            (X, Y, lambda u, v: (u, v, h / 2), lambda u, v: (u, v + t / 2 + h / 2)), (X, Y, lambda u, v: (u, v, -h / 2), lambda u, v: (u, -v - t / 2 - h / 2)),
            (Y, Z, lambda u, v: (-w / 2, u, v), lambda u, v: (-u - w / 2 - t / 2, v)), (Y, Z, lambda u, v: (w / 2, u, v), lambda u, v: (u + w / 2 + t / 2, v))):
        grid = [[bm.verts.new(shape(at(u, v))) for v in V] for u in U]
        for i in range(len(U) - 1):
            for j in range(len(V) - 1):
                f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
                for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    l[uv].uv = map_uv(U[a] + 1.7, V[b] + 1.1)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    made = [finish(o, mat)]
    for bx, bz in buttons:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.0115, location=(0, 0, 0))
        b = bpy.context.object
        b.name = name + " button"
        face = shape((bx, -t / 2, bz))
        lift = Vector(to(bx, -1.0, bz)) - Vector(to(bx, 0.0, bz))
        b.location = face + lift.normalized() * 0.003
        b.rotation_euler = lift.to_track_quat("Z", "Y").to_euler()
        b.scale = (1, 1, 0.55)
        made.append(finish(b, mat))
    runs = [[(x, v) for v in Z[2:-2]] for x in lines]
    for inset in seams:
        loop = [(u, -h / 2 + inset) for u in X] + [(w / 2 - inset, v) for v in Z] + [(u, h / 2 - inset) for u in reversed(X)] + [(-w / 2 + inset, v) for v in reversed(Z)]
        runs.append([(min(max(u, -w / 2 + inset), w / 2 - inset), min(max(v, -h / 2 + inset), h / 2 - inset)) for u, v in loop])
    for i, run in enumerate(runs):
        cu = bpy.data.curves.new(name + " seam", "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.0021, 3
        sp = cu.splines.new("POLY")
        sp.points.add(len(run) - 1)
        for p, (u, v) in zip(sp.points, run):
            p.co = (*shape((u, -t / 2, v)), 1)
        sp.use_cyclic_u = i >= len(lines)
        o = bpy.data.objects.new(name + " seam", cu)
        col.objects.link(o)
        o.data.materials.append(mat)
        made.append(o)
    return made


def along(path, z0, lean=0.0, h=1.0, thin=0.0):
    """Lay a block along a path in plan, standing at height z0: returns the length of the path and the function for
    `pad`. The block's face is on the right of the direction of travel. lean moves its top back by that much, thin
    takes that much off its thickness at the top. The path is a list of points, or (start, corner, end, radius) for
    two straight runs joined by a right-hand turn."""
    (ax, ay), (bx, by) = path[0], path[2 if len(path) == 4 else -1]
    if len(path) == 4:
        (cx, cy), rc = path[1], path[3]
        l1, arc, l2 = (cy - rc) - ay, math.pi / 2 * rc, bx - (cx + rc)
        total = l1 + arc + l2

        def at(s):
            if s <= l1:
                return Vector((ax, ay + s)), Vector((-1, 0))
            if s >= l1 + arc:
                return Vector((cx + rc + s - l1 - arc, by)), Vector((0, 1))
            a = (s - l1) / rc
            return Vector((cx + rc - rc * math.cos(a), cy - rc + rc * math.sin(a))), Vector((-math.cos(a), math.sin(a)))
    else:
        a, b = Vector(path[0]), Vector(path[1])
        total = (b - a).length
        d = (b - a) / total

        def at(s):
            return a + d * s, Vector((-d.y, d.x))

    def to(x, y, z):
        p, left = at(x + total / 2)
        k = (z + h / 2) / h
        q = p + left * (y * (1 - thin * k) + lean * (k - 1))
        return (q.x, q.y, z0 + h / 2 + z)
    return total, to


def leg_loft(name, corner, inward, top, rise, s_foot, s_top, flare, splay, mat):
    """A square leg whose outer corner stays on the corner of the frame. It widens from s_foot at the floor to s_top,
    and then in a quarter round of radius `flare` toward the
    rails, which meet it between top and rise. splay moves the foot outward (x, y)."""
    hs = [0.0, max(0.02, top - flare)] + [top - flare + flare * math.sin(math.pi / 2 * i / 7) for i in range(1, 8)]
    bm = bmesh.new()
    rings = []
    for z in hs + [rise]:
        k = min(1.0, z / top)
        s = s_foot + (s_top - s_foot) * k
        if z > top - flare:
            s += flare - math.sqrt(max(0.0, flare * flare - (min(z, top) - top + flare) ** 2))
        ox, oy = corner[0] - inward[0] * splay[0] * (1 - k), corner[1] - inward[1] * splay[1] * (1 - k)
        rings.append([bm.verts.new((ox + inward[0] * s * a, oy + inward[1] * s * b, z)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.angle_limit, mod.harden_normals = 0.005, 3, "ANGLE", R(50), True
    return finish(o, mat)


# ---------------------------------------------------------------- the benches
# D depth, long and short the sides of the L, H height, seat height, rail the bottom and top of what the seat rests on,
# t how thick the back is, lean and thin see `along`, tip the radius of the back's free top corners, turn the radius of
# the inside of its corner, edge and crown see `pad`.
SPEC = {
    1: dict(name="Rosin bench", D=21.75 * IN, long=74.75 * IN, short=56.75 * IN, H=32 * IN, seat=19 * IN, rail=(0.341, 0.393), t=0.135, lean=0.0, thin=0.25, tip=0.075, turn=0.05,
            edge=0.028, crown=0.014, cloth="welsh", wood="smoked", legs="bracket", leg=(0.032, 0.044, 0.05), splay=(0.0, 0.0)),
    2: dict(name="Elliot bench", D=24.8 * IN, long=77.2 * IN, short=54.7 * IN, H=31.7 * IN, seat=0.475, rail=(0.325, 0.365), t=0.095, lean=0.055, thin=0.3, tip=0.032, turn=0.02,
            edge=0.018, crown=0.012, cloth="cream", wood="blonde", legs="bracket", leg=(0.034, 0.044, 0.032), splay=(0.008, 0.022), seams=(0.008,)),
    3: dict(name="Chesnee bench", D=25 * IN, long=67 * IN, short=67 * IN, H=32.5 * IN, seat=0.465, rail=(0.292, 0.314), t=0.125, lean=0.03, thin=0.25, tip=0.035, turn=0.07,
            edge=0.026, crown=0.018, cloth="beige", wood="walnut", legs="round", leg=(0.0185, 0.022), splay=(0.05, 0.05), three=True, buttons=True),
    4: dict(name="Nalaya bench", D=26.77 * IN, long=74.41 * IN, short=52.76 * IN, H=32.68 * IN, seat=19.29 * IN, rail=(11.02 * IN, 0.352), t=0.17, lean=0.03, thin=0.25, tip=0.06, turn=0.06,
            edge=0.05, crown=0.022, cloth="olive", wood="oak", legs="round", leg=(0.014, 0.023), splay=(0.03, 0.03), covered=True),
}


def back_face(k, above=0.15):
    """How far the face of bench k's back stands from the wall, `above` metres over the seat: where a sitter's back is."""
    s = SPEC[k]
    z0 = (s["rail"][0] if s.get("covered") else s["rail"][1]) - 0.6 * s["edge"]
    u = (s["seat"] + above - z0) / (s["H"] - z0)
    return 0.002 + s["t"] / 2 + s["lean"] * (1 - u) + s["t"] / 2 * (1 - s["thin"] * u)


def corner_bench(k):
    """Bench k of SPEC, as (root, long side, short side, depth, height). Its corner is at the origin."""
    s, B = SPEC[k], mats()
    D, H, t, e, (r0, r1) = s["D"], s["H"], s["t"], s["edge"], s["rail"]
    cloth, wood, legs = B[s["cloth"]], B[s["wood"]], B[s["wood"] + "_obj"]
    gap, parts = 0.005, []
    long, short = s["long"], s["short"]
    three = s.get("three")
    # each piece of the set: x0, x1, y0, y1, and where its back runs
    sets = [(0.0, D, -(D if three else short), 0.0, "corner"), (D + gap, long, -D, 0.0, "back")]
    if three:
        sets.append((0.0, D, -short, -D - gap, "left"))
    c = t / 2 + 0.002                                 # the middle of the back stands this far from the wall where it touches it
    z0 = r0 if s.get("covered") else r1              # a covered frame: the back comes down over it
    sink = 0.6 * e
    h = H - z0 + sink
    for x0, x1, y0, y1, where in sets:
        # the back
        if where == "corner":
            rc = s["turn"] + t / 2
            n, to = along([(c, y0), (c, -c), (x1, -c), rc], z0 - sink, s["lean"], h, s["thin"])
            tips = (e if three else s["tip"], e if three else s["tip"], e, e)
        elif where == "back":
            n, to = along([(x0, -c), (x1, -c)], z0 - sink, s["lean"], h, s["thin"])
            tips = (s["tip"], s["tip"], e, e)
        else:
            n, to = along([(c, y0), (c, y1)], z0 - sink, s["lean"], h, s["thin"])
            tips = (s["tip"], s["tip"], e, e)
        buttons = []
        lines = [(-c - s["turn"] - t / 2 - y0) + math.pi / 4 * (s["turn"] + t / 2) - n / 2] if where == "corner" else []
        if s.get("buttons"):
            zs = [v - z0 - h / 2 for v in (H - 0.09, H - 0.235)]
            turn = n / 2
            xs = [-n / 2 + n * f for f in (0.22, 0.5, 0.78)] if where != "corner" else [-turn + 0.20, turn - 0.20]
            buttons = [(x, z) for x in xs for z in zs]
        parts += pad(s["name"] + " back", n, h, t, cloth, to, edge=min(e, t / 2 - 0.004), corners=tips, crown=0.020 if buttons else 0.010, reach=0.10, buttons=buttons, seams=s.get("seams", ()), lines=lines)
        # the seat: from just inside the back to the front of the frame
        inner = s["lean"] + t - 0.035
        sx0 = x0 + inner if where != "back" else x0
        sy1 = y1 - inner if where != "left" else y1
        w, d, z1 = x1 - sx0 - 0.002, sy1 - y0 - 0.002, r1 - sink
        th = s["seat"] - s["crown"] * 0.5 - z1
        mx, my = (sx0 + x1) / 2, (y0 + sy1) / 2
        parts += pad(s["name"] + " seat", w, d, th, cloth, lambda x, y, z, mx=mx, my=my, th=th: (mx + x, my + z, z1 + th / 2 - y), edge=min(e, th / 2 - 0.004),
                     corners=(e, e, max(e, 0.03), max(e, 0.03)), crown=s["crown"], reach=0.16, seams=s.get("seams", ()))
        # the frame
        rh = r1 - r0
        back_in = s["lean"]                          # a leaning back overhangs its frame by this much at the wall
        fx0, fx1 = x0 + (back_in if where != "back" else 0.0), x1
        fy0, fy1 = y0, y1 - (back_in if where != "left" else 0.0)
        px, py, fw, fd = (fx0 + fx1) / 2, (fy0 + fy1) / 2, fx1 - fx0, fy1 - fy0
        if s.get("covered"):
            parts += pad(s["name"] + " frame", fw - 0.004, fd - 0.004, rh + 0.03, cloth, lambda x, y, z, px=px, py=py: (px + x, py + z, r0 + (rh + 0.03) / 2 - y), edge=0.018)
        elif s["legs"] == "round":                   # one thin board under the seat
            o = P.slab(s["name"] + " board", [(px + x, py + y) for x, y in P.round_rect(fw, fd, 0.03)], rh, r1, wood, bevel=0.006)
            parts.append(o)
        else:
            b, in_ = 0.026, 0.0008                   # the legs run up to the seat; the rails are let in between them, a hair back
            for y in (fy0 + b / 2 + in_, fy1 - b / 2 - in_):
                parts.append(box(s["name"] + " rail", (fw - 0.05, b, rh), (px, y, (r0 + r1) / 2), wood, grain="x", bevel=0.003))
            for x in (fx0 + b / 2 + in_, fx1 - b / 2 - in_):
                parts.append(box(s["name"] + " rail", (b, fd - 0.05, rh), (x, py, (r0 + r1) / 2), wood, grain="y", bevel=0.003))
        for lx, ix in ((fx0, 1), (fx1, -1)):
            for ly, iy in ((fy0, 1), (fy1, -1)):
                if s["legs"] == "bracket":
                    parts.append(leg_loft(s["name"] + " leg", (lx, ly), (ix, iy), r0, r1, *s["leg"], s["splay"], legs))
                else:
                    rf, rt = s["leg"]
                    fx, fy = lx + ix * 0.045, ly + iy * 0.045
                    hx, hy = fx + ix * s["splay"][0], fy + iy * s["splay"][1]
                    parts.append(P.leg_between(s["name"] + " leg", (hx, hy, r0 + 0.004), (fx, fy, 0.0), rt, rf, legs))
    return P.group(s["name"], parts), long, short, D, H
