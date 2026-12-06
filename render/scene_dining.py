"""Dining room draft 2, rendered with the same materials and light as the other two rooms.

    python render/scene_dining.py --assets <asset dir> --tex <art dir> --out dining.png --wall white
                                  [--width 1920 --samples 400] [--table long|compact] [--seat cream|leather]
                                  [--orbit-dir <folder> ...]

Draft 2 follows the dining-room votes: a sturdy rectangular table, low open-backed chairs, a bare
floor, and one large drawing where draft 1 had four frames. Draft 1 (round table, cord seats, rug,
three plates) is in the history of this file.

Shares its helpers, materials, lights and render settings with scene_real.py, and the green
lamp and roller shade with scene_bedroom.py. The table and chairs are built here; the
pendant, tree, bowl, vase and fruit come from Poly Haven. The art directory needs
hippo.jpg and audubon395.jpg (fetch_assets.py makes the second).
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
ap.add_argument("--table", default="long")
ap.add_argument("--seat", default="cream")
dargs, _ = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
COMPACT, LEATHER = dargs.table == "compact", dargs.seat == "leather"

S.ROOM_W, S.ROOM_D = 156 * IN, 3.5          # 13 ft along the sideboard wall, 11.5 ft deep
S.WINDOW = (-2.9, -1.1, 0.9, 2.25)
W, D = S.ROOM_W, S.ROOM_D
TX, TY, TOP = W / 2, -1.95, 0.75            # table centre and the height of its top
SB_W, SB_D, SB_H = 1.83, 0.44, 0.75         # sideboard, 72 in wide

B = Bd.B
D_ = {
    "seat leather": pbr("seat leather", "brown_leather", 0.5, tint="#6f3d22", nor=0.6, rough=0.5, coat=0.06),
    "seat cream": pbr("seat cream", "rough_linen", 0.25, tint="#d3c7ad", nor=0.9, rough=0.93, sheen=0.4),
    "pot": flat("cream pot", "#e2dbcc", 0.5, coat=0.3),
    "soil": flat("soil", "#2b2118", 0.95),
}


# ---------------------------------------------------------------- shapes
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
    """A low-backed walnut dining chair: tapered legs, a padded seat, and one wide bent rail that stops just above
    the tabletop and wraps a little way round the sitter. It faces -y; the seat centre is the origin."""
    wal, legs = M["walnut"], M["walnut_obj"]
    parts = []
    for sx in (-1, 1):
        parts.append(leg_between("ch front leg", (sx * 0.185, -0.175, 0.415), (sx * 0.205, -0.195, 0.0), 0.019, 0.011, legs))
        parts.append(curve_tube("ch back post", [(sx * 0.197, 0.235, 0.0), (sx * 0.187, 0.20, 0.25), (sx * 0.185, 0.195, 0.44),
                                                 (sx * 0.185, 0.214, 0.60), (sx * 0.186, 0.234, 0.735)], 0.0155, legs))
        parts.append(box("ch side rail", (0.024, 0.37, 0.048), (sx * 0.185, 0.008, 0.398), wal, grain="y", bevel=0.005))
    for y in (-0.172, 0.185):
        parts.append(box("ch cross rail", (0.36, 0.024, 0.048), (0, y, 0.398), wal, grain="x", bevel=0.005))
    parts.append(box("ch seat", (0.45, 0.43, 0.05), (0, -0.002, 0.446), D_["seat leather" if LEATHER else "seat cream"], bevel=0.02, segs=5))
    back = arc_slab("ch back rail", 0.45, 0.085, 0.11, 0.02, wal)
    back.location = (0, 0.192, 0.715)
    back.rotation_euler = (R(-8), 0, 0)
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
    """A sturdy walnut table: a thick top on square legs at the corners, with the chairs along the two long sides
    so the ends stay clear. Long is 80 x 36 in with six chairs, compact is 60 x 34 in with four."""
    wal = M["walnut"]
    master = chair_master()
    tw, td = (60 * IN, 34 * IN) if COMPACT else (80 * IN, 36 * IN)
    thick, leg, inset, apron = 0.045, 0.072, 0.045, 0.085
    box("table top", (tw, td, thick), (TX, TY, TOP - thick / 2), wal, grain="x", bevel=0.009, segs=4)
    lx, ly = tw / 2 - inset - leg / 2, td / 2 - inset - leg / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("table leg", (leg, leg, TOP - thick), (TX + sx * lx, TY + sy * ly, (TOP - thick) / 2), wal, grain="z", bevel=0.006, segs=3)
        box("table apron", (0.026, 2 * ly - leg, apron), (TX + sx * lx, TY, TOP - thick - apron / 2), wal, grain="y", bevel=0.003, segs=2)
    for sy in (-1, 1):
        box("table apron", (2 * lx - leg, 0.026, apron), (TX, TY + sy * ly, TOP - thick - apron / 2), wal, grain="x", bevel=0.003, segs=2)
    side = td / 2 + 0.215 - 0.13
    if COMPACT:
        seats = [(TX - 0.34, TY + side, R(3)), (TX + 0.35, TY + side + 0.02, R(-4)),
                 (TX - 0.35, TY - side, R(180 - 3)), (TX + 0.33, TY - side - 0.10, R(180 + 8))]
    else:
        seats = [(TX - 0.61, TY + side, R(3)), (TX + 0.01, TY + side + 0.01, R(-2)), (TX + 0.62, TY + side + 0.02, R(-4)),
                 (TX - 0.62, TY - side, R(180 - 3)), (TX - 0.01, TY - side - 0.02, R(180 + 2)), (TX + 0.60, TY - side - 0.11, R(180 + 8))]
    for i, (x, y, yaw) in enumerate(seats):
        chair_at(master, x, y, yaw, i == 0)
    # one vase of leaves on the table, a little off centre
    vlo, vhi = place(S.ph_model("ceramic_vase_04"), TX - 0.12, TY + 0.03, TOP, rot=R(140), scale=0.9)
    stems = S.ph_model("anthurium_botany_01")            # the file holds six plants on one spot: keep one
    keep = [o for o in stems if o.name.endswith("_04_d")]
    for o in stems:
        if o not in keep:
            bpy.data.objects.remove(o)
    place(keep, TX - 0.12, TY + 0.03, vhi.z - 0.07, rot=R(120), scale=1.0)


# ---------------------------------------------------------------- sideboard wall
def sideboard(books):
    """A 72 in walnut sideboard on tapered legs: a door at each end and three drawers between them.
    On it: the green lamp, a bowl of pears, two books, and a small framed plate leaning on the wall (see art)."""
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
    blo, bhi = place(S.ph_model("wooden_bowl_01"), W / 2 - 0.12, yc - 0.02, top, scale=1.0)
    pears = S.ph_model("food_pears_asian_01")
    place(pears, W / 2 - 0.12, yc - 0.02, top + 0.035, rot=R(40), scale=1.0)
    z = top
    for yaw in (4, -7):
        lo2, hi2 = place([books.pop()], W / 2 + 0.16, yc - 0.03, z, rot=(0, R(90), R(yaw)))
        z = hi2.z
    return top


def leaning_frame(x, z, w, h, frame_mat, m, image, bar, lean=6):
    """A framed print standing on a shelf at height z and leaning back against the wall: frame_at builds it flat on
    the back wall with its bottom edge at the floor, then it is tipped and lifted."""
    before = set(col.objects)
    S.frame_at(0.0, h / 2, w, h, frame_mat, m, image, bar=bar)
    root = bpy.data.objects.new("leaning frame", None)
    col.objects.link(root)
    for o in set(col.objects) - before:
        if o is not root and o.parent is None:
            o.parent = root
    root.rotation_euler = (R(-lean), 0, 0)
    root.location = (x, -(h * math.sin(R(lean)) + 0.002), z)
    bpy.context.view_layer.update()


def art():
    """One large drawing over the sideboard, Cajal's hippocampus in a thin oak frame with a wide mat, and one small
    Audubon plate (395, three warblers) leaning on the wall at the far end of the sideboard. Nothing on the other walls."""
    fw, fh = 42 * IN, 33 * IN
    S.frame_at(W / 2, 1.10 + fh / 2, fw, fh, M["oak"], 4 * IN, "hippo.jpg", bar=0.8 * IN)
    leaning_frame(W / 2 + 0.72, SB_H, 12 * IN, 16 * IN, M["oak"], 1.5 * IN, "audubon395.jpg", 0.5 * IN)


# ---------------------------------------------------------------- pendant, tree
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
