# The MX-5's driver, second step: posed.npz + img*.png (scripts/driver_pose.py) -> engine/assets/driver.bin, in the game's car format
# (scripts/pcr2.py: PCR2; every vertex class 1, plain, its colour from its texture's layer), cut to what is inside the cabin.
# Run: python3 scripts/driver.py /tmp/driver engine/assets/driver.bin
import sys, struct, io, numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
Z = np.load(src + '/posed.npz'); P = Z['p'].astype(np.float64); N = Z['n']; UV = Z['uv'].copy(); T = Z['tris']; tm = Z['tmat']; mimg = Z['mimg']; base = Z['base']
UV[:, 1] = 1 - UV[:, 1]
# what is under the floor, ahead of the pedals' wall, in the door or in the tunnel is left out: none of it could be seen but from where it
# should not be - through the floor, the sill, the body's side
c = P[T].mean(1); y, z, x = c[:, 1], c[:, 2], c[:, 0]
floor = 0.262 + 0.025 * z + 0.012; wall = 0.38 + (y - 0.25) * 0.27 - 0.015
keep = (y > floor) & (z < wall) & ~((x < -0.655) & (y < 0.8)) & ~((x > -0.135) & (y < 0.56))
print('triangles', len(T), 'kept', int(keep.sum()), 'under floor', int((y <= floor).sum()), 'past wall', int((z >= wall).sum()), 'door', int(((x < -0.655) & (y < 0.8)).sum()), 'tunnel', int(((x > -0.135) & (y < 0.56)).sum()))
T = T[keep]; tm = tm[keep]
# a vertex per corner as it is; its layer and colour from its triangle's material
nl = len(P); lc = np.full(nl, 255); col = np.ones((nl, 3))
for j in range(3): lc[T[:, j]] = np.where(mimg[tm] >= 0, mimg[tm], 255); col[T[:, j]] = np.where((mimg[tm] >= 0)[:, None], 1.0, base[tm])
used = np.zeros(nl, bool); used[T.ravel()] = True; remap = np.cumsum(used) - 1; T = remap[T]; P, N, UV, lc, col = P[used], N[used], UV[used], lc[used], col[used]
rec = np.zeros(len(P), dtype=[('p', '<f4', 3), ('n', '<f4', 3), ('c', 'u1', 4), ('k', 'u1', 4), ('uv', '<f4', 2)])
rec['p'] = P; rec['n'] = N; rec['c'][:, :3] = np.clip(np.round(np.clip(col, 0, 1) ** (1 / 2.2) * 255), 0, 255); rec['c'][:, 3] = 255
rec['k'][:, 0] = 1; rec['k'][:, 1] = 0; rec['k'][:, 2] = lc; rec['k'][:, 3] = 255; rec['uv'] = UV
IMGS = []
for i in range(int(mimg.max()) + 1):
    im = Image.open(f'{src}/img{i}.png').convert('RGB').resize((1024, 1024), Image.LANCZOS); o = io.BytesIO(); im.save(o, 'JPEG', quality=90, subsampling=0); d = o.getvalue(); IMGS.append(d + b'\0' * (-len(d) % 4))
with open(out, 'wb') as fo:
    fo.write(struct.pack('<4sII', b'PCR2', len(rec), T.size)); fo.write(np.zeros(12, dtype='<f4').tobytes()); fo.write(struct.pack('<I', len(IMGS)))
    for d in IMGS: fo.write(struct.pack('<I', len(d))); fo.write(d)
    fo.write(rec.tobytes()); fo.write(T.astype('<u4').tobytes())
print('vertices', len(rec), 'bytes', 64 + sum(4 + len(d) for d in IMGS) + rec.nbytes + T.size * 4, 'bounds', P.min(0).round(3), P.max(0).round(3))
