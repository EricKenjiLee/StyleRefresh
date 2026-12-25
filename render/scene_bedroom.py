"""The bedroom, rendered with the pieces picked on the Pick pieces tab.

    python render/scene_bedroom.py --assets <asset dir> --tex <art dir> --out bedroom.png
                                   [--width 1920 --samples 400] [--a 1|2|3|4|5] [--b 1|2|3|4|5] [--orbit-dir <folder> ...]

The room has five slots: bed, nightstand, dresser, chair and desk. --pick bed=2,desk=4,chair=0 chooses the
ranked piece for each (0 leaves it out); --a sets the bed and --b the other four together, as ranks 1 to 5. The
pieces come from pieces.py and each function below says which is which. --mix renders one layer for the
mix-and-match pages (see scene_real.py).

Shares its helpers, materials, lights and render settings with scene_real.py. The bedding is draped with a
cloth simulation. The plants, clock, vases and books come from Poly Haven. The art directory needs land1.jpg,
land2.jpg and purkinje.jpg (fetch_assets.py makes them).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_real as S  # noqa: E402  (also sets up bpy and parses the shared arguments)
from scene_real import IN, M, R, Vector, bmesh, bpy, box, col, curve_tube, cyl, finish, flat, lin, pbr, place, rnd, scene  # noqa: E402

import pieces as P  # noqa: E402

PA, PB = S.PA, S.PB                          # the rank each switch shows: 1 to 5
PICK = S.PICK                                # slot -> rank, filled in by main(): bed, nightstand, dresser, chair, desk

S.ROOM_W, S.ROOM_D = 156 * IN, 3.8          # a 13 ft bed wall, 12.5 ft deep
S.WINDOW = (-3.0, -1.2, 0.9, 2.25)          # a higher sill than the living room, so furniture fits under it
W, D = S.ROOM_W, S.ROOM_D
MW, ML, MTOP = 1.524, 2.032, 0.55            # queen mattress, and the height of its top
# the bed sits toward the right wall, leaving the window corner for a chair, and far enough from that wall for the
# widest pair: the Leif platform bed, which is 15 in wider than the mattress, with a 24 in nightstand beside it
BX = W - 0.25 - 0.45 - 0.06 - MW / 2 - 0.13
FOOT = -0.06 - ML


def translucent(mat, amount):
    """Let some light through a fabric material (curtains, lamp shades)."""
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    p = nt.nodes["Principled BSDF"]
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(p.inputs["Base Color"].links[0].from_socket, tr.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = amount
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


B = {
    "duvet": pbr("duvet", "rough_linen", 0.5, tint="#e4e0d6", nor=0.8, rough=0.95, sheen=0.3),
    "sheet": pbr("sheet", "rough_linen", 0.35, tint="#e9e5db", nor=0.4, rough=0.92, sheen=0.3),
    "green": pbr("green velvet", "velour_velvet", 0.35, tint="#2f4a33", nor=1.0, rough=0.9, sheen=0.9),
    "mustard": pbr("mustard linen", "rough_linen", 0.3, tint="#b98a2c", nor=1.2, rough=0.95, sheen=0.5),
    "lumbar": pbr("mustard velvet", "velour_velvet", 0.35, tint="#bd8a26", nor=1.0, rough=0.9, sheen=0.9),
    "throw": pbr("throw", "knitted_fleece", 0.3, tint="#9c4a27", nor=1.6, rough=0.97, sheen=0.2),
    "rug": pbr("bedroom rug", "rough_linen", 0.5, tint="#a88238", nor=2.0, rough=0.97, sheen=0.4),
    "rug edge": pbr("bedroom rug border", "rough_linen", 0.5, tint="#d9cfb8", nor=2.0, rough=0.97, sheen=0.4),
    "cream": pbr("cream upholstery", "rough_linen", 0.3, tint="#d6ccb6", nor=0.7, rough=0.9, sheen=0.4),
    "woven": pbr("woven seat", "rough_linen", 0.12, tint="#c9b78f", nor=3.0, rough=0.9),
    "shade": translucent(pbr("roller shade", "rough_linen", 0.4, tint="#ece7da", nor=0.5, rough=0.95), 0.45),
    "glaze": flat("lamp green", "#22402b", 0.16, coat=0.8),
    "inner": flat("lamp inside", "#f1ead8", 0.6),
    "brass": flat("brass", "#b48a45", 0.32, metallic=1.0),
    "gilt": flat("gilt", "#c9a24c", 0.38, metallic=1.0),
    "leather": flat("cognac leather", "#8a4f2b", 0.42, coat=0.15),
    "stone": flat("pale stone", "#e6e1d6", 0.22, coat=0.4),
}
glow, _, gp = S.new_mat("bedside bulb")
gp.inputs["Emission Color"].default_value = (1.0, 0.74, 0.45, 1)
gp.inputs["Emission Strength"].default_value = 30.0


# ---------------------------------------------------------------- window
def roller_shade(win):
    y0, y1, z0, z1 = win
    drop = 0.50
    box("win shade", (0.003, y1 - y0 - 0.10, drop), (0.012, (y0 + y1) / 2, z1 - 0.05 - drop / 2), B["shade"])
    cyl("win shade roll", 0.022, 0.022, y1 - y0 - 0.10, (0.03, (y0 + y1) / 2, z1 - 0.045), M["trim"], rot=(R(90), 0, 0), verts=24)
    box("win shade bar", (0.012, y1 - y0 - 0.10, 0.02), (0.012, (y0 + y1) / 2, z1 - 0.05 - drop), M["trim"], bevel=0.003, segs=2)


# ---------------------------------------------------------------- bed
def grid_sheet(name, x0, x1, y0, y1, z, nx, ny, wobble=0.012):
    verts, faces, uvs = [], [], []
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            lump = (math.sin(x * 5.1 + ph[0]) * math.sin(y * 4.3 + ph[1]) + 0.6 * math.sin(x * 11.0 + y * 6.0 + ph[2])
                    + 0.5 * math.sin(y * 13.0 - x * 4.0 + ph[3]) + 0.3 * math.sin(x * 23.0 + ph[4]) * math.sin(y * 19.0 + ph[5]))
            verts.append((x, y, z + wobble * lump))
            uvs.append((x - x0, y - y0))
    for j in range(ny):
        for i in range(nx):
            v = j * (nx + 1) + i
            faces.append((v, v + 1, v + nx + 2, v + nx + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    me.update()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def drape(o, frames, mass, bending, thickness, mat, colliders, grow=0.0):
    """Drop a sheet onto the colliders with a cloth simulation, then freeze the result and give it thickness."""
    for c in colliders:
        if not any(m.type == "COLLISION" for m in c.modifiers):
            c.modifiers.new("collision", "COLLISION")
        c.collision.thickness_outer = 0.012
        c.collision.cloth_friction = 40
    cloth = o.modifiers.new("cloth", "CLOTH")
    s = cloth.settings
    s.quality = 10
    s.mass = mass
    s.tension_stiffness = s.compression_stiffness = 20
    s.shear_stiffness = 8
    s.bending_stiffness = bending
    s.shrink_min = -grow            # slightly more cloth than the flat sheet, so it rumples instead of lying taut
    s.air_damping = 2.0
    cloth.collision_settings.distance_min = 0.012
    cloth.collision_settings.collision_quality = 4
    cloth.point_cache.frame_start = 1
    cloth.point_cache.frame_end = frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    name = o.name
    bpy.data.objects.remove(o)
    scene.frame_set(1)
    out = bpy.data.objects.new(name, baked)
    col.objects.link(out)
    finish(out, mat)
    solid = out.modifiers.new("solid", "SOLIDIFY")
    solid.thickness = thickness
    solid.offset = 1.0
    sub = out.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 2
    return out


def prop_pillow(mesh, thick, x, back_y, base_z, height, k, lean, roll, yaw, mat):
    """Lean a pillow against whatever is at back_y; returns the y of its front face."""
    o = bpy.data.objects.new("bed pillow", mesh.copy())
    col.objects.link(o)
    o.data.materials.append(mat)
    o.scale = (k, k, k)
    o.rotation_euler = (R(-lean), R(roll), R(yaw))
    half = height * k / 2
    y = back_y - thick * k / 2 - half * math.sin(R(lean)) - 0.005
    o.location = (x, y, base_z + half * math.cos(R(lean)) - 0.03)
    sub = o.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return y - thick * k / 2 - half * math.sin(R(lean)) * 0.2


def bed():
    """First-ranked: EQ3's Marcel bed in walnut. Second: Thuma's Classic bed with its wooden headboard. Third:
    Blu Dot's Nook bed in moss velvet (the maker's own model), a low platform, so its mattress sits lower. Fourth: Edloe Finch's Lyra bed with cane panels and a low footboard. Fifth: Edloe Finch's Leif
    platform bed in oak, a low platform wider than the mattress. Settings 6 and 7 are not ranked yet: Thuma's
    Essential bed with its wooden headboard, a plain box the mattress lies on, and Mid in Mod's Ginny bed with
    padded leather-look panels between round wooden posts."""
    wal = M["walnut"]
    k = PICK["bed"]
    if not k:
        return
    if k == 3:
        mtop = 0.48                                  # the platform is 8 in off the floor; a 10 in mattress on its slats
        root = P.put(P.bed_nook(), BX, 0.0)
        lo, hi = S.bbox(P.kids(root))
        P.put(root, BX, -0.008 - hi.y)               # the headboard is 2 in thick, so its face meets the head of the mattress
        lo, hi = S.bbox(P.kids(root))
        head = -0.06
        frame_proxy = box("bed proxy", (hi.x - lo.x, hi.y - lo.y, 0.225), (BX, (lo.y + hi.y) / 2, 0.1125), wal)
    elif k == 5:
        mtop = P.LEIF_TOP + 0.25
        head = -0.05
        P.bed_frame("leif", BX, MW, ML, head_y=head)
        frame_proxy = box("bed proxy", (P.LEIF_W, ML + 0.14, P.LEIF_TOP), (BX, -0.05 - ML / 2 - 0.02, P.LEIF_TOP / 2), wal)
    elif k == 6:
        mtop = P.ESSENTIAL_H + 0.25
        head = -0.056
        P.bed_frame("essential", BX, MW, ML, head_y=head)
        frame_proxy = box("bed proxy", (P.ESSENTIAL_W + 0.02, ML + 0.15, P.ESSENTIAL_H), (BX, -0.05 - ML / 2 - 0.025, P.ESSENTIAL_H / 2), wal)
    else:
        mtop = MTOP
        head = -0.056 if k == 2 else -0.06 if k == 7 else -0.05
        P.bed_frame(("marcel", "thuma", "", "lyra", "", "", "ginny")[k - 1], BX, MW, ML, head_y=head)
        ph = 0.44 if k == 4 else 0.50 if k == 7 else 0.33      # the duvet hangs over the Lyra's and the Ginny's footboards
        frame_proxy = box("bed proxy", (MW + 0.20, ML + 0.14, ph), (BX, -0.05 - ML / 2 - 0.02, ph / 2), wal)
    mattress = box("mattress", (MW, ML, 0.25), (BX, -0.06 - ML / 2, mtop - 0.125), B["sheet"], bevel=0.045, segs=5)

    duvet = grid_sheet("duvet", BX - 1.04, BX + 1.04, FOOT - 0.22, -0.74, mtop + 0.03, 84, 64)
    duvet = drape(duvet, 80, 0.35, 0.7, 0.03, B["duvet"], [mattress, frame_proxy], grow=0.08)
    colliders = [mattress, frame_proxy, duvet]
    if True:                                         # the poppy-orange throw across the foot
        throw = grid_sheet("throw", BX - 0.99, BX + 0.99, FOOT + 0.20, FOOT + 0.72, mtop + 0.12, 80, 21, wobble=0.006)
        drape(throw, 60, 0.3, 0.4, 0.014, B["throw"], colliders, grow=0.07)
    for c in colliders:
        for m in [m for m in c.modifiers if m.type == "COLLISION"]:
            c.modifiers.remove(m)
    bpy.data.objects.remove(frame_proxy)

    # two sleeping pillows, two mustard squares, two green velvet squares, one long mustard pillow in front
    big, t_big = S.make_pillow(size=0.70, n=34, ratio=0.70, pressure=2.6)
    sq, t_sq = S.make_pillow(size=0.50, n=30, ratio=1.0, pressure=3.0)
    lum, t_lum = S.make_pillow(size=0.62, n=30, ratio=0.58, pressure=2.6)
    whites = [prop_pillow(big, t_big, BX + sx * 0.40, head, mtop, 0.49, 1.0, 12, roll, yaw, B["sheet"])
              for sx, roll, yaw in ((-1, 2, 3), (1, -2, -4))]
    golds = [prop_pillow(sq, t_sq, BX + sx * 0.27, y0, mtop, 0.50, 1.10, 15, roll, yaw, B["mustard"])
             for sx, roll, yaw, y0 in ((-1, -3, -4, whites[0]), (1, 2, 5, whites[1]))]
    greens = [prop_pillow(sq, t_sq, BX + dx, y0, mtop + 0.02, 0.50, 0.98, 24, roll, yaw, B["green"])
              for dx, roll, yaw, y0 in ((-0.31, -5, -9, golds[0]), (0.27, 4, 6, golds[1]))]
    prop_pillow(lum, t_lum, BX - 0.02, min(greens) - 0.03, mtop + 0.05, 0.36, 1.0, 30, 2, -3, B["lumbar"])


# ---------------------------------------------------------------- lamps and bedside tables
def dome_lamp(x, y, z):
    """A dark green table lamp with a dome shade, about 15 inches tall."""
    cyl("lamp base", 0.052, 0.046, 0.17, (x, y, z + 0.085), B["glaze"], verts=64)
    cyl("lamp collar", 0.034, 0.03, 0.012, (x, y, z + 0.176), B["brass"], verts=48)
    cyl("lamp neck", 0.008, 0.008, 0.10, (x, y, z + 0.23), B["brass"], verts=24)
    for name, radius, mat in (("lamp dome", 0.150, B["glaze"]), ("lamp dome inside", 0.146, B["inner"])):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=radius)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context="VERTS")
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        o.location = (x, y, z + 0.245)
        o.scale = (1, 1, 0.62)
        finish(o, mat)
    S.sphere("lamp finial", 0.009, (x, y, z + 0.245 + 0.150 * 0.62 + 0.006), B["brass"])
    S.sphere("bedside bulb", 0.028, (x, y, z + 0.275), glow)


def nightstands(books):
    """A matching pair, one each side of the bed, each with a green lamp. First-ranked: Edloe Finch's Leif in oak.
    Second: Avocado's Mid-Century Modern nightstand in walnut. Third: Medley's Atten in walnut. Fourth: Mid in Mod's Tromso in walnut. Fifth: Blu Dot's Clad nightstand (the maker's
    own model). Settings 6 and 7 are not ranked yet: Blu Dot's Series 11 nightstand (the maker's own model) and
    Edloe Finch's Lyra nightstand with cane drawers. Beside the Leif platform bed they stand against the edge of the platform."""
    k = PICK["nightstand"]
    if not k:
        return
    wide = PICK["bed"] == 5 or PICK.get("wide")        # "wide" places them for the Leif bed without building it
    for sx in (-1, 1):
        root, w, d, h = (P.nightstand_leif, P.nightstand_avocado, P.nightstand_atten, P.nightstand_tromso, P.nightstand_clad, P.nightstand_series11, P.nightstand_lyra)[k - 1]()
        x = BX + sx * ((P.LEIF_W / 2 + 0.02 if wide else MW / 2 + (0.12 if sx < 0 else 0.10)) + w / 2)
        yc = -0.03 - d / 2
        P.put(root, x, yc)
        dome_lamp(x - sx * 0.12, yc + 0.04, h)
        if sx < 0:
            clock = S.ph_model("alarm_clock_01")
            for o in [o for o in clock if o.name.startswith("wdg_")]:      # the rig's control shapes
                clock.remove(o)
                bpy.data.objects.remove(o)
            place(clock, x + 0.15, yc - 0.08, h, rot=R(-18), scale=0.8)
        else:
            z = h
            for yaw in (8, -6):
                lo, hi = place([books.pop()], x - 0.13, yc - 0.03, z, rot=(0, R(90), R(90 + yaw)))
                z = hi.z


