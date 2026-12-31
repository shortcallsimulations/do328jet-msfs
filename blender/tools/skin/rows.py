# rows.py <unwrap.jpg> sta0 sta1 th0 th1 axis(th|sta) [mask boxes 'sA:sB:tA:tB,...'] : rivet-row profile (DoG dark-dot response summed along the other axis)
import sys, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.signal import find_peaks
f = sys.argv[1]; s0, s1, t0, t1 = map(float, sys.argv[2:6]); ax = sys.argv[6]; boxes = sys.argv[7] if len(sys.argv) > 7 else ''
m = json.load(open(f + '.json')); mm = m['mm']; dth = m['dth']
px = lambda s: int(round((s / 1000.0 - m['y0']) / (mm / 1000.0))); py = lambda t: int(round((t - m['th0']) / dth))
a = np.asarray(Image.open(f).convert('L')).astype(float)
x0, x1, y0, y1 = px(s0), px(s1), py(t0), py(t1); A = a[y0:y1, x0:x1]
dog = gaussian_filter(A, 2.5) - gaussian_filter(A, 1.0)          # dark dots ~ 2-4 px -> positive
dog = np.clip(dog, 0, None)
bg = gaussian_filter(A, 25); dog = dog / (bg / 128.0 + 0.2)
M = np.ones_like(dog, bool)
for b in [x for x in boxes.split(',') if x]:
    sA, sB, tA, tB = map(float, b.split(':')); M[max(py(tA) - y0, 0):max(py(tB) - y0, 0), max(px(sA) - x0, 0):max(px(sB) - x0, 0)] = False
if ax == 'th':
    prof = (dog * M).sum(1) / np.maximum(M.sum(1), 1); coord = t0 + np.arange(len(prof)) * dth
else:
    prof = (dog * M).sum(0) / np.maximum(M.sum(0), 1); coord = s0 + np.arange(len(prof)) * mm
prof_s = gaussian_filter(prof, 1.2)
pk, pr = find_peaks(prof_s, prominence=prof_s.std() * 0.6, distance=int((2.5 / dth) if ax == 'th' else (60 / mm)))
print('axis', ax, 'n', len(pk))
for k in pk: print('  %8.1f  %.3f' % (coord[k], prof_s[k] / np.median(prof_s)))
np.save(f + '.prof_%s.npy' % ax, np.stack([coord, prof_s]))
