"""Build an average-sized, clothed, seated person with MPFB (MakeHuman for Blender) and save the finished meshes to a .blend
for scene_seated.py.

    BLENDER_USER_RESOURCES=$PWD/bl python person.py man out/man.blend [--set ankle_y=-0.46 ...]

Run it from a work folder that holds the add-on and its clothes, neither of which is in this repository:
  bl/extensions/user_default/mpfb               the MPFB extension, from extensions.blender.org (GPL)
  bl/extensions/.user/user_default/mpfb/data    the CC0 packs makehuman_system_assets, shirts01 and pants01

Local axes: the face of the backrest is y = 0, the person looks along -y, the floor is z = 0. Heights are the US means for
adults (CDC: men 68.9 in, women 63.5 in). The seated sizes were checked against the means of the people in the Army's
ANSUR II survey within 1 in and 12 lb of the CDC mean height and weight: back to knee 24.4 in for men and 23.7 in for
women, where these figures come to 24.0 and 23.4. They are about 2 in deeper at the belly than the survey's 10.5 and 10.1."""
import bpy, sys, os, json, math, time, addon_utils
from mathutils import Vector, Matrix
t0 = time.time()
# sliders: MPFB's height and weight; seat: its height in inches; ankle_y, hands: where the ankles and wrists go, in metres
PEOPLE = {
    'man': dict(name='man',
             sex='m',
             sliders=[0.532, 1.2],
             deep=0,
             skin='middleage_caucasian_male',
             hair='short02',
             clothes=['male_casualsuit01', 'shoes01'],
             seat=19,
             ankle_y=-0.44,
             lean=5,
             nod=10,
             hands={'l': [0.17, -0.534, 0.8], 'r': [-0.17, -0.534, 0.8]}),
    'woman': dict(name='woman',
             sex='f',
             sliders=[0.38, 1.2],
             deep=0,
             targets={'legs/upperlegs-height-incr': 1.0},
             skin='middleage_asian_female',
             hair='ponytail01',
             clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'shoes04'],
             puff={'toigo_fisherman_sweater': 0.016, 'toigo_wool_pants': 0.006},
             tint={'toigo_fisherman_sweater': [[214, 204, 184], 0.0, 0.12]},
             seat=17.8,
             sink=0.0,
             ankle_y=-0.47,
             lean=4,
             nod=10,
             hands={'l': [0.16, -0.55, 0.8], 'r': [-0.16, -0.55, 0.8]}),
}
A = dict(PEOPLE[sys.argv[1]], out=os.path.splitext(sys.argv[2])[0])
for kv in sys.argv[4:] if '--set' in sys.argv else []:
    k, v = kv.split('=', 1)
    A[k] = json.loads(v)
IN = 0.0254
bpy.ops.wm.read_factory_settings(use_empty=True)
M = 'bl_ext.user_default.mpfb'
addon_utils.enable(M, default_set=True)
import importlib
sv = lambda n: importlib.import_module(M + '.services.' + n)
H, T, O = sv('humanservice').HumanService, sv('targetservice').TargetService, sv('objectservice').ObjectService
DATA = os.path.abspath('bl/extensions/.user/user_default/mpfb/data')
fem = A['sex'] == 'f'


def macro(height, weight):
    d = T.get_default_macro_info_dict()
    d.update(gender=0.0 if fem else 1.0, age=A.get('age', 0.62), muscle=0.5, weight=weight, height=height, proportions=0.5, cupsize=0.45)
    return d


def body_stats(o):
    """Height (m) and volume (m3) of the skin alone."""
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg); me = e.to_mesh()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    z = [v.co.z for v in bm.verts]; lo, ht = min(z), max(z) - min(z)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, lo + 0.605 * ht), plane_no=(0, 0, 1))
    from mathutils.geometry import convex_hull_2d
    q = [Vector((g.co.x, g.co.y)) for g in r['geom_cut'] if isinstance(g, bmesh.types.BMVert) and abs(g.co.x) < 0.27]
    c = [q[i] for i in convex_hull_2d(q)]; waist = sum((c[i] - c[i - 1]).length for i in range(len(c))); bm.free(); e.to_mesh_clear()
    return ht, waist