# ---------------------------------------------------------------- foot of the bed, reading corner
def bench():
    """A walnut bench with a woven seat at the foot of the bed."""
    w, d, h = 1.22, 0.38, 0.45
    yc = FOOT - 0.16 - d / 2
    box("bench seat", (w - 0.05, d - 0.05, 0.03), (BX, yc, h - 0.012), B["woven"], bevel=0.012, segs=3)
    for sy in (-1, 1):
        box("bench rail", (w, 0.03, 0.045), (BX, yc + sy * (d / 2 - 0.015), h - 0.03), M["walnut"], grain="x", bevel=0.006)
        box("bench stretcher", (w - 0.16, 0.02, 0.025), (BX, yc + sy * (d / 2 - 0.04), 0.17), M["walnut"], grain="x", bevel=0.004, segs=2)
    for sx in (-1, 1):
        box("bench end rail", (0.03, d - 0.06, 0.045), (BX + sx * (w / 2 - 0.015), yc, h - 0.03), M["walnut"], grain="y", bevel=0.006)
        for sy in (-1, 1):
            leg = cyl("bench leg", 0.013, 0.021, h - 0.05, (BX + sx * (w / 2 - 0.06), yc + sy * (d / 2 - 0.04), (h - 0.05) / 2), M["walnut_obj"])
            leg.rotation_euler = (R(-4 * sy), R(5 * sx), 0)


