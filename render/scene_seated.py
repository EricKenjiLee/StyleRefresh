"""The dining corner with average-sized people at the table, to judge how the table's base gets on with their knees.

    python scene_seated.py --assets ... --tex ... --pick bench=1,table=19,chairs=1,sideboard=1 --out x.png \\
        --man man.blend --woman woman.blend --pull 7.5 [--view side]

The people come from person.py. The man sits on the long side of the bench, `--at` inches right of the middle of the
table; the woman sits on the chair at the end. `--pull` draws the table that many inches nearer the bench. `--view side`
looks along the bench from its open end, with the chairs left out and only the man at the table
(leave the sideboard out as well, with sideboard=0).

`--sets <folder>` renders the corner with each of the six sets of chairs in turn, nobody seated, for the pages that let
a visitor change the chairs: the still when `--out` is given, and every angle of `--turn`'s arc when `--turn` is. The
first set is rendered whole; the others only where the chairs can change the picture (rects.json has that rectangle for
each view), and cornerpack.py lays them into the first."""
import argparse
import json
import math
import os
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
ap.add_argument("--turn", default="", help="a folder: render the corner from an arc of angles instead, with and without the people")
ap.add_argument("--sets", default="", help="a folder: render every set of chairs instead, see above")
ap.add_argument("--states", default="pe", help="with --turn: p with the people, e without, pe both")
ap.add_argument("--angles", default="0:96:6", help="with --turn: first:last:step in degrees, 0 straight on, 90 along the bench")
opt, _ = ap.parse_known_args(sys.argv[1:])
Dn.PULL = opt.pull * IN
SEATS = []                                           # where the chairs went: x, y, yaw
OFF = 0.018
TREE, TOPBOX = [], []
CHAIRS = {}                                          # with --sets: the objects of each set of chairs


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


def arc():
    """The corner from an arc round the table: sets up one angle after the other and yields it. A wall the camera stands
    behind is hidden, and with it what stands against it: the tree goes with the window wall, the sideboard with the wall
    on the right."""
    cam, target, radius, height = scene.camera, Vector((1.36, -1.02, 0.62)), 3.45, 1.55
    cam.data.lens, cam.data.dof.use_dof = 31, False
    walls = {"right": [o for o in scene.objects if o.name in ("right wall", "base right")],
             "left": [o for o in scene.objects if o.name.startswith(("lw ", "win ")) or o.name == "base left"],
             "front": [o for o in scene.objects if o.name == "front wall"]}
    def low(o):                                      # the drawing over the bench belongs to the sideboard's slot too, but it stays
        return o.type != "MESH" or sum((o.matrix_world @ Vector(c)).x for c in o.bound_box) / 8 > 2.0
    goes = {"right": [o for o in scene.objects if o.get("slot") == "sideboard" and low(o)], "left": TREE}
    for o in scene.objects:
        if o.get("hide_with") in walls:
            walls[o["hide_with"]].append(o)
    first, last, step = (int(v) for v in opt.angles.split(":"))
    scene.render.use_persistent_data = True
    for a in range(first, last + 1, step):
        cam.location = (target.x + radius * math.sin(R(a)), target.y - radius * math.cos(R(a)), height)
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        behind = {"right": cam.location.x > S.ROOM_W - 0.2, "left": cam.location.x < 0.2, "front": cam.location.y < -S.ROOM_D + 0.2}
        for k, objs in walls.items():
            for o in objs:
                o.visible_camera = not behind[k]
        for k, objs in goes.items():                 # out of the room altogether, or it would leave a black shadow where it stood
            for o in objs:
                o.hide_render = behind[k]
        bpy.context.view_layer.update()
        yield a


def turn():
    """Every angle twice: p for with the people and their plates, e for empty."""
    folk = [o for o in scene.objects if o.name.startswith(("man ", "woman ", "plate"))]
    os.makedirs(opt.turn, exist_ok=True)
    for a in arc():
        for state in opt.states:
            dest = os.path.join(opt.turn, "%s%03d.jpg" % (state, a))
            if os.path.exists(dest):
                continue
            for o in folk:
                o.hide_render = state == "e"
            S.render_to(dest, S.args.orbit_width, S.args.orbit_samples, "JPEG")
            print("view", a, state, flush=True)


