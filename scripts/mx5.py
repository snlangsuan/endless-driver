# The player's car from "2015 Mazda MX-5" by Ddiaz Design (CC BY-NC-SA 4.0, see CREDITS.md) -> engine/assets/mx5.bin.
# Run: python3 scripts/mx5.py ~/Downloads/2015_mazda_mx-5.glb engine/assets/mx5.bin   (needs numpy and Pillow)
# In the game's car measure: x to the left, y up from the ground under the tyres, z ahead, metres; mirrored to right-hand drive. The maker's
# emblem is left out - on the nose, on the boot lid, on the wheels' caps and on the steering wheel - and the other badges kept: the car's name
# and the engine's plate on the rear bumper. Each vertex gets its colour from its material's texture (or plain colour), and a material class
# the shader lights it by:
# 0 body paint, 1 plain (its own colour, matte), 2 window glass, 3 metal, 4 tyre, 5 headlamp, 6 tail lamp, 7 indicator, 8 cabin, 9 black gloss,
# 10 the exhaust's tips (dark, sooty metal), 11 the black print round the windscreen's edge and behind the mirror (the frit), 13 a clear lamp
# lens not lit (the reversing lamps), 14 a red one not lit (the reflectors), 16 a badge (its colour and its cut-out shape from its texture),
# 17 the inside of a headlamp or a tail lamp - the projector, the reflectors, the bulbs, the tail lamp's red ring, as the model paints them -
# seen as through its lens, which is left out (the game's glass is not see-through: over the lamp it hid all of that, and the lamp was one
# blank lens); its bright parts glow with the lights - white at the front, red at the back, and brighter braking.
# The model's own textures go with it - the colour maps of the underbody and grille, the lamps' insides, the cabin, the brakes, the tyres and
# the badges, and the normal maps that go with them - each made 1024 x 1024 and stored as a JPEG (PNG where it has a cut-out) for the game to
# put into one texture array (playercar.js); a vertex on a textured part carries its place on the texture and which of the array's layers to
# take its colour and its normal from (its colour then is the material's own factor, the texture's taken in the shader).
# The engine's maps are left out: it is not seen.
# The format is in scripts/pcr2.py.
import sys
import numpy as np
from PIL import Image
from pcr2 import GLB, gather, hubs, records, write, unmirror

src, out = sys.argv[1], sys.argv[2]
glb = GLB(src)
# the class of each material, by its name
def klass(name, path):
    n = name.lower()
    if 'badge' in n: return 16
    if 'HeadLight' in path[-1]:
        if 'lightbucket' in n: return 17
        if 'lightglassnormal_clear' in n and '_Max_007_' in path[-1]: return None      # (the cover; the small lens of the projector behind it stays, class 5)
    if 'TailLight' in path[-1]:
        if 'lightbucket' in n: return 17
        if 'lightglassnormal' in n: return None      # (the red lens over all of it, and the clear one over the reversing lamp and the indicator)
    if 'carpaint_trim' in n or 'plasticroughblack_max_004' in n: return 9
    if 'carpaint' in n: return 0
    if 'windowsurround' in n: return 11
    if 'glass_windowfront' in n or 'softplastic' in n: return 2      # (softplastic: the soft top's rear window)
    if 'lightglassnormal_red' in n: return 6
    if 'lightglassnormal_orange' in n: return 7
    if 'lightglassnormal_clear' in n: return 5
    if 'nickel' in n or 'mirror' in n or 'rim_' in n or 'brake' in n: return 3
    if 'tyre' in n: return 4
    if 'interior' in n or 'fabric' in n: return 8
    return 1
# (1: rolls with its wheel - the rim, its cap, the tyre, the brake's disc; 2: the brake's calliper, which steers with the wheel but does not
# roll; 9: a piece of the soft top - its cloth, its frame, its rear window - so that the game can fold it away; 10: the doors' glass, which
# goes down with it; hubs() touches only 1 and 2)
def wheel(path, name):
    leaf = path[-1]
    if leaf.startswith(('MX5:Ani_Wheel_Caliper', 'MX5:SK_Brake')): return 2
    if leaf.startswith(('MAZDA:Wheel', 'MX5:')): return 1
    return 9 if any('Roof' in q for q in path) else 10 if any(('DoorL_Glass' in q or 'DoorR_Glass' in q) for q in path) else 0