def reading_chair():
    """In the corner by the window, turned toward the room. First-ranked: Edloe Finch's Adalyn chair.
    Second: Medley's Ridge chair. Third: Thuma's Classic club chair, which is wider, so it stands a little further out.
    Fourth: Mid in Mod's Lunet chair in olive. Only four were ranked, so the fifth setting shows the Adalyn again.
    Settings 6 and 7 are not ranked yet: Blu Dot's Dandy lounge chair in camel leather (the maker's own model) and
    Medley's Kaydan chair; both are as wide as the club chair."""
    k = PICK["chair"]
    if k == 3:
        P.put(P.chair_club(), 0.66, -1.12, R(48))
    elif k in (6, 7):
        P.put((P.chair_dandy, P.chair_kaydan)[k - 6](), 0.69, -1.16, R(48))
    elif k:
        P.put((P.chair_adalyn, P.chair_ridge, None, P.chair_lunet, P.chair_adalyn)[k - 1](), 0.60, -1.08, R(48))


def lit_back():
    """Walnut that gives off a little light of its own, for the back of a cabinet.

    In the walkaround a wall can be cut away with the camera behind it. The wall still shades the back of the
    furniture standing against it, which would show as a black slab, so a thin panel of this goes on the back.
    """
    if "walnut back" in bpy.data.materials:
        return bpy.data.materials["walnut back"]
    m = M["walnut"].copy()
    m.name = "walnut back"
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if p.inputs["Base Color"].links:
        nt.links.new(p.inputs["Base Color"].links[0].from_socket, p.inputs["Emission Color"])
    else:
        p.inputs["Emission Color"].default_value = p.inputs["Base Color"].default_value
    p.inputs["Emission Strength"].default_value = 0.55
    return m


