import sys, numpy as np
sys.path.insert(0, '.')
from wtn_lib import Geo
from PIL import Image, ImageDraw
def plot(g, L, uv, fn, scale=100, pad=0.1, colour='ratio'):
    sel = np.isin(g.TL[:, 0], L) & np.isin(g.TL[:, 1], L) & np.isin(g.TL[:, 2], L)
    TT = g.TL[sel]; li = np.searchsorted(L, TT); U = uv[li]; X = g.V[g.LV[TT]]
    a3 = 0.5 * np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1)
    f1 = U[:, 1] - U[:, 0]; f2 = U[:, 2] - U[:, 0]; a2 = 0.5 * (f1[:, 0] * f2[:, 1] - f1[:, 1] * f2[:, 0])
    r = a2 / np.maximum(a3, 1e-12)
    lo = U.reshape(-1, 2).min(0) - pad; hi = U.reshape(-1, 2).max(0) + pad
    W, H = ((hi - lo) * scale).astype(int)
    im = Image.new('RGB', (W, H), (25, 25, 25)); dr = ImageDraw.Draw(im)
    for k in np.argsort(a3)[::-1]:
        pts = [((U[k, j, 0] - lo[0]) * scale, H - (U[k, j, 1] - lo[1]) * scale) for j in range(3)]
        x = np.log2(max(r[k], 1e-3))
        if r[k] < 0: c = (255, 0, 255)
        elif x < 0: c = (int(255 * min(1, -x)), int(200 * (1 - min(1, -x))) + 40, 40)
        else: c = (40, int(200 * (1 - min(1, x))) + 40, int(255 * min(1, x)))
        dr.polygon(pts, fill=c)
    im.save(fn); return im.size
