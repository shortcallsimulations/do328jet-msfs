# FUSELAGE master clean-up, step 0 audit (cloud): where does the Painter v157 export differ from the deployed maps, and why?
#   NORM: deployed f19f44e1 vs FUSELAGE_v157.spp export (_v157_fus_8k Normal); classified per part / flatness / height activity.
import numpy as np, json, subprocess, sys, os
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
N = 8192; PRE = '/tmp/claude-0/fusm_v157'
d = np.load('/home/claude/do328/fus157/fus_tex_v157.npz'); P = d['P'].astype(np.float32); UV = d['UV'].astype(np.float32); PART = d['PART']; names = [str(x) for x in d['names']]
if not os.path.exists(PRE + '_tid.i32'):
    nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    TT = np.zeros((len(P), 3, 8), np.float32); TT[:, :, 0] = UV[:, :, 0]; TT[:, :, 1] = 1 - UV[:, :, 1]; TT[:, :, 2:5] = P; TT[:, :, 5:8] = nrm[:, None, :]
    TT.tofile(PRE + '_tris.f32'); subprocess.run(['/home/claude/do328/liv5/rast', str(N), PRE + '_tris.f32', str(len(TT)), PRE], check=True)
tid = np.fromfile(PRE + '_tid.i32', np.int32)
cov = tid >= 0
A = np.asarray(Image.open('/home/claude/do328/fus157/DO328_FUS_NORM_v157b.PNG').convert('RGB')).reshape(-1, 3)
B = np.asarray(Image.open('/home/claude/do328/fus157/exp/FUSELAGE_v157_FUSELAGE_Normal.1001.png').convert('RGB')).reshape(-1, 3)
dif = np.zeros(N * N, np.uint8); flatA = np.zeros(N * N, bool); flatB = np.zeros(N * N, bool)
F = np.array([128, 128, 255], np.int16)
for s in range(0, N * N, 1 << 24):
    a = A[s:s + (1 << 24)].astype(np.int16); b = B[s:s + (1 << 24)].astype(np.int16)
    dif[s:s + (1 << 24)] = np.abs(a - b).max(1); flatA[s:s + (1 << 24)] = np.abs(a - F).max(1) <= 2; flatB[s:s + (1 << 24)] = np.abs(b - F).max(1) <= 2
del A, B
H = np.zeros(N * N, bool)
for f in ['/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_joints_h16.png', '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_h16.png',
          '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_est_h16.png',
          '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_fasteners_h16.png', '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_joints_h16.png']:
    h = np.asarray(Image.open(f)).reshape(-1).astype(np.int32); H |= np.abs(h - 32767) > 60; del h
from scipy import ndimage
Hd = ndimage.binary_dilation(H.reshape(N, N), iterations=3).reshape(-1)          # height -> normal spreads ~2 texels
D = dif > 2
rep = {'covered': int(cov.sum()), 'diff_gt2_cov': int((D & cov).sum()), 'diff_gt2_uncov': int((D & ~cov).sum()),
       'diff_gt8_cov': int(((dif > 8) & cov).sum())}
m = D & cov
rep['cls'] = {'A_flat_B_not_heights': int((m & flatA & ~flatB & Hd).sum()), 'A_flat_B_not_noheights': int((m & flatA & ~flatB & ~Hd).sum()),
              'A_notflat': int((m & ~flatA).sum()), 'both_flat_small': int((m & flatA & flatB).sum())}
pt = PART[tid[m]]
cnt = np.bincount(pt, minlength=len(names))
rep['per_part'] = {names[i]: int(c) for i, c in sorted(enumerate(cnt), key=lambda x: -x[1]) if c > 0}
# A not flat in the diff region, per part (deployed has detail where Painter differs)
pt2 = PART[tid[m & ~flatA]]; c2 = np.bincount(pt2, minlength=len(names))
rep['per_part_A_notflat'] = {names[i]: int(c) for i, c in sorted(enumerate(c2), key=lambda x: -x[1]) if c > 0}
pt3 = PART[tid[m & flatA & ~flatB & ~Hd]]; c3 = np.bincount(pt3, minlength=len(names))
rep['per_part_flatA_noheights'] = {names[i]: int(c) for i, c in sorted(enumerate(c3), key=lambda x: -x[1]) if c > 0}
np.save('/tmp/claude-0/fusm_normdiff.npy', np.packbits(m)); np.save('/tmp/claude-0/fusm_flatA.npy', np.packbits(flatA)); np.save('/tmp/claude-0/fusm_Hd.npy', np.packbits(Hd))
json.dump(rep, open('audit_norm.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
