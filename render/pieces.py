"""The furniture picked on the Pick pieces tab, as 3D pieces for the three room scenes.

Four of them are the maker's own models: Blu Dot publishes a downloads pack with a .3ds file on each product
page, and `bludot()` reads those (New Standard 92" sofa, Cursive desk, Open Plan small desk, Keeps dining
table). They are not redistributed here; fetch_assets.py does not download them either. Put the .3ds files in
<assets>/bludot/ yourself. Everything else is modelled here from the stores' photos and listed dimensions, so
those are likenesses, not the products.

Every builder makes its piece at the origin, standing on the floor, with its front toward -y and its
footprint centred on the origin, and returns an empty that the parts hang from. `put` moves it into a room.
"""
import math
import os

import scene_real as S
from scene_real import IN, M, R, Vector, bmesh, bpy, box, col, curve_tube, cyl, finish, flat, pbr
from tds import read_3ds

_P = {}


def mats():
    if not _P:
        _P.update({
            "toffee": pbr("toffee leather", "brown_leather", 0.5, tint="#7d4320", coords="Object", nor=0.5, rough=0.48, coat=0.08),
            "cognac": pbr("cognac leather", "brown_leather", 0.5, tint="#8a5631", nor=0.5, rough=0.5, coat=0.06),
            "ochre": pbr("ochre weave", "rough_linen", 0.22, tint="#a58a52", nor=1.0, rough=0.93, sheen=0.5),
            "rust": pbr("rust velvet", "velour_velvet", 0.35, tint="#7c3a20", nor=1.0, rough=0.9, sheen=0.9),
            "swan": pbr("pale grey weave", "rough_linen", 0.22, tint="#c4c0b8", nor=1.0, rough=0.93, sheen=0.4),
            "tweed": pbr("grey tweed", "rough_linen", 0.14, tint="#7d8585", nor=1.6, rough=0.95, sheen=0.4),
            "cane": pbr("cane", "rough_linen", 0.05, tint="#d2b075", nor=5.0, rough=0.8),
            "dark": flat("shadow gap", "#17110c", 0.8),
        })
    return _P


# ---------------------------------------------------------------- helpers
def group(name, parts):
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    for o in parts:
        if o.parent is None:
            o.parent = root
    return root


def put(root, x, y, yaw=0.0, z=0.0):
    root.location = (x, y, z)
    root.rotation_euler = (0, 0, yaw)
    bpy.context.view_layer.update()
    return root


def clone(root):
    twin = bpy.data.objects.new(root.name, None)
    col.objects.link(twin)
    for c in root.children:
        d = c.copy()
        col.objects.link(d)
        d.parent = twin
    return twin


