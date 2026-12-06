"""Dining room draft 1, rendered with the same materials and light as the other two rooms.

    python render/scene_dining.py --assets <asset dir> --tex <art dir> --out dining.png --wall white
                                  [--width 1920 --samples 400] [--table rect|round] [--seat leather|cord]
                                  [--orbit-dir <folder> ...]

Shares its helpers, materials, lights and render settings with scene_real.py, and the green
lamp and roller shade with scene_bedroom.py. The table and chairs are built here; the
pendant, tree, bowls, vase and fruit come from Poly Haven. The art directory needs
audubon425.jpg, tectum.jpg, audubon395.jpg (fetch_assets.py makes them) and hippo.jpg.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_real as S  # noqa: E402  (also sets up bpy and parses the shared arguments)
import scene_bedroom as Bd  # noqa: E402  (its lamp, shade and materials; its room size is replaced below)
from scene_real import IN, M, R, Vector, bmesh, bpy, box, col, curve_tube, cyl, finish, flat, lin, pbr, place, rnd, scene  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--table", default="rect")
ap.add_argument("--seat", default="leather")
dargs, _ = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
ROUND, CORD = dargs.table == "round", dargs.seat == "cord"

S.ROOM_W, S.ROOM_D = 156 * IN, 3.5          # 13 ft along the sideboard wall, 11.5 ft deep
S.WINDOW = (-2.9, -1.1, 0.9, 2.25)
W, D = S.ROOM_W, S.ROOM_D
TX, TY, TOP = W / 2, -1.95, 0.75            # table centre and the height of its top
SB_W, SB_D, SB_H = 1.83, 0.44, 0.75         # sideboard, 72 in wide

B = Bd.B
D_ = {
    "seat leather": pbr("seat leather", "brown_leather", 0.5, tint="#6f3d22", nor=0.6, rough=0.5, coat=0.06),
    "seat cord": pbr("paper cord", "rough_linen", 0.07, tint="#b39a6b", nor=4.0, rough=0.88),
    "rug": pbr("dining rug", "rough_linen", 0.5, tint="#5b6648", nor=2.0, rough=0.97, sheen=0.4),
    "pot": flat("cream pot", "#e2dbcc", 0.5, coat=0.3),
    "soil": flat("soil", "#2b2118", 0.95),
    "black": M["blackwood"],
}


# ---------------------------------------------------------------- shapes
def disc(name, r, t, loc, mat, n=128, bevel=0.006):
    """A round table top with UVs in metres, so the grain runs straight across it."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=r, segments=n)
    geom = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, verts=[v for v in geom["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, t))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        flat_face = abs(f.normal.z) > 0.5
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = (c.y + 1.3, c.x + 0.7) if flat_face else (c.z, math.atan2(c.y, c.x) * r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = (loc[0], loc[1], loc[2] - t / 2)
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.harden_normals = bevel, 4, "ANGLE", True
    return finish(o, mat)


def leg_between(name, top, foot, r_top, r_foot, mat):
    """A tapered round leg from one point to another."""
    a, b = Vector(foot), Vector(top)
    o = cyl(name, r_foot, r_top, (b - a).length, (a + b) / 2, mat)
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return o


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


# ---------------------------------------------------------------- chairs and table
def chair_master():
    """A walnut dining chair with tapered legs, a bent back rail and a padded seat. It faces -y; the seat centre is the origin."""
    wal, legs = M["walnut"], M["walnut_obj"]
    parts = []
    for sx in (-1, 1):
        parts.append(leg_between("ch front leg", (sx * 0.185, -0.175, 0.415), (sx * 0.205, -0.195, 0.0), 0.019, 0.011, legs))
        parts.append(curve_tube("ch back post", [(sx * 0.195, 0.235, 0.0), (sx * 0.185, 0.195, 0.25), (sx * 0.183, 0.19, 0.44),
                                                 (sx * 0.185, 0.215, 0.62), (sx * 0.19, 0.25, 0.80)], 0.0155, legs))
        parts.append(box("ch side rail", (0.024, 0.37, 0.048), (sx * 0.185, 0.008, 0.398), wal, grain="y", bevel=0.005))
    for y in (-0.172, 0.185):
        parts.append(box("ch cross rail", (0.36, 0.024, 0.048), (0, y, 0.398), wal, grain="x", bevel=0.005))
    if CORD:
        parts.append(box("ch seat", (0.445, 0.425, 0.026), (0, 0.0, 0.432), D_["seat cord"], bevel=0.011, segs=4))
    else:
        parts.append(box("ch seat", (0.44, 0.42, 0.05), (0, -0.002, 0.446), D_["seat leather"], bevel=0.02, segs=5))
    back = arc_slab("ch back rail", 0.385, 0.05, 0.105, 0.02, wal)
    back.location = (0, 0.232, 0.735)
    back.rotation_euler = (R(-9), 0, 0)
    parts.append(back)
    root = bpy.data.objects.new("chair", None)
    col.objects.link(root)
    for o in parts:
        o.parent = root
    return root


def chair_at(master, x, y, yaw, first):
    if first:
        root = master
    else:
        root = bpy.data.objects.new("chair", None)
        col.objects.link(root)
        for c in master.children:
            d = c.copy()
            col.objects.link(d)
            d.parent = root
    root.location = (x, y, 0)
    root.rotation_euler = (0, 0, yaw)
    return root


def table_and_chairs():
    wal, legs = M["walnut"], M["walnut_obj"]
    master = chair_master()
    seats = []
    if ROUND:
        r = 24 * IN                                  # a 48 in top, four seats
        disc("table top", r, 0.03, (TX, TY, TOP - 0.015), wal)
        for k in range(4):
            a = R(45 + 90 * k)
            cx, sy = math.cos(a), math.sin(a)
            leg_between("table leg", (TX + cx * 0.24, TY + sy * 0.24, TOP - 0.03), (TX + cx * 0.47, TY + sy * 0.47, 0.0), 0.03, 0.015, legs)
        for a in (45, -45):
            box("table brace", (0.66, 0.06, 0.035), (TX, TY, TOP - 0.047), wal, grain="x", rot=(0, 0, R(a)), bevel=0.004)
        rc = r + 0.215 - 0.15
        for phi, jit, out in ((35, 4, 0.0), (140, -5, 0.02), (222, 3, 0.0), (318, -4, 0.10)):
            p = R(phi)
            seats.append((TX + (rc + out) * math.cos(p), TY + (rc + out) * math.sin(p), math.atan2(-math.cos(p), math.sin(p)) + R(jit)))
    else:
        tw, td = 72 * IN, 36 * IN                    # six seats
        box("table top", (tw, td, 0.03), (TX, TY, TOP - 0.015), wal, grain="x", bevel=0.008, segs=4)
        for sx in (-1, 1):
            box("table apron", (0.022, td - 0.34, 0.06), (TX + sx * (tw / 2 - 0.20), TY, TOP - 0.06), wal, grain="y", bevel=0.003, segs=2)
            for sy in (-1, 1):
                leg_between("table leg", (TX + sx * (tw / 2 - 0.20), TY + sy * (td / 2 - 0.15), TOP - 0.03),
                            (TX + sx * (tw / 2 - 0.12), TY + sy * (td / 2 - 0.09), 0.0), 0.029, 0.015, legs)
        for sy in (-1, 1):
            box("table apron", (tw - 0.42, 0.022, 0.06), (TX, TY + sy * (td / 2 - 0.15), TOP - 0.06), wal, grain="x", bevel=0.003, segs=2)
        side = td / 2 + 0.215 - 0.13
        end = tw / 2 + 0.215 - 0.11
        seats += [(TX - 0.44, TY + side, R(3)), (TX + 0.45, TY + side + 0.02, R(-4)),
                  (TX - 0.45, TY - side, R(180 - 3)), (TX + 0.43, TY - side - 0.09, R(180 + 7)),
                  (TX + end, TY + 0.01, R(-90 + 3)), (TX - end - 0.03, TY - 0.02, R(90 + 4))]
    for i, (x, y, yaw) in enumerate(seats):
        chair_at(master, x, y, yaw, i == 0)
    # a bowl of lemons in the middle of the table
    lo, hi = place(S.ph_model("wooden_bowl_02"), TX - 0.04, TY + 0.02, TOP, scale=2.3)
    rim = hi.z
    for k, (dx, dy, dz, yaw, tilt) in enumerate(((-0.055, 0.02, 0.035, 20, 70), (0.05, -0.035, 0.04, 140, 80), (0.03, 0.06, 0.045, 250, 65),
                                                 (-0.015, -0.01, 0.10, 80, 85), (0.0, -0.075, 0.05, 300, 75))):
        place(S.ph_model("lemon"), TX - 0.04 + dx, TY + 0.02 + dy, TOP + dz, rot=(R(tilt), 0, R(yaw)), scale=1.0)
    print("bowl rim %.3f" % (rim - TOP))


# ---------------------------------------------------------------- sideboard wall
def sideboard(books):
    """A 72 in walnut sideboard on tapered legs: a door at each end and three drawers between them.
    On it: the green lamp, a jug of leaves, a bowl of pears and two books."""
    wal = M["walnut"]
    w, d, z0, z1 = SB_W, SB_D, 0.19, SB_H
    x0, yb = W / 2, -0.012
    box("sb top", (w, d, 0.024), (x0, yb - d / 2, z1 - 0.012), wal, grain="x", bevel=0.004)
    box("sb bottom", (w - 0.04, d - 0.01, 0.02), (x0, yb - d / 2 + 0.005, z0 + 0.01), wal, grain="x")
    box("sb back", (w - 0.04, 0.012, z1 - z0 - 0.03), (x0, yb - 0.008, (z0 + z1) / 2), wal, grain="x")
    box("sb back outside", (w, 0.003, z1 - z0), (x0, yb + 0.0025, (z0 + z1) / 2), Bd.lit_back(), grain="x")
    for sx in (-1, 1):
        box("sb side", (0.022, d, z1 - z0 - 0.024), (x0 + sx * (w / 2 - 0.011), yb - d / 2, (z0 + z1 - 0.024) / 2), wal, grain="z", bevel=0.002, segs=2)
        for sy, tilt in ((-d + 0.06, 6), (-0.06, -4)):
            leg = cyl("sb leg", 0.012, 0.022, z0, (x0 + sx * (w / 2 - 0.10), yb + sy, z0 / 2), M["walnut_obj"])
            leg.rotation_euler = (R(tilt), R(6 * sx), 0)
    fz0, fz1 = z0 + 0.024, z1 - 0.028                    # the fronts fill this height
    gap, inner = 0.004, w - 0.044
    door_w = inner * 0.30
    mid_w = inner - 2 * door_w - 2 * gap
    for sx in (-1, 1):
        xc = x0 + sx * (inner / 2 - door_w / 2)
        box("sb door", (door_w - gap, 0.018, fz1 - fz0), (xc, yb - d + 0.011, (fz0 + fz1) / 2), wal, grain="z", bevel=0.002, segs=2)
        cyl("sb knob", 0.010, 0.013, 0.02, (xc - sx * (door_w / 2 - 0.05), yb - d - 0.006, (fz0 + fz1) / 2 + 0.06), B["brass"], rot=(R(90), 0, 0), verts=24)
    dh = (fz1 - fz0 - 2 * gap) / 3
    for r in range(3):
        zc = fz0 + dh / 2 + r * (dh + gap)
        box("sb drawer", (mid_w, 0.018, dh), (x0, yb - d + 0.011, zc), wal, grain="x", bevel=0.002, segs=2)
        box("sb pull", (0.16, 0.010, 0.010), (x0, yb - d - 0.016, zc + 0.02), B["brass"], bevel=0.003, segs=3)
        for px in (-0.065, 0.065):
            cyl("sb pull post", 0.004, 0.004, 0.018, (x0 + px, yb - d - 0.006, zc + 0.02), B["brass"], rot=(R(90), 0, 0), verts=12)
    lo, hi = Vector((x0 - w / 2, yb - d, 0)), Vector((x0 + w / 2, yb, z1))
    top, yc = hi.z, (lo.y + hi.y) / 2
    Bd.dome_lamp(W / 2 - SB_W / 2 + 0.17, yc + 0.02, top)
    vlo, vhi = place(S.ph_model("ceramic_vase_04"), W / 2 + 0.52, yc + 0.03, top, rot=R(140), scale=0.9)
    stems = S.ph_model("anthurium_botany_01")            # the file holds six plants on one spot: keep one
    keep = [o for o in stems if o.name.endswith("_04_d")]
    for o in stems:
        if o not in keep:
            bpy.data.objects.remove(o)
    place(keep, W / 2 + 0.52, yc + 0.03, vhi.z - 0.07, rot=R(120), scale=1.0)
    blo, bhi = place(S.ph_model("wooden_bowl_01"), W / 2 - 0.12, yc - 0.02, top, scale=1.0)
    pears = S.ph_model("food_pears_asian_01")
    place(pears, W / 2 - 0.12, yc - 0.02, top + 0.035, rot=R(40), scale=1.0)
    z = top
    for yaw in (4, -7):
        lo2, hi2 = place([books.pop()], W / 2 + 0.16, yc - 0.03, z, rot=(0, R(90), R(yaw)))
        z = hi2.z
    return top


def wall_frame_right(yc, cz, w, h, frame_mat, m, image, bar):
    """A framed print on the right wall: frame_at builds it on the back wall, then it is turned to face -x."""
    before = set(col.objects)
    S.frame_at(0.0, cz, w, h, frame_mat, m, image, bar=bar)
    root = bpy.data.objects.new("right wall frame", None)
    col.objects.link(root)
    for o in set(col.objects) - before:
        if o is not root and o.parent is None:
            o.parent = root
            o["hide_with"] = "right"
    root.rotation_euler = (0, 0, R(-90))
    root.location = (W, yc, 0)
    bpy.context.view_layer.update()


def art():
    """Two Audubon plates either side of Cajal's sparrow optic tectum, in thin black frames with wide mats, over the
    sideboard; Cajal's hippocampus drawing in a gilt frame on the right wall."""
    fw, fh, gap = 20 * IN, 26 * IN, 2.75 * IN
    cz = 1.13 + fh / 2
    for k, image in enumerate(("audubon425.jpg", "tectum.jpg", "audubon395.jpg")):
        S.frame_at(W / 2 + (k - 1) * (fw + gap), cz, fw, fh, D_["black"], 2.3 * IN, image, bar=0.6 * IN)
    wall_frame_right(-1.80, 1.45, 34 * IN, 27 * IN, B["gilt"], 3.4 * IN, "hippo.jpg", 0.8 * IN)


# ---------------------------------------------------------------- pendant, tree, rug
def pendant():
    objs = S.ph_model("modern_ceiling_lamp_01")
    lo, hi = place(objs, TX, TY, 0.0, scale=0.86)
    for o in objs:
        o.parent.location.z += TOP + 0.95 - lo.z      # the rod runs on up through the ceiling
    bpy.context.view_layer.update()
    lo, hi = S.bbox(objs)
    print("pendant bottom %.3f above the table" % (lo.z - TOP))
    globe = bpy.data.materials.get("modern_ceiling_globe")
    if globe:
        p = next(n for n in globe.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Emission Color"].default_value = (1.0, 0.80, 0.56, 1)
        p.inputs["Emission Strength"].default_value = 3.0
    light = bpy.data.lights.new("pendant light", "POINT")
    light.energy = 45
    light.color = (1.0, 0.82, 0.60)
    light.shadow_soft_size = 0.16
    lo_obj = bpy.data.objects.new("pendant light", light)
    lo_obj.location = (TX, TY, lo.z - 0.03)
    col.objects.link(lo_obj)


def tree():
    """A money tree (Pachira) in a terracotta pot in the corner between the window and the sideboard."""
    objs = S.ph_model("pachira_aquatica_01")
    keep = [o for o in objs if o.name.endswith("_d")]
    for o in objs:
        if o not in keep:
            bpy.data.objects.remove(o)
    bark = next(o for o in keep if "bark" in o.name)
    base = [bark.matrix_world @ v.co for v in bark.data.vertices]
    low = [p for p in base if p.z < 0.06]
    bx, by = sum(p.x for p in low) / len(low), sum(p.y for p in low) / len(low)
    px, py, pot_h = 0.50, -0.50, 0.40
    root = bpy.data.objects.new("tree", None)
    col.objects.link(root)
    for o in keep:
        o.parent = root
    k = 0.95
    root.scale = (k, k, k)
    root.rotation_euler = (0, 0, R(200))
    bpy.context.view_layer.update()
    c, s = math.cos(R(200)), math.sin(R(200))
    root.location = (px - k * (bx * c - by * s), py - k * (bx * s + by * c), pot_h - 0.05)
    bpy.context.view_layer.update()
    lo, hi = S.bbox(keep)
    print("tree", [round(v, 2) for v in (lo.x, hi.x, lo.y, hi.y, hi.z)])
    cyl("pot", 0.15, 0.21, pot_h, (px, py, pot_h / 2), D_["pot"], verts=64)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.212, minor_radius=0.016, location=(px, py, pot_h - 0.012), major_segments=64, minor_segments=12)
    finish(bpy.context.object, D_["pot"])
    cyl("pot soil", 0.195, 0.195, 0.01, (px, py, pot_h - 0.04), D_["soil"], verts=48)
    cyl("pot saucer", 0.19, 0.20, 0.02, (px, py, 0.01), D_["pot"], verts=64)


def rug():
    # a flat-woven moss rug with a narrow cream border, the same make as the bedroom's
    box("rug border", (3.0, 2.35, 0.010), (TX, TY, 0.005), B["rug edge"], bevel=0.004, segs=3)
    box("rug", (3.0 - 0.14, 2.35 - 0.14, 0.011), (TX, TY, 0.0055), D_["rug"], bevel=0.002, segs=2)


def corner_fill():
    """See scene_bedroom.corner_fill: a self-lit strip so a cut-away side wall does not leave a black band."""
    m = flat("wall end", "#efeadf", rough=0.9)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Emission Color"].default_value = lin("#efeadf")
    p.inputs["Emission Strength"].default_value = 0.6
    for x in (-0.1, W + 0.1):
        box("corner fill", (0.2, 0.002, S.ROOM_H), (x, -0.001, S.ROOM_H / 2), m)


def main():
    win = S.shell()
    outlet = bpy.data.objects.get("outlet")
    if outlet:
        outlet.location.x = W - 0.45
    corner_fill()
    Bd.roller_shade(win)
    rug()
    table_and_chairs()
    rnd.seed(11)        # the same books and texture offsets whichever table and seats were built
    books = [o for o in S.ph_model("decorative_book_set_01") if o.type == "MESH"]
    rnd.shuffle(books)
    sideboard(books)
    for leftover in books:
        bpy.data.objects.remove(leftover)
    art()
    pendant()
    tree()
    S.lights(win)
    bpy.data.lights["window light"].energy = 85
    bpy.data.lights["room fill"].energy = 11
    bpy.data.lights["sun"].energy = 4.4
    # the still is taken from just outside the room, through the wall opposite the sideboard
    S.camera(loc=(W / 2 - 0.75, -D - 1.55, 1.30), target=(W / 2 + 0.05, -0.9, 0.98), lens=26, focus=4.2)
    bpy.data.objects["front wall"].visible_camera = False
    S.ORBIT.update(target=(W / 2, -1.55, 0.85), radius=3.7, height=1.40)
    S.finish_and_render()


if __name__ == "__main__":
    main()
