# compare a FUSELAGE_master export with the shipped maps (covered texels of the m1 raster)
import numpy as np, json, subprocess, os, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
N = 8192; EX = sys.argv[1]; TAG = sys.argv[2]
PRE = '/tmp/claude-0/fusm_m1'
if not os.path.exists(PRE + '_tid.i32'):
    d = np.load('/mnt/user-data/uploads/do328jet/_stage/fusm/fus_dump_m1.npz'); m = d['TEX']; P = d['P'][m].astype(np.float32); UV = d['UV'][m].astype(np.float32)
    nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    TT = np.zeros((len(P), 3, 8), np.float32); TT[:, :, 0] = UV[:, :, 0]; TT[:, :, 1] = 1 - UV[:, :, 1]; TT[:, :, 2:5] = P; TT[:, :, 5:8] = nrm[:, None, :]
    TT.tofile(PRE + '_tris.f32'); subprocess.run(['/home/claude/do328/liv5/rast', str(N), PRE + '_tris.f32', str(len(TT)), PRE], check=True)
cov = (np.fromfile(PRE + '_tid.i32', np.int32) >= 0).reshape(N, N)
Hd = np.unpackbits(np.load('/tmp/claude-0/fusm_Hd4.npy'))[:N * N].reshape(N, N).astype(bool)
def st(d, m):
    x = d[m]; return {'n': int(m.sum()), 'le1': round(float((x <= 1).mean()), 5), 'le2': round(float((x <= 2).mean()), 5), 'le8': round(float((x <= 8).mean()), 5), 'p999': float(np.percentile(x, 99.9)), 'max': int(x.max())}
R = {}
A = np.asarray(Image.open('/home/claude/do328/apu/out_r2/DO328_FUS_ALBD_def.PNG').convert('RGB')).astype(np.int16)
B = np.asarray(Image.open(EX + '/FUSELAGE_m1_FUSELAGE_BaseColor.1001.png').convert('RGB')).astype(np.int16)
d = np.abs(A - B).max(-1); R['ALBD'] = st(d, cov); R['ALBD_all'] = st(d, np.ones_like(cov)); del A, B
C = np.asarray(Image.open('/home/claude/do328/apu/out_r2/DO328_FUS_COMP.PNG').convert('RGB')).astype(np.int16)
O = np.asarray(Image.open(EX + '/FUSELAGE_m1_FUSELAGE_OcclusionRoughnessMetallic.1001.png').convert('RGB')).astype(np.float32)
O4 = np.round(O.reshape(4096, 2, 4096, 2, 3).mean((1, 3))).astype(np.int16); del O
cov4 = cov.reshape(4096, 2, 4096, 2).all((1, 3))
for i, ch in enumerate('RGB'): R['COMP_' + ch] = st(np.abs(C[..., i] - O4[..., i]), cov4)
np.save('/tmp/claude-0/fusm_%s_aodiff.npy' % TAG, (C[..., 0] - O4[..., 0]).astype(np.int16)); del C, O4
A = np.asarray(Image.open('/home/claude/do328/fus157/DO328_FUS_NORM_v157b.PNG').convert('RGB')).astype(np.int16)
B = np.asarray(Image.open(EX + '/FUSELAGE_m1_FUSELAGE_Normal.1001.png').convert('RGB')).astype(np.int16)
d = np.abs(A - B).max(-1); R['NORM'] = st(d, cov); R['NORM_in_height_zones'] = st(d, cov & Hd); R['NORM_outside'] = st(d, cov & ~Hd)
np.save('/tmp/claude-0/fusm_%s_ndiff.npy' % TAG, d.astype(np.uint8))
json.dump(R, open('cmp_%s.json' % TAG, 'w'), indent=1); print(json.dumps(R, indent=1))
