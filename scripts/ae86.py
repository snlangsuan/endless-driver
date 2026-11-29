# A car met on the mountain passes (engine/src/ae86.js; not one the player drives), from "1985 Toyota Sprinter Trueno AE86 Project D" by
# Ddiaz Design (CC BY-NC-SA 4.0 - non-commercial, share-alike: see CREDITS.md) -> engine/assets/ae86.bin.
# Run: python3 scripts/ae86.py ~/Downloads/1985_toyota_sprinter_trueno_ae86_project_d.glb engine/assets/ae86.bin   (needs numpy and Pillow)
# As scripts/gr86.py (the format in scripts/pcr2.py). The body is class 0, the paint, its two tones from its own map - with no lettering and no badges: the writing on the doors and the maker's names on the tail are painted out. The cabin
# is left out (the game's glass is not seen through). The model is in centimetres-ish units, its nose toward +z: brought to 4.2 m long.
import sys
import numpy as np
from pcr2 import GLB, gather, hubs, records, write

src, out = sys.argv[1], sys.argv[2]
glb = GLB(src)
# (the paint map and the trim map, with the writing and the makers' names painted out, before anything reads them: the lettering on the doors
# - a white field - and the band of names along the top of the trim's map - black)
_img = glb.image
def image(im):
    P = _img(im)
    if im in PATCH:
        from PIL import ImageDraw
        P = P.convert('RGB'); w, h = P.size; x0, y0, x1, y1, col = PATCH[im]; ImageDraw.Draw(P).rectangle([int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)], fill=col)
    return P
glb.image = image
def img_of(part):
    for M in glb.J['materials']:
        if part in M.get('name', '').lower(): return glb.J['textures'][M['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
PATCH = {img_of('carpaint'): (0.41, 0.80, 0.69, 0.885, (255, 255, 255)), img_of('details_ext'): (0.0, 0.0, 1.0, 0.37, (5, 5, 5))}
def klass(name, path):
    n = name.lower()
    if any(h in n for h in ('details_mat_021', 'details_int', 'details_add')): return None      # the cabin
    if 'carpaint' in n: return 20
    if 'details_ext' in n: return 21
    if 'carbon' in n: return 9
    if 'glass_' in n and 'mat_glass' in n: return 2
    if n == 'orange_glass' or n == 'yellow': return 7
    if n == 'phong3': return 6
    if 'lights' in n: return 12
    if 'tyre' in n: return 4
    if 'tire_' in n: return 3
    return 1
def wheel(path, name):
    n = name.lower()
    if 'tire_brake' in n: return 2
    return 1 if ('tire_' in n or 'tyre' in n) else 0
# (every part keeps its own map now - the two tones of the paint, the weave of the bonnet, the wheels, the tyres' walls, the trim - where
# before only the lamps did, the rest a colour to each vertex: the paint's edge ran in steps from vertex to vertex. Normal maps for the big
# parts only: each map is a 1024 x 1024 layer.)
NRM = ('carpaint', 'carbon', 'tyre', 'tire_hub', 'details_ext')
R = gather(glb, klass, wheel=wheel, notex=lambda name: False,
           second=lambda k, M: M.get('emissiveTexture', {}).get('index') if k == 12 else (M.get('normalTexture', {}).get('index') if any(q in M.get('name', '').lower() for q in NRM) else None))
V, N, C, K, WH, I, UV, LC, LN = (R[q] for q in ('V', 'N', 'C', 'K', 'WH', 'I', 'UV', 'LC', 'LN'))
V[:, 2] *= -1; N[:, 2] *= -1                      # (gather turns a model whose nose is toward -z: this one's is toward +z)
sc = 4.2 / (V[:, 2].max() - V[:, 2].min()); V *= sc
K[K == 20] = 0; K[K == 21] = 1
HUB = hubs(V, WH)
# The head lamps: they lie folded down in the nose, each a pod - lid, housing, lamp and lens, modelled whole - and come up when the lights go on.
# Each pod is part 11 (not a wheel: vsPc turns it up about its hinge, the lid's rear edge - POD below is what that reckons with): every
# triangle that lies wholly inside the pod's box. A triangle of the body that only touches the box keeps to the body - it gets copies of its
# corners there, or it would be drawn out like a skin when the pod rises. The lens, window glass in the model, is a head lamp's (class 5).
POD = dict(x0=0.367, x1=0.626, z0=1.785, z1=2.01, y0=0.43)      # (half the car: the other pod is its mirror; hinge at y 0.693, z 1.785, and 61 degrees up: vertex.wgsl)
inr = (np.abs(V[:, 0]) > POD['x0']) & (np.abs(V[:, 0]) < POD['x1']) & (V[:, 2] > POD['z0']) & (V[:, 2] < POD['z1']) & (V[:, 1] > POD['y0'])
al = inr[I].all(1); pod = np.zeros(len(V), bool); pod[np.unique(I[al])] = True
rows = np.where(pod[I].any(1) & ~al)[0]; add = np.unique(I[rows][pod[I[rows]]]); remap = {int(v): len(V) + n for n, v in enumerate(add)}
for r in rows:
    for c in range(3):
        if pod[I[r, c]]: I[r, c] = remap[int(I[r, c])]
V = np.r_[V, V[add]]; N = np.r_[N, N[add]]; C = np.r_[C, C[add]]; K = np.r_[K, K[add]]; WH = np.r_[WH, WH[add]]; UV = np.r_[UV, UV[add]]; LC = np.r_[LC, LC[add]]; LN = np.r_[LN, LN[add]]
pod = np.r_[pod, np.zeros(len(add), bool)]; WH[pod] = 11; K[pod & (K == 2)] = 5
print('head lamp pods: verts', int(pod.sum()), 'triangles', int(al.sum()), 'body corners copied', len(add))
print('verts', len(V), 'tris', len(I), 'size', (V.max(0) - V.min(0)).round(3), 'hubs', np.round(HUB, 3).tolist(), 'classes', {int(k): int((K == k).sum()) for k in np.unique(K)}, 'wheels', {int(k): int((WH == k).sum()) for k in np.unique(WH)})
write(out, glb, R['LAYER'], records(V, N, C, K, WH, LC, LN, UV), I, HUB)
