#!/usr/bin/env python3
"""Quick shaded views of the yoke surface (vertex splatting with a z-buffer) for shape checks against the photos.
usage: python3 yoke_view.py <dir with _P.npy/_F.npy> <out.png> [view ...]
views: name:az:el (deg; az 0 = from aft looking forward, + = from the right; el + = from above)"""
import sys, math
import numpy as np
from PIL import Image

def normals(P, F):
    n = np.zeros_like(P); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3): np.add.at(n, F[:, k], fn)
    return n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]

def render(P, N, az, el, size=520, scale=1.45, extra=None):
    a, e = math.radians(az), math.radians(el)
    # camera looks along -d (d = direction from object to camera); object frame x outboard(+left as seen from aft), y aft, z up
    d = np.array([-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    right = np.cross(np.array([0, 0, 1.0]), d); right /= np.linalg.norm(right); up = np.cross(d, right)
    # seen from aft (az 0): +x (outboard) appears on the left -> screen u = -x
    u = P @ right; v = P @ up; dep = P @ d
    W, H = size, int(size * 0.75)
    cx = (u.max() + u.min()) / 2; cv = (v.max() + v.min()) / 2
    px = np.round(W / 2 + (u - cx) * scale).astype(int); py = np.round(H / 2 - (v - cv) * scale).astype(int)
    L = np.array([0.35, 0.55, 0.75]); L = L / np.linalg.norm(L)
    lam = np.clip(N @ L, 0, 1); hv = (L + d) / np.linalg.norm(L + d); spec = np.clip(N @ hv, 0, 1) ** 40
    face = (N @ d) > -0.2
    col = 0.18 + 0.62 * lam + 0.5 * spec
    img = np.full((H, W), 0.93); zb = np.full((H, W), -1e9)
    for ox, oy in [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]:
        x = px + ox; y = py + oy; ok = face & (x >= 0) & (x < W) & (y >= 0) & (y < H)
        idx = y[ok] * W + x[ok]; dd = dep[ok]; cc = col[ok]
        o = np.lexsort((dd, idx)); idx, dd, cc = idx[o], dd[o], cc[o]
        last = np.r_[idx[1:] != idx[:-1], True]
        idx, dd, cc = idx[last], dd[last], cc[last]
        zf = zb.ravel(); im = img.ravel(); better = dd > zf[idx]
        zf[idx[better]] = dd[better]; im[idx[better]] = cc[better]
    return np.clip(img, 0, 1)

def main():
    d = sys.argv[1]; out = sys.argv[2]
    P = np.load(d + '/_P.npy'); F = np.load(d + '/_F.npy'); N = normals(P, F)
    views = sys.argv[3:] or ['aft:0:0', 'pilot:0:35', 'quarter:35:25', 'side:90:0', 'top:0:89', 'below_fwd:160:-20']
    tiles = []
    for vw in views:
        nm, az, el = vw.split(':'); tiles.append(render(P, N, float(az), float(el)))
    cols = 3; rows = (len(tiles) + cols - 1) // cols; H, W = tiles[0].shape
    sheet = np.ones((rows * H, cols * W))
    for i, t in enumerate(tiles): sheet[(i // cols) * H:(i // cols + 1) * H, (i % cols) * W:(i % cols + 1) * W] = t
    Image.fromarray((sheet * 255).astype(np.uint8)).save(out)

if __name__ == '__main__':
    main()
