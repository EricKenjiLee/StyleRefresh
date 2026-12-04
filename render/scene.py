"""Path-traced render of room draft 1 ("Daylight naturalist").

Run with Blender's Python module (pip install bpy):

    python render/scene.py --tex <texture dir> --out room.png [--width 1920 --samples 300]
                           [--sofa leather|moss] [--wall sage|white]

The texture directory needs poster.jpg, purkinje.jpg, chick.jpg, hippo.jpg and
ph1.jpg .. ph7.jpg (stand-ins for personal photos). Dimensions follow the page's
sketch: the wall is 184 in wide, everything is in metres here.
"""
import argparse
import math
import os
import random
import sys

import bpy  # must come first: it registers bmesh and mathutils
import bmesh
from mathutils import Euler, Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument("--tex", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--width", type=int, default=1920)
ap.add_argument("--samples", type=int, default=300)
ap.add_argument("--sofa", default="leather")
ap.add_argument("--wall", default="sage")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

IN = 0.0254
ROOM_W, ROOM_D, ROOM_H = 184 * IN, 5.2, 2.6
rnd = random.Random(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection


# ---------------------------------------------------------------- materials
def lin(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes["Principled BSDF"]


def flat(name, color, rough=0.6, metallic=0.0, sheen=0.0, coat=0.0, bump=0.0, bump_scale=300.0):
    m, nt, p = new_mat(name)
    p.inputs["Base Color"].default_value = lin(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Coat Weight"].default_value = coat
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 3
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def wood(name, dark, light, axis, rough=0.42):
    """Procedural wood with the grain running along the given object axis."""
    m, nt, p = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    s = [26.0, 26.0, 26.0]
    s["xyz".index(axis)] = 1.6
    mp.inputs["Scale"].default_value = s
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 6
    noise.inputs["Roughness"].default_value = 0.62
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = lin(dark)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = lin(light)
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.08
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = rough
    return m


def floor_mat():
    m, nt, p = new_mat("oak floor")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.37
    brick.inputs["Color1"].default_value = lin("#c39a6b")
    brick.inputs["Color2"].default_value = lin("#b08557")
    brick.inputs["Mortar"].default_value = lin("#6b4a2c")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.0012
    brick.inputs["Brick Width"].default_value = 1.4
    brick.inputs["Row Height"].default_value = 0.125
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.2, 22.0, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.0
    noise.inputs["Detail"].default_value = 5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(brick.outputs["Color"], mix.inputs[6])
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.33
    return m


def image_mat(name, path, plane_aspect, rough=0.45):
    """Image scaled to cover the plane (centre crop)."""
    m, nt, p = new_mat(name)
    img = bpy.data.images.load(path)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    ia = img.size[0] / img.size[1]
    sx, sy = (plane_aspect / ia, 1.0) if ia > plane_aspect else (1.0, ia / plane_aspect)
    mp.inputs["Scale"].default_value = (sx, sy, 1)
    mp.inputs["Location"].default_value = ((1 - sx) / 2, (1 - sy) / 2, 0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    return m


LEATHER = args.sofa == "leather"
M = {
    "wall": flat("wall", "#b3c2a6" if args.wall == "sage" else "#f1ece1", 0.92, bump=0.02, bump_scale=900),
    "white": flat("white paint", "#f3efe6", 0.9),
    "trim": flat("trim", "#f6f3ec", 0.45),
    "floor": floor_mat(),
    "rug": flat("rug", "#ece4d2", 0.97, sheen=0.4, bump=0.5, bump_scale=700),
    "rug_line": flat("rug line", "#cfc2a8", 0.97, sheen=0.4, bump=0.5, bump_scale=700),
    "sofa": flat("sofa", "#99542d" if LEATHER else "#66784a", 0.5 if LEATHER else 0.95,
                 sheen=0.0 if LEATHER else 0.6, coat=0.15 if LEATHER else 0.0,
                 bump=0.12 if LEATHER else 0.45, bump_scale=260 if LEATHER else 900),
    "p1": flat("pillow sage", "#8a9e78" if LEATHER else "#c2633a", 0.96, sheen=0.6, bump=0.5, bump_scale=900),
    "p2": flat("pillow slate", "#566d7b" if LEATHER else "#eadcc2", 0.96, sheen=0.6, bump=0.5, bump_scale=900),
    "p3": flat("pillow yellow", "#d8a936", 0.96, sheen=0.6, bump=0.5, bump_scale=900),
    "p4": flat("pillow rust", "#bb5933" if LEATHER else "#566d7b", 0.96, sheen=0.6, bump=0.5, bump_scale=900),
    "chair": flat("chair fabric", "#d39c38", 0.96, sheen=0.6, bump=0.5, bump_scale=900),
    "wx": wood("walnut x", "#4a2c1a", "#8a5a3a", "x"),
    "wy": wood("walnut y", "#4a2c1a", "#8a5a3a", "y"),
    "wz": wood("walnut z", "#4a2c1a", "#8a5a3a", "z"),
    "oakx": wood("oak x", "#b08a58", "#d6b888", "x", 0.5),
    "oakz": wood("oak z", "#b08a58", "#d6b888", "z", 0.5),
    "black": flat("black metal", "#161616", 0.38, metallic=0.9),
    "blackwood": flat("black frame", "#18191a", 0.5),
    "brass": flat("brass", "#b08d4a", 0.3, metallic=1.0),
    "mat": flat("mat board", "#f2ecdc", 0.9),
    "pot": flat("pot", "#e4dccb", 0.75, bump=0.05, bump_scale=60),
    "soil": flat("soil", "#2e241c", 1.0),
    "leaf": flat("leaf", "#2f5e2f", 0.38, bump=0.05, bump_scale=40),
    "leaf2": flat("leaf2", "#3d7239", 0.38, bump=0.05, bump_scale=40),
    "stem": flat("stem", "#4f7a3c", 0.5),
    "linen": flat("linen box", "#d8ccb6", 0.95, bump=0.4, bump_scale=600),
    "brain": flat("brain", "#dcae96", 0.7),
    "ceramic": flat("ceramic", "#e8e1d2", 0.35),
    "paper": flat("pages", "#efe8d8", 0.9),
}
BOOK_COLORS = ["#c9b68f", "#7c8c7a", "#a8573a", "#e3d8c0", "#51626b", "#cf9c3f", "#8a9a86", "#3d4a45", "#c8beab", "#93654a", "#2f3d4a", "#b9a07a"]
BOOK_MATS = [flat("book %d" % i, c, 0.7) for i, c in enumerate(BOOK_COLORS)]

bulb, bnt, bp = new_mat("bulb")
bp.inputs["Emission Color"].default_value = (1.0, 0.72, 0.42, 1)
bp.inputs["Emission Strength"].default_value = 40.0


# ---------------------------------------------------------------- geometry helpers
def finish(o, mat, smooth=True):
    o.data.materials.append(mat)
    if smooth:
        for poly in o.data.polygons:
            poly.use_smooth = True
    return o


def box(name, size, loc, mat, bevel=0.0, rot=(0, 0, 0), segs=4, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segs
        mod.limit_method = "ANGLE"
        mod.harden_normals = True
        finish(o, mat, smooth=True)
    else:
        finish(o, mat, smooth=False)
    if parent:
        o.parent = parent
    return o


def cyl(name, r1, r2, depth, loc, mat, rot=(0, 0, 0), verts=40, parent=None):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    finish(o, mat, smooth=False)
    for poly in o.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    if parent:
        o.parent = parent
    return o


def sphere(name, radius, loc, mat, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=radius, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    finish(o, mat)
    if parent:
        o.parent = parent
    return o


def plane_facing_room(name, w, h, loc, mat):
    """Upright plane whose front faces -y (into the room), with upright UVs."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(math.radians(90), 0, 0))
    o = bpy.context.object
    o.name = name
    o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    finish(o, mat, smooth=False)
    return o


def mesh_obj(name, verts, faces, mat, parent=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    finish(o, mat, smooth)
    if parent:
        o.parent = parent
    return o


def curve_tube(name, pts, radius, mat, parent=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 6
    cu.resolution_u = 24
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(pts))
    o = bpy.data.objects.new(name, cu)
    col.objects.link(o)
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    o.rotation_euler = rot
    col.objects.link(o)
    return o


# ---------------------------------------------------------------- room shell
def shell():
    W, D, H = ROOM_W, ROOM_D, ROOM_H
    box("floor", (W + 0.4, D + 0.4, 0.1), (W / 2, -D / 2, -0.05), M["floor"])
    box("ceiling", (W + 0.4, D + 0.4, 0.1), (W / 2, -D / 2, H + 0.05), M["white"])
    box("back wall", (W + 0.4, 0.1, H), (W / 2, 0.05, H / 2), M["wall"])
    box("front wall", (W + 0.4, 0.1, H), (W / 2, -D - 0.05, H / 2), M["white"])
    box("right wall", (0.1, D, H), (W + 0.05, -D / 2, H / 2), M["white"])
    # left wall with a window opening
    y0, y1, z0, z1 = -3.5, -1.0, 0.5, 2.3
    box("lw front", (0.1, D + y0, H), (-0.05, (y0 - D) / 2, H / 2), M["white"])
    box("lw back", (0.1, -y1, H), (-0.05, y1 / 2, H / 2), M["white"])
    box("lw sill", (0.1, y1 - y0, z0), (-0.05, (y0 + y1) / 2, z0 / 2), M["white"])
    box("lw head", (0.1, y1 - y0, H - z1), (-0.05, (y0 + y1) / 2, (H + z1) / 2), M["white"])
    t = 0.045
    for name, size, loc in [
        ("win top", (0.07, y1 - y0, t), (-0.05, (y0 + y1) / 2, z1 - t / 2)),
        ("win bottom", (0.07, y1 - y0, t), (-0.05, (y0 + y1) / 2, z0 + t / 2)),
        ("win left", (0.07, t, z1 - z0), (-0.05, y0 + t / 2, (z0 + z1) / 2)),
        ("win right", (0.07, t, z1 - z0), (-0.05, y1 - t / 2, (z0 + z1) / 2)),
        ("win mid", (0.05, 0.035, z1 - z0), (-0.05, (y0 + y1) / 2, (z0 + z1) / 2)),
        ("win bar", (0.05, y1 - y0, 0.03), (-0.05, (y0 + y1) / 2, z0 + (z1 - z0) * 0.62)),
    ]:
        box(name, size, loc, M["trim"])
    box("win sill board", (0.16, y1 - y0 + 0.1, 0.03), (0.03, (y0 + y1) / 2, z0 - 0.015), M["trim"])
    # baseboards
    box("base back", (W, 0.016, 0.1), (W / 2, -0.008, 0.05), M["trim"], bevel=0.004, segs=2)
    box("base right", (0.016, D, 0.1), (W - 0.008, -D / 2, 0.05), M["trim"], bevel=0.004, segs=2)
    box("base left", (0.016, D, 0.1), (0.008, -D / 2, 0.05), M["trim"], bevel=0.004, segs=2)
    return (y0, y1, z0, z1)


# ---------------------------------------------------------------- gallery wall
def framed(x, y, w, h, frame_mat, mat_in, image, rough=0.45):
    """x, y, w, h in sketch units (tenths of an inch) relative to the gallery's top-left corner."""
    gx, gtop = 39.0 * IN, 81.0 * IN
    W, Hh = w / 10 * IN, h / 10 * IN
    cx, cz = gx + x / 10 * IN + W / 2, gtop - y / 10 * IN - Hh / 2
    bar, depth = 0.5 * IN, 0.024
    side = M["wz"] if frame_mat is M["wx"] else (M["oakz"] if frame_mat is M["oakx"] else frame_mat)
    box("frame top", (W, depth, bar), (cx, -depth / 2, cz + Hh / 2 - bar / 2), frame_mat)
    box("frame bottom", (W, depth, bar), (cx, -depth / 2, cz - Hh / 2 + bar / 2), frame_mat)
    box("frame left", (bar, depth, Hh - 2 * bar), (cx - W / 2 + bar / 2, -depth / 2, cz), side)
    box("frame right", (bar, depth, Hh - 2 * bar), (cx + W / 2 - bar / 2, -depth / 2, cz), side)
    iw, ih = W - 2 * bar, Hh - 2 * bar
    plane_facing_room("mat", iw, ih, (cx, -0.008, cz), M["mat"])
    m = mat_in / 10 * IN
    pw, ph = iw - 2 * m, ih - 2 * m
    plane_facing_room("print", pw, ph, (cx, -0.0085, cz),
                      image_mat("img " + os.path.basename(image), os.path.join(args.tex, image), pw / ph, rough))


def gallery():
    wal, oak, blk = M["wx"], M["oakx"], M["blackwood"]
    framed(0, 0, 130, 160, oak, 14, "ph1.jpg")
    framed(0, 185, 130, 95, oak, 10, "ph2.jpg")
    framed(0, 305, 130, 95, oak, 10, "ph3.jpg")
    framed(155, 0, 190, 250, wal, 0, "poster.jpg", rough=0.55)
    framed(155, 275, 190, 125, blk, 10, "chick.jpg")
    framed(370, 0, 160, 200, blk, 16, "purkinje.jpg")
    framed(370, 225, 160, 175, oak, 16, "ph4.jpg")
    framed(555, 0, 225, 130, blk, 10, "hippo.jpg")
    framed(555, 155, 100, 120, oak, 10, "ph5.jpg")
    framed(680, 155, 100, 120, oak, 10, "ph6.jpg")
    framed(555, 300, 225, 100, oak, 10, "ph7.jpg")


# ---------------------------------------------------------------- sofa
def pillow(name, size, thick, loc, rot, mat):
    n = 26
    verts, faces = [], []
    for side in (-1, 1):
        for j in range(n + 1):
            for i in range(n + 1):
                a, b = -1 + 2 * i / n, -1 + 2 * j / n
                t = thick / 2 * math.sqrt(max(0.0, (1 - a ** 4) * (1 - b ** 4)))
                pinch = 1 - 0.06 * (a * a) * (b * b)      # corners pull in a little
                verts.append((a * size / 2 * pinch, side * t, b * size / 2 * pinch))
    off = (n + 1) * (n + 1)
    for j in range(n):
        for i in range(n):
            v = j * (n + 1) + i
            faces.append((v, v + 1, v + n + 2, v + n + 1))
            faces.append((off + v, off + v + n + 1, off + v + n + 2, off + v + 1))
    o = mesh_obj(name, verts, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    for poly in o.data.polygons:
        poly.use_smooth = True
    o.location = loc
    o.rotation_euler = rot
    return o


def sofa():
    cx, w, d = 78.0 * IN, 84 * IN, 0.92
    back_y = -0.07
    cy = back_y - d / 2
    s = M["sofa"]
    for sx in (-1, 1):
        for yy in (back_y - 0.07, back_y - d + 0.07):
            cyl("sofa leg", 0.013, 0.024, 0.15, (cx + sx * (w / 2 - 0.09), yy, 0.075), M["wz"])
    box("sofa rail", (w - 0.04, d - 0.04, 0.035), (cx, cy, 0.168), M["wx"], bevel=0.004, segs=2)
    box("sofa body", (w - 0.3, d - 0.02, 0.13), (cx, cy + 0.01, 0.25), s, bevel=0.02)
    for sx in (-1, 1):
        box("sofa arm", (0.17, d, 0.44), (cx + sx * (w / 2 - 0.085), cy, 0.405), s, bevel=0.05, segs=6)
    box("sofa back", (w - 0.34, 0.2, 0.5), (cx, back_y - 0.1, 0.565), s, bevel=0.05, segs=6)
    cw = (w - 0.34) / 2 - 0.006
    for sx in (-1, 1):
        box("seat cushion", (cw, 0.71, 0.16), (cx + sx * (cw / 2 + 0.003), back_y - 0.2 - 0.355, 0.395), s, bevel=0.055, segs=8,
            rot=(math.radians(rnd.uniform(-0.6, 0.6)), 0, 0))
        box("back cushion", (cw, 0.17, 0.44), (cx + sx * (cw / 2 + 0.003), back_y - 0.275, 0.69), s, bevel=0.06, segs=8,
            rot=(math.radians(-9), 0, 0))
    r = math.radians
    pillow("pillow 1", 0.47, 0.15, (cx - 0.70, back_y - 0.42, 0.665), (r(-17), r(4), r(8)), M["p1"])
    pillow("pillow 2", 0.42, 0.14, (cx - 0.42, back_y - 0.50, 0.645), (r(-20), r(-6), r(-10)), M["p2"])
    pillow("pillow 3", 0.47, 0.15, (cx + 0.70, back_y - 0.42, 0.665), (r(-17), r(-5), r(-7)), M["p3"])
    pillow("pillow 4", 0.42, 0.14, (cx + 0.40, back_y - 0.50, 0.645), (r(-21), r(7), r(12)), M["p4"])


# ---------------------------------------------------------------- rug, table
def rug():
    cx, cy, w, d = 78.0 * IN, -1.62, 2.74, 1.83
    box("rug", (w, d, 0.009), (cx, cy, 0.0045), M["rug"], bevel=0.003, segs=2)
    inset, t = 0.16, 0.012
    for size, loc in [((w - 2 * inset, t, 0.001), (cx, cy - d / 2 + inset, 0.0096)), ((w - 2 * inset, t, 0.001), (cx, cy + d / 2 - inset, 0.0096)),
                      ((t, d - 2 * inset, 0.001), (cx - w / 2 + inset, cy, 0.0096)), ((t, d - 2 * inset, 0.001), (cx + w / 2 - inset, cy, 0.0096))]:
        box("rug line", size, loc, M["rug_line"])
    for dx, dy in [(-0.95, -0.45), (-0.5, 0.42), (0.1, -0.6), (0.62, 0.5), (1.0, -0.3), (-0.15, 0.1), (0.9, 0.1), (-1.0, 0.15)]:
        box("rug motif", (0.07, 0.07, 0.001), (cx + dx, cy + dy, 0.0096), M["rug_line"], rot=(0, 0, math.radians(45)))


def coffee_table():
    cx, cy, w, d, top = 79.0 * IN, -1.62, 1.22, 0.56, 0.41
    box("table top", (w, d, 0.032), (cx, cy, top - 0.016), M["wx"], bevel=0.006, segs=3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg = cyl("table leg", 0.012, 0.021, top - 0.03, (cx + sx * (w / 2 - 0.1), cy + sy * (d / 2 - 0.08), (top - 0.03) / 2), M["wz"])
            leg.rotation_euler = (math.radians(-5 * sy), math.radians(5 * sx), 0)
    for i in range(7):
        box("table slat", (w - 0.24, 0.035, 0.014), (cx, cy - 0.18 + i * 0.06, 0.15), M["wx"])
    for sx in (-1, 1):
        box("slat rail", (0.03, d - 0.18, 0.02), (cx + sx * (w / 2 - 0.13), cy, 0.137), M["wy"])
    box("table book 1", (0.3, 0.22, 0.028), (cx - 0.3, cy + 0.02, top + 0.014), BOOK_MATS[4], rot=(0, 0, math.radians(8)))
    box("table book 2", (0.26, 0.19, 0.022), (cx - 0.3, cy + 0.02, top + 0.039), BOOK_MATS[3], rot=(0, 0, math.radians(-4)))
    bowl = sphere("bowl", 0.085, (cx + 0.3, cy - 0.02, top + 0.045), M["ceramic"], scale=(1, 1, 0.55))
    return bowl


# ---------------------------------------------------------------- lamp, bookcase, chair, plant
def lamp():
    x, y = 129.6 * IN, -0.42
    cyl("lamp base", 0.17, 0.165, 0.03, (x, y, 0.015), M["black"], verts=64)
    curve_tube("lamp pole", [(x, y, 0.03), (x, y, 0.8), (x, y, 1.45), (x - 0.02, y - 0.03, 1.8), (x - 0.10, y - 0.08, 1.93),
                             (x - 0.19, y - 0.12, 1.86), (x - 0.2, y - 0.13, 1.74)], 0.011, M["black"])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.16)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context="VERTS")
    me = bpy.data.meshes.new("lamp shade")
    bm.to_mesh(me)
    bm.free()
    shade = bpy.data.objects.new("lamp shade", me)
    col.objects.link(shade)
    shade.location = (x - 0.2, y - 0.13, 1.585)
    shade.scale = (1, 1, 0.95)
    shade.modifiers.new("solid", "SOLIDIFY").thickness = 0.004
    finish(shade, M["black"])
    sphere("lamp bulb", 0.035, (x - 0.2, y - 0.13, 1.63), bulb)


def book_row(x0, x1, z, depth_y, lean_last=True):
    x = x0
    while True:
        t = rnd.uniform(0.02, 0.045)
        if x + t > x1:
            break
        hgt = rnd.uniform(0.19, 0.27)
        dep = rnd.uniform(0.15, 0.2)
        box("book", (t, dep, hgt), (x + t / 2, depth_y + (0.2 - dep) / 2, z + hgt / 2), rnd.choice(BOOK_MATS), bevel=0.002, segs=1)
        x += t + 0.0015


def small_leaf(parent_loc, length, az, lean, mat):
    leaf(parent_loc, 0.0, length, length * 0.42, az, lean, mat, bend=0.3, stem_r=0.003)


def bookcase():
    x0, w, d = 139.0 * IN, 36 * IN, 0.3
    yc = -d / 2 - 0.01
    top = 72 * IN
    for xx in (x0 + 0.014, x0 + w - 0.014):
        box("case side", (0.028, d, top), (xx, yc, top / 2), M["wz"], bevel=0.003, segs=2)
    levels = [72, 58.5, 45, 31.5, 18, 4.5]
    for lv in levels:
        box("shelf", (w - 0.056, d, 0.025), (x0 + w / 2, yc, lv * IN - 0.0125), M["wx"], bevel=0.002, segs=1)
    xin0, xin1 = x0 + 0.04, x0 + w - 0.04
    by = yc - 0.03                       # books sit a little back from the front edge
    s1, s2, s3, s4, s5 = (lv * IN for lv in levels[1:])
    # shelf 1: books, small plant
    book_row(xin0, xin0 + 0.5, s1, by)
    cyl("small pot", 0.045, 0.06, 0.1, (xin1 - 0.13, yc, s1 + 0.05), M["pot"])
    for i in range(6):
        small_leaf((xin1 - 0.13, yc, s1 + 0.09), rnd.uniform(0.13, 0.2), i * 60 + rnd.uniform(-15, 15), rnd.uniform(25, 55), M["leaf2"])
    # shelf 2: microscope, field guides with binoculars
    mx = xin0 + 0.16
    box("scope base", (0.13, 0.16, 0.022), (mx, yc, s2 + 0.011), M["black"], bevel=0.006)
    box("scope arm", (0.028, 0.03, 0.22), (mx + 0.04, yc, s2 + 0.13), M["black"], bevel=0.008, rot=(0, math.radians(-10), 0))
    box("scope stage", (0.1, 0.1, 0.008), (mx - 0.01, yc, s2 + 0.1), M["black"])
    cyl("scope tube", 0.016, 0.016, 0.17, (mx - 0.035, yc, s2 + 0.235), M["brass"], rot=(0, math.radians(-18), 0))
    cyl("scope lens", 0.011, 0.014, 0.05, (mx - 0.012, yc, s2 + 0.135), M["brass"], rot=(0, math.radians(-18), 0))
    cyl("scope knob", 0.018, 0.018, 0.05, (mx + 0.045, yc, s2 + 0.15), M["brass"], rot=(math.radians(90), 0, 0))
    gx = xin1 - 0.2
    for i, (bw, cidx) in enumerate([(0.24, 4), (0.21, 5), (0.23, 3)]):
        box("field guide", (bw, 0.16, 0.032), (gx, yc, s2 + 0.016 + i * 0.033), BOOK_MATS[cidx], bevel=0.003, segs=1, rot=(0, 0, math.radians(rnd.uniform(-5, 5))))
    for sx in (-1, 1):
        cyl("bino barrel", 0.024, 0.02, 0.12, (gx + sx * 0.03, yc, s2 + 0.099 + 0.024), M["black"], rot=(math.radians(90), 0, 0))
    box("bino bridge", (0.05, 0.04, 0.02), (gx, yc, s2 + 0.125), M["black"])
    # shelf 3: books with a gap
    book_row(xin0, xin0 + 0.36, s3, by)
    book_row(xin1 - 0.3, xin1, s3, by)
    # shelf 4: brain model, books
    bx = xin0 + 0.17
    cyl("brain stand", 0.05, 0.045, 0.014, (bx, yc, s4 + 0.007), M["wz"])
    cyl("brain post", 0.006, 0.006, 0.06, (bx, yc, s4 + 0.04), M["brass"])
    for sy in (-1, 1):
        br = sphere("brain half", 0.075, (bx, yc + sy * 0.034, s4 + 0.125), M["brain"], scale=(1.15, 0.5, 0.82))
        tex = bpy.data.textures.new("brain folds", "VORONOI")
        tex.noise_scale = 0.035
        dm = br.modifiers.new("folds", "DISPLACE")
        dm.texture = tex
        dm.strength = 0.012
        br.modifiers.new("sub", "SUBSURF").levels = 1
    book_row(xin1 - 0.34, xin1, s4, by)
    # shelf 5: two fabric boxes
    for xx in (x0 + w * 0.28, x0 + w * 0.72):
        box("storage box", (0.36, 0.26, 0.26), (xx, yc, s5 + 0.13), M["linen"], bevel=0.01)
        box("box pull", (0.09, 0.006, 0.02), (xx, yc - 0.133, s5 + 0.2), M["oakx"])


def chair():
    root = empty("chair", (3.92, -1.72, 0), (0, 0, math.radians(-62)))
    r = math.radians
    w = 0.64
    for sx in (-1, 1):
        x = sx * w / 2
        box("chair front leg", (0.036, 0.04, 0.57), (x, -0.31, 0.285), M["wz"], bevel=0.008, parent=root, rot=(r(4), 0, 0))
        box("chair back leg", (0.036, 0.04, 0.86), (x, 0.33, 0.42), M["wz"], bevel=0.008, parent=root, rot=(r(-13), 0, 0))
        box("chair arm", (0.055, 0.7, 0.03), (x, 0.0, 0.585), M["wy"], bevel=0.012, parent=root, rot=(r(-3), 0, 0))
        box("chair side rail", (0.03, 0.6, 0.05), (x, 0.0, 0.3), M["wy"], bevel=0.006, parent=root, rot=(r(-5), 0, 0))
    box("chair front rail", (w, 0.03, 0.05), (0, -0.29, 0.325), M["wx"], bevel=0.006, parent=root)
    box("chair back rail", (w, 0.03, 0.05), (0, 0.28, 0.275), M["wx"], bevel=0.006, parent=root)
    box("chair top rail", (w, 0.03, 0.06), (0, 0.42, 0.8), M["wx"], bevel=0.008, parent=root, rot=(r(-13), 0, 0))
    box("chair seat", (w - 0.07, 0.6, 0.12), (0, -0.02, 0.395), M["chair"], bevel=0.045, segs=8, parent=root, rot=(r(-5), 0, 0))
    box("chair back", (w - 0.07, 0.12, 0.5), (0, 0.3, 0.66), M["chair"], bevel=0.045, segs=8, parent=root, rot=(r(-14), 0, 0))


def leaf(base, stem_len, length, width, az_deg, lean_deg, mat, bend=0.45, stem_r=0.009):
    """A paddle leaf on a stem. Local frame: grows along +z, droops toward -y."""
    nu, nv = 18, 6
    verts, faces = [], []
    for i in range(nu + 1):
        u = i / nu
        half = width / 2 * (math.sin(math.pi * min(1.0, u ** 0.75 * 1.02)) ** 0.5 if 0 < u < 1 else 0.0)
        cz = stem_len + u * length * (1 - 0.12 * u)
        cyy = -bend * u * u * length * 0.55
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            verts.append((v * half, cyy + abs(v) * half * 0.42, cz + math.sin(u * 9 + v * 2) * 0.004))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            faces.append((a, a + 1, a + nv + 2, a + nv + 1))
    rot = Euler((0, 0, math.radians(az_deg))).to_matrix().to_4x4() @ Euler((math.radians(lean_deg), 0, 0)).to_matrix().to_4x4()
    mat4 = Matrix.Translation(base) @ rot
    o = mesh_obj("leaf", [tuple(mat4 @ Vector(v)) for v in verts], faces, mat)
    o.modifiers.new("solid", "SOLIDIFY").thickness = 0.0015
    if stem_len > 0:
        pts = [tuple(mat4 @ Vector(p)) for p in [(0, 0, 0), (0, 0.01, stem_len * 0.5), (0, 0, stem_len), (0, -bend * 0.02, stem_len + length * 0.5)]]
        curve_tube("stem", pts, stem_r, M["stem"])
    return o


def plant():
    x, y = 17.0 * IN, -0.42
    cyl("pot", 0.15, 0.2, 0.36, (x, y, 0.18), M["pot"], verts=64)
    cyl("soil", 0.185, 0.185, 0.01, (x, y, 0.345), M["soil"], verts=48)
    spec = [(-150, 16, 0.95, 0.62), (-95, 24, 0.8, 0.6), (-40, 20, 1.02, 0.7), (10, 12, 1.12, 0.74), (55, 22, 0.9, 0.66),
            (110, 18, 0.98, 0.62), (165, 26, 0.72, 0.56), (-10, 30, 0.62, 0.52)]
    for i, (az, lean, stem, length) in enumerate(spec):
        leaf((x + rnd.uniform(-0.04, 0.04), y + rnd.uniform(-0.04, 0.04), 0.33), stem, length, length * 0.38, az, lean,
             M["leaf"] if i % 2 else M["leaf2"])


# ---------------------------------------------------------------- light, camera, render
def lights(win):
    y0, y1, z0, z1 = win
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.78, 1.0, 1)
    bg.inputs["Strength"].default_value = 1.0
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.6
    sun.angle = math.radians(1.2)
    sun.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = Vector((1.0, 0.25, -1.1)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(so)
    portal = bpy.data.lights.new("window light", "AREA")
    portal.shape = "RECTANGLE"
    portal.size, portal.size_y = y1 - y0, z1 - z0
    portal.energy = 95
    portal.color = (0.86, 0.93, 1.0)
    po = bpy.data.objects.new("window light", portal)
    po.location = (-0.12, (y0 + y1) / 2, (z0 + z1) / 2)
    po.rotation_euler = Vector((1, 0, 0)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(po)
    fill = bpy.data.lights.new("room fill", "AREA")
    fill.shape = "RECTANGLE"
    fill.size, fill.size_y = 2.6, 1.5
    fill.energy = 18
    fill.color = (1.0, 0.97, 0.92)
    fo = bpy.data.objects.new("room fill", fill)
    fo.location = (ROOM_W / 2, -ROOM_D + 0.05, 1.5)
    fo.rotation_euler = Vector((0, 1, -0.1)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(fo)


def camera():
    cam = bpy.data.cameras.new("cam")
    cam.lens = 34
    cam.sensor_width = 36
    co = bpy.data.objects.new("cam", cam)
    co.location = (2.78, -4.95, 1.22)
    target = Vector((2.30, 0.0, 1.0))
    co.rotation_euler = (target - co.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(co)
    scene.camera = co


def render():
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = args.samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = True
    cy.max_bounces = 8
    cy.diffuse_bounces = 5
    cy.glossy_bounces = 4
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    scene.render.resolution_x = args.width
    scene.render.resolution_y = int(args.width * 10 / 16)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.abspath(args.out)
    for vt in ("AgX", "Filmic", "Standard"):
        try:
            scene.view_settings.view_transform = vt
            break
        except TypeError:
            continue
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = 0.0
    bpy.ops.render.render(write_still=True)


win = shell()
gallery()
sofa()
rug()
coffee_table()
lamp()
bookcase()
chair()
plant()
lights(win)
camera()
render()
print("wrote", args.out)