def kids(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


def leg_between(name, top, foot, r_top, r_foot, mat):
    """A tapered round leg from one point to another."""
    a, b = Vector(foot), Vector(top)
    o = cyl(name, r_foot, r_top, (b - a).length, (a + b) / 2, mat)
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return o


def bar(name, a, b, w, t, mat, bevel=0.004):
    """A straight member of section w x t from point a to point b. For a bar that runs in a y-z plane, w lies across the piece (along x)."""
    a, b = Vector(a), Vector(b)
    o = box(name, (w, t, (b - a).length), (a + b) / 2, mat, grain="z", bevel=bevel, segs=2)
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return o


def cushion(name, size, loc, mat, rot=(0, 0, 0), soft=0.045):
    return box(name, size, loc, mat, bevel=min(soft, min(size) / 2 - 0.002), rot=rot, segs=6)


def arc_slab(name, chord, sag, height, thick, mat, n=20):
    """A chair's back rail: a board bent in plan, ends on the x axis, bowing toward +y by sag."""
    rad = (chord * chord / 4 + sag * sag) / (2 * sag)
    half = math.asin(chord / 2 / rad)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rings = []
    for i in range(n + 1):
        a = -half + 2 * half * i / n
        ring = []
        for rr, z in ((rad - thick / 2, -height / 2), (rad + thick / 2, -height / 2), (rad + thick / 2, height / 2), (rad - thick / 2, height / 2)):
            ring.append(bm.verts.new((rr * math.sin(a), rr * math.cos(a) - (rad - sag), z)))
        rings.append((ring, a * rad))
    for (r0, s0), (r1, s1) in zip(rings, rings[1:]):
        for k in range(4):
            f = bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
            for l, (u, v) in zip(f.loops, ((k * 0.1, s0), (k * 0.1 + 0.1, s0), (k * 0.1 + 0.1, s1), (k * 0.1, s1))):
                l[uv].uv = (u + 0.4, v + 1.1)
    for ring, _ in (rings[0], rings[-1]):
        bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.harden_normals = 0.006, 3, "ANGLE", True
    return finish(o, mat)


def slab(name, outline, t, top, mat, bevel=0.006):
    """A flat board cut to an outline (a list of (x, y) points, anticlockwise), t thick, with its top face at height top.
    UVs are in metres with the grain along x."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, 0.0)) for x, y in outline])
    geom = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, verts=[v for v in geom["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, t))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv = bm.loops.layers.uv.new("UVMap")
    run = 0.0
    for f in bm.faces:
        flat_face = abs(f.normal.z) > 0.5
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = (c.y + 1.3, c.x + 0.7) if flat_face else (c.z, c.x + c.y + 0.3)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = (0, 0, top - t)
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.harden_normals = bevel, 4, "ANGLE", True
    return finish(o, mat)


def oval(a, b, n=96, power=2.0):
    """Outline of an ellipse (power 2) or a squarer superellipse (power 4 or 5) with half-axes a and b."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        pts.append((a * math.copysign(abs(c) ** (2 / power), c), b * math.copysign(abs(s) ** (2 / power), s)))
    return pts


# ---------------------------------------------------------------- Blu Dot's own models
def bludot(filename, name, mat_for, turn=0.0):
    """Read one of Blu Dot's .3ds files (inches, width along y) and stand it on the floor, centred, facing -y.
    mat_for(mesh name, lowest z, highest z, material name) returns the material for a group of faces; heights are in
    metres above the floor. turn is an extra turn about z, for files whose front is not where this guesses it."""
    path = os.path.join(S.A, "bludot", filename)
    meshes, _ = read_3ds(path)
    allv = [v for m in meshes for v in m["verts"]]
    lo = [min(v[i] for v in allv) for i in range(3)]
    hi = [max(v[i] for v in allv) for i in range(3)]
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    parts = []
    for m in meshes:
        bm = bmesh.new()
        # file (x = depth, y = width, z = up)  ->  scene (x = width, y = depth)
        vs = [bm.verts.new(((v[1] - cy) * IN, -(v[0] - cx) * IN, (v[2] - lo[2]) * IN)) for v in m["verts"]]
        mat_names = list(m["groups"]) or [""]
        which = {}
        for k, mn in enumerate(mat_names):
            for fi in m["groups"].get(mn, []):
                which[fi] = k
        for fi, (a, b, c) in enumerate(m["faces"]):
            if len({a, b, c}) < 3:
                continue
            try:
                f = bm.faces.new((vs[a], vs[b], vs[c]))
            except ValueError:
                continue
            f.material_index = which.get(fi, 0)
            f.smooth = True
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0002)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < R(38)
        zs = [v.co.z for v in bm.verts] or [0.0]
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        for mn in mat_names:
            me.materials.append(mat_for(m["name"], min(zs), max(zs), mn))
        parts.append(o)
    root = group(name, parts)
    inner = bpy.data.objects.new(name + " turn", None)
    col.objects.link(inner)
    for o in parts:
        o.parent = inner
    inner.parent = root
    inner.rotation_euler = (0, 0, turn)
    bpy.context.view_layer.update()
    return root


def sofa_new_standard():
    """Blu Dot New Standard 92 in sofa, in toffee leather on black legs. The maker's model."""
    P = mats()
    root = bludot("NS1-92SFA_New_Standard_92_Sofa.3DS", "New Standard sofa", lambda n, z0, z1, mn: M["black"] if z1 < 0.19 else P["toffee"])
    # the back is the tall side: turn the file round if it came in facing the wall
    hi_y = [(o.matrix_world @ v.co).y for o in kids(root) for v in o.data.vertices if (o.matrix_world @ v.co).z > 0.70]
    if hi_y and sum(hi_y) / len(hi_y) < 0:
        root.children[0].rotation_euler = (0, 0, math.pi)
        bpy.context.view_layer.update()
    return root


def desk_cursive():
    """Blu Dot Cursive desk in walnut. The maker's model."""
    return bludot("CS1-DESKEXC_Cursive_Desk.3ds", "Cursive desk", lambda n, z0, z1, mn: M["walnut_obj"])


def desk_open_plan():
    """Blu Dot Open Plan small desk in walnut. The maker's model."""
    return bludot("OP1-DESKXX_Open_Plan_Desk.3ds", "Open Plan desk", lambda n, z0, z1, mn: M["walnut_obj"])


def table_keeps():
    """Blu Dot Keeps dining table, 100 in, in walnut. The maker's model."""
    return bludot("KP1-100TBL_Keeps_100in_Table.3DS", "Keeps table", lambda n, z0, z1, mn: M["walnut_obj"])


