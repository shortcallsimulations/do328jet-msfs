# livery r3 (v1.57 review): gd_fill_r6 on the v1.57 raster (door UVs r5) from the PRE-gear-door default maps (ALBD 36902530, COMP
# e9bf7491) + NORM flattened under the door / seal / corner texels (r1 door UVs picked up the skin's panel / streak normals = the
# 'wet paint' look).   python3 gd_fill_r7.py <ALBD in> <COMP in> <NORM in> <out dir>
# v1.56 gear doors r6 (2026-11-12; r5 + the hyd-door corner skin faces (filled with the seal per side); r4 + the 138 hyd-door seal faces now skin, filled the same way per side): the door skins get a clean uniform paint per door in the DEFAULT livery: the median colour of the
# bright half of the outer-skin texels within 0.4 m (3D) of that door (r1-r3 UV inpainting pulled in AO / bay / bridge-face streaks from
# the template round the door holes). ALBD 8K + COMP 4K; NORM unchanged (flat already). Old skin texels outside the door footprint are
# never changed.   python3 gd_fill_r4.py <ALBD in> <COMP in> <out dir>
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS = None
A_IN, C_IN, N_IN, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); N = 8192
tid0 = np.fromfile('/tmp/claude-0/tl8_FUS_tid.i32', np.int32); old = tid0 >= 0
tid = np.fromfile('/tmp/claude-0/g5_FUS_tid.i32', np.int32)
S = np.load('/home/claude/do328/gd/sets_v157/set_FUS_ord.npz'); pn = S['names'][S['PART']].astype(str).copy()
CN = json.load(open('/home/claude/do328/gd/sets_v157/counts.json')); n0, n1 = CN['n_old'], CN['n_old'] + CN['n_new']
sx = np.sign(S['P'][n0:n1].mean(1)[:, 0]); pn[n0:n1] = np.where(sx > 0, 'SEAL_L', 'SEAL_R')
isdoor = np.zeros(len(pn), bool); isdoor[n0:] = True
door = np.zeros(N * N, bool); door[tid >= 0] = isdoor[tid[tid >= 0]]
foot = ndimage.binary_dilation(door.reshape(N, N), iterations=2).ravel()
S0 = np.load('/home/claude/do328/liv5/set_FUS.npz'); pn0 = S0['names'][S0['PART']].astype(str); skin_t = np.char.startswith(pn0, 'fuselage') | (pn0 == 'nose_00')
Pm = np.memmap('/tmp/claude-0/tl8_FUS_pos.f32', np.float32, 'r').reshape(-1, 3); Nm = np.memmap('/tmp/claude-0/tl8_FUS_nrm.f32', np.float32, 'r').reshape(-1, 3)
Pg = np.memmap('/tmp/claude-0/g5_FUS_pos.f32', np.float32, 'r').reshape(-1, 3)
ii = np.nonzero(old & ~foot)[0]; ii = ii[skin_t[tid0[ii]]]
ii = ii[(Nm[ii, 0] * Pm[ii, 0] + Nm[ii, 2] * (Pm[ii, 2] - 2.55)) > 0.3]
kd = cKDTree(Pm[ii])
alb = np.array(Image.open(A_IN).convert('RGB')).reshape(-1, 3); a0 = alb.copy()
cim = np.array(Image.open(C_IN).convert('RGB')); M = cim.shape[0]; f = N // M; comp = cim.reshape(-1, 3); c0 = comp.copy()
R = {}
for dn in sorted(set(pn[isdoor])):
    tids = np.nonzero(pn == dn)[0]; m = np.nonzero(np.isin(tid, tids))[0]
    sp = Pg[m[::max(1, len(m) // 400)]]
    nb = np.unique(np.concatenate([np.asarray(x, dtype=np.int64) for x in kd.query_ball_point(sp, 0.4)] + [np.zeros(0, np.int64)]))
    cols = a0[ii[nb]].astype(np.float32); lum = cols.mean(1); br = cols[lum >= np.median(lum)]
    col = np.median(br, 0).round().astype(np.uint8)
    yy, xx = np.divmod(ii[nb], N); cidx = (yy // f) * M + (xx // f); ccol = np.median(c0[cidx].astype(np.float32), 0).round().astype(np.uint8)
    # write: the door's own texels + their 2 px ring + uncovered texels within 4 px (never old skin outside the footprint)
    dm = np.zeros(N * N, bool); dm[m] = True; dm = dm.reshape(N, N)
    ring = ndimage.binary_dilation(dm, iterations=4).ravel() & ~(old & ~foot)
    alb[ring] = col
    r4 = ring.reshape(N, N).reshape(M, f, M, f).any((1, 3)).ravel() & ~(old & ~foot).reshape(M, f, M, f).all((1, 3)).ravel()
    comp[r4] = ccol
    R[dn] = {'texels': int(len(m)), 'nbr_skin_texels': int(len(nb)), 'albd': col.tolist(), 'comp': ccol.tolist(), 'written': int(ring.sum())}
assert (alb[old & ~foot] == a0[old & ~foot]).all()
# NORM: flat (128, 128, 255) on every door / seal / corner texel + its 4 px ring (never old skin outside the footprint)
nim = np.array(Image.open(N_IN).convert('RGB')); NN = nim.shape[0]; assert NN == N
nrm = nim.reshape(-1, 3); n0_ = nrm.copy()
allr = ndimage.binary_dilation(door.reshape(N, N), iterations=4).ravel() & ~(old & ~foot)
nrm[allr] = (128, 128, 255); R['_norm_flat_texels'] = int(allr.sum())
assert (nrm[old & ~foot] == n0_[old & ~foot]).all()
Image.fromarray(nrm.reshape(N, N, 3)).save(OUT + '/DO328_FUS_NORM.PNG')
Image.fromarray(alb.reshape(N, N, 3)).save(OUT + '/DO328_FUS_ALBD.PNG'); Image.fromarray(comp.reshape(M, M, 3)).save(OUT + '/DO328_FUS_COMP.PNG')
json.dump(R, open(OUT + '/fill_report.json', 'w'), indent=1)
for k, v in R.items(): print(k, v)
