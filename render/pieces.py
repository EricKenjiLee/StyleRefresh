"""The furniture picked on the Pick pieces tab, as 3D pieces for the three room scenes: the pieces ranked first,
second, third and fourth in each of the eleven categories, and fifth in the eight categories that were ranked
that deep. After them come twenty pieces added to the catalogue later and not ranked yet (the section "more
pieces" at the end): they are settings 6 and 7 of each slot in the scenes.

Twenty of them are the maker's own models: Blu Dot publishes a downloads pack with a .3ds file on each product
page, and `bludot()` reads those (New Standard 92" sofa, Cursive desk, Open Plan small desk, Keeps dining
table, Nook bed, Clad dresser, Swole coffee table, Shale credenza, Series 11 dresser, Clad nightstand, Open Plan
coffee table; and of the later pieces the Souvenir sofa, Strut wood coffee table, New Standard lounge chair,
Series 11 nightstand, Shale 4 drawer dresser, Dandy lounge chair, Open Plan large desk, Second Best 76" dining
table and Clad 2 door credenza). They are not redistributed here; fetch_assets.py does not download them either.
Put the .3ds files in <assets>/bludot/ yourself. Everything else is modelled here from the stores' photos and
listed dimensions, so those are likenesses, not the products.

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
            "ivory": pbr("ivory weave", "rough_linen", 0.2, tint="#d9d2c2", nor=1.5, rough=0.95, sheen=0.5),
            "charcoal": pbr("charcoal weave", "rough_linen", 0.16, tint="#4b4a44", nor=1.6, rough=0.95, sheen=0.4),
            "moss": pbr("moss velvet", "velour_velvet", 0.35, tint="#55552a", coords="Object", nor=1.0, rough=0.9, sheen=0.9),
            "steel": flat("dark steel", "#232527", 0.45, metallic=0.6),
            "olive": pbr("olive leather", "brown_leather", 0.5, tint="#5e5a3d", coords="Object", nor=0.4, rough=0.5, coat=0.05),
            "sage": pbr("sage weave", "rough_linen", 0.2, tint="#435a4b", nor=1.5, rough=0.95, sheen=0.5),
            "greige": pbr("grey-brown weave", "rough_linen", 0.12, tint="#5f534c", nor=1.8, rough=0.95, sheen=0.4),
            "marble": flat("white stone", "#ecebe6", 0.18, coat=0.5),
            "brass": flat("brass", "#b3915a", 0.3, metallic=1.0),
            "honey": pbr("honey oak", "oak_veneer_01", 0.9, nor=0.6, value=0.74, sat=1.1),
            "oak_obj": pbr("oak legs", "oak_veneer_01", 0.9, coords="Object", nor=0.6, value=1.0),
            "kirby": pbr("olive velvet", "velour_velvet", 0.35, tint="#3d501e", coords="Object", nor=1.0, rough=0.9, sheen=0.5),
            "boucle": pbr("white boucle", "knitted_fleece", 0.18, tint="#ece7dc", nor=1.8, rough=0.97, sheen=0.6),
            "chrome": flat("chrome", "#d6d6d6", 0.08, metallic=1.0),
            "smoked": pbr("smoked oak", "oak_veneer_01", 0.9, nor=0.6, value=0.50, sat=1.0),
            "mango": pbr("walnut-finish mango", "walnut_veneer", 0.9, nor=0.5, value=0.80, sat=1.08, rough_add=-0.05),
            "rich walnut": pbr("oiled black walnut", "walnut_veneer", 0.9, nor=0.5, value=0.50, sat=1.12, rough_add=-0.12),
            "russet": pbr("russet walnut stain", "walnut_veneer", 0.9, nor=0.4, value=0.46, sat=1.28, rough_add=-0.10),
            "iron": flat("black powder coat", "#1d1d1e", 0.42, metallic=0.3),
            "brown paint": flat("satin brown paint", "#4e3519", 0.42),
            "print walnut": pbr("walnut print", "walnut_veneer", 0.9, nor=0.3, value=0.40, sat=1.22, rough_add=-0.08),
            "print dark": pbr("dark walnut print", "walnut_veneer", 0.9, nor=0.3, value=0.27, sat=1.12, rough_add=-0.05),
            "sand oak": pbr("light brown oak print", "oak_veneer_01", 0.9, nor=0.4, value=0.60, sat=0.92),
            "rustic walnut": pbr("rustic walnut print", "walnut_veneer", 0.9, nor=0.3, value=0.56, sat=1.06, rough_add=-0.05),
            "inlay": flat("pale inlay", "#b08a58", 0.5),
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
    """A second copy of a piece, sharing its meshes. Copies the whole tree under the root: a part that is itself a
    holder with parts under it (the Nora chair's leaning back) comes along with them."""
    twin = bpy.data.objects.new(root.name, None)
    col.objects.link(twin)

    def under(src, dst):
        for c in src.children:
            d = c.copy()
            col.objects.link(d)
            d.parent = dst
            d.matrix_parent_inverse = c.matrix_parent_inverse.copy()
            under(c, d)
    under(root, twin)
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


LEIF_W, LEIF_TOP = 75 * IN, 0.27                  # the Leif platform: its width, and the height the mattress lies at
ESSENTIAL_W, ESSENTIAL_H = 66 * IN, 11.6 * IN     # Thuma's Essential bed: a box frame the mattress lies on
GINNY_W, GINNY_FOOT = 67 * IN, 0.54               # the Ginny bed: its width over the posts, and the height of its foot posts


def bed_frame(kind, cx, mw, ml, head_y=-0.05):
    """The frame of a queen bed built in place: its headboard against the back wall at x = cx, the mattress (mw x ml)
    running toward -y from head_y. kind is 'marcel' (EQ3 Marcel, a framed walnut panel on a low rail frame with square
    legs), 'thuma' (Thuma Classic with its wooden headboard: thick rounded rails and legs, a plain rounded board) or
    'lyra' (Edloe Finch Lyra: a headboard and a low footboard of three woven cane panels each in a wooden frame; the
    store lists no assembled size, so it is drawn as a standard queen frame with a 46 in headboard) or 'leif' (Edloe
    Finch Leif platform bed in oak: a low platform wider and longer than the mattress on angled round legs, with a
    plain headboard that has a short wing at each end; 75 W x 86 L x 42 H in), 'essential' (Thuma Essential bed with
    its wooden headboard: a plain walnut box 11.6 in high that the mattress lies on, and a plain board 38 in high
    behind it; the store's page gives the heights, the width is drawn at 66 in from the photos) or 'ginny' (Mid in
    Mod Ginny bed: round wooden posts and top rails, with padded panels in brown vegan leather for the headboard,
    footboard and side rails; listed at 68 W x 85 L x 45 H in, drawn an inch narrower so a nightstand clears it)."""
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
    elif kind == "lyra":
        P = mats()
        wood, post, hh, fh, r0, r1 = P["honey"], 0.05, 1.17, 0.43, 0.13, 0.31
        ox = mw / 2 + 0.02 + post / 2
        yh, yf = head_y + 0.03, head_y - ml - 0.05
        span = 2 * ox - post
        for sx in (-1, 1):
            parts.append(box("lyra head post", (post, post, hh), (cx + sx * ox, yh, hh / 2), wood, grain="z", bevel=0.004, segs=2))
            parts.append(box("lyra foot post", (post, post, fh), (cx + sx * ox, yf, fh / 2), wood, grain="z", bevel=0.004, segs=2))
            parts.append(box("lyra rail", (0.028, yh - yf - post, r1 - r0), (cx + sx * ox, (yh + yf) / 2, (r0 + r1) / 2), wood, grain="y", bevel=0.003, segs=2))
        for y, z0, z1 in ((yh, 0.40, hh), (yf, r0, fh)):
            parts.append(box("lyra top rail", (span, 0.035, 0.05), (cx, y, z1 - 0.025), wood, grain="x", bevel=0.003, segs=2))
            parts.append(box("lyra low rail", (span, 0.035, 0.06), (cx, y, z0 + 0.03), wood, grain="x", bevel=0.003, segs=2))
            pw = (span - 2 * 0.04) / 3
            for k in (1, 2):
                parts.append(box("lyra mullion", (0.04, 0.035, z1 - z0 - 0.11), (cx - span / 2 + k * (pw + 0.04) - 0.02, y, (z0 + z1) / 2 + 0.005), wood, grain="z", bevel=0.003, segs=2))
            parts.append(box("lyra cane", (span, 0.008, z1 - z0 - 0.10), (cx, y, (z0 + z1) / 2 + 0.005), P["cane"]))
    elif kind == "leif":
        oak, pw, top, pt, hh = M["oak"], LEIF_W, LEIF_TOP, 0.075, 42 * IN
        pl = 86 * IN - 0.04                           # the platform, in front of the headboard
        y0 = head_y - pl
        parts.append(box("leif platform", (pw, pl, pt), (cx, head_y - pl / 2, top - pt / 2), oak, grain="y", bevel=0.006, segs=3))
        parts.append(box("leif headboard", (pw - 0.10, 0.04, hh - top + pt), (cx, head_y + 0.02, (hh + top - pt) / 2), oak, grain="x", bevel=0.004, segs=2))
        for sx in (-1, 1):
            parts.append(box("leif wing", (0.03, 0.16, hh - top), (cx + sx * (pw / 2 - 0.05 - 0.015), head_y - 0.08, (hh + top) / 2), oak, grain="z", bevel=0.004, segs=2))
            for y in (head_y - 0.12, head_y - pl / 2, y0 + 0.12):
                parts.append(leg_between("leif leg", (cx + sx * (pw / 2 - 0.16), y, top - pt + 0.004), (cx + sx * (pw / 2 - 0.10), y + (0.03 if y > head_y - pl / 2 else -0.03 if y < head_y - pl / 2 else 0.0), 0.0),
                                         0.024, 0.013, mats()["oak_obj"]))
        return parts
    elif kind == "essential":
        fw, fl, fh, tb = ESSENTIAL_W, ml + 0.13, ESSENTIAL_H, 0.045
        yc = head_y - fl / 2 + 0.02
        parts.append(box("essential headboard", (fw, 0.05, 38 * IN), (cx, head_y + 0.03, 19 * IN), wal, grain="x", bevel=0.03, segs=5))
        for sx in (-1, 1):
            parts.append(box("essential side", (tb, fl, fh), (cx + sx * (fw / 2 - tb / 2), yc, fh / 2), wal, grain="y", bevel=0.012, segs=4))
        parts.append(box("essential foot", (fw - 2 * tb + 0.01, tb, fh), (cx, head_y - fl + 0.02 + tb / 2, fh / 2), wal, grain="x", bevel=0.012, segs=4))
    elif kind == "ginny":
        P = _more_mats()
        wood, lea, pr = P["oak_obj"], P["tan"], 0.028
        ox = GINNY_W / 2 - pr
        yh, yf = head_y + 0.03, head_y - ml - 0.055
        r0, r1 = 7.1 * IN, 14.4 * IN
        for sx in (-1, 1):
            parts.append(cyl("ginny head post", pr, pr, 45 * IN, (cx + sx * ox, yh, 22.5 * IN), wood, verts=32))
            parts.append(cyl("ginny foot post", pr, pr, GINNY_FOOT, (cx + sx * ox, yf, GINNY_FOOT / 2), wood, verts=32))
            parts.append(box("ginny rail", (0.03, yh - yf - 2 * pr, r1 - r0), (cx + sx * ox, (yh + yf) / 2, (r0 + r1) / 2), lea, bevel=0.012, segs=4))
        span = 2 * ox - 2 * pr + 0.01
        parts.append(cyl("ginny head top rail", 0.02, 0.02, span, (cx, yh, 43 * IN), wood, rot=(0, R(90), 0), verts=28))
        parts.append(box("ginny headboard", (span, 0.06, 20.9 * IN), (cx, yh, 40.2 * IN - 10.45 * IN), lea, bevel=0.024, segs=5))
        parts.append(cyl("ginny foot top rail", 0.02, 0.02, span, (cx, yf, GINNY_FOOT - 0.045), wood, rot=(0, R(90), 0), verts=28))
        parts.append(box("ginny footboard", (span, 0.06, 10.6 * IN), (cx, yf, r0 + 5.3 * IN), lea, bevel=0.024, segs=5))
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


# ================================================================ the third-ranked pieces
def taper_leg(name, top, foot, s_top, s_foot, mat):
    """A square leg that tapers from s_top at the point top to s_foot at the point foot. Its ends are cut level."""
    bm = bmesh.new()
    rings = []
    for (x, y, z), sz in ((foot, s_foot), (top, s_top)):
        h = sz / 2
        rings.append([bm.verts.new((x + dx * h, y + dy * h, z)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for k in range(4):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % 4], rings[1][(k + 1) % 4], rings[1][k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.harden_normals = 0.004, 2, "ANGLE", True
    return finish(o, mat, smooth=False)


# ---------------------------------------------------------------- Blu Dot's own models
def bed_nook():
    """Blu Dot Nook bed, queen, in moss velvet on black feet. The maker's model: a padded platform 8 in off the
    floor with a headboard whose ends wrap forward. 66 W x 86 L x 33 H in. Returns the root; the head is at +y."""
    P = mats()

    def mat_for(n, z0, z1, mn):
        if n.startswith("Foot Asm"):
            return M["black"]
        return M["oak"] if n.startswith("Slat") else P["moss"]
    return bludot("NO1-BDQUEE_Nook_Queen_Bed.3DS", "Nook bed", mat_for)


def dresser_clad():
    """Blu Dot Clad 4 drawer dresser: walnut drawers in a dark steel wrap on steel legs. The maker's model.
    72 W x 18 D x 28.5 H in. Returns (root, width, depth, height)."""
    P = mats()
    root = bludot("CD1-4DCRDZ_Clad_4_Drawer_Dresser.3DS", "Clad dresser", lambda n, z0, z1, mn: M["walnut_obj"] if mn.endswith("#25") else P["steel"])
    lo, hi = S.bbox(kids(root))
    return root, hi.x - lo.x, hi.y - lo.y, hi.z


def coffee_swole():
    """Blu Dot Swole coffee table in walnut: an oval top on four fat round legs. The maker's model.
    52 x 32 x 14 in. Returns (root, height of the top)."""
    root = bludot("SO1-LRGTBL_Swole_Large_Table.3DS", "Swole coffee table", lambda n, z0, z1, mn: M["walnut_obj"])
    return root, S.bbox(kids(root))[1].z


def sideboard_shale():
    """Blu Dot Shale credenza with four drawers and one door, in walnut. The maker's model.
    52 W x 21 D x 36 H in. Returns (root, width, depth, height)."""
    root = bludot("SH1-4DW1DR_Shale_4_Drawer_1_Door_Credenza.3DS", "Shale credenza", lambda n, z0, z1, mn: M["walnut_obj"])
    lo, hi = S.bbox(kids(root))
    return root, hi.x - lo.x, hi.y - lo.y, hi.z


# ---------------------------------------------------------------- Thuma's Classic seating
def _thuma_classic(name, w, d, h, arm_h, seat_h, inner, seats):
    """Thuma's Classic sofa and club chair share one build: a square walnut post at each corner, rails between
    them a hand above the floor, padded arms that fill the space between the posts, and loose seat and back
    cushions in an ivory weave."""
    P, wal = mats(), M["walnut"]
    iv = P["ivory"]
    arm = (w - inner) / 2
    rail0, rail1, post = 0.20, 0.265, 0.055
    parts = []
    for sx in (-1, 1):
        xo = sx * (w / 2 - post / 2)
        for y in (-d / 2 + post / 2, d / 2 - post / 2):
            parts.append(box("classic post", (post, post, arm_h - 0.012), (xo, y, (arm_h - 0.012) / 2), wal, grain="z", bevel=0.012, segs=4))
        parts.append(box("classic side rail", (0.032, d - 2 * post, rail1 - rail0), (xo, 0, (rail0 + rail1) / 2), wal, grain="y", bevel=0.004, segs=2))
        parts.append(cushion("classic arm", (arm - 0.012, d - post - 0.03, arm_h - rail1 + 0.004), (sx * (inner / 2 + (arm - 0.012) / 2), post / 2 - 0.005, (arm_h + rail1) / 2 + 0.002), iv, soft=0.035))
    for y in (-d / 2 + 0.035, d / 2 - 0.035):
        parts.append(box("classic rail", (w - 2 * post, 0.032, rail1 - rail0), (0, y, (rail0 + rail1) / 2), wal, grain="x", bevel=0.004, segs=2))
    if w > 1.5:
        for y in (-d / 2 + 0.06, d / 2 - 0.06):
            parts.append(box("classic centre leg", (0.05, 0.05, rail0 + 0.01), (0, y, (rail0 + 0.01) / 2), wal, grain="z", bevel=0.008, segs=3))
    parts.append(box("classic deck", (inner + 0.02, d - 0.10, 0.03), (0, 0, rail1 + 0.005), P["dark"]))
    parts.append(cushion("classic back panel", (inner + 0.02, 0.10, arm_h - rail1 - 0.02), (0, d / 2 - 0.085, (arm_h + rail1) / 2 - 0.01), iv, soft=0.035))
    sw = inner / seats
    seat_d, lean = d - 0.20, 9
    back_h = h - seat_h + 0.035
    for k in range(seats):
        xc = -inner / 2 + sw * (k + 0.5)
        parts.append(cushion("classic seat", (sw - 0.006, seat_d, seat_h - rail1 - 0.01), (xc, -d / 2 + 0.035 + seat_d / 2, (seat_h + rail1 + 0.01) / 2), iv, soft=0.05))
        parts.append(cushion("classic back", (sw - 0.006, 0.17, back_h), (xc, d / 2 - 0.235 + math.sin(R(lean)) * back_h / 2, seat_h - 0.03 + back_h / 2 * math.cos(R(lean))), iv,
                             rot=(R(-lean), 0, 0), soft=0.055))
    return group(name, parts)


def sofa_thuma():
    """Thuma Classic sofa in ivory on walnut. 80 W x 35.75 D x 30 H in, arms 24.5 in, seat 18 in, 68 in between the arms."""
    return _thuma_classic("Thuma Classic sofa", 80 * IN, 35.75 * IN, 30 * IN, 24.5 * IN, 18 * IN, 68 * IN, 2)


def chair_club():
    """Thuma Classic club chair in ivory on walnut. 35.25 W x 33.5 D x 30 H in, arms 24.5 in, seat 18 in."""
    return _thuma_classic("Thuma Classic club chair", 35.25 * IN, 33.5 * IN, 30 * IN, 24.5 * IN, 18 * IN, 23.5 * IN, 1)


def chair_lounge_thuma():
    """Thuma Classic lounge chair in ivory on walnut: a wide flat arm on a front and a back leg down each side, a
    low stretcher, and a seat and a reclined back pad between them. 31.5 W x 33 D x 29.5 H in, arms 22.5 in,
    seat 16.5 in."""
    P, wal = mats(), M["walnut"]
    w, d, h, arm_h, seat_h = 31.5 * IN, 33 * IN, 29.5 * IN, 22.5 * IN, 16.5 * IN
    x = w / 2 - 0.05
    parts = []
    for sx in (-1, 1):
        parts.append(box("lounge arm", (0.095, d - 0.02, 0.028), (sx * x, -0.01, arm_h - 0.014), wal, grain="y", bevel=0.008, segs=3))
        parts.append(box("lounge arm rail", (0.03, d - 0.20, 0.06), (sx * x, 0.0, arm_h - 0.028 - 0.03), wal, grain="y", bevel=0.004, segs=2))
        for y in (-d / 2 + 0.11, d / 2 - 0.10):
            parts.append(box("lounge leg", (0.04, 0.07, arm_h - 0.028), (sx * x, y, (arm_h - 0.028) / 2), wal, grain="z", bevel=0.006, segs=3))
        parts.append(box("lounge stretcher", (0.03, d - 0.21, 0.05), (sx * x, 0.005, 0.17), wal, grain="y", bevel=0.004, segs=2))
    for y in (-d / 2 + 0.11, d / 2 - 0.10):
        parts.append(box("lounge cross rail", (2 * x, 0.03, 0.05), (0, y, 0.17 if y > 0 else 0.245), wal, grain="x", bevel=0.004, segs=2))
    iw = 2 * x - 0.06
    parts.append(cushion("lounge seat", (iw, 0.64, 0.15), (0, -0.075, seat_h - 0.07), P["ivory"], rot=(R(6), 0, 0), soft=0.05))
    parts.append(cushion("lounge back", (iw, 0.15, 0.50), (0, 0.255, 0.545), P["ivory"], rot=(R(-22), 0, 0), soft=0.05))
    return group("Thuma Classic lounge chair", parts)


# ---------------------------------------------------------------- the rest
def nightstand_atten():
    """Medley Atten nightstand in walnut: an open shelf over one drawer with a small black knob, on a base with
    an arched front rail and four tapered legs. 20 W x 20 D x 26 H in. Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0, t = 20 * IN, 20 * IN, 26 * IN, 0.25, 0.02
    open_h = 5 * IN
    zs = h - t - open_h                         # top of the board between the shelf and the drawer
    parts = [box("atten top", (w, d, t), (0, 0, h - t / 2), wal, grain="x", bevel=0.003, segs=2),
             box("atten bottom", (w - 2 * t, d - 0.01, t), (0, 0.005, z0 + t / 2), wal, grain="x"),
             box("atten shelf", (w - 2 * t, d - 0.02, 0.018), (0, 0.01, zs - 0.009), wal, grain="x"),
             box("atten back", (w - 2 * t, 0.012, h - z0 - t), (0, d / 2 - 0.006, (h + z0 - t) / 2), wal, grain="x")]
    for sx in (-1, 1):
        parts.append(box("atten side", (t, d, h - z0 - t), (sx * (w / 2 - t / 2), 0, (h + z0 - t) / 2), wal, grain="z", bevel=0.003, segs=2))
        for sy in (-1, 1):
            parts.append(taper_leg("atten leg", (sx * (w / 2 - 0.035), sy * (d / 2 - 0.035), z0), (sx * (w / 2 - 0.022), sy * (d / 2 - 0.022), 0.0), 0.04, 0.022, M["walnut_obj"]))
        parts.append(box("atten side rail", (0.02, d - 0.10, 0.035), (sx * (w / 2 - 0.035), 0, z0 - 0.0175), wal, grain="y", bevel=0.003, segs=2))
    dh = zs - 0.018 - z0 - t - 0.006
    parts.append(box("atten drawer", (w - 2 * t - 0.006, 0.018, dh), (0, -d / 2 + 0.011, z0 + t + 0.003 + dh / 2), wal, grain="x", bevel=0.002, segs=2))
    parts.append(cyl("atten knob", 0.011, 0.011, 0.018, (0, -d / 2 - 0.007, z0 + t + 0.003 + dh * 0.62), P["dark"], rot=(R(90), 0, 0), verts=24))
    arch = arc_slab("atten arch", w - 0.10, 0.035, 0.02, 0.035, wal)
    arch.rotation_euler = (R(90), 0, 0)
    arch.location = (0, -d / 2 + 0.035, z0 - 0.055)
    parts.append(arch)
    return group("Atten nightstand", parts), w, d, h


def desk_kendall():
    """EQ3 Kendall desk: a walnut-veneer top on a thin black steel frame with a low stretcher. 54 W x 30 D x 30 H in."""
    w, d, h, t, s = 54 * IN, 30 * IN, 30 * IN, 0.03, 0.02
    blk = M["black"]
    x, y = w / 2 - 0.09, d / 2 - 0.06
    parts = [box("kendall top", (w, d, t), (0, 0, h - t / 2), M["walnut"], grain="x", bevel=0.003, segs=2)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box("kendall leg", (s, s, h - t), (sx * x, sy * y, (h - t) / 2), blk))
        parts.append(box("kendall end rail", (s, 2 * y, s), (sx * x, 0, h - t - s / 2), blk))
        parts.append(box("kendall low end rail", (s, 2 * y, s), (sx * x, 0, 0.13), blk))
    for sy in (-1, 1):
        parts.append(box("kendall rail", (2 * x, s, s), (0, sy * y, h - t - s / 2), blk))
    parts.append(box("kendall stretcher", (2 * x, s, s), (0, y, 0.13), blk))
    return group("Kendall desk", parts)


def table_adira():
    """Mid in Mod Adira dining table in walnut: a plain rectangular top on an apron and four square legs that taper
    and lean out toward the corners. 86.6 x 39.4 x 29.5 in. Returns (root, width, depth, top height)."""
    wal, legs = M["walnut"], M["walnut_obj"]
    w, d, top, t = 86.6 * IN, 39.4 * IN, 29.5 * IN, 0.03
    parts = [box("adira top", (w, d, t), (0, 0, top - t / 2), wal, grain="x", bevel=0.005, segs=3)]
    ax, ay = w / 2 - 0.20, d / 2 - 0.13
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(taper_leg("adira leg", (sx * ax, sy * ay, top - t), (sx * (ax + 0.085), sy * (ay + 0.045), 0.0), 0.075, 0.042, legs))
        parts.append(box("adira end apron", (0.022, 2 * ay - 0.07, 0.075), (sx * ax, 0, top - t - 0.0375), wal, grain="y", bevel=0.003, segs=2))
    for sy in (-1, 1):
        parts.append(box("adira apron", (2 * ax - 0.07, 0.022, 0.075), (0, sy * ay, top - t - 0.0375), wal, grain="x", bevel=0.003, segs=2))
    return group("Adira table", parts), w, d, top


def chair_malone():
    """Mid in Mod Malone dining arm chair in dark walnut and charcoal: the side frame is a Z, with a back leg that
    leans forward up to a short arm, and the arm runs back to a padded back rest. Padded seat.
    20.25 W x 22.75 D x 30 H in, seat 18 in high. Faces -y."""
    P, wal, legs = mats(), M["walnut"], M["walnut_obj"]
    x, parts = 0.235, []
    for sx in (-1, 1):
        parts.append(leg_between("malone front leg", (sx * x, -0.195, 0.43), (sx * (x + 0.006), -0.225, 0.0), 0.018, 0.012, legs))
        parts.append(leg_between("malone back leg", (sx * x, -0.015, 0.655), (sx * (x + 0.006), 0.31, 0.0), 0.019, 0.012, legs))
        parts.append(bar("malone arm", (sx * x, -0.06, 0.662), (sx * x, 0.215, 0.674), 0.045, 0.022, wal, bevel=0.007))
        parts.append(box("malone side rail", (0.022, 0.40, 0.04), (sx * x, 0.0, 0.405), wal, grain="y", bevel=0.004))
    for y in (-0.19, 0.19):
        parts.append(box("malone cross rail", (2 * x, 0.022, 0.04), (0, y, 0.405), wal, grain="x", bevel=0.004))
    parts.append(slab("malone seat", oval(x + 0.008, 0.23, power=4.5), 0.055, 0.46, P["charcoal"], bevel=0.02))
    back = slab("malone back", oval(x - 0.02, 0.105, power=3.2), 0.05, 0.05, P["charcoal"], bevel=0.02)
    back.location = (0, 0.265, 0.65)
    back.rotation_euler = (R(81), 0, 0)
    parts.append(back)
    return group("Malone chair", parts)


# ================================================================ the fourth-ranked pieces
def reeded(name, path, z0, z1, mat, pitch=0.016, depth=0.005, seg=6):
    """A reeded surface: half-round ribs that stand upright side by side along a path in plan (a list of (x, y)
    points; the ribs stand out to the right of the direction of travel), from height z0 to z1."""
    pts = [Vector((x, y)) for x, y in path]
    lens = [0.0]
    for a, b in zip(pts, pts[1:]):
        lens.append(lens[-1] + (b - a).length)
    n = max(1, round(lens[-1] / pitch))
    step = lens[-1] / (n * seg)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    cols, k = [], 0
    for i in range(n * seg + 1):
        s = i * step
        while k < len(pts) - 2 and lens[k + 1] < s:
            k += 1
        a, b = pts[k], pts[k + 1]
        p = a.lerp(b, min(1.0, (s - lens[k]) / max(lens[k + 1] - lens[k], 1e-9)))
        t = (b - a).normalized()
        q = p + Vector((t.y, -t.x)) * depth * abs(math.sin(math.pi * (i % seg) / seg))
        cols.append((bm.verts.new((q.x, q.y, z0)), bm.verts.new((q.x, q.y, z1)), s))
    for (a0, a1, s0), (b0, b1, s1) in zip(cols, cols[1:]):
        f = bm.faces.new((a0, b0, b1, a1))
        for l, c in zip(f.loops, ((s0, z0), (s1, z0), (s1, z1), (s0, z1))):
            l[uv].uv = (c[0] + 0.3, c[1] + 0.2)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return finish(o, mat, smooth=False)


def stadium(w, d, n=24):
    """Outline of a rectangle w x d whose short ends are half circles, anticlockwise."""
    r = d / 2
    pts = [(w / 2 - r + r * math.cos(a), r * math.sin(a)) for a in (-math.pi / 2 + math.pi * i / n for i in range(n + 1))]
    return pts + [(-w / 2 + r + r * math.cos(a), r * math.sin(a)) for a in (math.pi / 2 + math.pi * i / n for i in range(n + 1))]


def sofa_kano():
    """Mid in Mod Kano sofa in cognac leather: a shell whose back and arms are one height and lean outward, tufted
    inside in squares with buttons, a seat of channels that run front to back, and four splayed walnut legs.
    85.8 W x 35.4 D x 33.9 H in, seat 18.5 in high and 66.9 in between the arms."""
    P = mats()
    lea, legs = P["cognac"], M["walnut_obj"]
    w, d, h, seat, inner, leg = 85.8 * IN, 35.4 * IN, 33.9 * IN, 18.5 * IN, 66.9 * IN, 7.1 * IN
    arm, base1, bt = (w - inner) / 2, leg + 0.11, 0.19
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(leg_between("kano leg", (sx * (w / 2 - 0.20), sy * (d / 2 - 0.14), leg + 0.01), (sx * (w / 2 - 0.10), sy * (d / 2 - 0.05), 0.0), 0.026, 0.013, legs))
    parts.append(box("kano base", (w - 0.05, d - 0.05, base1 - leg), (0, 0, (leg + base1) / 2), lea, bevel=0.045, segs=5))
    zc, zh = (h + base1) / 2 - 0.015, h - base1 + 0.03
    parts.append(box("kano back", (w, bt, zh), (0, d / 2 - bt / 2, zc), lea, bevel=0.07, segs=6, rot=(R(-4), 0, 0)))
    for sx in (-1, 1):
        parts.append(box("kano arm", (arm - 0.03, d - 0.06, zh), (sx * (w / 2 - (arm - 0.03) / 2), -0.03, zc), lea, bevel=0.07, segs=6, rot=(0, R(4 * sx), 0)))
    n = 12
    cw = inner / n
    y_in = d / 2 - bt - 0.02                      # the face of the tufting on the back
    seat_d = y_in + d / 2 - 0.015
    rh = (h - 0.05 - seat + 0.02) / 2
    for i in range(n):
        xc = -inner / 2 + cw * (i + 0.5)
        parts.append(box("kano seat channel", (cw + 0.004, seat_d, seat - base1 + 0.03), (xc, -d / 2 + 0.015 + seat_d / 2, (seat + base1) / 2 - 0.015), lea, bevel=0.035, segs=5))
        for r in range(2):
            parts.append(box("kano tuft", (cw + 0.004, 0.085, rh + 0.004), (xc, y_in + 0.012 * r, seat - 0.02 + rh * (r + 0.5)), lea, bevel=0.036, segs=5, rot=(R(-4), 0, 0)))
    for i in range(1, n):
        parts.append(cyl("kano button", 0.011, 0.011, 0.012, (-inner / 2 + cw * i, y_in - 0.022, seat - 0.02 + rh), lea, rot=(R(90), 0, 0), verts=20))
    run, k = y_in + d / 2 - 0.07, 3
    for sx in (-1, 1):
        for i in range(k):
            for r in range(2):
                parts.append(box("kano arm tuft", (0.085, run / k + 0.004, rh + 0.004), (sx * (inner / 2 + 0.02 + 0.008 * r), -d / 2 + 0.07 + run / k * (i + 0.5), seat - 0.02 + rh * (r + 0.5)), lea,
                                 bevel=0.036, segs=5, rot=(0, R(4 * sx), 0)))
    return group("Kano sofa", parts)


def coffee_sino():
    """Medley Sino large rectangular coffee table as in its photo: a white stone top on a walnut box that covers
    three quarters of its length, the floor of the box running on as an open shelf under the rest, on four round
    tapered legs. 54 x 30 x 14 in. Returns (root, top height)."""
    P, wal = mats(), M["walnut"]
    w, d, top, t, z0, st = 54 * IN, 30 * IN, 14 * IN, 0.02, 0.115, 0.045
    bx0 = -w / 2 + 0.36                           # where the box starts
    parts = [box("sino top", (w, d, t), (0, 0, top - t / 2), P["marble"], bevel=0.003, segs=2),
             box("sino shelf", (w - 0.02, d - 0.02, st), (0, 0, z0 + st / 2), wal, grain="x", bevel=0.004, segs=2),
             box("sino box", (w / 2 - 0.012 - bx0, d - 0.024, top - t - z0 - st + 0.004), ((bx0 + w / 2 - 0.012) / 2, 0, (top - t + z0 + st) / 2), wal, grain="x", bevel=0.003, segs=2)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(leg_between("sino leg", (sx * (w / 2 - 0.075), sy * (d / 2 - 0.075), z0 + 0.005), (sx * (w / 2 - 0.07), sy * (d / 2 - 0.07), 0.0), 0.02, 0.011, M["walnut_obj"]))
    return group("Sino coffee table", parts), top


def chair_lala():
    """Medley Lala chair in a green weave: square arms, a boxed seat cushion and a loose back cushion that stands
    above the frame, on four tapered walnut legs. 33 W x 37 D x 33 H in (frame 28 in), seat 19 in high."""
    P = mats()
    g, legs = P["sage"], M["walnut_obj"]
    w, d, frame_h, h, seat, leg = 33 * IN, 37 * IN, 28 * IN, 33 * IN, 19 * IN, 0.15
    arm_w, arm_h, base1, yb = 0.115, 0.61, 0.31, 37 * IN / 2 - 0.025
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(leg_between("lala leg", (sx * (w / 2 - 0.075), sy * (d / 2 - 0.09), leg + 0.01), (sx * (w / 2 - 0.05), sy * (d / 2 - 0.065), 0.0), 0.022, 0.012, legs))
        parts.append(box("lala arm", (arm_w, d - 0.05, arm_h - base1 + 0.01), (sx * (w / 2 - arm_w / 2), 0, (arm_h + base1) / 2 - 0.005), g, bevel=0.028, segs=5))
    parts.append(box("lala base", (w - 0.01, d - 0.05, base1 - leg), (0, 0, (leg + base1) / 2), g, bevel=0.02, segs=4))
    # the back sits a few millimetres inside the arms: faces that coincide with the arms' render dark
    parts.append(box("lala back", (w - 0.02, 0.146, frame_h - base1 + 0.004), (0, yb - 0.077, (frame_h + base1) / 2 - 0.002), g, bevel=0.028, segs=5))
    inner = w - 2 * arm_w
    y0, y1 = -d / 2 + 0.015, yb - 0.15
    parts.append(cushion("lala seat", (inner - 0.008, y1 - y0, seat - base1 + 0.012), (0, (y0 + y1) / 2, (seat + base1) / 2 - 0.006), g, soft=0.045))
    bh, lean = h - seat + 0.02, 10
    parts.append(cushion("lala back cushion", (inner - 0.008, 0.17, bh), (0, y1 - 0.10 + math.sin(R(lean)) * bh / 2, seat - 0.02 + bh / 2 * math.cos(R(lean))), g, rot=(R(-lean), 0, 0), soft=0.06))
    return group("Lala chair", parts)


def chair_lunet():
    """Mid in Mod Lunet accent chair in olive faux leather: a thick wooden arch down each side that is front leg
    and arm in one, a deep padded seat and a padded back that leans, and two round back legs.
    27 W x 32.5 D x 31.5 H in, seat 17 in high, arms 23.5 in high."""
    P = mats()
    lea, legs = P["olive"], M["walnut_obj"]
    w, d, h, seat, arm_h, r = 27 * IN, 32.5 * IN, 31.5 * IN, 17 * IN, 23.5 * IN, 0.03
    x, rad = w / 2 - r, 0.20
    yf = -d / 2 + r + 0.02
    cz = arm_h - r - rad                           # centre height of the arch
    parts = []
    for sx in (-1, 1):
        pts = [(sx * x, yf, 0.0), (sx * x, yf, cz * 0.5), (sx * x, yf, cz)]
        pts += [(sx * x, yf + rad - rad * math.cos(a), cz + rad * math.sin(a)) for a in (math.pi * i / 8 for i in range(1, 8))]
        pts += [(sx * x, yf + 2 * rad, cz), (sx * (x - 0.02), yf + 2 * rad, 0.33)]
        parts.append(curve_tube("lunet arch", pts, r, legs))
        parts.append(cyl("lunet back leg", 0.024, 0.03, 0.26, (sx * (w / 2 - 0.12), d / 2 - 0.13, 0.13), legs, verts=32))
    bw = 2 * (x - r) + 0.004
    parts.append(cushion("lunet seat", (bw, 0.66, 0.20), (0, -d / 2 + 0.01 + 0.33, seat - 0.095), lea, rot=(R(3), 0, 0), soft=0.05))
    bh, lean = 0.56, 13
    parts.append(cushion("lunet back", (bw, 0.17, bh), (0, d / 2 - 0.21 + math.sin(R(lean)) * bh / 2 - 0.03, h - bh / 2 * math.cos(R(lean)) - 0.012), lea, rot=(R(-lean), 0, 0), soft=0.05))
    return group("Lunet chair", parts)


def _bar_pull(parts, name, x, y, z, length, mat):
    parts.append(box(name, (length, 0.01, 0.01), (x, y - 0.022, z), mat, bevel=0.003, segs=2))
    for sx in (-1, 1):
        parts.append(box(name + " post", (0.008, 0.02, 0.008), (x + sx * (length / 2 - 0.02), y - 0.012, z), mat))


def dresser_stanley():
    """Mid in Mod Stanley six-drawer dresser in walnut: reeded drawer fronts with dark bar pulls, in a case with
    rounded cheeks, on four stout round legs. 55.9 W x 17.7 D x 33.1 H in. Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0, cheek = 55.9 * IN, 17.7 * IN, 33.1 * IN, 0.17, 0.035
    parts = [box("stanley case", (w - 0.01, d - 0.03, h - z0 - 0.01), (0, 0.012, (h + z0) / 2 - 0.005), P["dark"]),
             box("stanley top", (w, d, 0.025), (0, 0, h - 0.0125), wal, grain="x", bevel=0.005, segs=3),
             box("stanley bottom", (w - 0.02, d - 0.01, 0.022), (0, 0.004, z0 + 0.011), wal, grain="x", bevel=0.003, segs=2)]
    for sx in (-1, 1):
        parts.append(box("stanley cheek", (cheek, d - 0.004, h - z0 - 0.02), (sx * (w / 2 - cheek / 2), 0, (h + z0) / 2), wal, grain="z", bevel=0.014, segs=4))
        for sy in (-1, 1):
            parts.append(cyl("stanley leg", 0.027, 0.03, z0 + 0.01, (sx * (w / 2 - 0.20), sy * (d / 2 - 0.09), (z0 + 0.01) / 2), M["walnut_obj"], verts=32))
    gap, rows = 0.006, 3
    fw = (w - 2 * cheek - 3 * gap) / 2
    fh = (h - z0 - 0.025 - 0.022 - (rows + 1) * gap) / rows
    yf = -d / 2 + 0.012
    for cxi in (-1, 1):
        for r in range(rows):
            xc, zc = cxi * (fw + gap) / 2, z0 + 0.022 + gap + fh / 2 + r * (fh + gap)
            parts.append(box("stanley front", (fw, 0.016, fh), (xc, yf + 0.008, zc), wal, grain="z"))
            parts.append(reeded("stanley reeds", [(xc - fw / 2, yf), (xc + fw / 2, yf)], zc - fh / 2, zc + fh / 2, wal, pitch=0.0125, depth=0.004))
            _bar_pull(parts, "stanley pull", xc - cxi * fw * 0.14, yf, zc + 0.01, 0.20, P["dark"])
    return group("Stanley dresser", parts), w, d, h


def nightstand_tromso():
    """Mid in Mod Tromso nightstand in walnut: two drawers with brass bar pulls in a plain case, on a recessed
    frame with four round tapered legs that lean outward. 23 W x 15.5 D x 22 H in. Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0, t = 23 * IN, 15.5 * IN, 22 * IN, 0.215, 0.02
    parts = [box("tromso case", (w, d - 0.012, h - z0), (0, 0.006, (h + z0) / 2), wal, grain="x", bevel=0.004, segs=2),
             box("tromso frame", (w - 0.09, d - 0.09, 0.035), (0, 0, z0 - 0.0175), wal, grain="x", bevel=0.003, segs=2)]
    fh = (h - z0 - 2 * t - 0.006) / 2
    for r in range(2):
        zc = z0 + t + fh / 2 + r * (fh + 0.006)
        parts.append(box("tromso drawer", (w - 2 * t - 0.004, 0.018, fh), (0, -d / 2 + 0.008, zc), wal, grain="x", bevel=0.002, segs=2))
        _bar_pull(parts, "tromso pull", 0, -d / 2 + 0.001, zc + 0.012, 0.13, P["brass"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(leg_between("tromso leg", (sx * (w / 2 - 0.085), sy * (d / 2 - 0.08), z0 - 0.01), (sx * (w / 2 - 0.045), sy * (d / 2 - 0.045), 0.0), 0.02, 0.011, M["walnut_obj"]))
    return group("Tromso nightstand", parts), w, d, h


DESK_RENDER_TOP = 0.745                           # the writing surface; the shelf at the back is higher


def desk_render():
    """Mid in Mod Render writing desk in oak: two drawers with ribbed fronts under the top, a raised shelf with
    two cubbies along the back, and four square legs that taper and lean outward. 39.5 W x 23 D x 33.5 H in,
    24 in clear under the drawers; the writing surface is about 29 in high."""
    P = mats()
    oak, legs = M["oak"], P["oak_obj"]
    w, d, h, under, top, t = 39.5 * IN, 23 * IN, 33.5 * IN, 24 * IN, DESK_RENDER_TOP, 0.02
    sd = 0.20                                     # depth of the raised shelf
    parts = [box("render top", (w, d, t), (0, 0, top - t / 2), oak, grain="x", bevel=0.004, segs=2),
             box("render bottom", (w - 0.004, d - 0.02, 0.018), (0, 0.008, under + 0.009), oak, grain="x"),
             box("render back", (w - 2 * t, 0.014, top - under - t), (0, d / 2 - 0.009, (top - t + under) / 2), oak, grain="x"),
             box("render shelf", (w, sd, 0.018), (0, d / 2 - sd / 2, h - 0.009), oak, grain="x", bevel=0.006, segs=3),
             box("render shelf back", (w - 2 * t, 0.014, h - top - 0.018), (0, d / 2 - 0.009, (h - 0.018 + top) / 2), oak, grain="x"),
             box("render divider", (0.016, sd - 0.03, h - top - 0.018), (-0.06, d / 2 - sd / 2 + 0.005, (h - 0.018 + top) / 2), oak, grain="z")]
    for sx in (-1, 1):
        parts.append(box("render side", (t, d - 0.004, top - under - t), (sx * (w / 2 - t / 2), 0, (top - t + under) / 2), oak, grain="x", bevel=0.003, segs=2))
        parts.append(box("render shelf side", (t, sd, h - top - 0.018), (sx * (w / 2 - t / 2), d / 2 - sd / 2, (h - 0.018 + top) / 2), oak, grain="z", bevel=0.003, segs=2))
        parts.append(bar("render shelf slope", (sx * (w / 2 - t / 2), d / 2 - sd + 0.004, h - 0.012), (sx * (w / 2 - t / 2), d / 2 - sd - 0.15, top + 0.004), t, 0.02, oak, bevel=0.003))
        for sy in (-1, 1):
            parts.append(taper_leg("render leg", (sx * (w / 2 - 0.10), sy * (d / 2 - 0.09), under + 0.004), (sx * (w / 2 - 0.02), sy * (d / 2 - 0.035), 0.0), 0.05, 0.028, legs))
    ribs, fh = 4, top - t - under - 0.018 - 0.012
    fw = (w - 2 * t - 0.012) / 2
    for cxi in (-1, 1):
        xc = cxi * (fw + 0.004) / 2
        parts.append(box("render drawer", (fw, 0.012, fh), (xc, -d / 2 + 0.016, under + 0.018 + 0.006 + fh / 2), P["dark"]))
        for r in range(ribs):
            parts.append(box("render rib", (fw, 0.018, fh / ribs - 0.005), (xc, -d / 2 + 0.009, under + 0.024 + fh / ribs * (r + 0.5)), oak, grain="x", bevel=0.007, segs=3))
    return group("Render desk", parts)


def table_alpine():
    """Mid in Mod Alpine large dining table in walnut: a plain top with its edge cut back underneath, on four
    tapered legs that lean out toward the corners. 63 x 35 x 29.5 in. Returns (root, width, depth, top height)."""
    wal, legs = M["walnut"], M["walnut_obj"]
    w, d, top, t = 63 * IN, 35 * IN, 29.5 * IN, 0.028
    parts = [box("alpine top", (w, d, t), (0, 0, top - t / 2), wal, grain="x", bevel=0.008, segs=3)]
    ax, ay = w / 2 - 0.23, d / 2 - 0.13
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(taper_leg("alpine leg", (sx * ax, sy * ay, top - t), (sx * (ax + 0.13), sy * (ay + 0.06), 0.0), 0.07, 0.036, legs))
        parts.append(box("alpine end apron", (0.022, 2 * ay - 0.06, 0.06), (sx * ax, 0, top - t - 0.03), wal, grain="y", bevel=0.003, segs=2))
    for sy in (-1, 1):
        parts.append(box("alpine apron", (2 * ax - 0.06, 0.022, 0.06), (0, sy * ay, top - t - 0.03), wal, grain="x", bevel=0.003, segs=2))
    return group("Alpine table", parts), w, d, top


def table_alpine_small():
    """Mid in Mod Alpine 47-inch dining table in walnut, the shorter one of the same design: clipped corners, the edge of
    the top cut back underneath, tapered legs near the corners. 47 x 29.5 x 29.5 in. Returns (root, width, depth, top height)."""
    wal, legs = M["walnut"], M["walnut_obj"]
    w, d, top, lip, under = 47 * IN, 29.5 * IN, 29.5 * IN, 0.009, 0.019
    parts = [slab("alpine top", round_rect(w, d, 0.022), lip, top, wal, bevel=0.003),
             slab("alpine top under", round_rect(w - 0.002, d - 0.002, 0.021), under, top - lip + 0.0005, wal, bevel=0.0)]
    for v in parts[1].data.vertices:                 # its lower edge is drawn in, which makes the slope
        if v.co.z < under / 2:
            v.co.x *= (w - 0.05) / w
            v.co.y *= (d - 0.05) / d
    z = top - lip - under
    ax, ay = w / 2 - 0.125, d / 2 - 0.105
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(taper_leg("alpine leg", (sx * ax, sy * ay, z), (sx * (ax + 0.075), sy * (ay + 0.055), 0.0), 0.058, 0.032, legs))
        parts.append(box("alpine end apron", (0.022, 2 * ay - 0.05, 0.055), (sx * (ax + 0.008), 0, z - 0.0275), wal, grain="y", bevel=0.003, segs=2))
    for sy in (-1, 1):
        parts.append(box("alpine apron", (2 * ax - 0.05, 0.022, 0.055), (0, sy * (ay + 0.008), z - 0.0275), wal, grain="x", bevel=0.003, segs=2))
    return group("Alpine 47 in table", parts), w, d, top


# Tables on one slim central post, 42 to 48 inches. They are for the corner benches only (scene_dining.py, tables 8 to 13):
# with no legs at the corners there is nothing in the way of sliding along a bench.
def lathe(name, profile, mat, n=96, disc=None):
    """A turned shape: profile is a list of (radius, height) from the floor up. Each point belongs to one smooth curve, and a
    point given twice makes a sharp edge. The grain runs up the shape; where the radius is over `disc` it runs straight
    across instead, as on a turned foot."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    mid = sum(r for r, _ in profile) / len(profile)
    rings, run = [], 0.0
    for i, (r, z) in enumerate(profile):
        if i:
            run += math.hypot(r - profile[i - 1][0], z - profile[i - 1][1])
        rings.append((r, run, [bm.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]))
    for (r0, v0, a), (r1, v1, b) in zip(rings, rings[1:]):
        if abs(r0 - r1) < 1e-7 and abs(v0 - v1) < 1e-7:
            continue
        for k in range(n):
            j = (k + 1) % n
            f = bm.faces.new((a[k], a[j], b[j], b[k]))
            flat_face = disc is not None and min(r0, r1) >= disc
            for l, (kk, v) in zip(f.loops, ((k, v0), (k + 1, v0), (k + 1, v1), (k, v1))):
                l[uv].uv = (l.vert.co.y + 0.9, l.vert.co.x + 0.4) if flat_face else (2 * math.pi * kk / n * mid + 0.2, v + 0.15)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return finish(o, mat)


def smooth_profile(pts, k=8):
    """A Catmull-Rom curve through (radius, height) points, k steps between each two."""
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for j in range(k):
            t = j / k
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(pts[-1])]


def bevelled_top(name, w, d, top, lip, under, inset, mat):
    """A round or oval top whose lower edge is cut back: an upright lip, then a slope in by `inset`."""
    a = slab(name, oval(w / 2, d / 2, n=144), lip, top, mat, bevel=min(0.004, lip * 0.45))
    b = slab(name + " under", oval(w / 2 - 0.0015, d / 2 - 0.0015, n=144), under, top - lip + 0.0005, mat, bevel=0.0)
    for v in b.data.vertices:
        if v.co.z < under / 2:
            v.co.x *= (w - 2 * inset) / w
            v.co.y *= (d - 2 * inset) / d
    return [a, b]


def table_hendrick():
    """Article Hendrick round dining table in smoked oak, the turned tulip table: everything in the one wood, a thin top cut
    back underneath, a waisted stem that flares into a round foot. 47.25 across x 29.25 H in, foot 23.5 in."""
    w, top, wood = 47.25 * IN, 29.25 * IN, mats()["smoked"]
    foot = smooth_profile([(0.2985, 0.012), (0.292, 0.022), (0.24, 0.033), (0.165, 0.050), (0.105, 0.078), (0.068, 0.125), (0.052, 0.20), (0.0435, 0.33), (0.0435, 0.45), (0.049, 0.58), (0.058, 0.66), (0.078, top - 0.038)])
    parts = bevelled_top("hendrick top", w, w, top, 0.010, 0.022, 0.06, wood)
    parts.append(lathe("hendrick post", [(0.0, 0.0), (0.296, 0.0), (0.296, 0.0), (0.2985, 0.003)] + foot, wood, disc=0.10))
    return group("Hendrick table", parts), w, w, top


def table_lippa_wood():
    """Modway Lippa 48 in round table, the one that is solid mango wood all through, in a walnut finish: a thin round-edged
    top, a straight slim stem and a wide turned foot. 48 across x 29.5 H in, top 1 in thick, foot 26.5 in."""
    w, top, t, wood = 48 * IN, 29.5 * IN, 1 * IN, mats()["mango"]
    foot = smooth_profile([(0.3365, 0.012), (0.325, 0.026), (0.25, 0.052), (0.165, 0.078), (0.100, 0.102), (0.058, 0.130), (0.0455, 0.165), (0.0405, 0.30), (0.0385, 0.46), (0.0385, 0.60), (0.045, 0.672), (0.063, top - t)])
    return group("Lippa wood table", [slab("lippa wood top", oval(w / 2, w / 2, n=144), t, top, wood, bevel=0.010),
                                      lathe("lippa wood post", [(0.0, 0.0), (0.333, 0.0), (0.333, 0.0), (0.3365, 0.004)] + foot, wood, disc=0.10)]), w, w, top


def table_marla():
    """Poly & Bark Marla round table in American black walnut: a 0.75 in top with a rounded edge, a waisted stem, a slim
    brass ring and a thick, softly domed foot. 47.25 across x 29.25 H in; the foot is about 22.7 in wide, read off the photo."""
    w, top, t, wood, ring = 47.25 * IN, 29.25 * IN, 0.75 * IN, mats()["rich walnut"], 0.158
    foot = smooth_profile([(0.2885, 0.022), (0.2860, 0.042), (0.262, 0.058), (0.200, 0.073), (0.130, 0.090), (0.085, 0.110), (0.061, 0.134), (0.0555, ring - 0.008)])
    stem = smooth_profile([(0.0545, ring + 0.008), (0.0490, 0.26), (0.0430, 0.42), (0.0408, 0.53), (0.0435, 0.64), (0.0520, top - t)])
    return group("Marla table", [slab("marla top", oval(w / 2, w / 2, n=144), t, top, wood, bevel=0.008),
                                 lathe("marla foot", [(0.0, 0.0), (0.272, 0.0), (0.272, 0.0), (0.283, 0.008)] + foot, wood, disc=0.10),
                                 lathe("marla ring", [(0.0560, ring - 0.0085), (0.0575, ring - 0.006), (0.0575, ring + 0.006), (0.0560, ring + 0.0085)], mats()["brass"]),
                                 lathe("marla stem", stem, wood)]), w, w, top


def _trumpet(name, foot, waist, neck, top, mat):
    """The black metal tulip stem of Modway's Lippa tables, from a foot of the given radius up to the underside of the top."""
    curve = smooth_profile([(foot, 0.008), (foot * 0.80, 0.030), (foot * 0.52, 0.056), (foot * 0.30, 0.090), (waist * 1.25, 0.150), (waist, 0.25), (waist * 0.97, 0.45), (waist * 1.02, 0.60), (neck * 0.86, top - 0.030), (neck * 1.35, top)])
    return lathe(name, [(0.0, 0.0), (foot, 0.0), (foot, 0.0)] + curve, mat)


def table_lippa_round():
    """Modway Lippa 48 in round table with a solid wood top: a thick top with a rounded edge and a fine line let in near the
    rim, in a walnut stain, on a black metal tulip stem. 48 across x 29.1 H in, top 1.6 in thick, foot 23.9 in."""
    w, top, t, wood = 48 * IN, 29.1 * IN, 1.6 * IN, mats()["russet"]
    parts = [slab("lippa top", oval(w / 2, w / 2, n=144), t, top, wood, bevel=0.016)]
    bpy.ops.mesh.primitive_torus_add(major_radius=20.3 * IN, minor_radius=0.0011, location=(0, 0, top - 0.0004), major_segments=160, minor_segments=6)
    parts.append(finish(bpy.context.object, mats()["dark"]))
    parts.append(_trumpet("lippa stem", 23.9 / 2 * IN, 0.0325, 0.046, top - t + 0.001, mats()["iron"]))
    return group("Lippa round table", parts), w, w, top


def table_lippa_oval():
    """Modway Lippa 48 in oval table: a 1 in walnut-veneered top cut back underneath, on a slimmer black metal tulip stem.
    48 W x 27.5 D x 28.5 H in, foot 20 in."""
    w, d, top = 48 * IN, 27.5 * IN, 28.5 * IN
    parts = bevelled_top("lippa oval top", w, d, top, 0.006, 0.0194, 0.045, M["walnut"])
    parts.append(_trumpet("lippa oval stem", 10 * IN, 0.0255, 0.040, top - 1 * IN + 0.001, mats()["iron"]))
    return group("Lippa oval table", parts), w, d, top


def _tulip_post(foot, top, mat):
    """The metal post of the 42 in tulip tables: slimmest near the top, on a wide flat cone of radius `foot`. Ends at `top`."""
    post = smooth_profile([(foot, 0.005), (foot - 0.005, 0.012), (0.20, 0.036), (0.11, 0.060), (0.068, 0.082), (0.060, 0.095), (0.048, 0.20), (0.035, 0.34), (0.027, 0.50), (0.026, 0.60), (0.033, top)])
    return lathe("tulip post", [(0.0, 0.0), (foot, 0.0), (foot, 0.0)] + post, mat)


def table_tulip_42(top=29.5 * IN, wood=None, metal="iron"):
    """English Elm's 42.1 in round tulip table: a walnut-finish MDF top with a square edge on a black metal post that is
    slimmest near the top and stands on a wide flat cone. The listing gives only the width; the rest is read off the photo."""
    w, t = 42.1 * IN, 0.022
    return group("Tulip 42 table", [slab("tulip 42 top", oval(w / 2, w / 2, n=144), t, top, wood or M["walnut"], bevel=0.002),
                                    _tulip_post(0.317, top - t, mats()[metal])]), w, w, top


def seam(name, a, b, top):
    """The hairline where two panels of a top meet, from point a to point b."""
    (x0, y0), (x1, y1) = a, b
    return box(name, (math.hypot(x1 - x0, y1 - y0), 0.0011, 0.0006), ((x0 + x1) / 2, (y0 + y1) / 2, top), mats()["dark"], rot=(0, 0, math.atan2(y1 - y0, x1 - x0)))


def table_tulip_brown():
    """English Elm's cheaper 42.12 in tulip table, 28.74 in high: a dark walnut print on a top of two half-round panels. It
    is sold on a black metal stem; here the stem is painted satin brown to go with the top."""
    top, r = 28.74 * IN, 21.05 * IN
    root, w, d, top = table_tulip_42(top, mats()["print walnut"], "brown paint")
    seam("tulip seam", (-r + 0.004, 0), (r - 0.004, 0), top).parent = root
    return root, w, d, top


def _sides(n, r0, r1, z0, top, quads, name, mat, out, back):
    """Quads drawn on every face of a tapering n-sided column, as (across, up the slope) in metres. r0 and r1 are the radii
    to the corners at heights z0 and top; `out` lifts the quads off the face and `back` gives them that much thickness."""
    c = math.cos(math.pi / n)
    lean = math.atan2((r0 - r1) * c, top - z0)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for k in range(n):
        yaw = math.pi / n + k * 2 * math.pi / n          # the middle of each side
        ux, uy, nx, ny = -math.sin(yaw), math.cos(yaw), math.cos(yaw), math.sin(yaw)

        def at(u, v, o):
            rad = r0 * c - v * math.sin(lean) + o * math.cos(lean)
            return rad * nx + u * ux, rad * ny + u * uy, z0 + v * math.cos(lean) + o * math.sin(lean)
        for q in quads:
            front = [bm.verts.new(at(u, v, out)) for u, v in q]
            faces = [(bm.faces.new(front), q)]
            if back:
                rear = [bm.verts.new(at(u, v, out - back)) for u, v in q]
                faces += [(bm.faces.new((front[i], rear[i], rear[(i + 1) % 4], front[(i + 1) % 4])), (q[i], q[i], q[(i + 1) % 4], q[(i + 1) % 4])) for i in range(4)]
            for f, pts in faces:
                for l, (u, v) in zip(f.loops, pts):
                    l[uv].uv = (u + 0.17 * k + 0.2, v + 0.1 + 0.37 * (k % 3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return finish(o, mat, smooth=False)


def _hex_base(top):
    """Six tapered boards round a dark core, a dark groove at each corner, pale lines let into every board one inside the
    other; the inner ones close to a point. 21.65 in across the corners at the floor and about 17 in under the top."""
    r0, r1, z0, wood, P = 21.65 / 2 * IN, 17.0 / 2 * IN, 0.016, mats()["print dark"], mats()
    c = math.cos(math.pi / 6)
    parts = [lathe("hex plinth", [(0.0, 0.0), (r0 * 0.985, 0.0), (r0 * 0.985, 0.0), (r0 * 0.985, z0), (r0 * 0.985, z0), (0.0, z0)], wood, n=6),
             lathe("hex core", [(0.0, z0), (r0 - 0.016, z0), (r0 - 0.016, z0), (r1 - 0.016, top)], P["dark"], n=6)]
    high = math.hypot((r0 - r1) * c, top - z0)
    half0, half1, gap, thick = r0 / 2, r1 / 2, 0.006, 0.012

    def board(quads, name, mat, out, back):
        return _sides(6, r0, r1, z0, top, quads, name, mat, out, back)
    parts.append(board([((-half0 + gap, 0.0), (half0 - gap, 0.0), (half1 - gap, high), (-half1 + gap, high))], "hex boards", wood, 0.0, thick))
    lines, wide = [], 0.0017
    for i in range(7):
        m = 0.016 + 0.0168 * i
        b, t, v0, v1 = half0 - m, half1 - 1.17 * m, 0.010 + 0.0165 * i, high
        if t < 0:                                        # the two sides meet below the top
            v1 = v0 + (high - v0) * b / (b - t)
            t = 0.0
        lines.append(((-b, v0), (b, v0), (b, v0 + wide), (-b, v0 + wide)))
        for s in (-1, 1):
            lines.append(((s * b - wide / 2, v0), (s * b + wide / 2, v0), (s * t + wide / 2, v1), (s * t - wide / 2, v1)))
    parts.append(board(lines, "hex inlay", P["inlay"], 0.0005, 0.0))
    return parts


def table_extend_42(leaf=0.0, post=None):
    """English Elm's 42.13 in round table that pulls apart for a leaf, 15.74 in, which makes it 57.87 in long with round ends
    and straight sides. 29.53 in high, walnut print on MDF, on one six-sided tapering base. With a `post`, the name of a
    metal, it is the same size of table as Target and others sell on a tulip stem with a 25.6 in foot."""
    r, top, t = 42.13 / 2 * IN, 29.53 * IN, 0.030
    h = leaf / 2
    edge = [(x + (h if i <= 36 or i >= 108 else -h), y) for i, (x, y) in enumerate(oval(r, r, n=144))]
    if leaf:                                             # the two ends of each straight side
        edge = edge[:37] + [(-h, r)] + edge[37:108] + [(-h, -r)] + [(h, -r)] + edge[109:]
    board = slab("extend top", edge, t, top, mats()["print walnut"], bevel=0.003)
    for l in board.data.uv_layers[0].data:               # the grain runs across the table, not along it
        l.uv = (l.uv[1], l.uv[0])
    parts = [board] + ([_tulip_post(25.6 / 2 * IN, top - t, mats()[post])] if post else _hex_base(top - t))
    for x in ((-h, h) if leaf else (0.0,)):
        parts.append(seam("extend seam", (x, -r + 0.004), (x, r - 0.004), top))
    if leaf:                                             # the leaf folds in half to go under the top
        parts.append(seam("leaf seam", (-h, 0), (h, 0), top))
    return group("Extending table", parts), 2 * r + leaf, 2 * r, top


def table_tribesigns(wood="sand oak"):
    """Tribesigns 55 in oval table: round ends either side of a band whose grain runs the other way, on a round cone of 24
    planks over a thin plinth. 55.11 x 39.37 x 29.92 in, top 1.18 in thick, plinth 23.62 in; the cone is about 19 in under
    the top, read off the photo. Light brown (a greyish oak print) or rustic brown (a warm walnut one)."""
    r, top, t, h, W_ = 39.37 / 2 * IN, 29.92 * IN, 1.18 * IN, 15.74 / 2 * IN, mats()[wood]
    half = [(h + r * math.cos(math.pi * (i / 72 - 0.5)), r * math.sin(math.pi * (i / 72 - 0.5))) for i in range(73)]
    band = slab("tribe band", [(-h, -r), (h, -r), (h, r), (-h, r)], t, top, W_, bevel=0.0007)
    for l in band.data.uv_layers[0].data:
        l.uv = (l.uv[1], l.uv[0])
    under = top - t
    r0, r1, z0 = 23.1 / 2 * IN, 18.9 / 2 * IN, 0.020
    high = math.hypot((r0 - r1) * math.cos(math.pi / 24), under - z0)
    a, b, gap = r0 * math.sin(math.pi / 24), r1 * math.sin(math.pi / 24), 0.0019
    return group("Tribesigns table", [
        slab("tribe end", half, t, top, W_, bevel=0.0007), slab("tribe end", [(-x, -y) for x, y in half], t, top, W_, bevel=0.0007), band,
        slab("tribe plinth", oval(23.62 / 2 * IN, 23.62 / 2 * IN, n=96), z0, z0, W_, bevel=0.002),
        lathe("tribe core", [(0.0, z0), (r0 - 0.006, z0), (r0 - 0.006, z0), (r1 - 0.006, under)], mats()["dark"], n=48),
        _sides(24, r0, r1, z0, under, [((-a + gap, 0.0), (a - gap, 0.0), (b - gap, high), (-b + gap, high))], "tribe planks", W_, 0.0, 0.008)]), 2 * (r + h), 2 * r, top


POST_TABLES = {8: table_hendrick, 9: table_lippa_wood, 10: table_marla, 11: table_lippa_round, 12: table_lippa_oval, 13: table_tulip_42,
               14: table_tulip_brown, 15: table_extend_42, 16: lambda: table_extend_42(15.74 * IN),
               17: lambda: table_extend_42(15.74 * IN, "iron"), 18: lambda: table_extend_42(15.74 * IN, "brown paint"),
               19: table_tribesigns, 20: lambda: table_tribesigns("rustic walnut"),
               21: lambda: table_extend_42(0.0, "brown paint")}


def chair_dinah():
    """Mid in Mod Dinah wishbone dining chair in walnut: a bent half-round rail that is back and arms in one, held
    up by the back legs, which sweep outward, and by a Y-shaped splat; a padded seat in a grey-brown weave and
    stretchers between the legs. 22.75 W x 23 D x 30 H in, seat 18.25 in high. Faces -y."""
    P, wal, legs = mats(), M["walnut"], M["walnut_obj"]
    seat, parts = 18.25 * IN, []
    fx, fy, bx, by = 0.225, -0.205, 0.195, 0.235
    for sx in (-1, 1):
        parts.append(leg_between("dinah front leg", (sx * fx, fy, seat + 0.012), (sx * (fx + 0.012), fy - 0.012, 0.0), 0.019, 0.013, legs))
        parts.append(curve_tube("dinah back leg", [(sx * bx, by + 0.02, 0.0), (sx * (bx + 0.003), by + 0.005, 0.26), (sx * (bx + 0.012), by - 0.005, 0.45), (sx * (bx + 0.045), by - 0.06, 0.62),
                                                  (sx * (bx + 0.07), by - 0.135, 0.745)], 0.017, legs))
        parts.append(leg_between("dinah side stretcher", (sx * (bx + 0.003), by + 0.008, 0.215), (sx * (fx + 0.006), fy - 0.006, 0.215), 0.01, 0.01, legs))
        parts.append(box("dinah side rail", (0.022, by - fy, 0.04), (sx * (fx + bx) / 2, (fy + by) / 2, seat - 0.045), wal, grain="y", bevel=0.004))
    parts.append(leg_between("dinah front stretcher", (-fx - 0.006, fy - 0.004, 0.27), (fx + 0.006, fy - 0.004, 0.27), 0.01, 0.01, legs))
    parts.append(leg_between("dinah back stretcher", (-bx - 0.003, by + 0.008, 0.20), (bx + 0.003, by + 0.008, 0.20), 0.01, 0.01, legs))
    parts.append(box("dinah front rail", (2 * fx, 0.022, 0.04), (0, fy, seat - 0.045), wal, grain="x", bevel=0.004))
    parts.append(box("dinah back rail", (2 * bx, 0.022, 0.04), (0, by - 0.005, seat - 0.045), wal, grain="x", bevel=0.004))
    bow = []
    for i in range(17):
        a = R(-112 + 14 * i)
        bow.append((0.272 * math.sin(a), 0.005 + 0.27 * math.cos(a), 0.722 + 0.036 * math.cos(a)))
    parts.append(curve_tube("dinah bow", bow, 0.0145, legs))
    parts.append(bar("dinah splat", (0, by - 0.012, seat - 0.03), (0, 0.262, 0.615), 0.05, 0.012, wal, bevel=0.004))
    for sx in (-1, 1):
        parts.append(bar("dinah splat arm", (sx * 0.012, 0.26, 0.60), (sx * 0.085, 0.262, 0.748), 0.03, 0.012, wal, bevel=0.004))
    parts.append(slab("dinah seat", oval(0.232, 0.225, power=4.0), 0.05, seat, P["greige"], bevel=0.02))
    return group("Dinah chair", parts)


def sideboard_harlan():
    """Mid in Mod Harlan 67 in sideboard in walnut: an oval plan, the round ends and the outer doors covered in
    upright reeds, a middle door of level slats, on eight thin round legs. 66.9 W x 17.5 D x 29.9 H in, 8 in
    off the floor. Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0, t, door = 66.93 * IN, 17.52 * IN, 29.9 * IN, 8.15 * IN, 0.022, 0.60
    r = d / 2 - 0.012                               # the body stands a little inside the top and bottom boards
    parts = [slab("harlan top", stadium(w, d), t, h, wal, bevel=0.005),
             slab("harlan bottom", stadium(w, d), t, z0 + t, wal, bevel=0.005),
             slab("harlan body", stadium(w - 0.034, 2 * r - 0.01), h - z0 - 2 * t + 0.004, h - t + 0.002, P["dark"], bevel=0.0)]
    cx = w / 2 - 0.012 - r
    left = [(-cx + r * math.cos(a), r * math.sin(a)) for a in (math.pi / 2 + math.pi * i / 24 for i in range(25))] + [(-door / 2 - 0.004, -r)]
    right = [(door / 2 + 0.004, -r)] + [(cx + r * math.cos(a), r * math.sin(a)) for a in (-math.pi / 2 + math.pi * i / 24 for i in range(25))]
    for path in (left, right):
        parts.append(reeded("harlan reeds", path, z0 + t, h - t, wal, pitch=0.0125, depth=0.005))
    n, bh = 10, h - z0 - 2 * t
    for i in range(n):
        parts.append(box("harlan slat", (door, 0.02, bh / n - 0.008), (0, -r - 0.002, z0 + t + bh / n * (i + 0.5)), wal, grain="x", bevel=0.004, segs=2))
    for x in (-w / 2 + 0.16, -door / 2 + 0.03, door / 2 - 0.03, w / 2 - 0.16):
        for sy in (-1, 1):
            parts.append(leg_between("harlan leg", (x, sy * (d / 2 - 0.075), z0 + 0.004), (x, sy * (d / 2 - 0.075), 0.0), 0.016, 0.011, M["walnut_obj"]))
    return group("Harlan sideboard", parts), w, d, h


# ================================================================ the fifth-ranked pieces
# Eight categories were ranked five deep. Three of the eight are Blu Dot's own models.
def dresser_series11():
    """Blu Dot Series 11 six-drawer dresser in walnut on a black steel sled base. The maker's model.
    56 W x 21 D x 29 H in. Returns (root, width, depth, height)."""
    P = mats()
    root = bludot("SE1-6DRWDR_Series_11_6_Drawer_Dresser.3DS", "Series 11 dresser", lambda n, z0, z1, mn: P["steel"] if n.startswith("S12162Ba") else M["walnut_obj"])
    lo, hi = S.bbox(kids(root))
    return root, hi.x - lo.x, hi.y - lo.y, hi.z


def nightstand_clad():
    """Blu Dot Clad nightstand: two walnut drawers in a dark steel wrap on steel legs. The maker's model.
    24 W x 18 D x 23 H in. Returns (root, width, depth, height)."""
    P = mats()
    root = bludot("CD1-NTDSTD_Clad_Nightstand.3DS", "Clad nightstand", lambda n, z0, z1, mn: M["walnut_obj"] if mn.endswith("#25") else P["steel"])
    lo, hi = S.bbox(kids(root))
    return root, hi.x - lo.x, hi.y - lo.y, hi.z


def coffee_open_plan():
    """Blu Dot Open Plan coffee table in walnut: a square top over a square shelf in an open frame. The maker's
    model. 45 x 45 x 14 in. Returns (root, height of the top)."""
    P = mats()
    root = bludot("OP1-COFTBL_Open_Plan_Coffee_Table.3ds", "Open Plan coffee table", lambda n, z0, z1, mn: P["steel"] if mn.endswith("#26") else M["walnut_obj"])
    return root, S.bbox(kids(root))[1].z


def sofa_kirby():
    """Mid in Mod Kirby sofa in olive green velvet: square arms, two seat cushions, two back cushions tufted with
    buttons, a bolster at each arm, on tapered walnut legs. 85 W x 33.9 D x 32.3 H in, seat 17.7 in high and
    67.7 in between the arms, arms 25.6 in high."""
    P = mats()
    g, legs = P["kirby"], M["walnut_obj"]
    w, d, h, seat, inner, arm_h, leg = 85 * IN, 33.9 * IN, 32.3 * IN, 17.7 * IN, 67.7 * IN, 25.6 * IN, 7.1 * IN
    arm, base1, yb = (w - inner) / 2, leg + 0.10, d / 2 - 0.02
    parts = []
    for x in (-w / 2 + 0.09, w / 2 - 0.09):
        for sy in (-1, 1):
            parts.append(leg_between("kirby leg", (x, sy * (d / 2 - 0.10), leg + 0.01), (x + (0.03 if x > 0 else -0.03), sy * (d / 2 - 0.07), 0.0), 0.024, 0.012, legs))
    parts.append(box("kirby base", (w - 0.01, d - 0.04, base1 - leg), (0, 0, (leg + base1) / 2), g, bevel=0.02, segs=4))
    # the back sits a few millimetres inside the arms: faces that coincide with the arms' render black
    parts.append(box("kirby back", (w - 0.02, 0.146, arm_h - base1 + 0.004), (0, yb - 0.077, (arm_h + base1) / 2 - 0.008), g, bevel=0.028, segs=5))
    for sx in (-1, 1):
        parts.append(box("kirby arm", (arm, d - 0.04, arm_h - base1 + 0.01), (sx * (w / 2 - arm / 2), 0, (arm_h + base1) / 2 - 0.005), g, bevel=0.028, segs=5))
    y0, y1 = -d / 2 + 0.015, yb - 0.15
    bh, lean, sw = h - seat + 0.02, 9, inner / 2
    for k in (-1, 1):
        xc = k * sw / 2
        parts.append(cushion("kirby seat", (sw - 0.006, y1 - y0, seat - base1 + 0.012), (xc, (y0 + y1) / 2, (seat + base1) / 2 - 0.006), g, soft=0.045))
        yc, zc = y1 - 0.09 + math.sin(R(lean)) * bh / 2, seat - 0.02 + bh / 2 * math.cos(R(lean))
        parts.append(cushion("kirby back cushion", (sw - 0.006, 0.16, bh), (xc, yc, zc), g, rot=(R(-lean), 0, 0), soft=0.055))
        for i in range(4):
            for r in (-1, 1):
                up = r * bh * 0.17
                parts.append(cyl("kirby button", 0.011, 0.011, 0.012, (xc + sw * (i - 1.5) / 4.6, yc - 0.082 + up * math.sin(R(lean)), zc + up * math.cos(R(lean))), g, rot=(R(90 - lean), 0, 0), verts=20))
        parts.append(cyl("kirby bolster", 0.078, 0.078, 0.46, (k * (inner / 2 - 0.082), y1 - 0.40, seat + 0.07), g, rot=(R(90), 0, 0), verts=40))
    return group("Kirby sofa", parts)


def table_pillar():
    """Thuma Pillar rectangular dining table, 80 in, in walnut: a plain top on two wide slab legs set in from the
    ends, with a beam under the top between them. 80 x 40 x 30 in, 48 in between the legs.
    Returns (root, width, depth, top height)."""
    wal = M["walnut"]
    w, d, top, t, between, lt, lw = 80 * IN, 40 * IN, 30 * IN, 0.032, 48 * IN, 0.05, 0.70
    parts = [box("pillar top", (w, d, t), (0, 0, top - t / 2), wal, grain="x", bevel=0.006, segs=3),
             box("pillar beam", (between, 0.045, 0.09), (0, 0, top - t - 0.045), wal, grain="x", bevel=0.003, segs=2)]
    for sx in (-1, 1):
        parts.append(box("pillar leg", (lt, lw, top - t), (sx * (between / 2 + lt / 2), 0, (top - t) / 2), wal, grain="z", bevel=0.005, segs=3))
    return group("Pillar table", parts), w, d, top


def chair_nora():
    """Edloe Finch Nora dining chair: a cantilevered frame of chromed steel tube, a seat in white boucle and a
    back of woven cane in an oak frame. 19 W x 20 D x 33 H in. Faces -y."""
    P, oak = mats(), M["oak"]
    x, r, seat = 0.225, 0.0125, 0.47
    parts = []
    for sx in (-1, 1):
        parts.append(curve_tube("nora frame", [(sx * x, 0.222, 0.80), (sx * x, 0.205, 0.62), (sx * x, 0.19, seat - 0.02), (sx * x, 0.17, seat - 0.045), (sx * x, 0.0, seat - 0.045),
                                              (sx * x, -0.20, seat - 0.045), (sx * x, -0.235, seat - 0.06), (sx * x, -0.235, 0.25), (sx * x, -0.235, 0.03), (sx * x, -0.21, r),
                                              (sx * x, 0.0, r), (sx * x, 0.225, r)], r, P["chrome"]))
    parts.append(cyl("nora floor bar", r, r, 2 * x, (0, 0.225, r), P["chrome"], rot=(0, R(90), 0), verts=20))
    parts.append(slab("nora seat", oval(x + 0.012, 0.225, power=5.0), 0.065, seat, P["boucle"], bevel=0.022))
    bw, bh, zc, lean = 2 * x + 0.02, 0.27, 0.70, 8
    back = [box("nora back top", (bw, 0.024, 0.035), (0, 0, bh / 2 - 0.0175), oak, grain="x", bevel=0.008, segs=3),
            box("nora back bottom", (bw, 0.024, 0.035), (0, 0, -bh / 2 + 0.0175), oak, grain="x", bevel=0.008, segs=3),
            box("nora cane", (bw - 0.05, 0.006, bh - 0.05), (0, 0, 0), P["cane"])]
    for sx in (-1, 1):
        back.append(box("nora back stile", (0.035, 0.024, bh), (sx * (bw / 2 - 0.0175), 0, 0), oak, grain="z", bevel=0.008, segs=3))
    holder = bpy.data.objects.new("nora back", None)
    col.objects.link(holder)
    for o in back:
        o.parent = holder
    holder.location = (0, 0.20, zc)
    holder.rotation_euler = (R(-lean), 0, 0)
    parts.append(holder)
    return group("Nora chair", parts)


def sideboard_emilia():
    """Medley Emilia two-door cabinet in walnut: two plain doors in a case, on a base with an arched front rail
    and four round tapered legs. 40 W x 20 D x 29 H in. Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0, t = 40 * IN, 20 * IN, 29 * IN, 0.21, 0.022
    parts = [box("emilia case", (w, d - 0.012, h - z0), (0, 0.006, (h + z0) / 2), wal, grain="x", bevel=0.004, segs=2)]
    dw = (w - 2 * t - 0.006) / 2
    for sx in (-1, 1):
        parts.append(box("emilia door", (dw, 0.02, h - z0 - 2 * t), (sx * (dw + 0.003) / 2, -d / 2 + 0.006, (h + z0) / 2), wal, grain="z", bevel=0.002, segs=2))
        for sy in (-1, 1):
            parts.append(leg_between("emilia leg", (sx * (w / 2 - 0.07), sy * (d / 2 - 0.07), z0 - 0.005), (sx * (w / 2 - 0.045), sy * (d / 2 - 0.05), 0.0), 0.02, 0.011, M["walnut_obj"]))
        parts.append(box("emilia side rail", (0.02, d - 0.14, 0.035), (sx * (w / 2 - 0.07), 0, z0 - 0.0175), wal, grain="y", bevel=0.003, segs=2))
    parts.append(box("emilia gap", (0.004, 0.004, h - z0 - 2 * t), (0, -d / 2 - 0.002, (h + z0) / 2), P["dark"]))
    for sy in (-1, 1):
        arch = arc_slab("emilia arch", w - 0.16, 0.03, 0.02, 0.035, wal)
        arch.rotation_euler = (R(90), 0, 0)
        arch.location = (0, sy * (d / 2 - 0.07), z0 - 0.05)
        parts.append(arch)
    return group("Emilia cabinet", parts), w, d, h


# ================================================================ more pieces, not ranked yet
# Twenty pieces added on 25 December 2026 from the stores' current catalogues. They take settings 6 and 7 in
# each slot (6 only for the dining table and the dining chairs). Nine are Blu Dot's own models; the other
# eleven are likenesses built from the stores' photos and listed sizes.
def _more_mats():
    P = mats()
    if "camel" not in P:
        P.update({
            "camel": pbr("camel leather", "brown_leather", 0.5, tint="#a7703c", coords="Object", nor=0.45, rough=0.5, coat=0.06),
            "honey_obj": pbr("honey oak legs", "oak_veneer_01", 0.9, coords="Object", nor=0.6, value=0.74, sat=1.1),
            "stone": pbr("stone weave", "rough_linen", 0.2, tint="#cfc9bb", coords="Object", nor=1.5, rough=0.95, sheen=0.5),
            "tan": pbr("tan leather", "brown_leather", 0.5, tint="#6f4a2a", nor=0.4, rough=0.55, coat=0.04),
            "pebble": pbr("warm grey weave", "rough_linen", 0.2, tint="#8f8778", nor=1.5, rough=0.95, sheen=0.5),
        })
    return P


def _back_to_wall(root, above=0.62):
    """Turn one of the maker's seating models round if its back (the tall side) came in at the front."""
    hi_y = [(o.matrix_world @ v.co).y for o in kids(root) for v in o.data.vertices if (o.matrix_world @ v.co).z > above]
    if hi_y and sum(hi_y) / len(hi_y) < 0:
        root.children[0].rotation_euler = (0, 0, math.pi)
        bpy.context.view_layer.update()
    return root


def round_rect(w, d, r, n=10):
    """Outline of a rectangle w x d with its corners rounded to radius r, anticlockwise from the right end of the front edge."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, -d / 2 + r, -90), (w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180)):
        pts += [(cx + r * math.cos(R(a0 + 90 * i / n)), cy + r * math.sin(R(a0 + 90 * i / n))) for i in range(n + 1)]
    return pts


def ribbon(name, path, z0, z1, thick, mat, bevel=0.003):
    """A wall of even thickness that follows a path in plan (a list of (x, y) points), from height z0 to z1.
    z0 and z1 are numbers, or lists with one height for each point of the path."""
    pts = [Vector((x, y)) for x, y in path]
    n = len(pts)
    lo = z0 if isinstance(z0, (list, tuple)) else [z0] * n
    hi = z1 if isinstance(z1, (list, tuple)) else [z1] * n
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rings, run = [], 0.0
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        t = (b - a).normalized()
        nrm = Vector((t.y, -t.x)) * thick / 2
        if i:
            run += (p - pts[i - 1]).length
        rings.append(([bm.verts.new((p.x + nrm.x, p.y + nrm.y, lo[i])), bm.verts.new((p.x + nrm.x, p.y + nrm.y, hi[i])),
                       bm.verts.new((p.x - nrm.x, p.y - nrm.y, hi[i])), bm.verts.new((p.x - nrm.x, p.y - nrm.y, lo[i]))], run))
    for (r0, s0), (r1, s1) in zip(rings, rings[1:]):
        for k in range(4):
            f = bm.faces.new((r0[k], r1[k], r1[(k + 1) % 4], r0[(k + 1) % 4]))
            for l, (u, v) in zip(f.loops, ((k * 0.13, s0), (k * 0.13, s1), (k * 0.13 + 0.13, s1), (k * 0.13 + 0.13, s0))):
                l[uv].uv = (u + 0.4, v + 0.9)
    bm.faces.new(rings[0][0])
    bm.faces.new(rings[-1][0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method, mod.harden_normals = bevel, 3, "ANGLE", True
    return finish(o, mat)


# ---------------------------------------------------------------- living room
def sofa_souvenir():
    """Blu Dot Souvenir sofa: a walnut surround with a shelf along the back, one seat cushion and a long bolster in a
    stone weave. The maker's model. 87 W x 42 D x 29 H in."""
    P = _more_mats()

    def mat_for(n, z0, z1, mn):
        if n in ("Boss-Extru", "Fillet1-1-"):
            return P["stone"]
        return M["black"] if z1 < 0.03 else M["walnut_obj"]
    return _back_to_wall(bludot("SV1-87SFWL_Souvenir_Sofa.3ds", "Souvenir sofa", mat_for), above=0.60)


def sofa_huxley():
    """Mid in Mod Huxley sofa in cognac vegan leather: wide square arms, two seat cushions and two back cushions,
    almost on the floor. 92.5 W x 39 D x 29.9 H in, seat 18.1 in high and 70.5 in between the arms, arms 23.6 in."""
    P = mats()
    lea = P["cognac"]
    w, d, h, seat, inner, arm_h, foot = 92.5 * IN, 39 * IN, 29.9 * IN, 18.1 * IN, 70.5 * IN, 23.6 * IN, 0.035
    arm, base1 = (w - inner) / 2, 0.27
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box("huxley foot", (0.07, 0.07, foot + 0.01), (sx * (w / 2 - 0.12), sy * (d / 2 - 0.12), (foot + 0.01) / 2), M["black"]))
        parts.append(box("huxley arm", (arm, d, arm_h - foot), (sx * (w / 2 - arm / 2), 0, (arm_h + foot) / 2), lea, bevel=0.03, segs=5))
    parts.append(box("huxley base", (w - 0.02, d - 0.03, base1 - foot), (0, -0.005, (base1 + foot) / 2), lea, bevel=0.022, segs=4))
    parts.append(box("huxley back", (w - 0.02, 0.24, arm_h + 0.02 - foot), (0, d / 2 - 0.125, (arm_h + 0.02 + foot) / 2), lea, bevel=0.03, segs=5))
    y0, y1 = -d / 2 + 0.012, d / 2 - 0.25
    bh, lean, sw = h - seat + 0.03, 10, inner / 2
    for k in (-1, 1):
        xc = k * sw / 2
        parts.append(cushion("huxley seat", (sw - 0.006, y1 - y0, seat - base1 + 0.012), (xc, (y0 + y1) / 2, (seat + base1) / 2 - 0.006), lea, soft=0.04))
        parts.append(cushion("huxley back cushion", (sw - 0.006, 0.21, bh), (xc, y1 - 0.105 + math.sin(R(lean)) * bh / 2, seat - 0.03 + bh / 2 * math.cos(R(lean))), lea,
                             rot=(R(-lean), 0, 0), soft=0.06))
    return group("Huxley sofa", parts)


def coffee_strut():
    """Blu Dot Strut wood coffee table in walnut: a top on a frame braced by a V on the long sides. The maker's
    model. 54 x 20 x 14 in. Returns (root, height of the top)."""
    P = mats()
    root = bludot("SR1-COFTBLWD_Strut_Wood_Coffee_Table.3DS", "Strut coffee table", lambda n, z0, z1, mn: M["walnut_obj"] if mn.endswith("#25") else P["steel"])
    return root, S.bbox(kids(root))[1].z


def coffee_plank():
    """EQ3 Plank rectangular coffee table in walnut: two boards, one near the floor and one above, with a box between
    them set in from every edge; half of each long face of the box is closed by a sliding door of level slats.
    The store lists no size, so it is drawn at about 54 x 28 x 14 in from its photos. Returns (root, top height)."""
    P, wal = mats(), M["walnut"]
    w, d, top, t, z0 = 54 * IN, 28 * IN, 14 * IN, 0.04, 0.018
    bx, by = 0.44, d / 2 - 0.07                     # half the length and half the depth of the box
    b0, b1 = z0 + t, top - t
    parts = [box("plank top", (w, d, t), (0, 0, top - t / 2), wal, grain="x", bevel=0.004, segs=2),
             box("plank base", (w, d, t), (0, 0, z0 + t / 2), wal, grain="x", bevel=0.004, segs=2),
             box("plank divider", (0.022, 2 * by - 0.03, b1 - b0), (0, 0, (b0 + b1) / 2), wal, grain="z")]
    for sx in (-1, 1):
        parts.append(box("plank end", (0.025, 2 * by, b1 - b0), (sx * (bx - 0.0125), 0, (b0 + b1) / 2), wal, grain="z", bevel=0.002, segs=2))
        for sy in (-1, 1):
            parts.append(cyl("plank foot", 0.02, 0.02, z0 + 0.004, (sx * (w / 2 - 0.12), sy * (d / 2 - 0.10), (z0 + 0.004) / 2), M["black"], verts=24))
    n = 11
    for sy, sx in ((-1, -1), (1, 1)):               # the door covers the left half at the front, the right half at the back
        xc = sx * bx / 2
        for i in range(n):
            parts.append(box("plank slat", (bx - 0.03, 0.012, (b1 - b0) / n - 0.006), (xc, sy * (by - 0.01), b0 + (b1 - b0) * (i + 0.5) / n), wal, grain="x", bevel=0.002, segs=2))
        for dx in (-1, 1):
            parts.append(box("plank door stile", (0.02, 0.008, b1 - b0 - 0.004), (xc + dx * (bx / 2 - 0.035), sy * (by - 0.022), (b0 + b1) / 2), wal, grain="z"))
    return group("Plank coffee table", parts), top


def chair_new_standard():
    """Blu Dot New Standard lounge chair in toffee leather on black legs. The maker's model. 40 W x 36 D x 32 H in."""
    P = mats()
    return _back_to_wall(bludot("NS1-LOUNGE_New_Standard_Lounge_Chair.3DS", "New Standard lounge chair", lambda n, z0, z1, mn: M["black"] if z1 < 0.19 else P["toffee"]))


def chair_burr():
    """Medley Burr accent chair, drawn with its walnut frame: on each side an arm that rises toward the back, a
    front leg under its front end and a back leg that starts under the arm and rakes back to the floor; a padded
    seat and a padded back in ivory. 26 W x 31 D x 28 H in, seat 16 in high."""
    P, wal = mats(), M["walnut"]
    x, parts = 0.305, []
    for sx in (-1, 1):
        parts.append(bar("burr arm", (sx * x, -0.385, 0.535), (sx * x, 0.37, 0.615), 0.048, 0.03, wal, bevel=0.008))
        parts.append(bar("burr front leg", (sx * x, -0.355, 0.525), (sx * (x + 0.01), -0.395, 0.0), 0.034, 0.045, wal))
        parts.append(bar("burr back leg", (sx * x, -0.17, 0.545), (sx * (x + 0.01), 0.385, 0.0), 0.034, 0.05, wal))
        parts.append(bar("burr seat rail", (sx * (x - 0.03), -0.33, 0.30), (sx * (x - 0.03), 0.22, 0.25), 0.026, 0.05, wal))
    parts.append(box("burr front rail", (2 * x - 0.03, 0.028, 0.05), (0, -0.325, 0.30), wal, grain="x", bevel=0.004))
    parts.append(box("burr back rail", (2 * x - 0.03, 0.028, 0.05), (0, 0.215, 0.25), wal, grain="x", bevel=0.004))
    iv, cw = P["ivory"], 2 * x - 0.065
    parts.append(cushion("burr seat", (cw, 0.57, 0.13), (0, -0.075, 0.355), iv, rot=(R(5.5), 0, 0), soft=0.045))
    parts.append(cushion("burr back", (cw, 0.12, 0.42), (0, 0.245, 0.51), iv, rot=(R(-20), 0, 0), soft=0.045))
    return group("Burr chair", parts)


# ---------------------------------------------------------------- bedroom
def nightstand_series11():
    """Blu Dot Series 11 nightstand: two walnut drawers on a black steel sled base. The maker's model.
    24 W x 17 D x 19 H in. Returns (root, width, depth, height)."""
    P = mats()
    root = bludot("SE1-NGTSTD_Series_11_Nightstand.3DS", "Series 11 nightstand", lambda n, z0, z1, mn: M["walnut_obj"] if mn.endswith("#25") else P["steel"])
    lo, hi = S.bbox(kids(root))
    return root, hi.x - lo.x, hi.y - lo.y, hi.z


def _cane_front(parts, name, wood, cane, xc, y, zc, fw, fh):
    """A drawer front: a wooden frame with woven cane set into it, and a finger rail along its top."""
    parts.append(box(name + " front", (fw, 0.02, fh), (xc, y + 0.01, zc), wood, grain="x", bevel=0.005, segs=3))
    parts.append(box(name + " cane", (fw - 0.07, 0.006, fh - 0.065), (xc, y - 0.002, zc - 0.004), cane, bevel=0.002, segs=2))
    parts.append(box(name + " pull", (fw - 0.02, 0.014, 0.016), (xc, y - 0.006, zc + fh / 2 - 0.008), wood, grain="x", bevel=0.004, segs=2))


def nightstand_lyra():
    """Edloe Finch Lyra nightstand in acacia: an open shelf over two drawers with woven cane fronts, on four short
    square legs. 25 W x 19 D x 25 H in. Returns (root, width, depth, height)."""
    P = _more_mats()
    wood = P["honey"]
    w, d, h, z0, t, post = 25 * IN, 19 * IN, 25 * IN, 0.13, 0.022, 0.04
    open_h = 0.145
    parts = [box("lyra top", (w, d, t), (0, 0, h - t / 2), wood, grain="x", bevel=0.006, segs=3),
             box("lyra bottom", (w - 2 * post, d - 0.02, t), (0, 0.005, z0 + t / 2), wood, grain="x"),
             box("lyra shelf", (w - 2 * post, d - 0.03, 0.018), (0, 0.01, h - t - open_h - 0.009), wood, grain="x"),
             box("lyra back", (w - 2 * post, 0.012, h - z0 - t), (0, d / 2 - 0.012, (h + z0 - t) / 2), wood, grain="x")]
    for sx in (-1, 1):
        parts.append(box("lyra side", (0.018, d - 2 * post, h - z0 - t), (sx * (w / 2 - 0.016), 0, (h + z0 - t) / 2), wood, grain="z"))
        for sy in (-1, 1):
            parts.append(box("lyra post", (post, post, h - t), (sx * (w / 2 - post / 2 - 0.003), sy * (d / 2 - post / 2 - 0.003), (h - t) / 2), wood, grain="z", bevel=0.006, segs=3))
    fh = (h - t - open_h - 0.018 - z0 - t - 3 * 0.008) / 2
    for r in range(2):
        _cane_front(parts, "lyra drawer", wood, P["cane"], 0, -d / 2 + 0.006, z0 + t + 0.008 + fh / 2 + r * (fh + 0.008), w - 2 * post - 0.008, fh)
    return group("Lyra nightstand", parts), w, d, h


def dresser_shale():
    """Blu Dot Shale four-drawer dresser in walnut with leather pulls, on a recessed base. The maker's model.
    72 W x 21 D x 28 H in. Returns (root, width, depth, height)."""
    P = _more_mats()
    root = bludot("SH1-4DRWER_Shale_4_Drawer_Dresser.3DS", "Shale dresser", lambda n, z0, z1, mn: P["tan"] if n[-2:] in ("26", "27", "28", "29") else M["walnut_obj"])
    lo, hi = S.bbox(kids(root))
    return root, hi.x - lo.x, hi.y - lo.y, hi.z


def dresser_lyra():
    """Edloe Finch Lyra four-drawer dresser in acacia: four drawers with woven cane fronts in a plain case, on a
    base with four legs that lean outward. 36 W x 19 D x 41 H in. Returns (root, width, depth, height)."""
    P = _more_mats()
    wood, legs = P["honey"], P["honey_obj"]
    w, d, h, z0, t = 36 * IN, 19 * IN, 41 * IN, 0.19, 0.024
    parts = [box("lyra case", (w - 0.004, d - 0.03, h - z0 - 0.004), (0, 0.012, (h + z0) / 2), wood, grain="z"),
             box("lyra top", (w, d, t), (0, 0, h - t / 2), wood, grain="x", bevel=0.006, segs=3),
             box("lyra base rail", (w - 0.10, d - 0.10, 0.04), (0, 0, z0 - 0.02), wood, grain="x", bevel=0.004, segs=2)]
    for sx in (-1, 1):
        parts.append(box("lyra cheek", (0.022, d - 0.004, h - z0 - t), (sx * (w / 2 - 0.011), 0, (h + z0 - t) / 2), wood, grain="z", bevel=0.003, segs=2))
        for sy in (-1, 1):
            parts.append(taper_leg("lyra leg", (sx * (w / 2 - 0.11), sy * (d / 2 - 0.09), z0 - 0.03), (sx * (w / 2 - 0.035), sy * (d / 2 - 0.045), 0.0), 0.05, 0.028, legs))
    rows, gap = 4, 0.01
    fh = (h - t - z0 - (rows + 1) * gap) / rows
    for r in range(rows):
        _cane_front(parts, "lyra drawer", wood, P["cane"], 0, -d / 2 + 0.004, z0 + gap + fh / 2 + r * (fh + gap), w - 0.044 - 0.008, fh)
    return group("Lyra dresser", parts), w, d, h


def chair_dandy():
    """Blu Dot Dandy lounge chair in camel leather on thin black legs. The maker's model. 35 W x 37 D x 32 H in."""
    P = _more_mats()
    return _back_to_wall(bludot("DN1-LNGCHR_Dandy_Lounge_Chair.3DS", "Dandy lounge chair", lambda n, z0, z1, mn: P["camel"] if mn[-2:] in ("27", "28") else M["black"]), above=0.70)


def chair_kaydan():
    """Medley Kaydan chair in a pale grey weave: low rolled arms that sweep up into a leaning back, a loose seat
    cushion and a loose back cushion, on four turned legs. 34 W x 37 D x 33 H in, seat 19 in high."""
    P = _more_mats()
    g, legs = P["pebble"], M["walnut_obj"]
    w, d, h, seat, leg, base1, arm_w = 34 * IN, 37 * IN, 33 * IN, 19 * IN, 0.17, 0.30, 0.15
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(leg_between("kaydan leg", (sx * (w / 2 - 0.09), sy * (d / 2 - 0.11), leg + 0.01), (sx * (w / 2 - 0.07), sy * (d / 2 - 0.08), 0.0), 0.024, 0.012, legs))
        parts.append(box("kaydan arm", (arm_w, d - 0.10, 0.27), (sx * (w / 2 - arm_w / 2), -0.02, 0.43), g, bevel=0.055, segs=6, rot=(R(-9), 0, R(3 * sx))))
    parts.append(box("kaydan base", (w - 0.03, d - 0.06, base1 - leg), (0, 0, (leg + base1) / 2), g, bevel=0.03, segs=5))
    parts.append(box("kaydan back", (w - 0.04, 0.20, 0.55), (0, d / 2 - 0.15, 0.56), g, bevel=0.06, segs=6, rot=(R(-9), 0, 0)))
    inner = w - 2 * arm_w
    parts.append(cushion("kaydan seat", (inner + 0.01, 0.66, seat - base1 + 0.01), (0, -0.10, (seat + base1) / 2), g, soft=0.06))
    bh, lean = 0.40, 13
    parts.append(cushion("kaydan back cushion", (inner - 0.03, 0.17, bh), (0, 0.21 + math.sin(R(lean)) * bh / 2, seat - 0.02 + bh / 2 * math.cos(R(lean))), g, rot=(R(-lean), 0, 0), soft=0.065))
    return group("Kaydan chair", parts)


SESSION_TOP = 30 * IN                              # the writing surface; the shell round it is higher


def desk_session():
    """Blu Dot Session desk in walnut: a top with a low curved shell round its back and sides, three drawer fronts
    under it and four round legs. 50 W x 25 D x 35 H in with 25 in clear underneath; the writing surface is drawn
    at 30 in."""
    wal, legs = M["walnut"], M["walnut_obj"]
    w, d, h, under, top, r = 50 * IN, 25 * IN, 35 * IN, 25 * IN, SESSION_TOP, 0.07
    parts = [slab("session top", round_rect(w, d, r), 0.025, top, wal, bevel=0.006),
             box("session case", (w - 0.09, d - 0.07, top - 0.025 - under), (0, 0.01, (top - 0.025 + under) / 2), wal, grain="x", bevel=0.004, segs=2)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(cyl("session leg", 0.017, 0.022, top - 0.02, (sx * (w / 2 - 0.045), sy * (d / 2 - 0.045), (top - 0.02) / 2), legs, verts=32))
    # the shell: up the left side, round the back, down the right side; its ends drop to the top in a curve
    rim = round_rect(w - 0.012, d - 0.012, r - 0.006)
    path = rim[11:33] + [rim[33]]                  # from the front end of the right side round to the front end of the left side
    path = [(path[0][0], -d / 2 + 0.05)] + path + [(path[-1][0], -d / 2 + 0.05)]
    n = len(path)
    hi = [top + (h - top) * min(1.0, 0.25 + 0.75 * math.sin(math.pi / 2 * min(1.0, min(i, n - 1 - i) / 2.0))) for i in range(n)]
    parts.append(ribbon("session shell", path, top - 0.02, hi, 0.012, wal, bevel=0.004))
    fh, y = top - 0.025 - under - 0.02, -d / 2 + 0.035
    for xc, fw in ((-0.47, 0.20), (0.0, 0.72), (0.47, 0.20)):
        parts.append(box("session drawer", (fw, 0.014, fh), (xc, y - 0.004, under + 0.008 + fh / 2), wal, grain="x", bevel=0.002, segs=2))
    return group("Session desk", parts)


def desk_open_plan_large():
    """Blu Dot Open Plan large desk in walnut. The maker's model. 54 W x 25 D x 30 H in."""
    P = mats()
    return bludot("OP1-DESKLG_Open_Plan_Large_Desk.3ds", "Open Plan large desk", lambda n, z0, z1, mn: P["steel"] if mn.endswith("#26") else M["walnut_obj"])


# ---------------------------------------------------------------- dining room
def table_second_best():
    """Blu Dot Second Best wood dining table, 76 in, in walnut: a top with a bevelled edge on broad flat legs at
    the corners. The maker's model. 76 x 33 x 30 in. In the file two of the four legs are open shells with a loose
    face over the gap, which render black, so each leg is rebuilt here as a solid board of the same shape: its top
    is cut on a slope, full height at the table's edge and 26.41 of 29.84 in at its inner edge, where it meets the
    rail under the end of the top in a mitre."""
    root = bludot("SB1-76TBLE-WL_Second_Best_76_Wood_Dining_Table.3DS", "Second Best table", lambda n, z0, z1, mn: M["walnut_obj"])
    top = S.bbox(kids(root))[1].z
    seen = []
    for o in kids(root):
        lo, hi = S.bbox([o])
        if hi.z - lo.z > 0.9 * top and hi.x - lo.x < 0.2:               # a leg, or the loose face of one
            if hi.x - lo.x > 0.01 and hi.y - lo.y > 0.01:
                seen.append((lo.copy(), hi.copy()))
            bpy.data.objects.remove(o)
    for lo, hi in seen:
        h = hi.z - lo.z - 0.0005
        yc = (lo.y + hi.y) / 2
        leg = box("second best leg", (hi.x - lo.x, hi.y - lo.y, h), ((lo.x + hi.x) / 2, yc, lo.z + h / 2), M["walnut"], grain="z", bevel=0.002, segs=2)
        drop = (hi.z - lo.z) * (29.84 - 26.41) / 29.84
        me = leg.data
        uv = me.uv_layers[0].data
        inner = [v.index for v in me.vertices if v.co.z > 0 and v.co.y * yc < 0]      # the top corners nearer the middle
        for poly in me.polygons:
            if abs(poly.normal.z) < 0.5:                                # on the upright faces the texture follows z
                for li in poly.loop_indices:
                    if me.loops[li].vertex_index in inner:
                        uv[li].uv = (uv[li].uv[0], uv[li].uv[1] - drop)
        for i in inner:
            me.vertices[i].co.z -= drop
        me.update()
        leg.parent = root
    bpy.context.view_layer.update()
    return root


def chair_mabel():
    """Mid in Mod Mabel dining chair in walnut: a shaped wooden seat on four round legs that splay, and a bent rail
    that is back and arms in one, held up by seven spindles; the two at the front lean forward.
    22.8 W x 20.9 D x 27.6 H in, seat 17.3 in high. Faces -y."""
    wal, legs = M["walnut"], M["walnut_obj"]
    seat, parts = 17.3 * IN, []
    for sx in (-1, 1):
        parts.append(leg_between("mabel front leg", (sx * 0.165, -0.15, seat - 0.02), (sx * 0.225, -0.215, 0.0), 0.02, 0.012, legs))
        parts.append(leg_between("mabel back leg", (sx * 0.15, 0.15, seat - 0.02), (sx * 0.205, 0.255, 0.0), 0.02, 0.012, legs))
    parts.append(slab("mabel seat", oval(0.228, 0.225, power=3.4), 0.036, seat, wal, bevel=0.014))
    # the rail: half an oval in plan, open to the front, a little higher at the back than at the arms
    a, b, yc = 0.268, 0.27, 0.0
    angs = [R(-108 + 216 * i / 36) for i in range(37)]
    path = [(a * math.sin(t), yc + b * math.cos(t)) for t in angs]
    mid = [0.672 + 0.012 * max(0.0, math.cos(t)) for t in angs]
    half = [0.014 + 0.012 * max(0.0, math.cos(t)) ** 2 for t in angs]
    parts.append(ribbon("mabel rail", path, [m - k for m, k in zip(mid, half)], [m + k for m, k in zip(mid, half)], 0.03, wal, bevel=0.008))
    for deg in (-96, -64, -32, 0, 32, 64, 96):
        t = R(deg)
        foot_t = R(deg * 0.78)
        parts.append(leg_between("mabel spindle", (a * math.sin(t), yc + b * math.cos(t), 0.668), (0.19 * math.sin(foot_t), 0.02 + 0.185 * math.cos(foot_t), seat - 0.012), 0.0085, 0.0095, legs))
    return group("Mabel chair", parts)


def sideboard_clad():
    """Blu Dot Clad two-door credenza: walnut doors in a dark steel wrap on steel legs. The maker's model.
    46 W x 18 D x 28.5 H in. Returns (root, width, depth, height)."""
    P = mats()
    root = bludot("CD1-2DCRDZ_Clad_2_Door_Credenza.3DS", "Clad credenza", lambda n, z0, z1, mn: M["walnut_obj"] if mn.endswith("#25") else P["steel"])
    lo, hi = S.bbox(kids(root))
    return root, hi.x - lo.x, hi.y - lo.y, hi.z


def sideboard_fortitude():
    """Mid in Mod Fortitude 75 in sideboard in a walnut finish: a long low case with rounded corners, its front and
    ends covered in upright square strips with dark gaps between them. 75.4 W x 17 D x 24.7 H in.
    Returns (root, width, depth, height)."""
    P, wal = mats(), M["walnut"]
    w, d, h, z0, t, r = 75.4 * IN, 17 * IN, 24.7 * IN, 0.025, 0.03, 0.12
    parts = [slab("fortitude top", round_rect(w, d, r), t, h, wal, bevel=0.008),
             slab("fortitude bottom", round_rect(w - 0.012, d - 0.006, r), 0.05, z0 + 0.05, wal, bevel=0.02),
             slab("fortitude body", round_rect(w - 0.05, d - 0.03, r - 0.02), h - t - z0 - 0.04, h - t + 0.002, P["dark"], bevel=0.0)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(cyl("fortitude foot", 0.02, 0.02, z0 + 0.004, (sx * (w / 2 - 0.25), sy * (d / 2 - 0.09), (z0 + 0.004) / 2), M["black"], verts=20))
    # the strips: along the left end, the front and the right end, not the back
    rim = round_rect(w - 0.024, d - 0.012, r - 0.006, n=24)
    k = len(rim) // 4
    path = [(rim[2 * k + k // 2][0] + 0.0, d / 2 - 0.02)] + rim[2 * k + k // 2 + 1:] + rim[:k + k // 2] + [(rim[k + k // 2 - 1][0], d / 2 - 0.02)]
    pts = [Vector(p) for p in path]
    lens = [0.0]
    for p0, p1 in zip(pts, pts[1:]):
        lens.append(lens[-1] + (p1 - p0).length)
    n = round(lens[-1] / 0.031)
    j = 0
    for i in range(n):
        s = lens[-1] * (i + 0.5) / n
        while j < len(pts) - 2 and lens[j + 1] < s:
            j += 1
        p0, p1 = pts[j], pts[j + 1]
        p = p0.lerp(p1, (s - lens[j]) / max(lens[j + 1] - lens[j], 1e-9))
        ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        parts.append(box("fortitude strip", (0.019, 0.016, h - t - z0 - 0.05), (p.x, p.y, (h - t + z0 + 0.05) / 2), wal, grain="z", bevel=0.002, segs=2, rot=(0, 0, ang)))
    return group("Fortitude sideboard", parts), w, d, h
