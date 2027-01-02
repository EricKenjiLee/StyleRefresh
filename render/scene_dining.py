"""The dining room, rendered with the pieces picked on the Pick pieces tab.

    python render/scene_dining.py --assets <asset dir> --tex <art dir> --out dining.png
                                  [--width 1920 --samples 400] [--a 1|2|3|4|5] [--b 1|2|3|4|5] [--orbit-dir <folder> ...]

The room has three slots: table, chairs and sideboard. --pick table=4,chairs=2,sideboard=5 chooses the ranked
piece for each (0 leaves it out; the chairs need a table to stand at); --a sets the table and --b the chairs and
sideboard together, as ranks 1 to 5. --mix renders one layer for the mix-and-match pages (see scene_real.py).
All of them come from pieces.py. --pick bench=1 to 4 puts a corner bench (benches.py) in the room, with its own
layout and camera; the default, 0, leaves it out.
The layout is that of draft 2, which followed the dining-room votes: a long wooden table, low open-backed chairs along its sides, a bare floor and one large drawing.

Shares its helpers, materials, lights and render settings with scene_real.py, and the green lamp and roller
shade with scene_bedroom.py. The pendant, tree, bowl, vase and fruit come from Poly Haven. The art directory
needs hippo.jpg and audubon395.jpg (fetch_assets.py makes the second).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_real as S  # noqa: E402  (also sets up bpy and parses the shared arguments)
import scene_bedroom as Bd  # noqa: E402  (its lamp, shade and materials; its room size is replaced below)
from scene_real import IN, M, R, Vector, bmesh, bpy, box, col, curve_tube, cyl, finish, flat, lin, pbr, place, rnd, scene  # noqa: E402

import pieces as P  # noqa: E402
import benches  # noqa: E402

PA, PB = S.PA, S.PB                          # the rank each switch shows: 1 to 5
PICK = S.PICK                                # slot -> rank, filled in by main(): table, chairs, sideboard

S.ROOM_W, S.ROOM_D = 156 * IN, 3.5          # 13 ft along the sideboard wall, 11.5 ft deep
S.WINDOW = (-2.9, -1.1, 0.9, 2.25)
W, D = S.ROOM_W, S.ROOM_D
TX, TY, TOP = W / 2, -1.95, 0.76           # table centre and the height of its top (both tables are 30 in)
SX, AX = W / 2, W / 2                       # the middle of the sideboard and of the large drawing
SIT, GAP = 24 * IN, 5 * IN                  # a corner bench's table stands at least this far from the face of its back, and from the front of its seat
PULL = 0.0                                  # how much nearer the long side the table is drawn once people have sat down (scene_seated.py)
NOOK = None                                 # with a corner bench: its (long side, short side, depth, height)

B = Bd.B
D_ = {
    "pot": flat("cream pot", "#e2dbcc", 0.5, coat=0.3),
    "soil": flat("soil", "#2b2118", 0.95),
}


# ---------------------------------------------------------------- table and chairs
def corner_bench():
    """--pick bench=1 to 4: a bench (benches.py) in the corner by the window, with the table in front of it and the
    chairs on the two open sides. The table is placed by its edges, at least SIT from the face of the bench's back and
    GAP from the front of its seat on both sides, so there is room to sit down and to slide along whatever its size. Everything else makes room for it: the sideboard moves to the right along the same
    wall, the drawing hangs over the bench and the tree stands in front of the window."""
    global TX, TY, SX, AX, NOOK
    off = 0.018                                      # clear of the skirting
    with S.slot("bench"):
        root, *size = benches.corner_bench(PICK["bench"])
        P.put(root, off, -off)
    NOOK = long, short, depth, high = size
    tw, td = (v * IN for v in {7: (47, 29.5), 8: (47.25, 47.25), 9: (48, 48), 10: (47.25, 47.25), 11: (48, 48), 12: (48, 27.5), 13: (42.1, 42.1),
                                    14: (42.1, 42.1), 15: (42.13, 42.13), 16: (57.87, 42.13), 17: (57.87, 42.13), 18: (57.87, 42.13), 19: (55.11, 39.37), 20: (55.11, 39.37), 21: (42.13, 42.13)}.get(PICK["table"], (63, 35)))
    edge = off + max(benches.back_face(PICK["bench"]) + SIT, depth + GAP)
    TX, TY = edge + tw / 2, -(edge - PULL + td / 2)
    print("bench: seat to table gap %.1f in, table %.1f in past the end of the long side" % ((edge - off - depth) / IN, (edge + tw - off - long) / IN))
    SX, AX = W - 0.22 - 0.61, off + long / 2 + 0.12


def table_and_chairs():
    """First-ranked table: Blu Dot's Keeps, 100 in (the maker's own model). Second: Medley's Danu, 84 in. Third:
    Mid in Mod's Adira, 87 in. First-ranked chairs: Mid in Mod's Piper. Second: Thuma's Studio chair. Third: Mid in
    Mod's Malone arm chair, which is deeper and wider. Fourth-ranked table: Mid in Mod's Alpine, 63 in. Fourth-ranked
    chairs: Mid in Mod's Dinah wishbone chair, the widest of them. Fifth-ranked table: Thuma's Pillar, 80 in, on two slab
    legs. Fifth-ranked chairs: Edloe Finch's Nora chair on a cantilevered steel frame. Setting 6 is not ranked yet: for the
    table Blu Dot's Second Best, 76 in (the maker's own model), and for the chairs Mid in Mod's Mabel chair, which has a
    hoop for back and arms. Table 7 is the Alpine in its 47 in size, for the corner benches.
    Tables 8 to 13 stand on one slim central post and go with the corner benches only: Article's Hendrick, Modway's Lippa
    in solid wood, Poly & Bark's Marla, Modway's Lippa round and oval on a black stem, and a 42 in tulip (pieces.POST_TABLES).
    14 is a cheaper 42 in tulip with its stem painted brown, 15 an extending table on a six-sided base and 16 the same table
    pulled out to 58 in. 17 and 18 have that same long top on a slim tulip stem, black or painted brown.
    19 and 20 are the Tribesigns 55 in oval on a plank cone, in light and in rustic brown. 21 is 18 closed, a 42 in round. Three along each long side, except at the 63 in table, which has two along each side and
    one at each end."""
    t, c = PICK["table"], PICK["chairs"]
    if not t:                                        # the chairs stand where the table puts them, so no table, no chairs
        return
    with S.slot("table"):
        if t in (1, 6):
            root = P.put((P.table_keeps if t == 1 else P.table_second_best)(), TX, TY)
            lo, hi = S.bbox(P.kids(root))
            tw, td, top = hi.x - lo.x, hi.y - lo.y, hi.z
        else:
            root, tw, td, top = (P.POST_TABLES[t] if t in P.POST_TABLES else (None, P.table_danu, P.table_adira, P.table_alpine, P.table_pillar, None, P.table_alpine_small)[t - 1])()
            P.put(root, TX, TY)
        print("table %.2f x %.2f, top at %.2f" % (tw, td, top))
        # one vase of leaves on the table, a little off centre
        vlo, vhi = place(S.ph_model("ceramic_vase_04"), TX - 0.12, TY + 0.03, top, rot=R(140), scale=0.9)
        stems = S.ph_model("anthurium_botany_01")            # the file holds six plants on one spot: keep one
        keep = [o for o in stems if o.name.endswith("_04_d")]
        for o in stems:
            if o not in keep:
                bpy.data.objects.remove(o)
        place(keep, TX - 0.12, TY + 0.03, vhi.z - 0.07, rot=R(120), scale=1.0)
    if c:
        with S.slot("chairs"):
            chairs(t, c, tw, td)


def chairs(t, c, tw, td):
    master = (P.chair_piper, P.chair_studio, P.chair_malone, P.chair_dinah, P.chair_nora, P.chair_mabel)[c - 1]()
    out = (0.085, 0.085, 0.14, 0.16, 0.10, 0.13)[c - 1]          # how far a chair's centre stands outside the edge of the table
    side = td / 2 + out
    if NOOK and t in P.POST_TABLES:                  # one pair, set round the open half of a round or oval top
        seats = []
        for a in (-97, -14) if tw == td else (-84, -8):
            ca, sa = math.cos(R(a)), math.sin(R(a))
            edge = 1 / math.hypot(ca / (tw / 2), sa / (td / 2))       # from the centre to the rim that way
            seats.append((TX + (edge + out + 0.02) * ca, TY + (edge + out + 0.02) * sa, R(a - 90 + (4 if a < -50 else -4))))
    elif NOOK:                                       # one pair: one on the long open side and one at the end
        seats = [(TX + (0.30 if tw > 1.4 else 0.08), TY - side - 0.06, R(180 + 8)), (TX + tw / 2 + out + 0.05, TY - 0.03, R(-90 - 7))]
    elif t == 4:
        gap, end = (0.30, 0.30, 0.31, 0.33, 0.30, 0.33)[c - 1], tw / 2 + out + 0.03
        seats = [(TX - gap, TY + side, R(3)), (TX + gap + 0.01, TY + side + 0.02, R(-4)),
                 (TX - gap - 0.01, TY - side, R(180 - 3)), (TX + gap - 0.01, TY - side - 0.09, R(180 + 8)),
                 (TX - end, TY + 0.01, R(90 + 3)), (TX + end + 0.02, TY - 0.02, R(-90 - 5))]
    else:
        gap = (0.70, (0.60, 0.60, 0.57, 0.59, 0.60, 0.59)[c - 1], 0.66, 0.0, 0.62, 0.60)[t - 1]
        seats = [(TX - gap, TY + side, R(3)), (TX + 0.01, TY + side + 0.01, R(-2)), (TX + gap + 0.01, TY + side + 0.02, R(-4)),
                 (TX - gap - 0.01, TY - side, R(180 - 3)), (TX - 0.01, TY - side - 0.02, R(180 + 2)), (TX + gap - 0.01, TY - side - 0.11, R(180 + 8))]
    for i, (x, y, yaw) in enumerate(seats):
        P.put(master if i == 0 else P.clone(master), x, y, yaw)


# ---------------------------------------------------------------- sideboard wall
def sideboard(books):
    """First-ranked: EQ3's Plank sideboard with a slatted sliding door. Second: Mid in Mod's Render fluted sideboard.
    Third: Blu Dot's Shale credenza (the maker's own model), which is a foot taller. Fourth: Mid in Mod's Harlan oval
    sideboard. Fifth: Medley's Emilia two-door cabinet, the narrowest. Settings 6 and 7 are not ranked yet: Blu Dot's
    Clad two-door credenza (the maker's own model) and Mid in Mod's Fortitude 75 in sideboard, the longest and lowest. On it: the green lamp, a bowl of pears, a small framed plate leaning on the wall (see art) and, where there is
    room, two books. The drawing over it and the small frame on it hang and stand by its size, so they are built
    with it."""
    k = PICK["sideboard"]
    if not k:
        return
    root, w, d, top = (P.sideboard_plank, P.sideboard_render, P.sideboard_shale, P.sideboard_harlan, P.sideboard_emilia, P.sideboard_clad, P.sideboard_fortitude)[k - 1]()
    yc = -0.012 - d / 2
    P.put(root, SX, yc)
    wide = w > 1.5
    Bd.dome_lamp(SX - w / 2 + 0.17, yc + 0.02, top)
    bx = SX - (0.12 if wide else 0.10)
    place(S.ph_model("wooden_bowl_01"), bx, yc - 0.02, top, scale=1.0 if wide else 0.85)
    place(S.ph_model("food_pears_asian_01"), bx, yc - 0.02, top + 0.035, rot=R(40), scale=1.0 if wide else 0.85)
    if wide:
        z = top
        for yaw in (4, -7):
            lo2, hi2 = place([books.pop()], SX + 0.16, yc - 0.03, z, rot=(0, R(90), R(yaw)))
            z = hi2.z
    art(w, top)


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


def art(sb_w, sb_h):
    """One large drawing over the sideboard, Cajal's hippocampus in a thin oak frame with a wide mat, and one small
    Audubon plate (395, three warblers) leaning on the wall toward the far end of the sideboard. Nothing on the other walls."""
    fw, fh = 42 * IN, 33 * IN
    S.frame_at(AX, (NOOK[3] + 0.36 if NOOK else max(1.10, sb_h + 0.48)) + fh / 2, fw, fh, M["oak"], 4 * IN, "hippo.jpg", bar=0.8 * IN)
    leaning_frame(SX + min(0.72, sb_w / 2 - 0.24), sb_h, 12 * IN, 16 * IN, M["oak"], 1.5 * IN, "audubon395.jpg", 0.5 * IN)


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
    px, py, pot_h = (0.40, -2.45, 0.40) if NOOK else (0.50, -0.50, 0.40)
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
    PICK.update(S.picks({"table": PA, "chairs": PB, "sideboard": PB, "bench": 0}))
    win = S.shell()
    outlet = bpy.data.objects.get("outlet")
    if outlet:
        outlet.location.x = W - 0.45
    corner_fill()
    Bd.roller_shade(win)
    if PICK["bench"]:
        corner_bench()
    table_and_chairs()
    rnd.seed("books")   # each slot and each fixed thing restarts the random numbers, so it comes out the same whatever else was built
    books = [o for o in S.ph_model("decorative_book_set_01") if o.type == "MESH"]
    rnd.shuffle(books)
    with S.slot("sideboard"):
        sideboard(books)
    for leftover in books:
        bpy.data.objects.remove(leftover)
    rnd.seed("pendant")
    pendant()
    rnd.seed("tree")
    tree()
    S.lights(win)
    bpy.data.lights["window light"].energy = 85
    bpy.data.lights["room fill"].energy = 11
    bpy.data.lights["sun"].energy = 4.4
    # the still is taken from just outside the room, through the wall opposite the sideboard
    S.camera(loc=(W / 2 - 0.75, -D - 1.55, 1.30), target=(W / 2 + 0.05, -0.9, 0.98), lens=26, focus=4.2)
    if NOOK:                                         # from the right, so that both sides of the bench show
        S.camera(loc=(3.10, -4.35, 1.60), target=(1.31, -0.75, 0.68), lens=31, focus=3.7)
    bpy.data.objects["front wall"].visible_camera = False
    S.ORBIT.update(target=(W / 2, -1.55, 0.85), radius=3.7, height=1.40)
    S.finish_and_render()


if __name__ == "__main__":
    main()
