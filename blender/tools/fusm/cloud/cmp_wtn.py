import numpy as np, sys, json
from PIL import Image
K, EX, SHIP_N, SHIP_C = sys.argv[1:5]; N = 4096
tid = np.fromfile('/tmp/claude-0/wtnn_%s_tid.i32' % K, np.int32).reshape(N, N); cov = tid >= 0
A = np.asarray(Image.open(SHIP_N).convert('RGB')).astype(np.int16); B = np.asarray(Image.open(EX + '/%s_Normal_Non-Color.1001.png' % sys.argv[5]).convert('RGB')).astype(np.int16)
d = np.abs(A - B).max(-1)[cov]
act = (np.abs(A - [128, 128, 255]).max(-1) > 2)[cov]
r = {'NORM_le2': round(float((d <= 2).mean()), 5), 'NORM_le4': round(float((d <= 4).mean()), 5), 'NORM_p999': float(np.percentile(d, 99.9)), 'NORM_max': int(d.max()),
     'detail_texels': int(act.sum()), 'detail_le2': round(float((d[act] <= 2).mean()), 4), 'detail_le6': round(float((d[act] <= 6).mean()), 4), 'detail_p95': float(np.percentile(d[act], 95))}
# mean |xy| tilt of detail texels: shipped vs painter
ta = np.abs(A[..., :2] - 128).max(-1)[cov][act]; tb = np.abs(B[..., :2] - 128).max(-1)[cov][act]
r['tilt_mean_shipped_painter'] = [round(float(ta.mean()), 2), round(float(tb.mean()), 2)]
C = np.asarray(Image.open(SHIP_C).convert('RGB')).astype(np.int16); O = np.asarray(Image.open(EX + '/%s_OcclusionRoughnessMetallic_Non-Color.1001.png' % sys.argv[5]).convert('RGB')).astype(np.int16)
for i, ch in enumerate('RGB'): r['COMP_' + ch + '_le1'] = round(float((np.abs(C[..., i] - O[..., i])[cov] <= 1).mean()), 5)
print(json.dumps(r))
