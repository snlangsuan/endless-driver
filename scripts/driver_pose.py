# Blender: the standing figure given a skeleton, seated at the MX-5's wheel, and written out as arrays in the car's measure
# (x to the left, y up from the ground under the tyres, z ahead, metres).
# The MX-5's driver, first step: "Male Rover1_02 wuthering waves" by ilyakardailskiy (CC BY 4.0, see CREDITS.md) -> a folder of arrays and images
# for scripts/driver.py. The model comes standing, arms out, with no skeleton; its two long plaits and the face's spare overlays are left out.
# Run: /Applications/Blender.app/Contents/MacOS/Blender -b -P scripts/driver_pose.py -- ~/Downloads/male_rover1_02_wuthering_waves.glb /tmp/driver
# then: python3 scripts/driver.py /tmp/driver engine/assets/driver.bin   (needs numpy and Pillow)
import bpy, sys, math, os, json
import numpy as np
from mathutils import Vector, Matrix, kdtree

argv = sys.argv[sys.argv.index('--') + 1:]; src, outdir = argv[0], argv[1]; os.makedirs(outdir, exist_ok=True)
CFG = json.loads(argv[2]) if len(argv) > 2 else {}
HEIGHT = CFG.get('height', 1.68)
# the seat, in the car's measure (read off sections of assets/mx5.bin): where the hip joints' middle goes, the wheel's rim, the pedals
SEAT_X = -0.36; HIP = Vector(CFG.get('hip', (SEAT_X, 0.385, -0.34))); RECLINE = math.radians(CFG.get('recline', 18))
WHEEL_C = Vector((SEAT_X, 0.765, 0.02)); WHEEL_R = 0.165
car2b = lambda p: Vector((p[0], -p[2], p[1])); b2car = lambda p: Vector((p[0], p[2], -p[1]))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
objs = [o for o in sc.objects if o.type == 'MESH']
keep = []
for o in objs:
    me = o.data; me.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    mat = me.materials[0] if me.materials else None
    tex = bool(mat and mat.node_tree and any(n.type == 'TEX_IMAGE' and n.image for n in mat.node_tree.nodes))
    ymax = max(v.co.y for v in me.vertices)
    # left out: the two long plaits that hang far out behind (they would go through the seat's back), and the face's spare overlays -
    # other eyes, a blush, a star - which have no texture of their own
    if ymax > 0.5 or not (tex or (mat and mat.name.startswith('bai2'))): print('drop', o.name.encode('ascii', 'replace').decode(), mat.name if mat else None); continue
    keep.append(o)
for o in objs:
    if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
