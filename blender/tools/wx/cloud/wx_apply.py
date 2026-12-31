# Light weathering: apply the saved r2 masks (wx_compose.py m_<K>_{grime,soot}.npy, mask resolution, dilated) to any ALBD (/ COMP) at a
# strength factor - for the Memphis maps, strength variants and the paint-kit layer.  Same formula as wx_compose.py:
#   ALBD lin x lerp(1, GRIME, k m) x lerp(1, SOOT, k s);  COMP G += 0.12 * 255 * k (m + s)
#   python3 wx_apply.py <mask dir> <ALBD dir> <out dir> <strength> <sets comma> [COMP dir]
import sys, os, numpy as np
from PIL import Image
MD, AD, OUT, K, SETS = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5].split(','); CD = sys.argv[6] if len(sys.argv) > 6 else None
os.makedirs(OUT, exist_ok=True)
GRIME = np.array([0.34, 0.31, 0.27], np.float32); SOOT = np.array([0.20, 0.19, 0.18], np.float32)
def s2l(c): c = c / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.round(255 * np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)).astype(np.uint8)
def up(M, n): return np.asarray(Image.fromarray(M).resize((n, n), Image.BILINEAR)) if n != M.shape[0] else M
def masks(k, n):
    MG = np.clip(np.load(os.path.join(MD, 'm_%s_grime.npy' % k)).astype(np.float32) * K, 0, 0.6)
    MS = np.clip(np.load(os.path.join(MD, 'm_%s_soot.npy' % k)).astype(np.float32) * K, 0, 0.6)
    return up(MG, n), up(MS, n)
def factor(ga, sa):   # linear multiply factor per texel (n, n, 3)
    return (1 - ga[..., None] * (1 - GRIME)) * (1 - sa[..., None] * (1 - SOOT))
for k in SETS:
    A = np.asarray(Image.open(os.path.join(AD, 'DO328_%s_ALBD.PNG' % k)).convert('RGB')); n = A.shape[0]; ga, sa = masks(k, n); A2 = np.empty_like(A)
    for r0 in range(0, n, 512):
        A2[r0:r0 + 512] = l2s(s2l(A[r0:r0 + 512].astype(np.float32)) * factor(ga[r0:r0 + 512], sa[r0:r0 + 512]))
    Image.fromarray(A2).save(os.path.join(OUT, 'DO328_%s_ALBD.PNG' % k), compress_level=6)
    print(k, 'ALBD', n, 'max change', int(np.abs(A2.astype(np.int16) - A.astype(np.int16)).max()), flush=True)
    if CD:
        C = np.asarray(Image.open(os.path.join(CD, 'DO328_%s_COMP.PNG' % k)).convert('RGB')).copy(); gc, sc = masks(k, C.shape[0])
        C[..., 1] = np.clip(C[..., 1] + 255 * 0.12 * (gc + sc), 0, 255).astype(np.uint8)
        Image.fromarray(C).save(os.path.join(OUT, 'DO328_%s_COMP.PNG' % k), compress_level=6)