def desk(books):
    """Against the left wall, under the window, with a Piper dining chair. First-ranked: Blu Dot's Cursive desk.
    Second: Blu Dot's Open Plan small desk. Both are the maker's own models. Third: EQ3's Kendall desk.
    Fourth: Mid in Mod's Render writing desk, which has a raised shelf along the back: the plant stands on that.
    Only four desks were ranked, so the fifth setting shows the Cursive again. Settings 6 and 7 are not ranked
    yet: Blu Dot's Session desk, which has a low shell round its back and sides, and Blu Dot's Open Plan large desk
    (the maker's own model)."""
    k = PICK["desk"]
    if not k:
        return
    root = P.put((P.desk_cursive, P.desk_open_plan, P.desk_kendall, P.desk_render, P.desk_cursive, P.desk_session, P.desk_open_plan_large)[k - 1](), 0.0, 0.0, R(90))
    lo, hi = S.bbox(P.kids(root))
    w, d, top = hi.y - lo.y, hi.x - lo.x, hi.z
    yc = (-2.72, -2.50, -2.72, -2.55, -2.72, -2.68, -2.72)[k - 1]
    P.put(root, 0.02 + d / 2, yc, R(90))
    print("desk %.2f wide, %.2f deep, %.2f high" % (w, d, top))
    P.put(P.chair_piper(), d + 0.20, yc - (0.30 if k in (1, 5) else 0.0), R(-90 + 12))
    shelf = k == 4
    if k == 6:
        top = P.SESSION_TOP                      # things stand on the writing surface, inside the shell
    place(S.ph_model("potted_plant_04"), 0.13 if shelf else 0.20, yc + w / 2 - 0.22, top, rot=R(110), scale=1.0 if shelf or k == 6 else 1.3)
    z = P.DESK_RENDER_TOP if shelf else top
    for yaw in (5, -8, 12):
        lo, hi = place([books.pop()], 0.40 if shelf else 0.24, yc - w / 2 + 0.26, z, rot=(0, R(90), R(yaw)))
        z = hi.z


