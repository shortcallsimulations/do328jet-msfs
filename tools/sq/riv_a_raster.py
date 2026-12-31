# Rivet re-draw step A: UV raster of the FUSELAGE set at 8K (same order / classes as skin/raster_r4.py): tid, pos, class
# (1 = FUS_Fuselage outward skin = where the rivet layers live, 2 = everything else).   python3 riv_a_raster.py <out prefix>
import sys, numpy as np, subprocess
sys.path.insert(0, '/home/claude/do328/skin/sv')
import fsurf2 as F
PRE = sys.argv[1]; N = 8192
d = np.load('/home/claude/do328/fus157/fus_tex_v157.npz'); P = d['P']; UV = d['UV']; PART = d['PART']; names = list(d['names'])
SKIN = names.index('FUS_Fuselage')
sk = np.where(PART == SKIN)[0]; Q = P[sk].astype(np.float64)
nrm = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
cen = Q.mean(1); zc_ = np.interp(cen[:, 1], F.Y, F.ZC); rad = np.stack([cen[:, 0], np.zeros(len(cen)), cen[:, 2] - zc_], 1)
rad /= np.maximum(np.linalg.norm(rad, axis=1), 1e-12)[:, None]; outward = np.abs((nrm * rad).sum(1)) > 0.6
order = np.concatenate([sk[~outward], sk[outward], np.where(PART != SKIN)[0]])
cls = np.concatenate([np.full((~outward).sum(), 2, np.uint8), np.ones(outward.sum(), np.uint8), np.full((PART != SKIN).sum(), 2, np.uint8)])
TT = np.zeros((len(order), 3, 8), np.float32)
TT[:, :, 0] = UV[order][:, :, 0]; TT[:, :, 1] = 1.0 - UV[order][:, :, 1]; TT[:, :, 2:5] = P[order]
TT.tofile(PRE + '_tris.f32'); np.save(PRE + '_order.npy', order); np.save(PRE + '_cls.npy', cls)
subprocess.run(['/home/claude/do328/liv5/rast', str(N), PRE + '_tris.f32', str(len(TT)), PRE], check=True)
import os; os.remove(PRE + '_nrm.f32')
tid = np.fromfile(PRE + '_tid.i32', np.int32); C = np.zeros(N * N, np.uint8); m = tid >= 0; C[m] = cls[tid[m]]
np.save(PRE + '_class.npy', C.reshape(N, N)); print('covered', int(m.sum()), 'skin-out texels', int((C == 1).sum()))