R = gather(glb, klass, wheel=wheel, notex=lambda name: 'engine' in name.lower() or 'tiled' in name.lower(),
           cut=lambda name: 'interior' in name.lower() or 'chassis' in name.lower(),      # (cut-out parts of the cabin's and the underbody's textures: triangles that are mostly clear are left out)
           # (the paint smooth: its normal map is the inner panels', not seen; and no normal maps for the lamps' lenses, the badges, the soft top's
           # stitching and the brakes - too small to be seen, and each a layer the game would have to hold)
           second=lambda k, M: None if k in (0, 5, 6, 7, 16) or any(q in M['name'].lower() for q in ('decal', 'brake')) else M.get('normalTexture', {}).get('index'))
V, N, C, K, WH, I, UV, LC, LN = (R[q] for q in ('V', 'N', 'C', 'K', 'WH', 'I', 'UV', 'LC', 'LN'))
# (this model's own measure: a hundredth of a metre's, and its nose toward +z where gather() takes -z for ahead - so made a hundred times
# larger and turned half round. gather() has it standing on its tyres over the origin already, and mirrored.)
V *= 100; V[:, [0, 2]] *= -1; N[:, [0, 2]] *= -1
# The badges. All of them are flat pieces on one sheet of lettering and emblems, cut out by its clear parts: those that take the maker's emblem
# from the sheet (its lower left) go - the one on the nose and the one on the boot lid; the car's name and the engine's plate on the rear bumper
# stay, the lettering of each turned over on it so that it reads rightly on the mirrored car (unmirror). The caps of the wheels keep their dark discs, the
# emblem painted out of their sheet (EDIT below).
bt = (K[I[:, 0]] == 16) & (WH[I[:, 0]] == 0); uvc = UV[I].mean(1); emb = bt & (uvc[:, 1] > 0.39) & (uvc[:, 0] < 0.78)
print('badge triangles', int(bt.sum()), 'of the emblem', int(emb.sum())); I = I[~emb]
bv = np.zeros(len(V), bool); bv[np.unique(I[(K[I[:, 0]] == 16) & (WH[I[:, 0]] == 0)])] = True
for sx in (-1, 1):
    sel = bv & (np.sign(V[:, 0]) == sx)
    if sel.any(): print('badge kept at', V[sel].min(0).round(3), V[sel].max(0).round(3)); unmirror(V, N, sel, UV)
# (the grey fitting at the top of the boot lid, where the badge was, read as a spot on the paint: it goes; and the exhaust's tips are their own
# class - as bright metal they gave back the sky and looked like two lamps under the bumper)
tc = V[I].mean(1); tk = K[I[:, 0]]
I = I[~((tk == 1) & (np.abs(tc[:, 0]) < 0.13) & (tc[:, 1] > 0.7) & (tc[:, 2] < -1.68))]
# (and the badge on the middle of the lid is part of the body's own skin, modelled in relief: there the skin is pressed flat into the lid's
# surface around it - a plane fitted to the paint just outside - its triangles kept. Cut out, they left a hole the badge's shape.)
for cen in ([0, 0.885, -1.657], [0, 0.898, -1.775]):
    cen = np.array(cen); dd = np.linalg.norm((V - cen)[:, [0, 2]], axis=1); paint = K == 0
    ring = paint & (dd > 0.07) & (dd < 0.14) & (np.abs(V[:, 1] - cen[1]) < 0.06) & (N[:, 1] > 0.6)
    A = np.c_[np.ones(ring.sum()), V[ring][:, 0], V[ring][:, 2]]; co = np.linalg.lstsq(A, V[ring][:, 1], rcond=None)[0]
    inn = paint & (dd < 0.065) & (np.abs(V[:, 1] - cen[1]) < 0.05)
    V[inn, 1] = co[0] + co[1] * V[inn, 0] + co[2] * V[inn, 2]; nn = np.array([-co[1], 1, -co[2]]); N[inn] = nn / np.linalg.norm(nn)