def build(h, w):
    o = H.create_human(scale=0.1, macro_detail_dict=macro(h, min(w, 1.0)), detailed_helpers=True, extra_vertex_groups=True)
    more = max(0, w - 0.8) / 0.2                              # the weight slider stops short of the average waist: widen the trunk as well
    for n, k in (('measure-waist-circ-incr', 1.0), ('measure-hips-circ-incr', 0.35), ('measure-bust-circ-incr', 0.3), ('measure-underbust-circ-incr', 0.5), ('torso-scale-depth-incr', A.get('deep', 0.35))):
        if more: T.load_target(o, os.path.abspath('bl/extensions/user_default/mpfb/data/targets/torso/%s.target.gz' % n), weight=more * k * 0.5, name=n)
    for n, k in A.get('targets', {}).items(): T.load_target(o, os.path.abspath('bl/extensions/user_default/mpfb/data/targets/%s.target.gz' % n), weight=k, name=n.split('/')[-1])
    T.bake_targets(o)
    return o


o = build(*A['sliders'])
print('stature %.1f in, waist %.1f in' % tuple(x / IN for x in body_stats(o)))
rig = H.add_builtin_rig(o, 'game_engine')
H.set_character_skin(DATA + '/skins/%s/%s.mhmat' % (A['skin'], A['skin']), o, skin_type='MAKESKIN')
parts = [('eyes', 'high-poly/high-poly', 'Eyes'), ('eyebrows', 'eyebrow001/eyebrow001', 'Eyebrows'), ('eyelashes', 'eyelashes01/eyelashes01', 'Eyelashes'), ('hair', '%s/%s' % (A['hair'], A['hair']), 'Hair')]
parts += [('clothes', '%s/%s' % (c, c), 'Clothes') for c in A['clothes']]
worn = {}
for k, f, kind in parts:
    p = '%s/%s/%s.mhclo' % (DATA, k, f)
    if not os.path.exists(p):
        import glob; p = glob.glob(os.path.dirname(p) + '/*.mhclo')[0]
    worn[f.split('/')[0]] = H.add_mhclo_asset(p, o, asset_type=kind, subdiv_levels=0, material_type='MAKESKIN')
B, mw = rig.pose.bones, rig.matrix_world
up = bpy.context.view_layer.update
up()
head = lambda b: mw @ B[b].head
tail = lambda b: mw @ B[b].tail


def turn(b, axis, deg):
    """Turn bone b about a world axis through its head."""
    p = B[b]; W = mw @ p.matrix; c = W.translation.copy()
    p.matrix = mw.inverted() @ (Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-c) @ W); up()


def aim(b, kid, goal):
    """Swing bone b so that the head of its child `kid` points at goal."""
    a, c = head(kid) - head(b), goal - head(b); q = a.rotation_difference(c)
    p = B[b]; W = mw @ p.matrix; h0 = W.translation.copy()
    p.matrix = mw.inverted() @ (Matrix.Translation(h0) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h0) @ W); up()


def limb(a, b, c, goal, pole):
    """Two-bone reach: the head of c goes to goal and the joint between bends towards pole."""
    p0, l1, l2 = head(a), (head(b) - head(a)).length, (head(c) - head(b)).length
    d = goal - p0; L = min(d.length, (l1 + l2) * 0.999); u = d.normalized()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); y = math.sqrt(max(0, l1 * l1 - x * x))
    n = (pole - u * pole.dot(u)).normalized()
    aim(a, b, p0 + u * x + n * y); aim(b, c, p0 + u * L)


