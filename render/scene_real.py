"""Room draft 1 rendered with real furniture models and scanned materials.

Same room and layout as scene.py, but the furniture comes from CC0 model
libraries (Poly Haven, ShareTextures) and the surfaces use photographed PBR
textures. Fetch the assets first with fetch_assets.py, then:

    python render/scene_real.py --assets <asset dir> --tex <art dir> --out room.png
                                [--width 1920 --samples 400] [--sofa leather|moss] [--wall sage|white]

The art directory holds poster.jpg, purkinje.jpg, chick.jpg, hippo.jpg and
ph1.jpg .. ph7.jpg (photos for the small frames).
"""
import argparse
import glob
import math
import os
import random
import sys

import bpy  # must come first: it registers bmesh and mathutils
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument("--assets", required=True)
ap.add_argument("--tex", required=True)
ap.add_argument("--out", default="")
ap.add_argument("--width", type=int, default=1920)
ap.add_argument("--samples", type=int, default=400)
ap.add_argument("--sofa", default="leather")
ap.add_argument("--wall", default="sage")
ap.add_argument("--save-blend", default="")
ap.add_argument("--orbit-dir", default="", help="also render a sweep of views around the room into this folder")
ap.add_argument("--orbit-frames", type=int, default=25)
ap.add_argument("--orbit-span", type=float, default=96.0, help="degrees swept, centred on the straight-on view")
ap.add_argument("--orbit-width", type=int, default=1280)
ap.add_argument("--orbit-samples", type=int, default=96)
args, _ = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])   # scene_bedroom.py adds its own

IN = 0.0254
ROOM_W, ROOM_D, ROOM_H = 184 * IN, 5.2, 2.6
A = os.path.abspath(args.assets)
rnd = random.Random(11)
R = math.radians

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.use_scripts_auto_execute = False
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


def flat(name, color, rough=0.6, metallic=0.0, sheen=0.0, coat=0.0):
    m, nt, p = new_mat(name)
    p.inputs["Base Color"].default_value = lin(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Coat Weight"].default_value = coat
    return m


def load_image(path, data=False):
    img = bpy.data.images.load(path, check_existing=True)
    if data:
        img.colorspace_settings.name = "Non-Color"
    return img


def mean_lum(img, mask=None):
    """Mean linear luminance of an 8-bit image, optionally where mask (same size) is dark."""
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)[:, :3]
    keep = slice(None, None, 7)
    if mask is not None:
        mk = np.empty(w * h * 4, dtype=np.float32)
        mask.pixels.foreach_get(mk)
        sel = mk.reshape(-1, 4)[:, 0] < 0.5
        px = px[sel]
    px = px[keep]
    lin_px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
    return float((lin_px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).mean())


def tint_chain(nt, color_socket, tint, mean, lo=0.45, hi=1.9):
    """Recolour a texture: keep its light and dark detail, replace its hue with tint."""
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = max(mean, 1e-4)
    clamp = nt.nodes.new("ShaderNodeClamp")
    clamp.inputs["Min"].default_value = lo
    clamp.inputs["Max"].default_value = hi
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    mul.inputs[6].default_value = lin(tint)
    nt.links.new(color_socket, bw.inputs[0])
    nt.links.new(bw.outputs[0], div.inputs[0])
    nt.links.new(div.outputs[0], clamp.inputs["Value"])
    nt.links.new(clamp.outputs[0], mul.inputs[7])
    return mul.outputs[2]