# ---------------------------------------------------------------- living room
def sofa_kendra():
    """Mid in Mod Kendra 84 in sofa: cognac leather, a straight back and arms of one height with vertical channels
    inside, one bench cushion, thin black legs. 84 W x 35 D x 32.7 H in, seat 18.9 in high."""
    P = mats()
    lea = P["cognac"]
    w, d, h, base0, base1, seat = 84 * IN, 35 * IN, 32.7 * IN, 0.15, 0.28, 18.9 * IN
    arm = 0.185
    parts = []
    for x in (-w / 2 + 0.07, 0.0, w / 2 - 0.07):
        for y in (-d / 2 + 0.07, d / 2 - 0.07):
            parts.append(cyl("sofa leg", 0.009, 0.016, base0, (x, y, base0 / 2), M["black"], verts=20))
    parts.append(box("sofa base", (w, d, base1 - base0), (0, 0, (base0 + base1) / 2), lea, bevel=0.02, segs=4))
    parts.append(box("sofa back", (w, 0.16, h - base1), (0, d / 2 - 0.08, (h + base1) / 2), lea, bevel=0.03, segs=5))
    inner = w - 2 * arm
    for sx in (-1, 1):
        parts.append(box("sofa arm", (arm, d - 0.14, h - base1), (sx * (w / 2 - arm / 2), -0.07, (h + base1) / 2), lea, bevel=0.03, segs=5))
    parts.append(cushion("sofa seat", (inner - 0.01, d - 0.16 - 0.05, seat - base1 + 0.01), (0, -0.085, (seat + base1) / 2), lea, soft=0.04))
    n = 16
    cw = inner / n
    for i in range(n):
        parts.append(box("back channel", (cw + 0.004, 0.075, h - seat + 0.03), (-inner / 2 + cw * (i + 0.5), d / 2 - 0.16 - 0.02, (h + seat) / 2 - 0.02), lea, bevel=0.032, segs=5))
    run = d - 0.16 - 0.03
    k = 6
    for sx in (-1, 1):
        for i in range(k):
            parts.append(box("arm channel", (0.075, run / k + 0.004, h - seat + 0.03), (sx * (inner / 2 + 0.02), -d / 2 + 0.03 + run / k * (i + 0.5), (h + seat) / 2 - 0.02), lea, bevel=0.032, segs=5))
    return group("Kendra sofa", parts)


def coffee_iris():
    """Medley Iris oval coffee table in walnut: an oval top and an oval shelf on four square posts whose ends show
    through the top. About 54 x 28 x 16 in."""
    wal = M["walnut"]
    a, b, top = 0.685, 0.355, 0.41
    parts = [slab("iris top", oval(a, b), 0.032, top, wal, bevel=0.008),
             slab("iris shelf", oval(a - 0.07, b - 0.055), 0.024, 0.115, wal, bevel=0.006)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box("iris post", (0.045, 0.045, top + 0.005), (sx * 0.40, sy * 0.195, (top + 0.005) / 2), wal, grain="z", bevel=0.005, segs=3))
        parts.append(box("iris end rail", (0.032, 0.39 - 0.045, 0.045), (sx * 0.40, 0, top - 0.032 - 0.0225), wal, grain="y", bevel=0.003, segs=2))
    for sy in (-1, 1):
        parts.append(box("iris rail", (0.80 - 0.045, 0.032, 0.045), (0, sy * 0.195, top - 0.032 - 0.0225), wal, grain="x", bevel=0.003, segs=2))
    return group("Iris coffee table", parts), top


def coffee_beam():
    """Thuma Beam coffee table in walnut: two boards, one on the floor and one above it, held apart by a solid
    block toward one end and a thin upright at the other. About 48 x 24 x 14 in."""
    wal = M["walnut"]
    w, d, t, top = 1.22, 0.61, 0.038, 0.36
    parts = [box("beam top", (w, d, t), (0, 0, top - t / 2), wal, grain="x", bevel=0.006, segs=3),
             box("beam base", (w, d, t), (0, 0, t / 2 + 0.004), wal, grain="x", bevel=0.006, segs=3),
             box("beam block", (0.34, d - 0.14, top - 2 * t), (0.24, 0, top / 2), wal, grain="z", bevel=0.004, segs=2),
             box("beam upright", (0.032, 0.26, top - 2 * t), (-0.46, 0, top / 2), wal, grain="z", bevel=0.003, segs=2)]
    return group("Beam coffee table", parts), top


def _lounge_cushions(parts, w, seat_top, mat, depth=0.62, back_h=0.50, lean=14, thick=0.15, y0=-0.02):
    parts.append(cushion("seat cushion", (w, depth, thick), (0, y0, seat_top - thick / 2), mat, rot=(R(3), 0, 0), soft=0.05))
    yb = y0 + depth / 2 - thick / 2 + 0.03
    parts.append(cushion("back cushion", (w, thick, back_h), (0, yb + math.sin(R(lean)) * back_h / 2, seat_top + back_h / 2 * math.cos(R(lean)) - 0.01), mat,
                         rot=(R(-lean), 0, 0), soft=0.05))