# ---------------------------------------------------------------- dresser wall
def dresser(books):
    """Against the right wall, past the foot of the bed. First-ranked: EQ3's Stadium double dresser in oak and cane.
    Second: EQ3's Marcel double dresser in walnut. Third: Blu Dot's Clad dresser (the maker's own model). Fourth: Mid in Mod's Stanley dresser with reeded fronts.
    Fifth: Blu Dot's Series 11 dresser (the maker's own model). Settings 6 and 7 are not ranked yet: Blu Dot's Shale
    four-drawer dresser (the maker's own model) and Edloe Finch's Lyra four-drawer dresser, which is a yard wide and
    41 in tall, so it carries no lamp and the drawing hangs higher. Over it hangs a Cajal drawing in a wide mat,
    centred on the dresser, so it belongs to this slot."""
    k = PICK["dresser"]
    if not k:
        return
    root, w, d, z1 = (P.dresser_stadium, P.dresser_marcel, P.dresser_clad, P.dresser_stanley, P.dresser_series11, P.dresser_shale, P.dresser_lyra)[k - 1]()
    yc = -(D - 0.08 - w / 2)
    P.put(root, W - 0.015 - d / 2, yc, R(-90))
    b0 = (0.12, 0.12, 0.24, 0.19, 0.17, 0.26, 0.19)[k - 1]         # the Clad stands on 9 in legs, the Stanley on 7 in legs
    back = box("dr back outside", (0.003, w, z1 - b0), (W - 0.0125, yc, b0 + (z1 - b0) / 2), lit_back(), grain="y")
    # on top: a second green lamp, flowers, a short stack of books
    xt = W - 0.015 - d / 2
    tall = z1 > 0.95
    if not tall:
        dome_lamp(xt + 0.04, yc + w / 2 - 0.24, z1)
    vy = yc + 0.16 if tall else yc - 0.05
    lo, hi = place(S.ph_model("ceramic_vase_01"), xt + 0.02, vy, z1, scale=0.8)
    stems = S.ph_model("anthurium_botany_01")            # the file holds six plants on one spot: keep one
    keep = [o for o in stems if o.name.endswith("_04_d")]
    for o in stems:
        if o not in keep:
            bpy.data.objects.remove(o)
    plo, phi = place(keep, xt + 0.02, vy, hi.z - 0.05, rot=R(200), scale=0.85)
    print("dresser vase height %.3f, leaves to %.3f" % (hi.z - lo.z, phi.z - lo.z))
    z = z1
    for yaw in (3, -6):
        lo, hi = place([books.pop()], xt - 0.02, yc - w / 2 + 0.24, z, rot=(0, R(90), R(yaw)))
        z = hi.z
    if tall:
        wall_frame_right(yc + w / 2 + 0.50, 1.50, 16 * IN, 20 * IN, B["gilt"], 3.4 * IN, "purkinje.jpg", 0.8 * IN)     # beside it, not over it
    else:
        wall_frame_right(yc - 0.08, 1.50, 16 * IN, 20 * IN, B["gilt"], 3.4 * IN, "purkinje.jpg", 0.8 * IN)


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
    """Two landscape paintings in gilt frames over the bed. (The Cajal drawing over the dresser is built with it.)"""
    bar = 1.4 * IN
    fw, fh, gap = 24 * IN + 2 * bar, 20 * IN + 2 * bar, 3 * IN
    cz = 1.22 + fh / 2
    for sx, image in ((-1, "land1.jpg"), (1, "land2.jpg")):
        S.frame_at(BX + sx * (fw + gap) / 2, cz, fw, fh, B["gilt"], 0.0, image, bar=bar, depth=0.034)
        p = bpy.data.materials["img " + image].node_tree.nodes["Principled BSDF"]     # oil on canvas, no glass
        p.inputs["Coat Weight"].default_value = 0.15
        p.inputs["Coat Roughness"].default_value = 0.3
        p.inputs["Roughness"].default_value = 0.5