def patch(objs, width, height):
    """The part of the picture, in pixels (left, top, right, bottom), that the objects can change: where they are, and the
    floor within a foot or so of them, for their shadows."""
    from bpy_extras.object_utils import world_to_camera_view
    xs, ys = [], []
    for o in objs:
        if o.type != "MESH":
            continue
        box = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo, hi = ([f(p[i] for p in box) for i in range(3)] for f in (min, max))
        for m, zs in ((0.05, (lo[2] - 0.05, hi[2] + 0.05)), (0.38, (0.0,))):
            for x in (lo[0] - m, hi[0] + m):
                for y in (lo[1] - m, hi[1] + m):
                    for z in zs:
                        v = world_to_camera_view(scene, scene.camera, Vector((x, y, max(0.0, z))))
                        if v.z > 0.25:
                            xs.append(v.x * width)
                            ys.append((1 - v.y) * height)
                        else:                        # the floor runs out under the camera
                            ys.append(height)
    return [max(0, int(min(xs)) - 8), max(0, int(min(ys)) - 8), min(width, int(max(xs)) + 9), min(height, int(max(ys)) + 9)]


def sets():
    """Every set of chairs, see the top of the file."""
    S.render_setup()
    os.makedirs(opt.sets, exist_ok=True)
    path = os.path.join(opt.sets, "rects.json")
    rects = json.load(open(path)) if os.path.exists(path) else {}

    def view(name, width, samples, whole):
        height, rd = int(width * 10 / 16), scene.render
        bpy.context.view_layer.update()              # or the camera is still where it was made
        boxes = [patch(objs, width, height) for objs in CHAIRS.values()]
        if os.path.exists(path):                     # another run may be filling the same folder
            with open(path) as f:
                rects.update(json.load(f))
        # A patch that pictures were rendered with is kept: worked out again, it can come out a few pixels taller.
        x0, y0, x1, y1 = rects.setdefault(name, [f(b[i] for b in boxes) for i, f in enumerate((min, min, max, max))])
        for c in CHAIRS:
            dest = os.path.join(opt.sets, "%s-%d.png" % (name, c))
            if os.path.exists(dest) or (c == 1 and not whole):
                continue
            for k, objs in CHAIRS.items():
                for o in objs:
                    o.hide_render = k != c
            if c > 1:
                q = 0.25                             # a quarter pixel in, so rounding cannot move an edge
                rd.use_border = rd.use_crop_to_border = True
                rd.border_min_x, rd.border_max_x = (x0 + q) / width, (x1 + q) / width
                rd.border_min_y, rd.border_max_y = (height - y1 + q) / height, (height - y0 + q) / height
            S.render_to(dest, width, samples)
            rd.use_border = rd.use_crop_to_border = False
            print("set", name, c, flush=True)
        with open(path, "w") as f:
            json.dump(rects, f)

    if S.args.out:
        view("still", S.args.width, S.args.samples, True)
    if opt.turn:                                     # the first set's whole views are turn()'s e000.jpg and so on
        for a in arc():
            view("v%03d" % a, S.args.orbit_width, S.args.orbit_samples, False)


def reach():
    """How far the set stands out from the wall behind the bench, for the plan: edges in inches from the two walls."""
    def box_of(names):
        pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(names) for c in o.bound_box]
        return [round(v / IN, 1) for v in (min(p.x for p in pts), max(p.x for p in pts), -max(p.y for p in pts), -min(p.y for p in pts))] if pts else None
    print("plan: top", [round(v / IN, 1) for v in TOPBOX], "chairs", [[round(x / IN, 1), round(-y / IN, 1), round(math.degrees(w), 1)] for x, y, w in SEATS], "chair box", box_of("piper"))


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
    if opt.sets:
        for k in range(1, 7):
            had, seats = set(bpy.data.objects), SEATS[:]
            if k == 1:
                CHAIRS[1] = [o for o in had if o.get("slot") == "chairs" or o.name.startswith("piper")]
            else:
                P.put = lambda root, x, y, yaw=0.0, z=0.0: (seats.append((x, y, yaw)), put(root, x, y, yaw, z))[1]
                seats.clear()
                chairs0(t, k, tw, td)
                P.put = put
                CHAIRS[k] = [o for o in bpy.data.objects if o not in had]
            bpy.context.view_layer.update()
            pts = [o.matrix_world @ Vector(q) for o in CHAIRS[k] if o.type == "MESH" for q in o.bound_box]
            print("chairs %d:" % k, [[round(x / IN, 1), round(-y / IN, 1), round(math.degrees(w), 1)] for x, y, w in seats],
                  "reach", round(max(p.x for p in pts) / IN, 1), round(-min(p.y for p in pts) / IN, 1))
    TOPBOX[:] = [Dn.TX - tw / 2, Dn.TX + tw / 2, -Dn.TY - td / 2, -Dn.TY + td / 2]
    reach()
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


def tree():
    had = set(bpy.data.objects)
    tree0()
    TREE.extend(o for o in bpy.data.objects if o not in had)


tree0, Dn.tree = Dn.tree, tree
Dn.chairs, S.camera = chairs, camera
if opt.sets:
    S.finish_and_render = sets
elif opt.turn:
    S.args.orbit_dir, S.orbit = opt.turn, turn
if __name__ == "__main__":
    Dn.main()