# (and the high brake lamp on the middle of the boot lid, with its housing: unlit, a dark spot on the red)
tc = V[I].mean(1); tk = K[I[:, 0]]; I = I[~(np.isin(tk, [1, 6, 9]) & (np.abs(tc[:, 0]) < 0.2) & (tc[:, 1] > 0.75) & (tc[:, 2] < -1.2) & (tc[:, 2] > -1.75))]
# (and the model's own holder for a number plate on the rear bumper, a black panel: the game hangs its own plate there - playercar.js)
tc = V[I].mean(1); tk = K[I[:, 0]]; hold = (tk == 1) & (np.abs(tc[:, 0]) < 0.17) & (tc[:, 1] > 0.3) & (tc[:, 1] < 0.53) & (tc[:, 2] < -1.85); print('plate holder triangles', int(hold.sum())); I = I[~hold]
tc = V[I].mean(1); ex = np.unique(I[(K[I[:, 0]] == 3) & (tc[:, 1] < 0.3) & (tc[:, 2] < -1.5)]); K[ex] = 10
# (the lamps at the back that are not lit driving along: the clear lenses - the reversing lamps, low in the bumper's corners, in the middle
# under the number plate and inside the tail lamps - class 13, and the red reflectors low on the bumper's sides, class 14: the shader draws
# them as the lenses they are, unlit. As head and tail lamps they shone white and red under the bumper at night.)
K[(K == 5) & (V[:, 2] < -1.0)] = 13
# (and the indicators' repeaters on the front wings' sides, clear lenses too: they flash with the indicators and are not lit with the lamps -
# as headlamps they shone white on the car's sides at night)
rep = (K == 5) & (np.abs(V[:, 0]) > 0.78) & (V[:, 2] > 0.3) & (V[:, 2] < 1.2) & (V[:, 1] > 0.5); print('side repeater verts', int(rep.sum()), V[rep].min(0).round(3), V[rep].max(0).round(3)); K[rep] = 13
# (and the clear lenses low in the front bumper's corners: not lamps that are lit driving along either - lit, they shone as a second pair of
# headlamps under the real ones)
low = (K == 5) & (V[:, 2] > 1.0) & (V[:, 1] < 0.45); print('low front lens verts', int(low.sum()), V[low].min(0).round(3), V[low].max(0).round(3)); K[low] = 13
K[(K == 6) & (V[:, 2] < -1.0) & (V[:, 1] < 0.6) & (np.abs(V[:, 0]) > 0.75)] = 14
# the wheels: each wheel and tyre vertex goes to the wheel of its quarter; its hub is the middle of that quarter's tyre
HUB = hubs(V, WH)
# the soft top: part 9 (not a wheel: it goes with the body, and the shader folds it back when the top is down - vsPc)
# (and its lining, which is part of the cabin's one big piece: that piece's vertices above the seats' height. A triangle that joins lining to
# cabin gets copies of its cabin corners, marked as lining too, so that it folds away whole instead of stretching across the open car.)
if (WH == 9).any():
    par = np.arange(len(V)); key = {}
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    cab = (K == 8) & (WH == 0); T = I[cab[I[:, 0]] & cab[I[:, 1]] & cab[I[:, 2]]]
    for i in np.unique(T):
        j = key.setdefault(tuple(np.round(V[i], 4)), i)
        if j != i: par[find(i)] = find(j)
    for a_, b_, c_ in T: ra = find(a_); par[find(b_)] = ra; par[find(c_)] = ra
    U = np.unique(T); roots = np.array([find(i) for i in U]); top = U[np.argmax(V[U][:, 1])]; big = U[roots == find(top)]
    lin = np.zeros(len(V), bool); lin[big] = True; lin &= ((V[:, 1] > 1.02) & (V[:, 2] < -0.1)) | ((V[:, 1] > 0.905) & (V[:, 2] < -0.6) & (np.abs(V[:, 0]) > 0.45))      # (and the trim that rises beside each seat to carry it, above the body's waist: it folds too - left, it stood there as a stub of pillar)
    WH[lin] = 9
    # (and the black pillar trim behind each door, which stands above the body's waist only to meet the raised top: with the top down nothing
    # is left standing behind the doors - no pillar)
    pil = (WH == 0) & (K == 9) & (V[:, 1] > 0.96) & (V[:, 2] < -0.3) & (V[:, 2] > -0.7) & (np.abs(V[:, 0]) > 0.55); WH[pil] = 9; print('pillar trim verts', int(pil.sum()))
    t9 = WH[I] == 9; mix_ = t9.any(1) & ~t9.all(1) & (WH[I] != 10).all(1); add = np.unique(I[mix_][~t9[mix_]]); remap = {int(v): len(V) + n for n, v in enumerate(add)}
    Inew = I.copy(); rows = np.where(mix_)[0]
    for rI in rows:
        for c_ in range(3):
            if WH[I[rI, c_]] != 9: Inew[rI, c_] = remap[int(I[rI, c_])]
    I = Inew; V = np.r_[V, V[add]]; N = np.r_[N, N[add]]; C = np.r_[C, C[add]]; K = np.r_[K, K[add]]; WH = np.r_[WH, np.full(len(add), 9, WH.dtype)]; UV = np.r_[UV, UV[add]]; LC = np.r_[LC, LC[add]]; LN = np.r_[LN, LN[add]]
    print('lining verts', int(lin.sum()), 'copied corners', len(add))