def rug():
    # a flat-woven ochre rug with a narrow cream border
    box("rug border", (2.1, 2.5, 0.010), (BX, -2.15, 0.005), B["rug edge"], bevel=0.004, segs=3)
    box("rug", (2.1 - 0.14, 2.5 - 0.14, 0.011), (BX, -2.15, 0.0055), B["rug"], bevel=0.002, segs=2)


def corner_fill():
    """The back wall carries on behind the side walls. With a side wall cut away in the walkaround that strip
    would show as a black band (the hidden wall still shades it), so it gets a wall-coloured panel that lights itself."""
    m = flat("wall end", "#efeadf", rough=0.9)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Emission Color"].default_value = lin("#efeadf")
    p.inputs["Emission Strength"].default_value = 0.6
    for x in (-0.1, W + 0.1):
        box("corner fill", (0.2, 0.002, S.ROOM_H), (x, -0.001, S.ROOM_H / 2), m)


def main():
    PICK.update(S.picks({"bed": PA, "nightstand": PB, "dresser": PB, "chair": PB, "desk": PB, "wide": 0}))
    win = S.shell()
    corner_fill()
    roller_shade(win)
    rug()
    with S.slot("bed"):
        bed()
    rnd.seed("books")   # each slot and each fixed thing restarts the random numbers, so it comes out the same whatever else was built
    books = [o for o in S.ph_model("decorative_book_set_01") if o.type == "MESH"]
    rnd.shuffle(books)
    with S.slot("nightstand"):
        nightstands(books)
    with S.slot("dresser"):
        dresser(books)
    with S.slot("desk"):
        desk(books)
    for leftover in books:
        bpy.data.objects.remove(leftover)
    rnd.seed("art")
    art()
    bench()
    with S.slot("chair"):
        reading_chair()
    S.lights(win)
    bpy.data.lights["window light"].energy = 80      # a smaller room with a white bed needs less light than the living room
    bpy.data.lights["room fill"].energy = 10
    bpy.data.lights["sun"].energy = 4.2
    # the still is taken from just outside the room, through the wall opposite the bed
    S.camera(loc=(1.0, -5.2, 1.45), target=(2.38, -0.95, 0.78), lens=24, focus=4.4)
    bpy.data.objects["front wall"].visible_camera = False
    S.ORBIT.update(target=(BX - 0.3, -1.2, 0.80), radius=3.7, height=1.35)
    S.finish_and_render()


if __name__ == "__main__":
    main()