def chair_eim():
    """Medley Eim accent chair: a walnut frame with turned legs, sloping arms on thin spindles, and loose seat and
    back cushions in an ochre weave. About 29 W x 33 D x 31 H in."""
    P, wal, legs = mats(), M["walnut"], M["walnut_obj"]
    x, parts = 0.34, []
    for sx in (-1, 1):
        parts.append(leg_between("eim front leg", (sx * x, -0.36, 0.585), (sx * (x + 0.012), -0.40, 0.0), 0.021, 0.014, legs))
        parts.append(leg_between("eim back leg", (sx * x, 0.37, 0.80), (sx * (x + 0.012), 0.30, 0.0), 0.02, 0.014, legs))
        parts.append(bar("eim arm", (sx * x, -0.44, 0.60), (sx * x, 0.37, 0.555), 0.062, 0.026, wal, bevel=0.008))
        parts.append(box("eim side rail", (0.03, 0.70, 0.06), (sx * x, -0.01, 0.275), wal, grain="y", bevel=0.005))
        for k in range(5):
            y = -0.25 + k * 0.12
            parts.append(cyl("eim spindle", 0.0075, 0.0075, 0.29, (sx * x, y, 0.435 - 0.004 * k), legs, verts=12))
    for y in (-0.35, 0.33):
        parts.append(box("eim cross rail", (2 * x, 0.03, 0.06), (0, y, 0.275), wal, grain="x", bevel=0.005))
    parts.append(box("eim top rail", (2 * x, 0.028, 0.05), (0, 0.365, 0.765), wal, grain="x", bevel=0.006))
    for k in range(4):
        parts.append(box("eim back slat", (2 * x - 0.03, 0.014, 0.035), (0, 0.345 + 0.004 * k, 0.36 + 0.105 * k), wal, grain="x", bevel=0.003, segs=2))
    _lounge_cushions(parts, 2 * x - 0.06, 0.47, P["ochre"], depth=0.62, back_h=0.48, lean=13, thick=0.16)
    return group("Eim chair", parts)


def chair_addie():
    """EQ3 Addie lounge chair: a bent walnut hoop down each side that is leg, arm and leg in one, with a padded
    seat and back in rust velvet between them. About 28 W x 31 D x 30 H in."""
    P, wal, legs = mats(), M["walnut"], M["walnut_obj"]
    x, parts = 0.335, []
    for sx in (-1, 1):
        for dx in (0.0,):
            parts.append(curve_tube("addie hoop", [(sx * (x + 0.01), -0.36, 0.0), (sx * x, -0.355, 0.30), (sx * x, -0.35, 0.52), (sx * x, -0.30, 0.60), (sx * x, -0.10, 0.615),
                                                  (sx * x, 0.18, 0.60), (sx * x, 0.30, 0.56), (sx * x, 0.345, 0.40), (sx * (x + 0.01), 0.37, 0.0)], 0.02, legs))
    for y in (-0.33, 0.33):
        parts.append(box("addie cross rail", (2 * x, 0.03, 0.05), (0, y, 0.255), wal, grain="x", bevel=0.005))
    for sx in (-1, 1):
        parts.append(box("addie side rail", (0.028, 0.66, 0.05), (sx * (x - 0.03), 0, 0.255), wal, grain="y", bevel=0.005))
    _lounge_cushions(parts, 2 * x - 0.075, 0.45, P["rust"], depth=0.60, back_h=0.50, lean=12, thick=0.17)
    return group("Addie chair", parts)


# ---------------------------------------------------------------- bedroom
def chair_adalyn():
    """Edloe Finch Adalyn lounge chair: an angular wood frame (a raked back leg, a sloping arm and a braced front leg
    on each side) with a reclined seat and back in pale grey. 28 W x 33 D x 33 H in."""
    P, wal = mats(), M["walnut"]
    x, parts = 0.325, []
    for sx in (-1, 1):
        parts.append(bar("adalyn arm", (sx * x, -0.36, 0.585), (sx * x, 0.30, 0.50), 0.055, 0.026, wal, bevel=0.006))
        parts.append(bar("adalyn front leg", (sx * x, -0.30, 0.575), (sx * x, -0.40, 0.0), 0.03, 0.045, wal))
        parts.append(bar("adalyn back leg", (sx * x, -0.12, 0.34), (sx * x, 0.44, 0.0), 0.03, 0.05, wal))
        parts.append(bar("adalyn back post", (sx * x, 0.13, 0.30), (sx * x, 0.40, 0.84), 0.03, 0.045, wal))
        parts.append(bar("adalyn seat rail", (sx * x, -0.34, 0.345), (sx * x, 0.20, 0.285), 0.03, 0.05, wal))
    parts.append(box("adalyn front rail", (2 * x, 0.03, 0.05), (0, -0.33, 0.34), wal, grain="x", bevel=0.004))
    parts.append(box("adalyn top rail", (2 * x, 0.028, 0.05), (0, 0.39, 0.81), wal, grain="x", bevel=0.004, rot=(R(-26), 0, 0)))
    g = P["swan"]
    parts.append(cushion("adalyn seat", (2 * x - 0.06, 0.60, 0.13), (0, -0.06, 0.40), g, rot=(R(6.5), 0, 0), soft=0.045))
    parts.append(cushion("adalyn back", (2 * x - 0.06, 0.13, 0.58), (0, 0.235, 0.63), g, rot=(R(-26), 0, 0), soft=0.045))
    return group("Adalyn chair", parts)