rf = WH == 9
print('door glass verts', int((WH == 10).sum()), 'y', V[WH == 10][:, 1].min().round(3), V[WH == 10][:, 1].max().round(3))
if rf.any(): print('soft top verts', int(rf.sum()), 'x', V[rf][:, 0].min().round(3), V[rf][:, 0].max().round(3), 'y', V[rf][:, 1].min().round(3), V[rf][:, 1].max().round(3), 'z', V[rf][:, 2].min().round(3), V[rf][:, 2].max().round(3))
print('verts', len(V), 'tris', len(I), 'size', (V.max(0) - V.min(0)).round(3), 'hubs', np.round(HUB, 3).tolist())
rec = records(V, N, C, K, WH, LC, LN, UV)
# The frit's distance from the clear glass, for the band of dots along its edge (the shader's): from each of its vertices to the nearest point of
# the glass's triangles' edges, sampled every few millimetres.
fm = K == 11
if fm.any():
    gt = I[K[I[:, 0]] == 2]; E = np.concatenate([gt[:, [0, 1]], gt[:, [1, 2]], gt[:, [2, 0]]]); tt = np.linspace(0, 1, 9)[None, :, None]
    G = (V[E[:, 0]][:, None, :] * (1 - tt) + V[E[:, 1]][:, None, :] * tt).reshape(-1, 3)
    fd = np.array([np.sqrt(((G - p) ** 2).sum(1)).min() for p in V[fm]])
    rec['c'][fm, 3] = np.clip(np.round(fd / 0.1 * 255), 0, 255); print('frit verts', fm.sum(), 'distance to glass m: min', fd.min().round(4), 'max', fd.max().round(3))
