"""Bedroom draft 1, rendered with the same materials and light as the living room.

    python render/scene_bedroom.py --assets <asset dir> --tex <art dir> --out bedroom.png
                                   [--width 1920 --samples 400] [--bedding ivory|moss] [--wall sage|white]
                                   [--orbit-dir <folder> ...]

Shares its helpers, materials, lights and render settings with scene_real.py.
The bed, nightstands, dresser, lamps and curtains are built here to the specs
in the draft; the bedding is draped with a cloth simulation. Small objects come
from Poly Haven. The art directory needs audubon425.jpg, audubon395.jpg,
tectum.jpg and note0.jpg .. note9.jpg as well (fetch_assets.py makes them).
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_real as S  # noqa: E402  (also sets up bpy and parses the shared arguments)
from scene_real import IN, M, R, Vector, bmesh, bpy, box, col, curve_tube, cyl, finish, flat, np, pbr, place, rnd, scene  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--bedding", default="ivory")
bargs, _ = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
MOSS = bargs.bedding == "moss"

S.ROOM_W, S.ROOM_D = 156 * IN, 3.8          # a 13 ft bed wall, 12.5 ft deep
W, D = S.ROOM_W, S.ROOM_D
CX = W / 2                                   # the bed is centred on its wall
MW, ML, MTOP = 1.524, 2.032, 0.55            # queen mattress, and the height of its top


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


IVORY, MOSS_GREEN = "#d8cfbc", "#55663f"
B = {
    "duvet": pbr("duvet", "rough_linen", 0.5, tint=MOSS_GREEN if MOSS else IVORY, nor=1.0, rough=0.95, sheen=0.4),
    "sheet": pbr("sheet", "rough_linen", 0.35, tint="#ebe5d8", nor=0.4, rough=0.92, sheen=0.3),
    "sham": pbr("sham", "rough_linen", 0.35, tint=IVORY if MOSS else "#4d5b38", nor=1.0, rough=0.95, sheen=0.4),
    "lumbar": pbr("lumbar", "velour_velvet", 0.35, tint="#d39a22", nor=1.0, rough=0.9, sheen=0.9),
    "throw": pbr("throw", "knitted_fleece", 0.3, tint="#34495a", nor=1.6, rough=0.97, sheen=0.2),
    "rug": pbr("bedroom rug", "rough_linen", 0.5, tint="#b39b78", nor=2.0, rough=0.97, sheen=0.4),
    "curtain": translucent(pbr("curtain", "rough_linen", 0.4, tint="#e9e3d4", nor=0.8, rough=0.95, sheen=0.3), 0.4),
    "shade": translucent(pbr("lamp shade", "rough_linen", 0.25, tint="#efe6d2", coords="Object", nor=0.8, rough=0.95), 0.55),
    "glaze": flat("lamp glaze", "#55707f", 0.22, coat=0.6),
    "brass": flat("brass", "#b48a45", 0.32, metallic=1.0),
    "tape": flat("paper tape", "#d8c7a0", 0.85),
}
glow, _, gp = S.new_mat("bedside bulb")
gp.inputs["Emission Color"].default_value = (1.0, 0.74, 0.45, 1)
gp.inputs["Emission Strength"].default_value = 30.0


# ---------------------------------------------------------------- curtains
def curtains(win):
    y0, y1, z0, z1 = win
    x, top = 0.10, 2.42
    ya, yb = max(y0 - 0.25, -D + 0.06), y1 + 0.25
    rod = cyl("win rod", 0.011, 0.011, yb - ya, (x, (ya + yb) / 2, top), M["black"], rot=(R(90), 0, 0), verts=24)
    rod["hide_with"] = "left"
    for yy in (ya, yb):
        S.sphere("win rod end", 0.02, (x, yy, top), M["black"])
        box("win rod bracket", (0.09, 0.012, 0.012), (x / 2, yy + (0.08 if yy == ya else -0.08), top), M["black"])
    for name, a, b in (("win curtain front", ya + 0.02, ya + 0.50), ("win curtain back", yb - 0.50, yb - 0.02)):
        ny, nz = 72, 22
        verts, faces, uvs = [], [], []
        folds = 6.5
        for j in range(nz + 1):
            z = 0.025 + (top - 0.035) * j / nz
            for i in range(ny + 1):
                t = i / ny
                y = a + (b - a) * t
                amp = 0.034 * (0.75 + 0.25 * j / nz)          # folds open slightly toward the hem
                xx = x + amp * math.sin(2 * math.pi * folds * t + 0.6) + 0.006 * math.sin(7 * z + 11 * t)
                verts.append((xx, y, z))
                uvs.append((t * 1.6, z))                     # the cloth is wider than the gathered panel
        for j in range(nz):
            for i in range(ny):
                v = j * (ny + 1) + i
                faces.append((v, v + 1, v + ny + 2, v + ny + 1))
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        uv = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            uv.data[loop.index].uv = uvs[loop.vertex_index]
        me.update()
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        finish(o, B["curtain"])
        sub = o.modifiers.new("sub", "SUBSURF")
        sub.levels = sub.render_levels = 1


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
    box("headboard", (MW + 0.20, 0.04, 0.80), (CX, -0.03, 0.65), wal, grain="x", bevel=0.006)
    for sx in (-1, 1):
        box("headboard post", (0.05, 0.03, 0.26), (CX + sx * (MW / 2 - 0.05), -0.035, 0.13), wal, grain="z", bevel=0.003, segs=2)
        box("bed rail", (0.03, ML + 0.05, 0.16), (CX + sx * (MW / 2 + 0.03), -0.05 - (ML + 0.05) / 2, 0.25), wal, grain="y", bevel=0.004)
    box("bed foot rail", (MW + 0.09, 0.03, 0.16), (CX, -0.05 - ML - 0.035, 0.25), wal, grain="x", bevel=0.004)
    deck = box("bed deck", (MW + 0.03, ML + 0.03, 0.02), (CX, -0.05 - ML / 2 - 0.01, 0.29), wal, grain="y")
    for sx in (-1, 1):
        leg = cyl("bed leg", 0.016, 0.027, 0.17, (CX + sx * (MW / 2 - 0.06), -0.05 - ML + 0.06, 0.085), M["walnut_obj"])
        leg.rotation_euler = (R(6), R(6 * sx), 0)
    mattress = box("mattress", (MW, ML, 0.25), (CX, -0.06 - ML / 2, MTOP - 0.125), B["sheet"], bevel=0.045, segs=5)
    frame_proxy = box("bed proxy", (MW + 0.10, ML + 0.09, 0.33), (CX, -0.05 - ML / 2 - 0.02, 0.165), wal)

    foot = -0.06 - ML
    duvet = grid_sheet("duvet", CX - 1.04, CX + 1.04, foot - 0.22, -0.66, MTOP + 0.03, 84, 66)
    duvet = drape(duvet, 80, 0.35, 0.7, 0.03, B["duvet"], [mattress, frame_proxy], grow=0.08)
    throw = grid_sheet("throw", CX - 0.99, CX + 0.99, foot + 0.20, foot + 0.72, MTOP + 0.12, 80, 21, wobble=0.006)
    throw = drape(throw, 60, 0.3, 0.4, 0.014, B["throw"], [mattress, frame_proxy, duvet], grow=0.07)
    for c in (mattress, frame_proxy, duvet):
        for m in [m for m in c.modifiers if m.type == "COLLISION"]:
            c.modifiers.remove(m)
    bpy.data.objects.remove(frame_proxy)
    del deck

    big, t_big = S.make_pillow(size=0.70, n=34, ratio=0.70, pressure=2.6)
    lum, t_lum = S.make_pillow(size=0.56, n=30, ratio=0.5, pressure=2.6)
    head = -0.05
    front = []
    for sx, roll, yaw in ((-1, 3, 4), (1, -2, -5)):
        front.append(prop_pillow(big, t_big, CX + sx * 0.385, head, MTOP, 0.49, 1.0, 14, roll, yaw, B["sheet"]))
    for sx, roll, yaw, y0 in ((-1, -4, -7, front[0]), (1, 5, 6, front[1])):
        prop_pillow(big, t_big, CX + sx * 0.36, y0, MTOP, 0.49, 0.9, 27, roll, yaw, B["sham"])
    prop_pillow(lum, t_lum, CX + 0.03, min(front) - t_big * 0.9 - 0.10, MTOP, 0.28, 1.0, 34, 3, -4, B["lumbar"])


# ---------------------------------------------------------------- nightstands and lamps
def bedside_lamp(x, y, z):
    foot = cyl("lamp foot", 0.05, 0.045, 0.012, (x, y, z + 0.006), B["brass"], verts=48)
    base = S.sphere("lamp base", 0.085, (x, y, z + 0.012 + 0.105), B["glaze"])
    base.scale = (1, 1, 1.24)
    cyl("lamp neck", 0.011, 0.011, 0.13, (x, y, z + 0.222 + 0.065), B["brass"], verts=24)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.16, radius2=0.13, depth=0.21, end_fill_type="NOTHING",
                                    location=(x, y, z + 0.39))
    shade = bpy.context.object
    shade.name = "bedside shade"
    finish(shade, B["shade"])
    shade.modifiers.new("solid", "SOLIDIFY").thickness = 0.002
    S.sphere("bedside bulb", 0.032, (x, y, z + 0.39), glow)
    del foot


def nightstand(x, books, left):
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
    sx = -1 if left else 1          # the lamp stands on the side away from the bed
    bedside_lamp(x + sx * 0.10, yc + 0.04, z1)
    if left:
        clock = S.ph_model("alarm_clock_01")
        for o in [o for o in clock if o.name.startswith("wdg_")]:      # the rig's control shapes
            clock.remove(o)
            bpy.data.objects.remove(o)
        place(clock, x + 0.14, yc - 0.09, z1, rot=R(-18), scale=0.8)
    else:
        z = z1
        for yaw in (6, -9):
            lo, hi = place([books.pop()], x - 0.12, yc - 0.06, z, rot=(0, R(90), R(90 + yaw)))
            z = hi.z
    z = z0 + 0.02
    for yaw in ((4, -7, 10) if left else (-5, 8)):
        lo, hi = place([books.pop()], x + 0.02, yc - 0.01, z, rot=(0, R(90), R(90 + yaw)))
        z = hi.z


# ---------------------------------------------------------------- dresser wall
def dresser(books):
    """Six drawers on tapered legs against the right wall, built facing -y and then turned to face the bed."""
    wal = M["walnut"]
    w, d, z0, z1 = 1.40, 0.46, 0.16, 0.80
    parts = [
        box("dr top", (w, d, 0.024), (0, -d / 2, z1 - 0.012), wal, grain="x", bevel=0.004),
        box("dr bottom", (w - 0.04, d - 0.01, 0.02), (0, -d / 2 + 0.005, z0 + 0.01), wal, grain="x"),
        box("dr back", (w - 0.04, 0.012, z1 - z0 - 0.03), (0, -0.008, (z0 + z1) / 2), wal, grain="x"),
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
    for row in range(3):
        zc = z0 + 0.02 + 0.006 + dh / 2 + row * (dh + 0.006)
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
    yc = -2.0
    root.rotation_euler = (0, 0, R(-90))
    root.location = (W - 0.015, yc, 0)
    bpy.context.view_layer.update()
    # on top: the plant by the light, a vase, a short stack of books
    xt = W - 0.015 - d / 2
    lo, hi = place(S.ph_model("potted_plant_02"), xt + 0.02, yc + 0.42, z1, rot=R(140), scale=0.8)
    print("dresser plant height %.3f" % (hi.z - lo.z))
    place(S.ph_model("ceramic_vase_01"), xt + 0.04, yc - 0.12, z1, scale=0.8)
    z = z1
    for yaw in (3, -6, 9):
        lo, hi = place([books.pop()], xt - 0.02, yc - 0.46, z, rot=(0, R(90), R(yaw)))
        z = hi.z
    return yc, z1


def taped_notes(yc):
    """Ten 4 x 6 inch prints stuck to the right wall with paper tape, above the dresser."""
    names = ["note%d.jpg" % i for i in range(8)] + ["purkinje.jpg", "chick.jpg"]
    order = [0, 8, 3, 5, 1, 6, 2, 9, 4, 7]
    x = W - 0.0015
    for n, k in enumerate(order):
        r, c = divmod(n, 5)
        portrait = (n * 7 + r) % 3 == 0
        pw, ph = (0.102, 0.152) if portrait else (0.152, 0.102)
        cy = yc + 0.14 - c * 0.20 + rnd.uniform(-0.008, 0.008)
        cz = 1.58 - r * 0.20 + rnd.uniform(-0.008, 0.008)
        tilt = R(rnd.uniform(-2.5, 2.5))
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        vs = []
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
            a, b = (u - 0.5) * pw, (v - 0.5) * ph
            ya, zb = a * math.cos(tilt) - b * math.sin(tilt), a * math.sin(tilt) + b * math.cos(tilt)
            vs.append((bm.verts.new((x - (0.0008 if v == 0 else 0.0), cy - ya, cz + zb)), (u, v)))
        f = bm.faces.new([p[0] for p in vs])
        for loop, (_, tex) in zip(f.loops, vs):
            loop[uv].uv = tex
        me = bpy.data.meshes.new("taped print")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("taped print", me)
        col.objects.link(o)
        mat = S.image_mat("note " + names[k], os.path.join(S.args.tex, names[k]), pw / ph)
        p = mat.node_tree.nodes["Principled BSDF"]
        p.inputs["Coat Weight"].default_value = 0.0
        p.inputs["Roughness"].default_value = 0.45
        o.data.materials.append(mat)
        o["hide_with"] = "right"
        tape = box("paper tape", (0.0006, 0.042, 0.015), (x - 0.0012, cy + rnd.uniform(-0.01, 0.01), cz + ph / 2 * math.cos(tilt) - 0.002),
                   B["tape"], rot=(R(rnd.uniform(-9, 9)), 0, 0))
        tape["hide_with"] = "right"


# ---------------------------------------------------------------- the rest
def art():
    wal, blk = M["walnut"], M["blackwood"]
    fw, fh, gap, cz = 17 * IN, 23 * IN, 3 * IN, 1.25 + 23 * IN / 2
    S.frame_at(CX - fw - gap, cz, fw, fh, wal, 1.75 * IN, "audubon425.jpg")
    S.frame_at(CX, cz, fw, fh, blk, 2.0 * IN, "tectum.jpg")
    S.frame_at(CX + fw + gap, cz, fw, fh, wal, 1.75 * IN, "audubon395.jpg")


def rug():
    box("rug", (2.6, 2.3, 0.011), (CX, -2.0, 0.0055), B["rug"], bevel=0.004, segs=3)


def basket():
    lo, hi = place(S.ph_model("wicker_basket_02"), 0.42, -0.42, 0.0, rot=R(25))
    print("basket size", [round(hi[i] - lo[i], 3) for i in range(3)])


def main():
    win = S.shell()
    curtains(win)
    art()
    rug()
    bed()
    books = [o for o in S.ph_model("decorative_book_set_01") if o.type == "MESH"]
    rnd.shuffle(books)
    nightstand(CX - MW / 2 - 0.06 - 0.25, books, True)
    nightstand(CX + MW / 2 + 0.06 + 0.25, books, False)
    yc, _ = dresser(books)
    for leftover in books:
        bpy.data.objects.remove(leftover)
    taped_notes(yc)
    basket()
    S.lights(win)
    bpy.data.lights["window light"].energy = 70      # a smaller room with a white bed needs less light than the living room
    bpy.data.lights["room fill"].energy = 9
    bpy.data.lights["sun"].energy = 4.2
    # the still is taken from just outside the room, through the wall opposite the bed
    S.camera(loc=(0.50, -4.55, 1.50), target=(2.32, -0.90, 0.74), lens=27, focus=4.0)
    bpy.data.objects["front wall"].visible_camera = False
    S.ORBIT.update(target=(CX, -1.15, 0.80), radius=3.7, height=1.35)
    S.finish_and_render()


if __name__ == "__main__":
    main()