def chair_ridge():
    """Medley Ridge accent chair: a square walnut frame with level arms and a brace from the front leg up to the
    back of each arm, and loose seat and back cushions in grey tweed. About 30 W x 33 D x 31 H in."""
    P, wal = mats(), M["walnut"]
    x, parts = 0.36, []
    for sx in (-1, 1):
        parts.append(bar("ridge front leg", (sx * x, -0.36, 0.60), (sx * (x + 0.012), -0.385, 0.0), 0.035, 0.045, wal))
        parts.append(bar("ridge back leg", (sx * x, 0.31, 0.60), (sx * (x + 0.012), 0.40, 0.0), 0.035, 0.045, wal))
        parts.append(bar("ridge back post", (sx * x, 0.30, 0.55), (sx * x, 0.38, 0.79), 0.035, 0.04, wal))
        parts.append(box("ridge arm", (0.05, 0.76, 0.03), (sx * x, -0.02, 0.61), wal, grain="y", bevel=0.006))
        parts.append(bar("ridge brace", (sx * x, -0.33, 0.30), (sx * x, 0.27, 0.585), 0.028, 0.04, wal))
        parts.append(box("ridge side rail", (0.03, 0.68, 0.06), (sx * x, 0.0, 0.275), wal, grain="y", bevel=0.004))
    for y in (-0.345, 0.33):
        parts.append(box("ridge cross rail", (2 * x, 0.03, 0.06), (0, y, 0.275), wal, grain="x", bevel=0.004))
    parts.append(box("ridge top rail", (2 * x, 0.03, 0.05), (0, 0.375, 0.765), wal, grain="x", bevel=0.005))
    _lounge_cushions(parts, 2 * x - 0.07, 0.47, P["tweed"], depth=0.64, back_h=0.46, lean=12, thick=0.17)
    return group("Ridge chair", parts)