def verts(obj, group=None):
    e = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); r = [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear(); return r


X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
foot_up = {s: head('foot_' + s).z for s in 'lr'}                # the ankle's height standing in these shoes
low = min(v.z for n, ob in worn.items() if 'shoe' in n for v in verts(ob)) if any('shoe' in n for n in worn) else 0
for s in 'lr': foot_up[s] -= low
feet = {s: B['foot_' + s].matrix.to_quaternion() for s in 'lr'}
lean = A.get('lean', 4)                                          # degrees the trunk leans forward of upright
turn('spine_01', X, lean * 0.6); turn('spine_02', X, lean * 0.4)
turn('neck_01', X, A.get('nod', 8) * 0.5); turn('head', X, A.get('nod', 8) * 0.5)


def legs():
    for s, k in (('l', 1), ('r', -1)):
        hip = head('thigh_' + s)
        ankle = Vector((k * A.get('feet_x', 0.13), A['ankle_y'], foot_up[s]))
        limb('thigh_' + s, 'calf_' + s, 'foot_' + s, ankle, Vector((k * A.get('knees', 0.18), -1, 0.9)))
        q = B['foot_' + s]; W = mw @ q.matrix
        q.matrix = mw.inverted() @ (Matrix.Translation(W.translation) @ (Matrix.Rotation(math.radians(k * 8), 4, 'Z') @ (mw.to_quaternion() @ feet[s]).to_matrix().to_4x4())); up()


cloth = [ob for n, ob in worn.items() if n in A['clothes'] and 'shoe' not in n]
for it in range(4):                                              # settle on the seat, back against the backrest
    legs()
    V = [v for n, ob in worn.items() if ob in cloth and not any(q in n for q in ('sweater', 'shirt')) for v in verts(ob)]
    hz = head('thigh_l').z; hy = head('thigh_l').y
    seat = min(v.z for v in V if v.y > hy - 0.12 and abs(v.x) < 0.2 and v.z > hz - 0.25)
    back = max(v.y for v in V if abs(v.x) < 0.25)
    d = Vector((0, -A.get('off_back', 0.0) - back, A['seat'] * IN - A.get('sink', 0.9) * IN - seat))
    p = B['pelvis']; W = mw @ p.matrix; p.matrix = mw.inverted() @ (Matrix.Translation(d) @ W); up()
legs()
if 'hands' in A:
    for s, k in (('l', 1), ('r', -1)):
        h = Vector(A['hands'][s])
        limb('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, h, Vector((k * A.get('elbow_out', 0.75), 0.25, -1)))
        aim('hand_' + s, 'middle_01_' + s, h + Vector((-k * 0.35, -1, -0.06)))
        # palm down: roll the hand about its own axis until the knuckles are level
        ax = (head('middle_01_' + s) - head('hand_' + s)).normalized()
        kn = head('pinky_01_' + s) - head('index_01_' + s); kn -= ax * kn.dot(ax)
        want = X * k; want = want - ax * want.dot(ax)
        ang = math.degrees(math.atan2(ax.dot(kn.cross(want)), kn.dot(want)))
        turn('lowerarm_' + s, (head('hand_' + s) - head('lowerarm_' + s)).normalized(), ang * 0.5)
        kn = head('pinky_01_' + s) - head('index_01_' + s); ax = (head('middle_01_' + s) - head('hand_' + s)).normalized(); kn -= ax * kn.dot(ax); want = X * k; want = want - ax * want.dot(ax)
        turn('hand_' + s, ax, math.degrees(math.atan2(ax.dot(kn.cross(want)), kn.dot(want))))
        side = (head('pinky_01_' + s) - head('index_01_' + s)).normalized() * k
        for f in ('index', 'middle', 'ring', 'pinky'):
            for j, g in (('01', 14), ('02', 20), ('03', 12)): turn('%s_%s_%s' % (f, j, s), side, g)
# ---- measure
hid = [q for q in o.modifiers if q.type == 'MASK' and q.name != 'Hide helpers' and q.show_viewport]
for q in hid: q.show_viewport = False
SK = [v for v in verts(o) if abs(v.x) < 0.10 and A['seat'] * IN + 0.13 < v.z < A['seat'] * IN + 0.26]
Yt = [v.y for v in SK if v.y > head('thigh_l').y - 0.24]
for q in hid: q.show_viewport = True
print('ABDOMEN skin depth %.1f in' % ((max(Yt) - min(Yt)) / IN))
V = [v for ob in cloth for v in verts(ob)]; S_ = [v for n, ob in worn.items() if 'shoe' in n for v in verts(ob)]; P = verts(o)
kz = head('calf_l').z
knee = min(v.y for v in V if v.z > kz - 0.10); top = max(v.z for v in V if v.y < head('calf_l').y + 0.05)
belly = min(v.y for v in V if abs(v.x) < 0.12 and A['seat'] * IN + 0.10 < v.z < A['seat'] * IN + 0.30 and v.y > head('thigh_l').y - 0.30)
R_ = dict(knee_from_back=-knee / IN, knee_top=top / IN, belly_from_back=-belly / IN, toe_from_back=-min(v.y for v in S_) / IN, heel_from_back=-max(v.y for v in S_) / IN, sole=min(v.z for v in S_) / IN,
          crown=max(v.z for v in P) / IN, sitting_height=(max(v.z for v in P) / IN - A['seat'] + A.get('sink', 0.9)), shoulder_w=(max(v.x for v in V if v.z > 1.0) - min(v.x for v in V if v.z > 1.0)) / IN)
print('MEASURED', json.dumps({k: round(v, 1) for k, v in R_.items()}))
json.dump(R_, open(A['out'] + '.json', 'w'))
# ---- freeze the meshes
neck = head('neck_01'); wr = {k: head('hand_' + k) for k in 'lr'}; el = {k: head('lowerarm_' + k) for k in 'lr'}


def shows(v):
    if v.z > neck.z + 0.015 or (v - neck).length < A.get('collar', 0.115): return True
    for k in 'lr':
        u = (wr[k] - el[k]).normalized(); d = (v - wr[k]).dot(u)
        if d > -A.get('bare', 0.035) and (v - wr[k] - u * d).length < 0.12 and v.z > A['seat'] * IN + 0.1: return True
    return False


dg = bpy.context.evaluated_depsgraph_get(); keep = []
for ob in [o] + list(worn.values()):
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(ob.matrix_world)
    if ob is o and A['sex'] == 'f':
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not shows(v.co)], context='VERTS'); bm.to_mesh(me); bm.free()
    part = ob.name.split('.')[-1]
    if part in A.get('puff', {}):                                # let a garment stand off the one under it
        nn = [v.normal.copy() for v in me.vertices]
        for v, q in zip(me.vertices, nn): v.co += q * A['puff'][part]
    if part in A.get('tint', {}):                                # a plain colour that keeps the weave's light and dark
        for mt in me.materials:
            pb = next(x for x in mt.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); L = mt.node_tree.links
            src = pb.inputs['Base Color'].links[0].from_socket if pb.inputs['Base Color'].links else None
            bw, mx = mt.node_tree.nodes.new('ShaderNodeRGBToBW'), mt.node_tree.nodes.new('ShaderNodeMapRange')
            col, lo, hi = A['tint'][part]
            mul = mt.node_tree.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; mul.inputs[0].default_value = [((c / 255 + 0.055) / 1.055) ** 2.4 for c in col]
            mx.inputs['From Min'].default_value, mx.inputs['From Max'].default_value, mx.inputs['To Min'].default_value, mx.inputs['To Max'].default_value = lo, hi, 0.55, 1.1
            if src: L.new(src, bw.inputs[0]); L.new(bw.outputs[0], mx.inputs[0]); L.new(mx.outputs[0], mul.inputs['Scale']); L.new(mul.outputs[0], pb.inputs['Base Color'])
    n = bpy.data.objects.new(A['name'] + ' ' + ob.name.split('.')[-1], me); keep.append(n)
bpy.ops.file.pack_all()
bpy.data.libraries.write(A['out'] + '.blend', set(keep), fake_user=True)
print('saved', [k.name for k in keep], '%.0fs' % (time.time() - t0))
