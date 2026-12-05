"""Bedroom draft 2, rendered with the same materials and light as the living room.

    python render/scene_bedroom.py --assets <asset dir> --tex <art dir> --out bedroom.png --wall white
                                   [--width 1920 --samples 400] [--headboard wood|cream] [--throw none|rust]
                                   [--orbit-dir <folder> ...]

Shares its helpers, materials, lights and render settings with scene_real.py.
The furniture is built here to the specs in the draft; the bedding is draped
with a cloth simulation. The chair, plants, clock, vases and books come from
Poly Haven. The art directory needs land1.jpg, land2.jpg and purkinje.jpg
(fetch_assets.py makes them).
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_real as S  # noqa: E402  (also sets up bpy and parses the shared arguments)
from scene_real import IN, M, R, Vector, bmesh, bpy, box, col, curve_tube, cyl, finish, flat, lin, pbr, place, rnd, scene  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--headboard", default="wood")      # stands in for the headboard the owner already has
ap.add_argument("--throw", default="none")
bargs, _ = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
CREAM, RUST = bargs.headboard == "cream", bargs.throw == "rust"

S.ROOM_W, S.ROOM_D = 156 * IN, 3.8          # a 13 ft bed wall, 12.5 ft deep
S.WINDOW = (-3.0, -1.2, 0.9, 2.25)          # a higher sill than the living room, so furniture fits under it
W, D = S.ROOM_W, S.ROOM_D
MW, ML, MTOP = 1.524, 2.032, 0.55            # queen mattress, and the height of its top
BX = W - 0.25 - 0.45 - 0.06 - MW / 2         # the bed sits toward the right wall, leaving the window corner for a chair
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
    wal = M["walnut"]
    if CREAM:
        frame = B["cream"]
        box("headboard", (MW + 0.26, 0.09, 0.66), (BX, -0.05, 0.70), frame, bevel=0.04, segs=6)
        head = -0.10
    else:
        frame = wal
        box("headboard", (MW + 0.20, 0.04, 0.80), (BX, -0.03, 0.65), wal, grain="x", bevel=0.006)
        head = -0.05
    rail_w, rail_bevel = (0.06, 0.02) if CREAM else (0.03, 0.004)
    for sx in (-1, 1):
        if not CREAM:
            box("headboard post", (0.05, 0.03, 0.26), (BX + sx * (MW / 2 - 0.05), -0.035, 0.13), wal, grain="z", bevel=0.003, segs=2)
        box("bed rail", (rail_w, ML + 0.05, 0.16), (BX + sx * (MW / 2 + rail_w / 2), -0.05 - (ML + 0.05) / 2, 0.25), frame, grain="y", bevel=rail_bevel)
    box("bed foot rail", (MW + 2 * rail_w + 0.03, rail_w, 0.16), (BX, -0.05 - ML - 0.02 - rail_w / 2, 0.25), frame, grain="x", bevel=rail_bevel)
    box("bed deck", (MW + 0.03, ML + 0.03, 0.02), (BX, -0.05 - ML / 2 - 0.01, 0.29), wal, grain="y")
    for sx in (-1, 1):
        leg = cyl("bed leg", 0.016, 0.027, 0.17, (BX + sx * (MW / 2 - 0.06), -0.05 - ML + 0.06, 0.085), M["walnut_obj"])
        leg.rotation_euler = (R(6), R(6 * sx), 0)
    mattress = box("mattress", (MW, ML, 0.25), (BX, -0.06 - ML / 2, MTOP - 0.125), B["sheet"], bevel=0.045, segs=5)
    frame_proxy = box("bed proxy", (MW + 0.14, ML + 0.12, 0.33), (BX, -0.05 - ML / 2 - 0.02, 0.165), wal)

    duvet = grid_sheet("duvet", BX - 1.04, BX + 1.04, FOOT - 0.22, -0.74, MTOP + 0.03, 84, 64)
    duvet = drape(duvet, 80, 0.35, 0.7, 0.03, B["duvet"], [mattress, frame_proxy], grow=0.08)
    colliders = [mattress, frame_proxy, duvet]
    if RUST:
        throw = grid_sheet("throw", BX - 0.99, BX + 0.99, FOOT + 0.20, FOOT + 0.72, MTOP + 0.12, 80, 21, wobble=0.006)
        drape(throw, 60, 0.3, 0.4, 0.014, B["throw"], colliders, grow=0.07)
    for c in colliders:
        for m in [m for m in c.modifiers if m.type == "COLLISION"]:
            c.modifiers.remove(m)
    bpy.data.objects.remove(frame_proxy)

    # two sleeping pillows, two mustard squares, two green velvet squares, one long mustard pillow in front
    big, t_big = S.make_pillow(size=0.70, n=34, ratio=0.70, pressure=2.6)
    sq, t_sq = S.make_pillow(size=0.50, n=30, ratio=1.0, pressure=3.0)
    lum, t_lum = S.make_pillow(size=0.62, n=30, ratio=0.58, pressure=2.6)
    whites = [prop_pillow(big, t_big, BX + sx * 0.40, head, MTOP, 0.49, 1.0, 12, roll, yaw, B["sheet"])
              for sx, roll, yaw in ((-1, 2, 3), (1, -2, -4))]
    golds = [prop_pillow(sq, t_sq, BX + sx * 0.27, y0, MTOP, 0.50, 1.10, 15, roll, yaw, B["mustard"])
             for sx, roll, yaw, y0 in ((-1, -3, -4, whites[0]), (1, 2, 5, whites[1]))]
    greens = [prop_pillow(sq, t_sq, BX + dx, y0, MTOP + 0.02, 0.50, 0.98, 24, roll, yaw, B["green"])
              for dx, roll, yaw, y0 in ((-0.31, -5, -9, golds[0]), (0.27, 4, 6, golds[1]))]
    prop_pillow(lum, t_lum, BX - 0.02, min(greens) - 0.03, MTOP + 0.05, 0.36, 1.0, 30, 2, -3, B["lumbar"])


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


def nightstand(x, books):
    wal = M["walnut"]
    w, d, z0, z1 = 0.50, 0.40, 0.20, 0.56
    yc = -0.03 - d / 2
    box("ns top", (w, d, 0.022), (x, yc, z1 - 0.011), wal, grain="x", bevel=0.004)
    box("ns bottom", (w - 0.04, d - 0.01, 0.02), (x, yc + 0.005, z0 + 0.01), wal, grain="x", bevel=0.002, segs=2)
    box("ns shelf", (w - 0.04, d - 0.03, 0.016), (x, yc + 0.015, 0.385), wal, grain="x")
    for sx in (-1, 1):
        box("ns side", (0.02, d, z1 - z0 - 0.022), (x + sx * (w / 2 - 0.01), yc, (z0 + z1 - 0.022) / 2), wal, grain="z", bevel=0.002, segs=2)
        leg = cyl("ns leg", 0.011, 0.02, z0, (x + sx * (w / 2 - 0.05), yc - d / 2 + 0.05, z0 / 2), M["walnut_obj"])
        leg.rotation_euler = (R(6), R(6 * sx), 0)
        leg = cyl("ns leg", 0.011, 0.02, z0, (x + sx * (w / 2 - 0.05), yc + d / 2 - 0.05, z0 / 2), M["walnut_obj"])
        leg.rotation_euler = (R(-4), R(6 * sx), 0)
    box("ns back", (w - 0.04, 0.012, z1 - z0 - 0.03), (x, yc + d / 2 - 0.008, (z0 + z1) / 2), wal, grain="x")
    box("ns drawer", (w - 0.048, 0.016, 0.135), (x, yc - d / 2 + 0.012, 0.465), wal, grain="x", bevel=0.002, segs=2)
    cyl("ns knob", 0.009, 0.012, 0.018, (x, yc - d / 2 - 0.004, 0.465), B["brass"], rot=(R(90), 0, 0), verts=24)
    dome_lamp(x - 0.06, yc + 0.03, z1)
    clock = S.ph_model("alarm_clock_01")
    for o in [o for o in clock if o.name.startswith("wdg_")]:      # the rig's control shapes
        clock.remove(o)
        bpy.data.objects.remove(o)
    place(clock, x + 0.16, yc - 0.10, z1, rot=R(-18), scale=0.8)
    z = z0 + 0.02
    for yaw in (4, -7, 10):
        lo, hi = place([books.pop()], x + 0.02, yc - 0.01, z, rot=(0, R(90), R(90 + yaw)))
        z = hi.z


def side_table(x, books):
    """A small round table with a pale stone top on bent black legs, on the far side of the bed."""
    y, r, top = -0.30, 0.215, 0.55
    cyl("side top", r, r, 0.02, (x, y, top - 0.01), B["stone"], verts=64)
    for k in range(4):
        a = R(45 + 90 * k)
        cx, sy = math.cos(a), math.sin(a)
        pts = [(x + cx * r * q, y + sy * r * q, zz) for q, zz in ((0.55, top - 0.022), (0.86, top - 0.06), (0.96, top - 0.20), (0.80, 0.24), (0.86, 0.10), (1.0, 0.0))]
        curve_tube("side leg", pts, 0.009, M["black"])
    for zz, q in ((top - 0.028, 0.80), (0.22, 0.80)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r * q, minor_radius=0.008, location=(x, y, zz), major_segments=64, minor_segments=10)
        finish(bpy.context.object, M["black"])
    z = top
    for yaw in (8, -6):
        lo, hi = place([books.pop()], x - 0.02, y - 0.02, z, rot=(0, R(90), R(90 + yaw)))
        z = hi.z
    place(S.ph_model("ceramic_vase_02"), x + 0.09, y + 0.08, top, scale=0.55)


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
    """The Poly Haven arm chair, re-covered in cognac leather, in the corner by the window."""
    objs = S.ph_model("modern_arm_chair_01")
    for o in objs:
        for slot in o.material_slots:
            if slot.material and "pillow" in slot.material.name:
                nt = slot.material.node_tree
                p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
                for name, val in (("Base Color", lin("#8a4f2b")), ("Roughness", 0.42), ("Metallic", 0.0)):
                    for link in list(p.inputs[name].links):
                        nt.links.remove(link)
                    p.inputs[name].default_value = val
    lo, hi = place(objs, 0.60, -0.72, 0.0, rot=R(52))
    print("chair footprint", [round(v, 2) for v in (lo.x, hi.x, lo.y, hi.y, hi.z)])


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


def bookshelf(books):
    """A long low walnut bookcase under the window: open shelves on the left, one door on the right, splayed legs.
    Built facing -y at the origin, then turned to stand against the left wall."""
    wal = M["walnut"]
    w, d, z0, z1 = 1.40, 0.32, 0.16, 0.74
    open_w = 0.92
    xa, xb = -w / 2 + 0.022, -w / 2 + open_w
    parts = [
        box("bk top", (w, d, 0.024), (0, -d / 2, z1 - 0.012), wal, grain="x", bevel=0.004),
        box("bk bottom", (w - 0.04, d - 0.01, 0.02), (0, -d / 2 + 0.005, z0 + 0.01), wal, grain="x"),
        box("bk back", (w - 0.04, 0.012, z1 - z0 - 0.03), (0, -0.008, (z0 + z1) / 2), wal, grain="x"),
        box("bk back outside", (w, 0.003, z1 - z0), (0, 0.0025, (z0 + z1) / 2), lit_back(), grain="x"),
        box("bk divider", (0.02, d - 0.02, z1 - z0 - 0.03), (xb + 0.01, -d / 2 + 0.005, (z0 + z1) / 2), wal, grain="z"),
        box("bk shelf", (open_w - 0.022, d - 0.03, 0.018), ((xa + xb) / 2, -d / 2 + 0.01, (z0 + z1) / 2), wal, grain="x"),
        box("bk door", (w / 2 - xb - 0.046, 0.018, z1 - z0 - 0.056), ((xb + 0.02 + w / 2 - 0.022) / 2, -d + 0.011, (z0 + z1) / 2 - 0.002), wal, grain="z", bevel=0.002, segs=2),
        cyl("bk knob", 0.009, 0.012, 0.018, (xb + 0.07, -d - 0.004, (z0 + z1) / 2 + 0.05), B["brass"], rot=(R(90), 0, 0), verts=24),
    ]
    for sx in (-1, 1):
        parts.append(box("bk side", (0.022, d, z1 - z0 - 0.024), (sx * (w / 2 - 0.011), -d / 2, (z0 + z1 - 0.024) / 2), wal, grain="z", bevel=0.002, segs=2))
        for sy, tilt in ((-d + 0.05, 7), (-0.05, -4)):
            leg = cyl("bk leg", 0.012, 0.022, z0, (sx * (w / 2 - 0.09), sy, z0 / 2), M["walnut_obj"])
            leg.rotation_euler = (R(tilt), R(8 * sx), 0)
            parts.append(leg)

    def row(x0, x1, z, lean=False):
        x, last = x0, None
        while books:
            b = books[-1]
            lo, hi = S.bbox([b])
            if x + (hi.x - lo.x) > x1 or hi.z - lo.z > 0.26:
                if hi.z - lo.z > 0.26:
                    bpy.data.objects.remove(books.pop())      # too tall for these shelves
                    continue
                break
            books.pop()
            place([b], x, -d + 0.035, z, ax="lo", ay="lo")
            parts.append(b.parent)
            x += hi.x - lo.x + 0.0008
            last = b
        if lean and last is not None and books:
            b = books.pop()
            place([b], x + 0.004, -d + 0.035, z, rot=(0, R(13), 0), ax="lo", ay="lo")
            parts.append(b.parent)

    low, mid = z0 + 0.02, (z0 + z1) / 2 + 0.009
    row(xa + 0.01, xa + 0.50, mid, lean=True)
    row(xa + 0.30, xb - 0.02, low)
    z = low
    for yaw in (95, 84):
        b = books.pop()
        lo, hi = place([b], xa + 0.14, -d / 2, z, rot=(0, R(90), R(yaw)))
        parts.append(b.parent)
        z = hi.z
    root = bpy.data.objects.new("bookshelf", None)
    col.objects.link(root)
    for o in parts:
        o.parent = root
    yc = -2.12
    root.rotation_euler = (0, 0, R(90))
    root.location = (0.015, yc, 0)
    bpy.context.view_layer.update()
    xt = 0.015 + d / 2
    lo, hi = place(S.ph_model("potted_plant_02"), xt + 0.01, yc + 0.40, z1, rot=R(30), scale=0.85)
    print("shelf plant height %.3f" % (hi.z - lo.z))
    place(S.ph_model("potted_plant_04"), xt, yc - 0.22, z1, rot=R(110), scale=1.5)
    place(S.ph_model("wooden_bowl_01"), xt, yc - 0.52, z1, scale=0.8)


# ---------------------------------------------------------------- dresser wall
def dresser(books):
    """Six drawers on tapered legs against the right wall, built facing -y and then turned to face the bed."""
    wal = M["walnut"]
    w, d, z0, z1 = 1.40, 0.46, 0.16, 0.80
    parts = [
        box("dr top", (w, d, 0.024), (0, -d / 2, z1 - 0.012), wal, grain="x", bevel=0.004),
        box("dr bottom", (w - 0.04, d - 0.01, 0.02), (0, -d / 2 + 0.005, z0 + 0.01), wal, grain="x"),
        box("dr back", (w - 0.04, 0.012, z1 - z0 - 0.03), (0, -0.008, (z0 + z1) / 2), wal, grain="x"),
        box("dr back outside", (w, 0.003, z1 - z0), (0, 0.0025, (z0 + z1) / 2), lit_back(), grain="x"),
        box("dr divider", (0.02, d - 0.03, z1 - z0 - 0.03), (0, -d / 2 + 0.01, (z0 + z1) / 2), wal, grain="z"),
    ]
    for sx in (-1, 1):
        parts.append(box("dr side", (0.022, d, z1 - z0 - 0.024), (sx * (w / 2 - 0.011), -d / 2, (z0 + z1 - 0.024) / 2), wal, grain="z", bevel=0.002, segs=2))
        for sy, tilt in ((-d + 0.06, 6), (-0.06, -4)):
            leg = cyl("dr leg", 0.012, 0.022, z0, (sx * (w / 2 - 0.07), sy, z0 / 2), M["walnut_obj"])
            leg.rotation_euler = (R(tilt), R(6 * sx), 0)
            parts.append(leg)
    dh = (z1 - 0.024 - z0 - 0.02 - 4 * 0.006) / 3
    dw = (w - 0.044 - 0.02 - 4 * 0.004) / 2
    for r in range(3):
        zc = z0 + 0.02 + 0.006 + dh / 2 + r * (dh + 0.006)
        for sx in (-1, 1):
            xc = sx * (0.01 + 0.004 + dw / 2)
            parts.append(box("dr drawer", (dw, 0.018, dh), (xc, -d + 0.011, zc), wal, grain="x", bevel=0.002, segs=2))
            parts.append(box("dr pull", (0.13, 0.010, 0.010), (xc, -d - 0.016, zc + 0.02), B["brass"], bevel=0.003, segs=3))
            for px in (-0.05, 0.05):
                parts.append(cyl("dr pull post", 0.004, 0.004, 0.018, (xc + px, -d - 0.006, zc + 0.02), B["brass"], rot=(R(90), 0, 0), verts=12))
    root = bpy.data.objects.new("dresser", None)
    col.objects.link(root)
    for o in parts:
        o.parent = root
    yc = -2.05
    root.rotation_euler = (0, 0, R(-90))
    root.location = (W - 0.015, yc, 0)
    bpy.context.view_layer.update()
    # on top: a second green lamp, flowers, a short stack of books
    xt = W - 0.015 - d / 2
    dome_lamp(xt + 0.04, yc + 0.46, z1)
    lo, hi = place(S.ph_model("ceramic_vase_01"), xt + 0.02, yc - 0.05, z1, scale=0.8)
    stems = S.ph_model("anthurium_botany_01")            # the file holds six plants on one spot: keep one
    keep = [o for o in stems if o.name.endswith("_04_d")]
    for o in stems:
        if o not in keep:
            bpy.data.objects.remove(o)
    plo, phi = place(keep, xt + 0.02, yc - 0.05, hi.z - 0.05, rot=R(200), scale=0.85)
    print("dresser vase height %.3f, leaves to %.3f" % (hi.z - lo.z, phi.z - lo.z))
    z = z1
    for yaw in (3, -6):
        lo, hi = place([books.pop()], xt - 0.02, yc - 0.48, z, rot=(0, R(90), R(yaw)))
        z = hi.z
    return yc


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


def art(dresser_y):
    """Two landscape paintings in gilt frames over the bed, and one Cajal drawing in a wide mat over the dresser."""
    bar = 1.4 * IN
    fw, fh, gap = 24 * IN + 2 * bar, 20 * IN + 2 * bar, 3 * IN
    cz = 1.22 + fh / 2
    for sx, image in ((-1, "land1.jpg"), (1, "land2.jpg")):
        S.frame_at(BX + sx * (fw + gap) / 2, cz, fw, fh, B["gilt"], 0.0, image, bar=bar, depth=0.034)
        p = bpy.data.materials["img " + image].node_tree.nodes["Principled BSDF"]     # oil on canvas, no glass
        p.inputs["Coat Weight"].default_value = 0.15
        p.inputs["Coat Roughness"].default_value = 0.3
        p.inputs["Roughness"].default_value = 0.5
    wall_frame_right(dresser_y - 0.08, 1.50, 16 * IN, 20 * IN, B["gilt"], 3.4 * IN, "purkinje.jpg", 0.8 * IN)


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
    win = S.shell()
    corner_fill()
    roller_shade(win)
    rug()
    bed()
    rnd.seed(11)        # the same books and texture offsets whichever headboard and throw were built
    books = [o for o in S.ph_model("decorative_book_set_01") if o.type == "MESH"]
    rnd.shuffle(books)
    nightstand(BX - MW / 2 - 0.06 - 0.25, books)
    side_table(BX + MW / 2 + 0.06 + 0.225, books)
    yc = dresser(books)
    bookshelf(books)
    for leftover in books:
        bpy.data.objects.remove(leftover)
    art(yc)
    bench()
    reading_chair()
    S.lights(win)
    bpy.data.lights["window light"].energy = 80      # a smaller room with a white bed needs less light than the living room
    bpy.data.lights["room fill"].energy = 10
    bpy.data.lights["sun"].energy = 4.2
    # the still is taken from just outside the room, through the wall opposite the bed
    S.camera(loc=(1.0, -5.2, 1.45), target=(2.25, -0.90, 0.78), lens=26, focus=4.4)
    bpy.data.objects["front wall"].visible_camera = False
    S.ORBIT.update(target=(BX - 0.3, -1.2, 0.80), radius=3.7, height=1.35)
    S.finish_and_render()


if __name__ == "__main__":
    main()
