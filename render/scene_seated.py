"""The dining corner with average-sized people at the table, to judge how the table's base gets on with their knees.

    python scene_seated.py --assets ... --tex ... --pick bench=1,table=19,chairs=1,sideboard=1 --out x.png \\
        --man man.blend --woman woman.blend --pull 7.5 [--view side]

The people come from person.py. The man sits on the long side of the bench, `--at` inches right of the middle of the
table; the woman sits on the chair at the end. `--pull` draws the table that many inches nearer the bench. `--view side`
looks along the bench from its open end, with the chairs left out and only the man at the table
(leave the sideboard out as well, with sideboard=0)."""
import argparse
import math
import sys

import scene_dining as Dn
from scene_dining import IN, S, P, R, Vector, bpy, flat, scene
import benches

ap = argparse.ArgumentParser()
ap.add_argument("--man", default="")
ap.add_argument("--woman", default="")
ap.add_argument("--pull", type=float, default=0.0)
ap.add_argument("--at", type=float, default=0.0)
ap.add_argument("--view", default="room")
opt, _ = ap.parse_known_args(sys.argv[1:])
Dn.PULL = opt.pull * IN
SEATS = []                                           # where the chairs went: x, y, yaw
OFF = 0.018


def person(path, x, y, yaw=0.0):
    """Bring in a seated figure. Its own origin is on the floor under the face of the backrest, and it looks along -y."""
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = src.objects
    root = bpy.data.objects.new("person", None)
    Dn.col.objects.link(root)
    for o in dst.objects:
        Dn.col.objects.link(o)
        o.parent = root
    return P.put(root, x, y, yaw)


def plate(x, y, z):
    white = flat("stoneware", "#e9e4d9", 0.35, coat=0.4)
    o = P.lathe("plate", [(0.0, 0.004), (0.085, 0.004), (0.128, 0.018), (0.132, 0.020), (0.130, 0.014), (0.088, 0.0), (0.0, 0.0)], white, n=96)
    o.location = (x, y, z + 0.0005)


def clearances(tw, td):
    """What matters here: how far the base stands in from the edge of the top, and how near the man's knees and shoes come."""
    dg = bpy.context.evaluated_depsgraph_get()
    base = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("piper") and any(k in o.name for k in ("tribe planks", "tribe plinth", " post", " stem", " foot"))]
    legs = [o for o in bpy.data.objects if o.name.startswith("man ") and ("suit" in o.name or "shoe" in o.name)]
    from mathutils.bvhtree import BVHTree
    for o in legs:
        e, best = o.evaluated_get(dg), None
        for b in base:
            be = b.evaluated_get(dg)
            tree, inv = BVHTree.FromObject(be, dg), b.matrix_world.inverted()
            for v in e.data.vertices:
                w = o.matrix_world @ v.co
                if w.z < 0.66:
                    hit = tree.find_nearest(inv @ w)
                    if hit[3] is not None and (best is None or hit[3] < best[0]):
                        side = (inv @ w - hit[0]).dot(hit[1])
                        best = (hit[3], w.z / IN, side)
        if best is None:
            continue
        print("clear: %s to the base %.1f in, %.0f in off the floor%s" % (o.name, best[0] / IN, best[1], "" if best[2] > 0 else " TOUCHING"))


chairs0, tables0, camera0 = Dn.chairs, Dn.table_and_chairs, S.camera


def chairs(t, c, tw, td):
    put = P.put
    P.put = lambda root, x, y, yaw=0.0, z=0.0: (SEATS.append((x, y, yaw)), put(root, x, y, yaw, z))[1]
    chairs0(t, c, tw, td)
    P.put = put
    bpy.context.view_layer.update()
    top = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((Dn.TX, Dn.TY + td / 2 - 0.20, 1.1)), Vector((0, 0, -1)))[1].z
    back = -(OFF + benches.back_face(Dn.PICK["bench"]))
    man = Dn.TX + opt.at * IN
    if opt.man:
        person(opt.man, man, back)
        plate(man, Dn.TY + td / 2 - 0.20, top)
        bpy.context.view_layer.update()
        clearances(tw, td)
    if opt.woman and opt.view == "room":
        x, y, yaw = SEATS[-1]
        person(opt.woman, x - 0.175 * math.sin(yaw), y + 0.175 * math.cos(yaw), yaw)
        plate(Dn.TX + tw / 2 - 0.20, Dn.TY - 0.05, top)
    if opt.view != "room":
        for o in list(bpy.data.objects):
            if o.name.startswith(("piper", "Piper")):
                o.hide_render = True


def camera(loc, target, lens, focus):
    if Dn.NOOK and opt.view == "side":
        loc, target, lens, focus = (3.95, -1.02, 0.80), (1.3, -0.86, 0.66), 33, 2.5
    camera0(loc=loc, target=target, lens=lens, focus=focus)


Dn.chairs, S.camera = chairs, camera
if __name__ == "__main__":
    Dn.main()