# The tail lamps' round red part is two lamps: its ring is the tail lamp, lit with the lights, and its middle the brake lamp, lit only braking.
# So that the shader can tell them apart, each vertex of a tail lamp's inside carries how far it is from the middle of that round part, as a
# share of the red's own radius (the colour's fourth byte: 200 at its rim, no more than 240; the middle disc ends at about 0.6 of it).
# And the band that runs out from the round part round the side lamps and back, a U lying on its side: on the car a red light guide, lit with
# the tail lamp. The model has it as a pale band of the housing under the red lens that is left out: its vertices are marked (255) - those of
# the housing's one big piece that are pale and lie outside the round part - and the shader makes the pale of them red, and lights it.
lamp = (K == 17) & (V[:, 2] < 0)
if lamp.any():
    P = glb.image(next(im for im, li in R['LAYER'].items() if li == LC[lamp][0])).convert('RGB').resize((512, 512))
    t = (np.asarray(P) / 255.0) ** 2.2; uv = np.mod(UV, 1); px = t[np.clip((uv[:, 1] * 512).astype(int), 0, 511), np.clip((uv[:, 0] * 512).astype(int), 0, 511)]
    red = lamp & (1 - px[:, 1] / np.maximum(px[:, 0], 1e-3) > 0.85) & (px[:, 0] > 0.1); pale = (px.min(1) / np.maximum(px.max(1), 1e-3) > 0.6) & (px.max(1) > 0.3)
    for sx in (-1, 1):
        q = red & (np.sign(V[:, 0]) == sx); cen = (V[q].min(0) + V[q].max(0)) / 2; rad = np.hypot(V[q][:, 0] - cen[0], V[q][:, 1] - cen[1]).max()
        sel = lamp & (np.sign(V[:, 0]) == sx); dist = np.hypot(V[:, 0] - cen[0], V[:, 1] - cen[1]) / rad; rec['c'][sel, 3] = np.clip(np.round(dist[sel] * 200), 0, 240)
        # (the housing: the largest piece of this lamp, its triangles joined through vertices at the same place)
        T = I[sel[I[:, 0]]]; key = {}; w = {}
        for i in np.unique(T): w[i] = key.setdefault(tuple(np.round(V[i], 4)), len(key))
        par = list(range(len(key)))
        def find(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for a_, b_, c_ in T: ra = find(w[a_]); par[find(w[b_])] = ra; par[find(w[c_])] = ra
        ids = np.unique(T); roots = np.array([find(w[i]) for i in ids]); big = ids[roots == np.bincount(roots).argmax()]
        u = np.zeros(len(V), bool); u[big] = True; u &= pale & (dist > 1.12); rec['c'][u, 3] = 255
        print('tail lamp', sx, 'middle', cen.round(3), 'radius', rad.round(4), 'light guide verts', int(u.sum()), V[u].min(0).round(3), V[u].max(0).round(3))
# The maker's emblem painted out of the sheets that carry it (by the image's number in the model):
J = glb.J; img = lambda name, key: J['textures'][next(m for m in J['materials'] if name in m['name'])[key]['index']]['source'] if key != 'base' else J['textures'][next(m for m in J['materials'] if name in m['name'])['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
def box(P, x0, y0, x1, y1, col):      # (a rectangle of the sheet, in shares of its width and height, made one colour - its clear parts left clear)
    P = P.convert('RGBA'); a = np.asarray(P).copy(); h, w = a.shape[:2]; a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w), :3] = col; return Image.fromarray(a)
def cap(P):      # (the wheels' caps: the pale emblem on the dark disc made as dark as the disc)
    a = np.asarray(P.convert('RGBA')).copy(); pale = a[..., :3].max(2) > 60; a[pale, :3] = (30, 30, 30); return Image.fromarray(a)
def solid(P):      # (the underbody's sheet: its clear parts made dark and the sheet whole - the parts drawn from them have no cut-out in the game)
    B = Image.new('RGBA', P.size, (20, 20, 20, 255)); B.alpha_composite(P.convert('RGBA')); return B.convert('RGB')
EMB = (0.635, 0.455, 0.80, 0.585)      # (the emblem on the steering wheel's boss, on the cabin's sheets)
EDIT = {img('RimBadge', 'base'): cap, img('Chassis', 'base'): solid,
        img('Interior_Max', 'base'): lambda P: box(P, *EMB, (28, 28, 28)), img('Interior_Max', 'normalTexture'): lambda P: box(P.convert('RGB'), *EMB, (128, 128, 255)).convert('RGB')}
write(out, glb, R['LAYER'], rec, I, HUB, edit=EDIT)
