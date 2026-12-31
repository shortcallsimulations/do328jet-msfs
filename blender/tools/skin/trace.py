# ridge tracing of thin lines (joints / laps) in an unwrap.  trace(f, 'h', s0, s1, th_start, w) -> [(sta, th)], 'v': (th0, th1, sta_start, w_mm)
import json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_laplace
_cache = {}
def load(f):
    if f not in _cache:
        m = json.load(open(f + '.json')); a = np.asarray(Image.open(f).convert('L')).astype(float)
        r = -gaussian_laplace(a, 1.6); r = np.abs(r)       # dark or bright thin line
        _cache[f] = (m, a, r)
    return _cache[f]
def trace(f, mode, a0, a1, start, w, step=None, smooth=3):
    m, a, r = load(f); mm = m['mm']; dth = m['dth']
    px = lambda s: (s / 1000.0 - m['y0']) / (mm / 1000.0); py = lambda t: (t - m['th0']) / dth
    out = []
    if mode == 'h':                 # along STA, line at angle ~start, search +-w deg
        cur = py(start); W = w / dth
        for X in range(int(px(a0)), int(px(a1))):
            lo, hi = int(max(cur - W, 0)), int(min(cur + W, r.shape[0] - 1))
            col = gaussian_filter(r[lo:hi, max(X - 2, 0):X + 3].mean(1), 1.0)
            k = lo + int(np.argmax(col)); cur = 0.7 * cur + 0.3 * k
            out.append((m['y0'] * 1000 + X * mm, m['th0'] + k * dth, float(col.max())))
    else:                           # along angle, line at STA ~start (mm), search +-w mm
        cur = px(start); W = w / mm
        for Yp in range(int(py(a0)), int(py(a1))):
            lo, hi = int(max(cur - W, 0)), int(min(cur + W, r.shape[1] - 1))
            row = gaussian_filter(r[max(Yp - 2, 0):Yp + 3, lo:hi].mean(0), 1.0)
            k = lo + int(np.argmax(row)); cur = 0.7 * cur + 0.3 * k
            out.append((m['y0'] * 1000 + k * mm, m['th0'] + Yp * dth, float(row.max())))
    o = np.array(out)
    if smooth and len(o) > 2 * smooth:
        k = np.ones(2 * smooth + 1) / (2 * smooth + 1)
        idx = 1 if mode == 'h' else 0
        o[smooth:-smooth, idx] = np.convolve(o[:, idx], k, mode='valid')
    return o
def summary(o, mode, n=12):
    sel = np.linspace(0, len(o) - 1, n).astype(int)
    return [(round(o[i, 0]), round(o[i, 1], 1)) for i in sel]
