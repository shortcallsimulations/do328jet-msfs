import numpy as np, json
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
N = 8192
tid = np.fromfile('/tmp/claude-0/fusm_v157_tid.i32', np.int32).reshape(N, N); cov8 = tid >= 0
cov4 = cov8.reshape(4096, 2, 4096, 2).all((1, 3))
C = np.asarray(Image.open('/home/claude/do328/apu/out_r2/DO328_FUS_COMP.PNG').convert('RGB')).astype(np.int16)
B = np.asarray(Image.open('/home/claude/do328/fus157/exp/FUSELAGE_v157_FUSELAGE_OcclusionRoughnessMetallic.1001.png').convert('RGB')).astype(np.float32)
B4 = np.round(B.reshape(4096, 2, 4096, 2, 3).mean((1, 3))).astype(np.int16); del B
rep = {}
for i, ch in enumerate('RGB'):
    d = np.abs(C[..., i] - B4[..., i])[cov4]
    rep[ch] = {'le2': round(float((d <= 2).mean()), 4), 'le8': round(float((d <= 8).mean()), 4), 'p99': float(np.percentile(d, 99)), 'meanC': round(float(C[..., i][cov4].mean()), 1), 'meanB': round(float(B4[..., i][cov4].mean()), 1)}
A = np.asarray(Image.open('/home/claude/do328/apu/out_r2/DO328_FUS_ALBD_def.PNG').convert('RGB')).astype(np.int16)
BC = np.asarray(Image.open('/home/claude/do328/fus157/exp/FUSELAGE_v157_FUSELAGE_BaseColor.1001.png').convert('RGB')).astype(np.int16)
d = np.abs(A - BC).max(-1)[cov8]
rep['ALBD'] = {'le2': round(float((d <= 2).mean()), 4), 'le8': round(float((d <= 8).mean()), 4), 'p99': float(np.percentile(d, 99))}
print(json.dumps(rep, indent=1))