for o in list(sc.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in keep: o.select_set(True)
bpy.context.view_layer.objects.active = keep[0]; bpy.ops.object.join(); body = bpy.context.view_layer.objects.active; me = body.data
co = np.array([v.co[:] for v in me.vertices]); zmin, zmax = co[:, 2].min(), co[:, 2].max(); s = HEIGHT / (zmax - zmin)
me.transform(Matrix.Translation((0, 0, -zmin * s)) @ Matrix.Scale(s, 4)); me.update()
co = np.array([v.co[:] for v in me.vertices]); H = co[:, 2].max(); print('verts', len(co), 'height', round(H, 3), 'x', co[:, 0].min().round(3), co[:, 0].max().round(3), 'y', co[:, 1].min().round(3), co[:, 1].max().round(3))

# ---- landmarks, from the figure's own shape
def sl(z, dz=0.02, xlo=0.015, xhi=0.3):
    m = (abs(co[:, 2] - z) < dz) & (co[:, 0] > xlo) & (co[:, 0] < xhi); q = co[m]; return q
def mid(q): return np.array([(q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2])
zh, zk, za = 0.53 * H, 0.285 * H, 0.06 * H
qk = sl(zk); qa = sl(za, 0.015); qt = sl(0.44 * H)
knee = mid(qk); ank = mid(qa[qa[:, 1] > np.median(qa[:, 1]) - 0.03]); th = mid(qt)
hipx = th[0] * 0.92; hipy = th[1]
tor = lambda z: (lambda q: (q[:, 1].min() + q[:, 1].max()) / 2)(co[(abs(co[:, 2] - z) < 0.02) & (abs(co[:, 0]) < 0.12)])
# the arm: a line through its vertices (x beyond the trunk)
am = (co[:, 0] > 0.24) & (co[:, 2] > 0.5 * H); A = co[am]; ax = A[:, 0]
pz = np.polyfit(ax, A[:, 2], 1); py = np.polyfit(ax, A[:, 1], 1); xs = 0.105 * H * 0.9; xt = ax.max()
arm = lambda x: Vector((x, np.polyval(py, x), np.polyval(pz, x)))
sh = arm(xs); tip = arm(xt); el = sh.lerp(tip, CFG.get('elbow', 0.44)); wr = sh.lerp(tip, CFG.get('wrist', 0.78))
J = {'hips': Vector((0, hipy, zh)), 'spine': Vector((0, tor(0.62 * H), 0.62 * H)), 'chest': Vector((0, tor(0.74 * H), 0.74 * H)), 'neck': Vector((0, tor(0.855 * H), 0.855 * H)),
     'head': Vector((0, tor(0.89 * H), 0.89 * H)), 'top': Vector((0, tor(0.89 * H), H)),
     'thigh': Vector((hipx, hipy, zh)), 'knee': Vector((knee[0], knee[1], zk)), 'ankle': Vector((ank[0], ank[1], za)), 'toe': Vector((ank[0], ank[1] - 0.16, 0.02)),
     'shoulder': sh, 'elbow': el, 'wrist': wr, 'tip': tip}
for k, v in J.items(): print(k, [round(c, 3) for c in v])

# ---- the skeleton
arm_d = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', arm_d); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
def bone(name, a, b, parent=None):
    e = arm_d.edit_bones.new(name); e.head = a; e.tail = b; e.roll = 0
    if parent: e.parent = arm_d.edit_bones[parent]
    return e
mir = lambda v: Vector((-v.x, v.y, v.z))
bone('hips', J['hips'], J['spine']); bone('spine', J['spine'], J['chest'], 'hips'); bone('chest', J['chest'], J['neck'], 'spine'); bone('neck', J['neck'], J['head'], 'chest'); bone('head', J['head'], J['top'], 'neck')
for sd, f in (('L', lambda v: v), ('R', mir)):
    bone('thigh.' + sd, f(J['thigh']), f(J['knee']), 'hips'); bone('shin.' + sd, f(J['knee']), f(J['ankle']), 'thigh.' + sd); bone('foot.' + sd, f(J['ankle']), f(J['toe']), 'shin.' + sd)
    bone('clav.' + sd, Vector((f(J['shoulder']).x * 0.25, J['shoulder'].y, J['shoulder'].z)), f(J['shoulder']), 'chest')
    bone('upper.' + sd, f(J['shoulder']), f(J['elbow']), 'clav.' + sd); bone('fore.' + sd, f(J['elbow']), f(J['wrist']), 'upper.' + sd); bone('hand.' + sd, f(J['wrist']), f(J['tip']), 'fore.' + sd)
bpy.ops.object.mode_set(mode='OBJECT')
# The weights, made here (the bone heat finds no answer on a figure of so many separate pieces): each vertex goes with the bones it lies
# nearest - by its distance to each bone's line, steeply, the nearest three - and then the weights are evened out along the mesh's own
# edges so that a joint bends over a hand's breadth, not at a line. The head and all on it go with the head alone; a side's limbs take
# nothing from the other side's.
names = [b.name for b in arm_d.bones]; ni = {n: i for i, n in enumerate(names)}; NV = len(me.vertices)
def segd(a, b):
    a = np.array(a); b = np.array(b); ab = b - a; t = np.clip(((co - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(co - (a + t[:, None] * ab), axis=1)
D = np.stack([segd(b.head_local, b.tail_local) for b in arm_d.bones], 1)
D[:, [ni['clav.L'], ni['clav.R']]] = 9
for sd, sgn in (('L', 1), ('R', -1)):
    other = [ni[n] for n in names if n.endswith('.R' if sd == 'L' else '.L')]; m = co[:, 0] * sgn > 0.0; D[np.ix_(m, other)] = 9
# (the arms hang near the trunk's side: what is the trunk's - within its width, below the armpit - is not given to an arm)
trunk = (abs(co[:, 0]) < J['shoulder'].x * 0.93) & (co[:, 2] < J['shoulder'].z - 0.05)
for n in names:
    if n.split('.')[0] in ('upper', 'fore', 'hand'): D[trunk, ni[n]] = 9
# (and the legs' are not the hands', which hang beside the thighs)
legs = (abs(co[:, 0]) < 0.2) & (co[:, 2] < J['hips'].z)
for n in names:
    if n.split('.')[0] in ('fore', 'hand'): D[legs, ni[n]] = 9
armm = abs(co[:, 0]) > 0.24
for n in names:
    if n.split('.')[0] in ('thigh', 'shin', 'foot', 'hips', 'spine'): D[armm & (co[:, 2] > 0.5 * H), ni[n]] = 9
Wt = 1 / (D ** 2 + 1e-5) ** 2; srt = np.sort(Wt, 1)[:, -3][:, None]; Wt[Wt < srt] = 0; Wt /= Wt.sum(1, keepdims=True)
E = np.array([e.vertices[:] for e in me.edges])
# (pieces that only touch - a strap on a thigh, a cuff on an arm - have no edges to what is under them: so points that share a place are
# evened as one, by joining each vertex to its nearest few in space as well)
kd = kdtree.KDTree(NV)
for i in range(NV): kd.insert(co[i], i)
kd.balance(); XE = []
for i in range(NV):
    for _, j, d in kd.find_n(co[i], 5):
        if j != i and d < 0.02: XE.append((i, j))
E = np.concatenate([E, np.array(XE)]) if XE else E
for it in range(CFG.get('smooth', 6)):
    acc = Wt.copy(); cnt = np.ones(NV)
    np.add.at(acc, E[:, 0], Wt[E[:, 1]]); np.add.at(acc, E[:, 1], Wt[E[:, 0]]); np.add.at(cnt, E[:, 0], 1); np.add.at(cnt, E[:, 1], 1); Wt = acc / cnt[:, None]
headz = J['neck'].z + 0.035; hm = co[:, 2] > headz; Wt[hm] = 0; Wt[hm, ni['head']] = 1
Wt /= Wt.sum(1, keepdims=True)

# ---- the pose: each bone's turn from rest (about its own head), parents first
REST = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm_d.bones}; PAR = {b.name: (b.parent.name if b.parent else None) for b in arm_d.bones}
ROT = {}; POS = {}
def world_rot(n): return ROT[n]
def place(n, rot, head=None):      # rot: the bone's whole turn in the world; head: where its head is (else where its parent carries it)
    p = PAR[n]
    if head is None: head = POS[p] + ROT[p] @ (REST[n][0] - REST[p][0])
    ROT[n] = rot; POS[n] = head
def aim(n, d, base=None):          # the least turn that lays the bone along d (from its parent's turn, or base)
    p = PAR[n]; R0 = base if base is not None else (ROT[p] if p else Matrix.Identity(3)); cur = R0 @ (REST[n][1] - REST[n][0]).normalized()
    q = cur.rotation_difference(Vector(d).normalized()).to_matrix(); return q @ R0
fwd = Vector((0, -1, 0)); up = Vector((0, 0, 1))
Rb = Matrix.Rotation(-RECLINE, 3, 'X')       # leaning back: the top toward +y (the figure faces -y)
FLEX = CFG.get('flex', (5, 6, 6))
place('hips', Rb, car2b(HIP)); place('spine', Matrix.Rotation(math.radians(FLEX[0]), 3, 'X') @ Rb); place('chest', Matrix.Rotation(math.radians(FLEX[1]), 3, 'X') @ ROT['spine'])
place('neck', Matrix.Rotation(math.radians(FLEX[2]), 3, 'X') @ ROT['chest']); place('head', Matrix.Rotation(math.radians(CFG.get('head', 3)), 3, 'X'))
print('head top (car)', [round(c, 3) for c in b2car(POS['head'] + ROT['head'] @ (J['top'] - J['head']))])
LEG = CFG.get('leg', {}); TH_UP = math.radians(LEG.get('up', 11)); SPLAY = math.radians(LEG.get('splay', 9))
ends = {}
for sd, sgn in (('L', 1), ('R', -1)):
    d = Vector((sgn * math.sin(SPLAY), -math.cos(TH_UP) * math.cos(SPLAY), math.sin(TH_UP)))
    place('thigh.' + sd, aim('thigh.' + sd, d, Matrix.Identity(3)))
    kn = POS['thigh.' + sd] + ROT['thigh.' + sd] @ (REST['shin.' + sd][0] - REST['thigh.' + sd][0])
    ak = car2b(Vector((SEAT_X + sgn * LEG.get('foot_x', 0.11), LEG.get('ankle_y', 0.365), LEG.get('ankle_z', 0.40))))
    # (the shin turned from the thigh's own turn, so that the knee bends as a knee does, not twisted)
    place('shin.' + sd, aim('shin.' + sd, ak - kn)); place('foot.' + sd, aim('foot.' + sd, Vector((0, -0.94, 0.34)), ROT['shin.' + sd]))
    ends['knee.' + sd] = b2car(kn)
    # the arm: the hand to the wheel's rim at a quarter to three, the elbow let down and a little out
    place('clav.' + sd, Matrix.Rotation(sgn * math.radians(CFG.get('protract', 14)), 3, 'Z') @ ROT['chest'])      # (the shoulder brought forward, as reaching for a wheel brings it)
    S = POS['clav.' + sd] + ROT['clav.' + sd] @ (REST['upper.' + sd][0] - REST['clav.' + sd][0])
    grip = car2b(WHEEL_C + Vector((sgn * WHEEL_R, 0.02, -0.01))); la = (REST['fore.' + sd][0] - REST['upper.' + sd][0]).length; lb = (REST['hand.' + sd][0] - REST['fore.' + sd][0]).length
    hl = (REST['hand.' + sd][1] - REST['hand.' + sd][0]).length; T = grip - fwd * (hl * 0.45)      # (the wrist short of the rim by the palm)
    u = T - S; dist = min(u.length, (la + lb) * 0.985); u.normalize(); pole = Vector((sgn * 0.45, 0.25, -1.0)); w = (pole - u * pole.dot(u)).normalized()
    xk = (la * la - lb * lb + dist * dist) / (2 * dist); hk = math.sqrt(max(la * la - xk * xk, 0)); E = S + u * xk + w * hk; Wp = S + u * dist
    place('upper.' + sd, aim('upper.' + sd, E - S)); place('fore.' + sd, aim('fore.' + sd, Wp - E)); place('hand.' + sd, aim('hand.' + sd, Vector((-sgn * 0.25, -1, 0.25))))
    ends['wrist.' + sd] = b2car(Wp); ends['reach.' + sd] = round((T - S).length / (la + lb), 3)
print('ends', {k: ([round(c, 3) for c in v] if hasattr(v, '__len__') else v) for k, v in ends.items()})

# ---- skinned, by hand (linear blend), so nothing depends on the modifier: each vertex and its normal
Mb = []
for n in names: R = np.array(ROT[n]); h0 = np.array(REST[n][0]); p1 = np.array(POS[n]); Mb.append((R, p1 - R @ h0))
P = np.zeros((NV, 3));
for i, (R, t) in enumerate(Mb): P += Wt[:, i:i + 1] * (co @ R.T + t)
me.calc_loop_triangles()
cn = np.array([c.vector[:] for c in me.corner_normals]) if hasattr(me, 'corner_normals') else np.array([l.normal[:] for l in me.loops])
lv = np.array([l.vertex_index for l in me.loops]); uvl = np.array([d.uv[:] for d in me.uv_layers.active.data])
Nn = np.zeros((len(lv), 3))
for i, (R, t) in enumerate(Mb): Nn += Wt[lv, i:i + 1] * (cn @ R.T)
Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
tris = np.array([t.loops[:] for t in me.loop_triangles]); tmat = np.array([t.material_index for t in me.loop_triangles])
# the materials' images, saved beside
imgs = []; mimg = []
for m in me.materials:
    im = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None) if m and m.node_tree else None
    if im is None: mimg.append(-1); continue
    if im not in imgs:
        imgs.append(im); im.file_format = 'PNG'; im.filepath_raw = os.path.join(outdir, f'img{len(imgs) - 1}.png'); im.save()
    mimg.append(imgs.index(im))
base = [list(m.diffuse_color[:3]) if m else [0.8, 0.8, 0.8] for m in me.materials]
for i, m in enumerate(me.materials):
    bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.node_tree else None
    if bs: base[i] = list(bs.inputs['Base Color'].default_value[:3])
Pl = P[lv]; car = np.c_[Pl[:, 0], Pl[:, 2], -Pl[:, 1]]; carn = np.c_[Nn[:, 0], Nn[:, 2], -Nn[:, 1]]
np.savez(os.path.join(outdir, 'posed.npz'), p=car, n=carn, uv=uvl, tris=tris, tmat=tmat, mimg=np.array(mimg), base=np.array(base), lv=lv)
print('posed', car.min(0).round(3), car.max(0).round(3), 'tris', len(tris), 'images', len(imgs), 'mats', [(m.name[:24], mimg[i]) for i, m in enumerate(me.materials)])

# ---- a look at it: the posed figure from the side, the front and above
for i, v in enumerate(me.vertices): v.co = P[i]
me.update(); body.parent = None
for m in list(body.modifiers): body.modifiers.remove(m)
bpy.data.objects.remove(rig, do_unlink=True)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'; sc.render.resolution_x = 800; sc.render.resolution_y = 800
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.5; cam.data.clip_end = 50
ctr = car2b(Vector((SEAT_X, 0.72, -0.15)))
for name, d in [('side', (-1, 0, 0)), ('side2', (1, 0, 0)), ('front', (0, -1, 0.15)), ('top', (0, -0.2, 1)), ('q', (-0.8, -1, 0.5))]:
    dv = Vector(d).normalized(); cam.location = ctr + dv * 5; cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, 'pose_' + name + '.png'); bpy.ops.render.render(write_still=True)