def pbr(name, tex_id, size=1.0, tint=None, coords="UV", nor=1.0, rough=None, rough_add=0.0, sheen=0.0, coat=0.0,
        value=1.0, sat=1.0, rot=0.0, color=None):
    """Material from a Poly Haven texture set. size is the width in metres one texture tile covers."""
    d = os.path.join(A, "ph_tex", tex_id)
    m, nt, p = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1 / size)
    mp.inputs["Rotation"].default_value = (0, 0, rot)
    nt.links.new(tc.outputs["UV" if coords == "UV" else "Object"], mp.inputs["Vector"])

    def tex(fname, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = load_image(glob.glob(os.path.join(d, fname + ".*"))[0], data)
        if coords != "UV":
            n.projection = "BOX"
            n.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    diff = tex("Diffuse", False)
    out = diff.outputs["Color"]
    if color:
        rgb = nt.nodes.new("ShaderNodeRGB")     # paint: one flat colour, only the surface relief comes from the scan
        rgb.outputs[0].default_value = lin(color)
        out = rgb.outputs[0]
    elif tint:
        out = tint_chain(nt, out, tint, mean_lum(diff.image))
    elif value != 1.0 or sat != 1.0:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat
        hsv.inputs["Value"].default_value = value
        nt.links.new(out, hsv.inputs["Color"])
        out = hsv.outputs["Color"]
    nt.links.new(out, p.inputs["Base Color"])
    if rough is None:
        r = tex("Rough", True)
        if rough_add:
            add = nt.nodes.new("ShaderNodeMath")
            add.operation = "ADD"
            add.use_clamp = True
            add.inputs[1].default_value = rough_add
            nt.links.new(r.outputs["Color"], add.inputs[0])
            nt.links.new(add.outputs[0], p.inputs["Roughness"])
        else:
            nt.links.new(r.outputs["Color"], p.inputs["Roughness"])
    else:
        p.inputs["Roughness"].default_value = rough
    if nor:
        n = tex("nor_gl", True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nor
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Coat Weight"].default_value = coat
    return m


def image_mat(name, path, plane_aspect):
    """A print behind glass: the image, centre-cropped to the plane, under a clear glossy coat."""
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
    p.inputs["Roughness"].default_value = 0.6
    p.inputs["Coat Weight"].default_value = 1.0
    p.inputs["Coat Roughness"].default_value = 0.03
    return m


LEATHER = args.sofa == "leather"
WALL = "#b3c2a6" if args.wall == "sage" else "#f1ece1"
M = {
    "wall": pbr("wall", "painted_plaster_wall", 1.6, color=WALL, nor=0.2, rough=0.88),
    "white": pbr("white wall", "painted_plaster_wall", 1.6, color="#efeadf", nor=0.2, rough=0.88),
    "trim": flat("trim", "#f4f1ea", 0.4),
    "floor": pbr("floor", "laminate_floor_02", 2.4, nor=0.8, coat=0.15),
    "walnut": pbr("walnut", "walnut_veneer", 0.9, nor=0.6, value=0.62, sat=1.05, rough_add=-0.05),
    "walnut_obj": pbr("walnut legs", "walnut_veneer", 0.9, coords="Object", nor=0.6, value=0.62, sat=1.05),
    "oak": pbr("oak", "oak_veneer_01", 0.9, nor=0.6, value=1.0),
    "rug": pbr("rug", "rough_linen", 0.5, tint="#bfb399", nor=2.0, rough=0.97, sheen=0.4),
    "linen_box": pbr("linen box", "rough_linen", 0.25, tint="#d6cab2", nor=1.0, rough=0.95, sheen=0.3),
    "chair_fabric": pbr("chair fabric", "rough_linen", 0.22, tint="#d09a35", coords="Object", nor=1.0, rough=0.93, sheen=0.5),
    "p1": pbr("pillow 1", "rough_linen", 0.3, tint="#8a9e78" if LEATHER else "#c2633a", nor=1.2, rough=0.95, sheen=0.5),
    "p2": pbr("pillow 2", "velour_velvet", 0.35, tint="#566d7b" if LEATHER else "#eadcc2", nor=1.0, rough=0.9, sheen=0.9),
    "p3": pbr("pillow 3", "rough_linen", 0.3, tint="#d8a936", nor=1.2, rough=0.95, sheen=0.5),
    "p4": pbr("pillow 4", "knitted_fleece", 0.3, tint="#b5552f" if LEATHER else "#566d7b", nor=1.4, rough=0.97, sheen=0.7),
    "black": flat("black metal", "#101010", 0.35, metallic=1.0),
    "blackwood": flat("black frame", "#141414", 0.42),
    "mat": flat("mat board", "#f1ebdc", 0.92),
    "pot": flat("white ceramic", "#e6dfd0", 0.35),
    "plate": flat("outlet", "#eeeae2", 0.35),
    "cord": flat("cord", "#1a1a1a", 0.6),
}
bulb, _, bp = new_mat("bulb")
bp.inputs["Emission Color"].default_value = (1.0, 0.72, 0.42, 1)
bp.inputs["Emission Strength"].default_value = 25.0


# ---------------------------------------------------------------- geometry helpers
def finish(o, mat, smooth=True):
    o.data.materials.append(mat)
    for poly in o.data.polygons:
        poly.use_smooth = smooth
    return o


def box(name, size, loc, mat, grain="x", bevel=0.0, rot=(0, 0, 0), segs=3, along="v"):
    """A box with UVs in metres. grain names the axis the wood grain (texture V) runs along."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    off = (rnd.random() * 3, rnd.random() * 3)
    gi = "xyz".index(grain)
    for f in bm.faces:
        ni = max(range(3), key=lambda i: abs(f.normal[i]))
        axes = [i for i in range(3) if i != ni]
        if gi in axes:
            va, ua = gi, [i for i in axes if i != gi][0]
        else:
            ua, va = axes
        if along == "u":
            ua, va = va, ua
        for l in f.loops:
            l[uv].uv = (l.vert.co[ua] + off[0], l.vert.co[va] + off[1])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segs
        mod.limit_method = "ANGLE"
        mod.harden_normals = True
    return finish(o, mat, smooth=bool(bevel))


def cyl(name, r1, r2, depth, loc, mat, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    for poly in o.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    return o


def sphere(name, radius, loc, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius, location=loc)
    o = bpy.context.object
    o.name = name
    return finish(o, mat)


def plane_facing_room(name, w, h, loc, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(R(90), 0, 0))
    o = bpy.context.object
    o.name = name
    o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, mat, smooth=False)


def curve_tube(name, pts, radius, mat):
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
    return o


# ---------------------------------------------------------------- imported models
ALL_FILES = {}
for root_dir, _, files in os.walk(A):
    for f in files:
        ALL_FILES.setdefault(f.lower(), os.path.join(root_dir, f))


def append_blend(path):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        col.objects.link(o)
    bpy.context.view_layer.update()      # matrix_world is only valid after this
    for img in bpy.data.images:          # relink textures that did not resolve
        if img.source == "FILE" and not img.packed_file and not os.path.exists(bpy.path.abspath(img.filepath)):
            hit = ALL_FILES.get(os.path.basename(img.filepath.replace("\\", "/")).lower())
            if hit:
                img.filepath = hit
    return objs


def ph_model(asset_id):
    return append_blend(glob.glob(os.path.join(A, "ph_models", asset_id, "*.blend"))[0])


def bbox(objs):
    bpy.context.view_layer.update()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i], hi[i] = min(lo[i], w[i]), max(hi[i], w[i])
    return lo, hi


def place(objs, x, y, z, rot=(0, 0, 0), scale=1.0, ax="c", ay="c"):
    """Rotate and scale a model about its origin, then move it so its footprint sits at (x, y) on height z.

    ax / ay pick which part of the bounding box lands on x / y: "c" centre, "lo" low edge, "hi" high edge.
    """
    root = bpy.data.objects.new("root", None)
    col.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.parent = root
    root.rotation_euler = rot if isinstance(rot, tuple) else (0, 0, rot)
    root.scale = (scale,) * 3
    lo, hi = bbox(objs)
    pick = lambda mode, a, b: {"c": (a + b) / 2, "lo": a, "hi": b}[mode]
    root.location = (x - pick(ax, lo.x, hi.x), y - pick(ay, lo.y, hi.y), z - lo.z)
    bpy.context.view_layer.update()
    return bbox(objs)


def ray(origin, direction):
    hit, loc, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(origin), Vector(direction))
    return loc if hit else None


# ---------------------------------------------------------------- room shell
WINDOW = (-3.5, -1.0, 0.5, 2.3)     # the left wall's window: y0, y1, sill height, head height


def shell():
    W, D, H = ROOM_W, ROOM_D, ROOM_H
    box("floor", (W + 0.4, D + 0.4, 0.1), (W / 2, -D / 2, -0.05), M["floor"], grain="y", along="u")
    box("ceiling", (W + 0.4, D + 0.4, 0.1), (W / 2, -D / 2, H + 0.05), M["white"])
    box("back wall", (W + 0.4, 0.1, H), (W / 2, 0.05, H / 2), M["wall"])
    box("front wall", (W + 0.4, 0.1, H), (W / 2, -D - 0.05, H / 2), M["white"])
    box("right wall", (0.1, D, H), (W + 0.05, -D / 2, H / 2), M["white"])
    y0, y1, z0, z1 = WINDOW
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
    box("win sill board", (0.16, y1 - y0 + 0.1, 0.03), (0.03, (y0 + y1) / 2, z0 - 0.015), M["trim"], bevel=0.004)
    box("base back", (W, 0.014, 0.1), (W / 2, -0.007, 0.05), M["trim"], bevel=0.004, segs=2)
    box("base right", (0.014, D, 0.1), (W - 0.007, -D / 2, 0.05), M["trim"], bevel=0.004, segs=2)
    box("base left", (0.014, D, 0.1), (0.007, -D / 2, 0.05), M["trim"], bevel=0.004, segs=2)
    # wall outlet between the sofa and the bookcase
    box("outlet", (0.072, 0.006, 0.116), (3.38, -0.003, 0.33), M["plate"], bevel=0.002, segs=2)
    return (y0, y1, z0, z1)


# ---------------------------------------------------------------- gallery wall
def framed(x, y, w, h, frame_mat, mat_in, image):
    """x, y, w, h in sketch units (tenths of an inch) from the gallery's top-left corner."""
    gx, gtop = 39.0 * IN, 81.0 * IN
    W, Hh = w / 10 * IN, h / 10 * IN
    frame_at(gx + x / 10 * IN + W / 2, gtop - y / 10 * IN - Hh / 2, W, Hh, frame_mat, mat_in / 10 * IN, image)


def frame_at(cx, cz, W, Hh, frame_mat, m, image, bar=0.55 * IN, depth=0.026):
    """A framed print on the back wall: centre (cx, cz), outer size W x Hh, mat border m, all in metres."""
    gap = 0.004
    yc = -gap - depth / 2
    box("frame top", (W, depth, bar), (cx, yc, cz + Hh / 2 - bar / 2), frame_mat, grain="x", bevel=0.0012, segs=2)
    box("frame bottom", (W, depth, bar), (cx, yc, cz - Hh / 2 + bar / 2), frame_mat, grain="x", bevel=0.0012, segs=2)
    box("frame left", (bar, depth, Hh - 2 * bar), (cx - W / 2 + bar / 2, yc, cz), frame_mat, grain="z", bevel=0.0012, segs=2)
    box("frame right", (bar, depth, Hh - 2 * bar), (cx + W / 2 - bar / 2, yc, cz), frame_mat, grain="z", bevel=0.0012, segs=2)
    iw, ih = W - 2 * bar, Hh - 2 * bar
    box("frame backing", (iw, 0.004, ih), (cx, -gap - 0.006, cz), M["mat"])
    pw, ph = iw - 2 * m, ih - 2 * m
    if m:
        # mat board with a window, so the print sits a hair behind it
        t = 0.0018
        yb = -gap - 0.012
        box("mat t", (iw, t, m), (cx, yb, cz + ih / 2 - m / 2), M["mat"])
        box("mat b", (iw, t, m), (cx, yb, cz - ih / 2 + m / 2), M["mat"])
        box("mat l", (m, t, ph), (cx - iw / 2 + m / 2, yb, cz), M["mat"])
        box("mat r", (m, t, ph), (cx + iw / 2 - m / 2, yb, cz), M["mat"])
    plane_facing_room("print", pw, ph, (cx, -gap - 0.0095, cz),
                      image_mat("img " + image, os.path.join(args.tex, image), pw / ph))


def gallery():
    wal, oak, blk = M["walnut"], M["oak"], M["blackwood"]
    framed(0, 0, 130, 160, oak, 14, "ph1.jpg")
    framed(0, 185, 130, 95, oak, 10, "ph2.jpg")
    framed(0, 305, 130, 95, oak, 10, "ph3.jpg")
    framed(155, 0, 190, 250, wal, 0, "poster.jpg")
    framed(155, 275, 190, 125, blk, 10, "chick.jpg")
    framed(370, 0, 160, 200, blk, 16, "purkinje.jpg")
    framed(370, 225, 160, 175, oak, 16, "ph4.jpg")
    framed(555, 0, 225, 130, blk, 10, "hippo.jpg")
    framed(555, 155, 100, 120, oak, 10, "ph5.jpg")
    framed(680, 155, 100, 120, oak, 10, "ph6.jpg")
    framed(555, 300, 225, 100, oak, 10, "ph7.jpg")


# ---------------------------------------------------------------- sofa and pillows
def sofa_material(obj):
    d = glob.glob(os.path.join(A, "st", "sofa_6", "*2K"))[0]
    find = lambda key, data: load_image(glob.glob(os.path.join(d, "*%s*" % key))[0], data)
    base, metal, rough, normal = find("Basecolor", False), find("Metallic", True), find("Roughness", True), find("Normal", True)
    m, nt, p = new_mat("sofa")

    def tex(img):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        return n

    b, mt, r, n = tex(base), tex(metal), tex(rough), tex(normal)
    if LEATHER:
        tinted = tint_chain(nt, b.outputs["Color"], "#7a4324", mean_lum(base, metal), lo=0.4, hi=2.2)
    else:   # a woven cover: darker and more even than the leather scan it borrows its creases from
        tinted = tint_chain(nt, b.outputs["Color"], "#465433", mean_lum(base, metal), lo=0.65, hi=1.5)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(mt.outputs["Color"], mix.inputs[0])
    nt.links.new(tinted, mix.inputs[6])
    nt.links.new(b.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], p.inputs["Base Color"])
    nt.links.new(mt.outputs["Color"], p.inputs["Metallic"])
    if LEATHER:
        nt.links.new(r.outputs["Color"], p.inputs["Roughness"])
        p.inputs["Coat Weight"].default_value = 0.08
    else:
        p.inputs["Roughness"].default_value = 0.92
        p.inputs["Sheen Weight"].default_value = 0.25
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    obj.data.materials.clear()
    obj.data.materials.append(m)


def make_pillow(size=0.5, n=30, ratio=1.0, pressure=4.5):
    """A pillow inflated with a short cloth simulation, so the seams pucker like a real one.

    size is the width; ratio is height / width (1 for a square throw pillow).
    """
    verts, uvs, index = [], [], {}
    nj = max(2, round(n * ratio))

    def vid(i, j, side):
        edge = i in (0, n) or j in (0, nj)
        key = (i, j, 0 if edge else side)
        if key not in index:
            a, b = -1 + 2 * i / n, -1 + 2 * j / nj
            index[key] = len(verts)
            verts.append((a * size / 2, 0.0 if edge else side * 0.004, b * size * ratio / 2))
            uvs.append(((a + 1) / 2 * size, (b + 1) / 2 * size * ratio))
        return index[key]

    faces = []
    for j in range(nj):
        for i in range(n):
            faces.append((vid(i, j, -1), vid(i + 1, j, -1), vid(i + 1, j + 1, -1), vid(i, j + 1, -1)))
            faces.append((vid(i, j, 1), vid(i, j + 1, 1), vid(i + 1, j + 1, 1), vid(i + 1, j, 1)))
    me = bpy.data.meshes.new("pillow")
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    me.update()
    o = bpy.data.objects.new("pillow", me)
    col.objects.link(o)
    cloth = o.modifiers.new("cloth", "CLOTH")
    s = cloth.settings
    s.quality = 8
    s.mass = 0.25
    s.tension_stiffness = 30
    s.compression_stiffness = 30
    s.shear_stiffness = 15
    s.bending_stiffness = 0.4
    s.use_pressure = True
    s.uniform_pressure_force = pressure
    s.effector_weights.gravity = 0.0
    cloth.point_cache.frame_start = 1
    cloth.point_cache.frame_end = 45
    for f in range(1, 46):
        scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    scene.frame_set(1)
    ys = [v.co.y for v in baked.vertices]
    thick = max(ys) - min(ys)
    cz = sum(v.co.z for v in baked.vertices) / len(baked.vertices)
    cx = sum(v.co.x for v in baked.vertices) / len(baked.vertices)
    cy = (max(ys) + min(ys)) / 2
    for v in baked.vertices:
        v.co -= Vector((cx, cy, cz))
    for poly in baked.polygons:
        poly.use_smooth = True
    print("pillow thickness after simulation: %.3f m" % thick)
    return baked, thick


def sofa():
    objs = append_blend(os.path.join(A, "st", "sofa_6", "sofa_6.blend"))
    body = max((o for o in objs if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    sofa_material(body)
    for poly in body.data.polygons:
        poly.use_smooth = True
    co = np.empty(len(body.data.vertices) * 3, dtype=np.float32)
    body.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    back_is_plus_y = co[co[:, 2] > 0.8 * co[:, 2].max(), 1].mean() > (co[:, 1].min() + co[:, 1].max()) / 2
    cx = 78.0 * IN
    lo, hi = place(objs, cx, -0.05, 0.0, rot=0.0 if back_is_plus_y else math.pi, scale=0.96, ay="hi")
    print("sofa bbox", [round(v, 3) for v in lo], [round(v, 3) for v in hi])

    mesh, thick = make_pillow()
    spots = [(-0.60, 0.50, "p1", 6, 10), (-0.30, 0.44, "p2", -8, -14), (0.62, 0.50, "p3", -5, -8), (0.33, 0.44, "p4", 9, 13)]
    for dx, size, mat, roll, yaw in spots:
        x = cx + dx
        seat = ray((x, lo.y + 0.30, 1.5), (0, 0, -1))
        seat_z = seat.z if seat else 0.43
        backhit = ray((x, lo.y + 0.05, seat_z + 0.24), (0, 1, 0))
        back_y = backhit.y if backhit else hi.y - 0.3
        lean = 20
        k = size / 0.5
        o = bpy.data.objects.new("pillow " + mat, mesh.copy())
        col.objects.link(o)
        o.data.materials.append(M[mat])
        o.scale = (k, k, k)
        o.rotation_euler = (R(-lean), R(roll), R(yaw))
        half = size / 2
        o.location = (x, back_y - thick * k / 2 - half * math.sin(R(lean)) * 0.45 - 0.01, seat_z + half * math.cos(R(lean)) - 0.035)
        sub = o.modifiers.new("sub", "SUBSURF")
        sub.levels = sub.render_levels = 1
    return lo, hi


# ---------------------------------------------------------------- rug, table
def rug():
    cx, cy, w, d = 78.0 * IN, -1.62, 2.74, 1.83
    box("rug", (w, d, 0.011), (cx, cy, 0.0055), M["rug"], bevel=0.004, segs=3)


def coffee_table(books):
    cx, cy, w, d, top = 79.0 * IN, -1.62, 1.22, 0.56, 0.41
    box("table top", (w, d, 0.03), (cx, cy, top - 0.015), M["walnut"], grain="x", bevel=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg = cyl("table leg", 0.012, 0.02, top - 0.03, (cx + sx * (w / 2 - 0.1), cy + sy * (d / 2 - 0.08), (top - 0.03) / 2), M["walnut_obj"])
            leg.rotation_euler = (R(-5 * sy), R(5 * sx), 0)
    for i in range(7):
        box("table slat", (w - 0.24, 0.035, 0.014), (cx, cy - 0.18 + i * 0.06, 0.15), M["walnut"], grain="x", bevel=0.002, segs=2)
    for sx in (-1, 1):
        box("slat rail", (0.03, d - 0.18, 0.02), (cx + sx * (w / 2 - 0.13), cy, 0.137), M["walnut"], grain="y", bevel=0.002, segs=2)
    z = top
    for i, yaw in enumerate((8, -6)):
        lo, hi = place([books.pop()], cx - 0.3, cy + 0.01, z, rot=(0, R(90), R(90 + yaw)))
        z = hi.z
    place(ph_model("wooden_bowl_01"), cx + 0.28, cy - 0.02, top, rot=R(25), scale=0.9)


# ---------------------------------------------------------------- lamp, bookcase, chair, plant
def lamp():
    x, y = 129.6 * IN, -0.42
    cyl("lamp base", 0.17, 0.165, 0.03, (x, y, 0.015), M["black"], verts=64)
    curve_tube("lamp pole", [(x, y, 0.03), (x, y, 0.8), (x, y, 1.45), (x - 0.02, y - 0.03, 1.8), (x - 0.10, y - 0.08, 1.93),
                             (x - 0.19, y - 0.12, 1.86), (x - 0.2, y - 0.13, 1.74)], 0.011, M["black"])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=0.16)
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
    curve_tube("lamp cord", [(x + 0.05, y + 0.15, 0.006), (x + 0.12, y + 0.3, 0.006), (x + 0.02, y + 0.38, 0.006), (3.38, -0.03, 0.02),
                             (3.38, -0.012, 0.2), (3.38, -0.012, 0.31)], 0.003, M["cord"])


def bookcase(books):
    x0, w, d = 139.0 * IN, 36 * IN, 0.3
    yc = -d / 2 - 0.01
    top = 72 * IN
    for xx in (x0 + 0.014, x0 + w - 0.014):
        box("case side", (0.028, d, top), (xx, yc, top / 2), M["walnut"], grain="z", bevel=0.002, segs=2)
    levels = [72, 58.5, 45, 31.5, 18, 4.5]
    for lv in levels:
        box("shelf", (w - 0.056, d, 0.025), (x0 + w / 2, yc, lv * IN - 0.0125), M["walnut"], grain="x", bevel=0.002, segs=2)
    box("case back rail", (w - 0.056, 0.018, 0.07), (x0 + w / 2, -0.02, top - 0.06), M["walnut"], grain="x")
    xin0, xin1 = x0 + 0.03, x0 + w - 0.03
    spine_y = yc - d / 2 + 0.03
    ztop, s1, s2, s3, s4, s5 = (lv * IN for lv in levels)

    def row(xa, xb, z, lean_end=False):
        x = xa
        last = None
        while books:
            b = books[-1]
            lo, hi = bbox([b])
            bw = hi.x - lo.x
            if x + bw > xb:
                break
            books.pop()
            place([b], x, spine_y, z, ax="lo", ay="lo")
            x += bw + 0.0008
            last = b
        if lean_end and last is not None and books:
            b = books.pop()
            lo, hi = place([b], x + 0.004, spine_y, z, rot=(0, R(13), 0), ax="lo", ay="lo")
        return x

    def stack(x, z, count, yaw0=0):
        for i in range(count):
            lo, hi = place([books.pop()], x, yc + 0.01, z, rot=(0, R(90), R(yaw0 + rnd.uniform(-6, 6))))
            z = hi.z
        return z

    # top of the case
    place(ph_model("ceramic_vase_01"), x0 + 0.22, yc, ztop, scale=0.85)
    stack(x0 + w - 0.26, ztop, 2, yaw0=90)
    # shelf 1: books and a small succulent
    row(xin0, xin0 + 0.52, s1, lean_end=True)
    place(ph_model("potted_plant_04"), xin1 - 0.13, yc - 0.01, s1, rot=R(40), scale=1.25)
    # shelf 2: microscope, binoculars on a stack of field guides
    place(ph_model("vintage_microscope"), xin0 + 0.15, yc - 0.01, s2, rot=R(-35), scale=0.76)
    z = stack(xin1 - 0.22, s2, 3, yaw0=90)
    place(ph_model("vintage_binocular"), xin1 - 0.22, yc - 0.01, z, rot=R(20))
    # shelf 3: two runs of books around a vase
    row(xin0, xin0 + 0.33, s3)
    place(ph_model("ceramic_vase_02"), x0 + w / 2 + 0.04, yc, s3, scale=0.8)
    row(xin1 - 0.3, xin1, s3)
    # shelf 4: books, then a short stack
    row(xin0, xin0 + 0.46, s4, lean_end=True)
    stack(xin1 - 0.17, s4, 3, yaw0=90)
    # shelf 5: two fabric boxes
    for xx in (x0 + w * 0.28, x0 + w * 0.72):
        box("storage box", (0.36, 0.26, 0.26), (xx, yc, s5 + 0.13), M["linen_box"], bevel=0.012, segs=4)
        box("box pull", (0.09, 0.006, 0.02), (xx, yc - 0.133, s5 + 0.2), M["oak"], bevel=0.002, segs=2)


def chair():
    objs = ph_model("modern_arm_chair_01")
    for o in objs:
        for slot in o.material_slots:
            if slot.material and "pillow" in slot.material.name:
                # swap the black leather for ochre linen, keeping the model's own creases
                src = slot.material.node_tree
                p = next(n for n in src.nodes if n.type == "BSDF_PRINCIPLED")
                fab = M["chair_fabric"].node_tree
                tc = src.nodes.new("ShaderNodeTexCoord")
                mp = src.nodes.new("ShaderNodeMapping")
                mp.inputs["Scale"].default_value = (1 / 0.22,) * 3
                img = src.nodes.new("ShaderNodeTexImage")
                img.image = next(n.image for n in fab.nodes if n.type == "TEX_IMAGE" and n.image.colorspace_settings.name != "Non-Color")
                img.projection = "BOX"
                img.projection_blend = 0.3
                src.links.new(tc.outputs["Object"], mp.inputs["Vector"])
                src.links.new(mp.outputs["Vector"], img.inputs["Vector"])
                for l in list(p.inputs["Base Color"].links):
                    src.links.remove(l)
                src.links.new(tint_chain(src, img.outputs["Color"], "#b98a2f", mean_lum(img.image)), p.inputs["Base Color"])
                for name, val in (("Roughness", 0.93), ("Metallic", 0.0)):
                    for l in list(p.inputs[name].links):
                        src.links.remove(l)
                    p.inputs[name].default_value = val
                p.inputs["Sheen Weight"].default_value = 0.5
    place(objs, 3.92, -1.72, 0.0, rot=R(-62))


def leaf_material(k):
    d = os.path.join(A, "monstera")
    m, nt, p = new_mat("monstera leaf %d" % k)

    def tex(kind, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = load_image(os.path.join(d, "leaf%d_%s.png" % (k, kind)), data)
        n.extension = "CLIP"
        return n

    c, a, b = tex("color", False), tex("alpha", True), tex("bump", True)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(c.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(a.outputs["Color"], p.inputs["Alpha"])
    nt.links.new(b.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = 0.32
    p.inputs["Coat Weight"].default_value = 0.25
    p.inputs["Coat Roughness"].default_value = 0.15
    return m


def leaf_blade(length, mat, fold, droop):
    """One blade as a bent sheet. Local frame: origin where the petiole joins, +y to the tip, +z the upper face.

    The numbers match monstera_tex.py: the texture spans x -17..17 and y -14.5..19.5 leaf units, 22 units base to tip.
    """
    n, unit = 16, length / 22
    verts, faces, uvs = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (-17 + 34 * i / n) * unit, (-14.5 + 34 * j / n + 5) * unit
            z = fold * abs(x) - 0.45 * x * x / length - (droop if y > 0 else 0.5) * y * y / length
            z += 0.006 * math.sin(x * 40) * math.sin(y * 31)
            verts.append((x, y, z))
            uvs.append((i / n, j / n))
    for j in range(n):
        for i in range(n):
            v = j * (n + 1) + i
            faces.append((v, v + 1, v + n + 2, v + n + 1))
    me = bpy.data.meshes.new("monstera leaf")
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    me.update()
    o = bpy.data.objects.new("monstera leaf", me)
    col.objects.link(o)
    finish(o, mat)
    sub = o.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 2
    return o


def monstera():
    """A Monstera deliciosa 'Albo Variegata' on a moss pole, in the terracotta pot from the Poly Haven plant."""
    x, y = 17.0 * IN, -0.44
    objs = [o for o in ph_model("potted_plant_02")]
    for o in [o for o in objs if "leaves" in o.name]:
        objs.remove(o)
        bpy.data.objects.remove(o)
    lo, hi = place(objs, x, y, 0.0, rot=R(200), scale=0.92)
    soil = hi.z - 0.03
    coir, nt, p = new_mat("moss pole")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 260
    noise.inputs["Detail"].default_value = 6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = lin("#2f2114")
    ramp.color_ramp.elements[1].color = lin("#7a5a36")
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = 1.0
    pole_top = 1.3
    cyl("moss pole", 0.034, 0.03, pole_top - soil + 0.1, (x, y + 0.02, (pole_top + soil - 0.1) / 2), coir, verts=24)
    stem_mat = flat("monstera stem", "#3f6a35", 0.45)
    front = R(-70)
    spine = [(x + 0.05 * math.cos(front + 0.5 * math.sin(h * 9)), y + 0.02 + 0.05 * math.sin(front + 0.5 * math.sin(h * 9)), h)
             for h in np.linspace(soil - 0.02, pole_top + 0.03, 12)]
    curve_tube("monstera stem", spine, 0.012, stem_mat)
    mats = [leaf_material(k) for k in range(5)]
    # node height, azimuth (0 = toward the sofa, -90 = into the room), blade length, texture, petiole length, tilt below level
    leaves = [(0.42, -100, 0.21, 3, 0.20, 62), (0.52, -52, 0.23, 1, 0.24, 58), (0.66, -128, 0.25, 0, 0.26, 55),
              (0.78, -20, 0.27, 2, 0.30, 50), (0.90, -80, 0.30, 4, 0.33, 52), (1.02, 12, 0.30, 1, 0.33, 46),
              (1.12, -112, 0.32, 2, 0.34, 48), (1.21, -42, 0.34, 0, 0.36, 44), (1.29, -75, 0.27, 3, 0.26, 30)]
    for h, az, length, k, lp, tilt in leaves:
        az, t = R(az + rnd.uniform(-6, 6)), R(tilt + rnd.uniform(-5, 5))
        out = Vector((math.cos(az), math.sin(az), 0))
        p0 = Vector((x, y + 0.02, h)) + out * 0.04
        el = R(rnd.uniform(38, 55))
        p1 = p0 + (out * math.cos(el) + Vector((0, 0, math.sin(el)))) * lp
        mid = p0 + (out * math.cos(el) * 0.35 + Vector((0, 0, math.sin(el) * 0.7))) * lp
        tip_dir = out * math.cos(t) - Vector((0, 0, math.sin(t)))
        normal = out * math.sin(t) + Vector((0, 0, math.cos(t)))
        side = tip_dir.cross(normal)
        curve_tube("petiole", [tuple(p0), tuple(mid), tuple(p1 - tip_dir * 0.03), tuple(p1 + tip_dir * 0.02)], 0.0055, stem_mat)
        blade = leaf_blade(length, mats[k], fold=rnd.uniform(0.05, 0.16), droop=rnd.uniform(0.25, 0.5))
        roll = Matrix.Rotation(R(rnd.uniform(-14, 14)), 4, "Y")
        frame = Matrix((side, tip_dir, normal)).transposed().to_4x4()
        blade.matrix_world = Matrix.Translation(p1) @ frame @ roll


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
    sun.energy = 5.0
    sun.angle = R(0.9)
    sun.color = (1.0, 0.93, 0.82)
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
    po.visible_camera = False
    col.objects.link(po)
    fill = bpy.data.lights.new("room fill", "AREA")
    fill.shape = "RECTANGLE"
    fill.size, fill.size_y = 2.6, 1.5
    fill.energy = 16
    fill.color = (1.0, 0.97, 0.92)
    fo = bpy.data.objects.new("room fill", fill)
    fo.location = (ROOM_W / 2, -ROOM_D + 0.05, 1.5)
    fo.rotation_euler = Vector((0, 1, -0.1)).to_track_quat("-Z", "Y").to_euler()
    fo.visible_camera = False
    col.objects.link(fo)


def camera(loc=(2.78, -4.95, 1.22), target=(2.30, 0.0, 1.0), lens=34, focus=4.4):
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens
    cam.sensor_width = 36
    cam.dof.use_dof = True
    cam.dof.focus_distance = focus
    cam.dof.aperture_fstop = 4.0
    co = bpy.data.objects.new("cam", cam)
    co.location = loc
    target = Vector(target)
    co.rotation_euler = (target - co.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(co)
    scene.camera = co


def render_setup():
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.015
    cy.use_denoising = True
    cy.max_bounces = 8
    cy.diffuse_bounces = 5
    cy.glossy_bounces = 4
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    scene.render.resolution_percentage = 100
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


def render_to(path, width, samples, fmt="PNG"):
    scene.cycles.samples = samples
    scene.render.resolution_x = width
    scene.render.resolution_y = int(width * 10 / 16)
    scene.render.image_settings.file_format = fmt
    if fmt == "JPEG":
        scene.render.image_settings.quality = 88
    scene.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)


ORBIT = {"target": (2.30, -0.95, 0.95), "radius": 4.1, "height": 1.25}


def orbit():
    """Views from an arc around the middle of the room, for the drag-to-rotate page.

    The arc is wider than the room, so a side or front wall is hidden from the camera
    (it still blocks and bounces light) whenever the camera is behind it.
    """
    cam = scene.camera
    target, radius, height = Vector(ORBIT["target"]), ORBIT["radius"], ORBIT["height"]
    cam.data.dof.focus_distance = radius
    groups = {
        "right": [o for o in scene.objects if o.name in ("right wall", "base right")],
        "left": [o for o in scene.objects if o.name.startswith(("lw ", "win ")) or o.name == "base left"],
        "front": [o for o in scene.objects if o.name == "front wall"],
    }
    for o in scene.objects:                      # things fixed to a wall disappear with it
        if o.get("hide_with") in groups:
            groups[o["hide_with"]].append(o)
    n = args.orbit_frames
    os.makedirs(args.orbit_dir, exist_ok=True)
    for i in range(n):
        dest = os.path.join(args.orbit_dir, "v%02d.jpg" % i)
        if os.path.exists(dest):
            continue
        th = R(-args.orbit_span / 2 + args.orbit_span * i / (n - 1))
        cam.location = (target.x + radius * math.sin(th), target.y - radius * math.cos(th), height)
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        behind = {"right": cam.location.x > ROOM_W - 0.2, "left": cam.location.x < 0.2, "front": cam.location.y < -ROOM_D + 0.2}
        for key, objs in groups.items():
            for o in objs:
                o.visible_camera = not behind[key]
        render_to(dest, args.orbit_width, args.orbit_samples, "JPEG")
        print("orbit frame", i, "of", n, flush=True)


def finish_and_render():
    render_setup()
    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
    if args.out:
        render_to(args.out, args.width, args.samples)
        print("wrote", args.out, flush=True)
    if args.orbit_dir:
        orbit()


def main():
    win = shell()
    gallery()
    sofa()
    rug()
    book_objs = [o for o in ph_model("decorative_book_set_01") if o.type == "MESH"]
    rnd.shuffle(book_objs)
    coffee_table(book_objs)
    bookcase(book_objs)
    for leftover in book_objs:
        bpy.data.objects.remove(leftover)
    lamp()
    chair()
    monstera()
    lights(win)
    camera()
    finish_and_render()


if __name__ == "__main__":
    main()