def dresser_stadium():
    """EQ3 Stadium double dresser: an oak case with soft corners on short round legs, six drawers with woven cane
    set into their fronts. About 63 W x 19 D x 30 H in. Returns (root, width, depth, height)."""
    P, oak = mats(), M["oak"]
    w, d, h, z0 = 1.60, 0.48, 0.76, 0.10
    parts = [box("stadium case", (w, d - 0.02, h - z0), (0, 0.01, (h + z0) / 2), oak, grain="x", bevel=0.022, segs=5)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(cyl("stadium leg", 0.024, 0.028, z0 + 0.01, (sx * (w / 2 - 0.14), sy * (d / 2 - 0.09), (z0 + 0.01) / 2), M["oak"], verts=32))
    gap, rows = 0.012, 3
    fw = (w - 0.06 - gap) / 2
    fh = (h - z0 - 0.05 - 2 * gap) / rows
    for cxi in (-1, 1):
        for r in range(rows):
            xc, zc = cxi * (fw + gap) / 2, z0 + 0.025 + fh / 2 + r * (fh + gap)
            parts.append(box("stadium front", (fw, 0.02, fh), (xc, -d / 2 + 0.008, zc), oak, grain="x", bevel=0.007, segs=3))
            parts.append(box("stadium cane", (fw - 0.09, 0.006, fh - 0.075), (xc, -d / 2 - 0.004, zc), P["cane"], bevel=0.0025, segs=2))
    return group("Stadium dresser", parts), w, d, h


def dresser_marcel():
    """EQ3 Marcel double dresser in walnut: drawer fronts made of lapped boards, like siding, on a leg frame with a
    stretcher. About 66 W x 20 D x 32 H in. Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0 = 1.68, 0.50, 0.81, 0.21
    parts = [box("marcel case", (w, d - 0.03, h - z0), (0, 0.015, (h + z0) / 2), wal, grain="x", bevel=0.004)]
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            if sx or sy > 0:
                parts.append(box("marcel leg", (0.045, 0.045, z0), (sx * (w / 2 - 0.075), sy * (d / 2 - 0.07), z0 / 2), wal, grain="z", bevel=0.004, segs=2))
    for sy in (-1, 1):
        parts.append(box("marcel rail", (w - 0.15, 0.03, 0.045), (0, sy * (d / 2 - 0.07), z0 - 0.0225), wal, grain="x", bevel=0.003, segs=2))
    parts.append(box("marcel stretcher", (w - 0.15, 0.03, 0.03), (0, 0, 0.075), wal, grain="x", bevel=0.003, segs=2))
    for sx in (-1, 1):
        parts.append(box("marcel end rail", (0.03, d - 0.14, 0.03), (sx * (w / 2 - 0.075), 0, 0.075), wal, grain="y", bevel=0.003, segs=2))
    n, gap = 6, 0.006
    fw = (w - 0.05 - gap) / 2
    bh = (h - z0 - 0.045) / n
    for cxi in (-1, 1):
        for r in range(n):
            parts.append(box("marcel board", (fw, 0.02, bh + 0.012), (cxi * (fw + gap) / 2, -d / 2 + 0.012, z0 + 0.022 + bh / 2 + r * bh), wal, grain="x",
                             bevel=0.003, segs=2, rot=(R(-9), 0, 0)))
    return group("Marcel dresser", parts), w, d, h


def nightstand_leif():
    """Edloe Finch Leif nightstand in oak: an open shelf over one drawer with a small dark knob, on four round
    splayed legs. 25.5 W x 16 D x 22.5 H in. Returns (root, width, depth, height)."""
    P, oak = mats(), M["oak"]
    w, d, h, z0, t = 25.5 * IN, 16 * IN, 22.5 * IN, 0.16, 0.02
    parts = [box("leif top", (w, d, t), (0, 0, h - t / 2), oak, grain="x", bevel=0.004),
             box("leif bottom", (w - 2 * t, d - 0.01, t), (0, 0.005, z0 + t / 2), oak, grain="x"),
             box("leif shelf", (w - 2 * t, d - 0.02, 0.016), (0, 0.01, z0 + 0.215), oak, grain="x"),
             box("leif back", (w - 2 * t, 0.012, h - z0 - t), (0, d / 2 - 0.006, (h + z0 - t) / 2), oak, grain="x")]
    for sx in (-1, 1):
        parts.append(box("leif side", (t, d, h - z0 - t), (sx * (w / 2 - t / 2), 0, (h + z0 - t) / 2), oak, grain="z", bevel=0.003, segs=2))
        for sy in (-1, 1):
            parts.append(leg_between("leif leg", (sx * (w / 2 - 0.07), sy * (d / 2 - 0.06), z0), (sx * (w / 2 - 0.035), sy * (d / 2 - 0.03), 0.0), 0.02, 0.012, oak))
    parts.append(box("leif drawer", (w - 2 * t - 0.006, 0.018, 0.19), (0, -d / 2 + 0.01, z0 + t + 0.098), oak, grain="x", bevel=0.002, segs=2))
    parts.append(cyl("leif knob", 0.011, 0.011, 0.016, (0, -d / 2 - 0.007, z0 + t + 0.10), P["dark"], rot=(R(90), 0, 0), verts=24))
    return group("Leif nightstand", parts), w, d, h


def nightstand_avocado():
    """Avocado Mid-Century Modern nightstand in walnut: a boxed drawer with a cut-out finger pull on four legs that
    lean outward, tied by stretchers. About 24 W x 18 D x 24 H in. Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0 = 0.61, 0.46, 0.61, 0.375
    parts = [box("avo case", (w, d, h - z0), (0, 0, (h + z0) / 2), wal, grain="x", bevel=0.012, segs=4),
             box("avo drawer", (w - 0.07, 0.014, h - z0 - 0.065), (0, -d / 2 - 0.003, (h + z0) / 2), wal, grain="x", bevel=0.003, segs=2),
             box("avo pull", (0.15, 0.016, 0.03), (0, -d / 2 - 0.0035, h - 0.0325 - 0.016), P["dark"], bevel=0.004, segs=2)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(bar("avo leg", (sx * 0.19, sy * (d / 2 - 0.07), z0 + 0.01), (sx * 0.285, sy * (d / 2 - 0.07), 0.0), 0.04, 0.05, wal))
        parts.append(bar("avo side stretcher", (sx * 0.24, -(d / 2 - 0.07), 0.19), (sx * 0.24, d / 2 - 0.07, 0.19), 0.03, 0.04, wal))
    for sy in (-1, 1):
        parts.append(box("avo stretcher", (0.46, 0.03, 0.055), (0, sy * (d / 2 - 0.07), 0.215), wal, grain="x", bevel=0.004, segs=2))
    return group("Avocado nightstand", parts), w, d, h


def bed_frame(kind, cx, mw, ml, head_y=-0.05):
    """The frame of a queen bed built in place: its headboard against the back wall at x = cx, the mattress (mw x ml)
    running toward -y from head_y. kind is 'marcel' (EQ3 Marcel, a framed walnut panel on a low rail frame with square
    legs) or 'thuma' (Thuma Classic with its wooden headboard: thick rounded rails and legs, a plain rounded board)."""
    wal = M["walnut"]
    parts = []
    if kind == "thuma":
        rw, rh, rz, ov = 0.05, 0.19, 0.265, 0.045
        parts.append(box("headboard", (mw + 2 * (rw + ov) + 0.02, 0.05, 0.66), (cx, head_y + 0.03, 0.655), wal, grain="x", bevel=0.022, segs=5))
        for sx in (-1, 1):
            parts.append(box("bed rail", (rw, ml + 0.10, rh), (cx + sx * (mw / 2 + ov + rw / 2), head_y - (ml + 0.10) / 2 + 0.02, rz), wal, grain="y", bevel=0.016, segs=4))
            for y in (head_y - 0.06, head_y - ml - 0.02):
                parts.append(box("bed leg", (0.10, 0.10, rz - rh / 2 + 0.01), (cx + sx * (mw / 2 + ov - 0.02), y, (rz - rh / 2 + 0.01) / 2), wal, grain="z", bevel=0.016, segs=4))
        parts.append(box("bed foot rail", (mw + 2 * (rw + ov), rw, rh), (cx, head_y - ml - 0.055, rz), wal, grain="x", bevel=0.016, segs=4))
        parts.append(box("bed centre leg", (0.07, 0.07, 0.17), (cx, head_y - ml / 2, 0.085), wal, grain="z", bevel=0.01, segs=3))
    else:
        rw, rh, rz, ov = 0.035, 0.13, 0.275, 0.03
        ox = mw / 2 + ov + rw / 2
        for sx in (-1, 1):
            parts.append(box("headboard post", (0.05, 0.04, 0.99), (cx + sx * ox, head_y + 0.025, 0.495), wal, grain="z", bevel=0.004, segs=2))
            parts.append(box("bed rail", (rw, ml + 0.07, rh), (cx + sx * ox, head_y - (ml + 0.07) / 2, rz), wal, grain="y", bevel=0.004, segs=2))
            parts.append(box("bed foot leg", (0.05, 0.05, rz + rh / 2), (cx + sx * ox, head_y - ml - 0.055, (rz + rh / 2) / 2), wal, grain="z", bevel=0.004, segs=2))
        parts.append(box("headboard top rail", (2 * ox - 0.05, 0.04, 0.055), (cx, head_y + 0.025, 0.99 - 0.0275), wal, grain="x", bevel=0.004, segs=2))
        parts.append(box("headboard low rail", (2 * ox - 0.05, 0.04, 0.05), (cx, head_y + 0.025, 0.40), wal, grain="x", bevel=0.004, segs=2))
        parts.append(box("headboard panel", (2 * ox - 0.05, 0.02, 0.99 - 0.055 - 0.425), (cx, head_y + 0.03, (0.935 + 0.425) / 2), wal, grain="x"))
        parts.append(box("bed foot rail", (2 * ox - 0.05, rw, rh), (cx, head_y - ml - 0.055, rz), wal, grain="x", bevel=0.004, segs=2))
    parts.append(box("bed deck", (mw + 0.03, ml + 0.03, 0.02), (cx, head_y - ml / 2 - 0.01, 0.29), wal, grain="y"))
    return parts


# ---------------------------------------------------------------- dining room
def table_danu():
    """Medley Danu dining table, 84 in, in walnut: a top with gently bowed sides and rounded corners on four round
    legs that splay toward the corners. 84 x 40 x 30 in. Returns (root, width, depth, top height)."""
    wal, legs = M["walnut"], M["walnut_obj"]
    w, d, top, t = 84 * IN, 40 * IN, 0.76, 0.04
    parts = [slab("danu top", oval(w / 2, d / 2, n=128, power=5.0), t, top, wal, bevel=0.012)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(leg_between("danu leg", (sx * (w / 2 - 0.36), sy * (d / 2 - 0.20), top - t), (sx * (w / 2 - 0.20), sy * (d / 2 - 0.10), 0.0), 0.034, 0.016, legs))
        parts.append(box("danu cleat", (0.06, d - 0.36, 0.03), (sx * (w / 2 - 0.37), 0, top - t - 0.015), wal, grain="y", bevel=0.003, segs=2))
    return group("Danu table", parts), w, d, top


def chair_piper():
    """Mid in Mod Piper dining chair in walnut: round legs, a shaped wooden seat and one wide curved back board.
    17.5 W x 17.7 D x 29.9 H in, seat 17.7 in high. Faces -y."""
    wal, legs = M["walnut"], M["walnut_obj"]
    x, parts = 0.185, []
    for sx in (-1, 1):
        parts.append(cyl("piper front leg", 0.016, 0.019, 0.43, (sx * x, -0.165, 0.215), legs, verts=24))
        parts.append(curve_tube("piper back post", [(sx * x, 0.19, 0.0), (sx * x, 0.185, 0.25), (sx * x, 0.185, 0.44), (sx * x, 0.205, 0.60), (sx * x, 0.225, 0.745)], 0.0175, legs))
        parts.append(box("piper side rail", (0.022, 0.33, 0.04), (sx * x, 0.01, 0.405), wal, grain="y", bevel=0.004))
    for y in (-0.165, 0.185):
        parts.append(box("piper cross rail", (2 * x, 0.022, 0.04), (0, y, 0.405), wal, grain="x", bevel=0.004))
    parts.append(box("piper seat", (0.435, 0.40, 0.028), (0, -0.005, 0.438), wal, grain="y", bevel=0.012, segs=4))
    back = arc_slab("piper back", 0.41, 0.05, 0.20, 0.016, wal)
    back.location = (0, 0.20, 0.655)
    back.rotation_euler = (R(-8), 0, 0)
    parts.append(back)
    return group("Piper chair", parts)


def chair_studio():
    """Thuma Studio dining chair in walnut: square posts joined by a runner along the floor on each side, a plain
    seat board and a flat board for the back. About 18 W x 19.5 D x 31 H in. Faces -y."""
    wal = M["walnut"]
    x, s, parts = 0.205, 0.035, []
    for sx in (-1, 1):
        parts.append(box("studio front post", (s, s, 0.445), (sx * x, -0.205, 0.2225), wal, grain="z", bevel=0.004, segs=2))
        parts.append(box("studio back post", (s, s, 0.79), (sx * x, 0.215, 0.395), wal, grain="z", bevel=0.004, segs=2))
        parts.append(box("studio runner", (s, 0.42 + s, s), (sx * x, 0.005, s / 2), wal, grain="y", bevel=0.004, segs=2))
        parts.append(box("studio side rail", (0.022, 0.42 - s, 0.045), (sx * x, 0.005, 0.42), wal, grain="y", bevel=0.003, segs=2))
    parts.append(box("studio seat", (2 * x + s, 0.435, 0.028), (0, -0.01, 0.457), wal, grain="y", bevel=0.006, segs=3))
    parts.append(box("studio back", (2 * x - s, 0.02, 0.15), (0, 0.215, 0.70), wal, grain="x", bevel=0.004, segs=2))
    return group("Studio chair", parts)


def sideboard_plank():
    """EQ3 Plank dining sideboard, standard width, in walnut: a case on a recessed plinth, one sliding door of thin
    upright slats over the left half and open shelves on the right. About 48 W x 18 D x 32 H in.
    Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0, t = 1.22, 0.46, 0.82, 0.045, 0.028
    parts = [box("plank plinth", (w - 0.06, d - 0.07, z0), (0, 0.01, z0 / 2), wal, grain="x"),
             box("plank top", (w, d, t), (0, 0, h - t / 2), wal, grain="x", bevel=0.004),
             box("plank bottom", (w, d, t), (0, 0, z0 + t / 2), wal, grain="x", bevel=0.003, segs=2),
             box("plank back", (w - 2 * t, 0.012, h - z0 - 2 * t), (0, d / 2 - 0.008, (h + z0) / 2), wal, grain="x"),
             box("plank divider", (0.022, d - 0.05, h - z0 - 2 * t), (0, 0.02, (h + z0) / 2), wal, grain="z")]
    for sx in (-1, 1):
        parts.append(box("plank side", (t, d, h - z0 - 2 * t), (sx * (w / 2 - t / 2), 0, (h + z0) / 2), wal, grain="z", bevel=0.003, segs=2))
    inner_h = h - z0 - 2 * t
    for k in (1, 2):
        zc = z0 + t + inner_h * k / 3
        parts.append(box("plank shelf", (w - 2 * t, d - 0.06, 0.022), (0, 0.025, zc), wal, grain="x"))
    # the sliding door: upright slats on two hidden rails, in front of the left half
    x0, x1 = -w / 2 + t + 0.004, -0.004
    n = 27
    for i in range(n):
        xc = x0 + (x1 - x0) * (i + 0.5) / n
        parts.append(box("plank slat", (0.011, 0.012, inner_h - 0.008), (xc, -d / 2 + 0.012, (h + z0) / 2), wal, grain="z", bevel=0.002, segs=2))
    for zc in (z0 + t + inner_h * 0.3, z0 + t + inner_h * 0.7):
        parts.append(box("plank door rail", (x1 - x0, 0.008, 0.02), ((x0 + x1) / 2, -d / 2 + 0.022, zc), wal, grain="x"))
    return group("Plank sideboard", parts), w, d, h


def sideboard_render():
    """Mid in Mod Render fluted sideboard in walnut: four doors ribbed with level flutes, on a low plinth.
    70.8 W x 16.5 D x 29.7 H in. Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0 = 70.8 * IN, 16.5 * IN, 29.7 * IN, 0.064
    parts = [box("render plinth", (w - 0.08, d - 0.06, z0), (0, 0.01, z0 / 2), wal, grain="x"),
             box("render case", (w, d - 0.016, h - z0), (0, 0.008, (h + z0) / 2), wal, grain="x", bevel=0.004)]
    doors, ribs = 4, 17
    dw = (w - 0.03) / doors
    rh = (h - z0 - 0.04) / ribs
    for k in range(doors):
        xc = -w / 2 + 0.015 + dw * (k + 0.5)
        parts.append(box("render door", (dw - 0.004, 0.006, h - z0 - 0.036), (xc, -d / 2 + 0.011, (h + z0) / 2), P["dark"]))
        for r in range(ribs):
            parts.append(box("render rib", (dw - 0.005, 0.016, rh - 0.004), (xc, -d / 2 + 0.006, z0 + 0.02 + rh * (r + 0.5)), wal, grain="x", bevel=0.0065, segs=3))
    return group("Render sideboard", parts), w, d, h
