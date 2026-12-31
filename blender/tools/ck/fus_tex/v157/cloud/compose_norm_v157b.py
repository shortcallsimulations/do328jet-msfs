# v1.57b FUSELAGE normal map (2026-11-13): deployed DO328_FUS_NORM (7f71a015) everywhere, EXCEPT the FUS_Fuselage skin texels whose skin
# height maps changed from r3 to r4 (the straightened nose lap, nose rivet rows, FR10 joint, FR10-door rows) + 4 px, which take the
# Painter export of FUSELAGE_v157.spp (STA <= 5.35) (v1.57 mesh, re-bake + occluder AO, skin r4 layers).  Everything else stays as deployed: the
# post-Painter edits (zf3 hatch clean-up, ext2 hydraulic doors, gear-door flats, ...) are not in the Painter stack, and the
# 672 stretched door / hatch wall triangles (UV slivers across the sheet) bake differently every time.
#   python3 compose_norm_v157b.py <deployed NORM> <painter Normal> <r3 dir> <r4 dir> <raster prefix> <dump npz> <out png> <report json>
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
DEP, PNT, R3, R4, PRE, NPZ, OUT, REP = sys.argv[1:9]; N = 8192
A = np.array(Image.open(DEP).convert('RGB')); B = np.array(Image.open(PNT).convert('RGB'))
ch = np.zeros((N, N), bool)
for k, k4 in (('joints', 'r4_joints'), ('rivets', 'r4_rivets'), ('rivets_est', 'r4_rivets_est')):
    a = np.array(Image.open('%s/FUSELAGE_skin_r3_%s_h16.png' % (R3, k))).astype(np.int32)
    b = np.array(Image.open('%s/FUSELAGE_skin_%s_h16.png' % (R4, k4))).astype(np.int32)
    ch |= np.abs(a - b) > 64
ch = ndimage.binary_dilation(ch, iterations=4)
tid = np.fromfile(PRE + '_tid.i32', np.int32).reshape(N, N)
D = np.load(NPZ); PART = D['PART']; names = list(D['names']); SK = names.index('FUS_Fuselage')
nsk = (PART == SK).sum()                                  # raster order: skin triangles first, then every other part
skin = (tid >= 0) & (tid < nsk)
TT = np.fromfile(PRE + '_tris.f32', np.float32).reshape(-1, 3, 8)
sliver = (np.ptp(TT[:, :, 0], axis=1) * N > 300) | (np.ptp(TT[:, :, 1], axis=1) * N > 300)
skin &= ~sliver[np.clip(tid, 0, None)]
Pm = np.memmap(PRE + '_pos.f32', np.float32, 'r').reshape(-1, 3)
# only the nose (the smoothed-frame region): beyond STA 5.35 r3 / r4 differ on ~140 texels of rasteriser noise (python vs C)
nose = np.zeros(N * N, bool); cand = np.nonzero((ch & skin).reshape(-1))[0]; nose[cand] = np.asarray(Pm[cand, 1]) <= 5.35
M = ch & skin & nose.reshape(N, N)
sta = np.asarray(Pm[np.nonzero(M.reshape(-1))[0], 1])
C = A.copy(); C[M] = B[M]
Image.fromarray(C).save(OUT)
ring = ndimage.binary_dilation(M, iterations=2) & ~M & skin
dd = np.abs(A.astype(int) - B.astype(int)).max(2)
rep = {'texels_replaced': int(M.sum()), 'sta_range': [round(float(sta.min()), 3), round(float(sta.max()), 3)] if len(sta) else None,
       'boundary_ring_texels': int(ring.sum()), 'boundary_painter_vs_deployed_p95': float(np.percentile(dd[ring], 95)) if ring.any() else None,
       'boundary_max': int(dd[ring].max()) if ring.any() else None, 'replaced_diff_p50_p95': [float(x) for x in np.percentile(dd[M], [50, 95])]}
json.dump(rep, open(REP, 'w'), indent=1); print(rep)
