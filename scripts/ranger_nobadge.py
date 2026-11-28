# Takes what is left of the maker's badges off the Ranger (engine/assets/ranger.bin and ranger_lo.bin, the format in chunks.js: SCT4): the oval's
# rim on the tailgate and the oval's seat in the middle of the grille. The badges' faces were left out when the model was cut down; the rim and
# the seat stayed, and read as the badge still. Each is a piece of its own in the mesh: every piece that lies wholly inside one of the boxes
# below goes. The vertices stay as they are (unused ones cost nothing drawn); only the triangles are fewer.
# Run: python3 scripts/ranger_nobadge.py engine/assets/ranger.bin engine/assets/ranger_lo.bin   (needs numpy; running it again changes nothing)
import sys, struct
import numpy as np

# (x across, y up, z ahead, metres: lowest corner, highest corner)
BOXES = [((-0.16, 0.96, -2.60), (0.15, 1.11, -2.53)),      # the tailgate's oval
         ((-0.15, 0.88, 2.55), (0.15, 1.03, 2.65))]        # the grille's
for path in sys.argv[1:]:
    b = open(path, 'rb').read(); nv, ni = struct.unpack('<II', b[4:12]); RG = 4 if b[3] == 52 else 2
    rec = np.frombuffer(b, dtype=[('p', '<i2', 3), ('n', 'i1', 3), ('c', 'u1')], count=nv, offset=12)
    V = rec['p'].astype(float) * RG / 32767; I = np.frombuffer(b, '<u2', ni, 12 + nv * 10).reshape(-1, 3).astype(int)
    # the mesh's pieces: triangles joined through vertices at the same place
    key = {}; w = np.empty(nv, int)
    for i, p in enumerate(map(tuple, rec['p'])): w[i] = key.setdefault(p, len(key))
    par = np.arange(len(key))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a, b_, c in w[I]: ra = find(a); par[find(b_)] = ra; par[find(c)] = ra
    lab = np.array([find(x) for x in w[I[:, 0]]]); keep = np.ones(len(I), bool)
    for l in np.unique(lab):
        P = V[np.unique(I[lab == l])]
        if any((P.min(0) >= np.array(lo) - 1e-6).all() and (P.max(0) <= np.array(hi) + 1e-6).all() for lo, hi in BOXES): keep[lab == l] = False
    I2 = I[keep]; print(path, 'triangles', len(I), '->', len(I2))
    with open(path, 'wb') as fo: fo.write(b[:8]); fo.write(struct.pack('<I', I2.size)); fo.write(b[12:12 + nv * 10]); fo.write(I2.astype('<u2').tobytes())
