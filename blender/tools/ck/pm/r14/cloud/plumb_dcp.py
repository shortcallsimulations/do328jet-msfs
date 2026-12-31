import numpy as np, json
from PIL import Image
from scipy.ndimage import gaussian_filter1d
im = np.asarray(Image.open('ph/dcp_centre.jpg').convert('RGB')).astype(float); L = im.mean(2); Hh, Ww = L.shape
def cross(c, lo, hi, up=True, k=4):
    mid = (lo+hi)/2
    for i in range(k, len(c)-k):
        a, b = c[i-1], c[i]
        if up and a < mid <= b and c[i-k:i].min() < lo and c[i:i+k].max() > hi: return i-1 + (mid-a)/(b-a)
        if not up and a > mid >= b and c[i-k:i].max() > hi and c[i:i+k].min() < lo: return i-1 + (a-mid)/(a-b)
    return None
def colpts(xs, y0, y1, lo, hi, up):
    out = []
    for x in xs:
        c = gaussian_filter1d(L[y0:y1, x-1:x+2].mean(1), 0.6); r = cross(c, lo, hi, up)
        if r is not None: out.append((x, y0+r))
    return out
def rowpts(ys, x0, x1, lo, hi, up, rev=False):
    out = []
    for y in ys:
        r = gaussian_filter1d(L[y-1:y+2, x0:x1].mean(0), 0.6)
        if rev: r = r[::-1]
        i = cross(r, lo, hi, up)
        if i is not None: out.append(((x1-1-i) if rev else (x0+i), y))
    return out
lines = {}
lines['railL_low'] = colpts(range(20, 700, 20), 235, 345, 100, 140, True)
lines['railR_low'] = colpts(range(1920, 2570, 20), 235, 345, 100, 140, True)
lines['railL_up'] = colpts(range(20, 520, 20), 150, 300, 110, 150, False)
lines['railR_up'] = colpts(range(2050, 2570, 20), 150, 300, 110, 150, False)
lines['apL'] = rowpts(range(480, 830, 20), 0, 420, 175, 200, True)
lines['apR'] = rowpts(range(480, 830, 20), 2150, 2576, 175, 200, True, rev=True)
for k, v in lines.items(): print(k, len(v), [(round(a, 1), round(b, 1)) for a, b in v])
json.dump(lines, open('plumb_dcp_lines.json', 'w'))
