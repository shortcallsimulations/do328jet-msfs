# r19: raster the pitot rings (annulus r_in..r_out about each ring centre, measured in the ring plane) into the FUSELAGE UV space
# (UV_TEX, Painter tile 1001: pixel x = u * S, y = (1 - v) * S), 4 x 4 supersampled.  Two 8K bitmaps for Painter fill layers:
#   FUSELAGE_pitotring_mult_srgb.png  - base colour MULTIPLY: 1 outside, M_PaintBlack / paint white (~0.125 sRGB) inside
#   FUSELAGE_pitotring_rough_add.png  - roughness LINEAR DODGE: 0 outside, +0.22 inside (paint 0.33 -> M_PaintBlack 0.55)
#   python3 ring_raster.py <ring_tris.json> <out_dir> [size]
import json, sys, os
import numpy as np
from PIL import Image
RJ, OUT = sys.argv[1], sys.argv[2]; S = int(sys.argv[3]) if len(sys.argv) > 3 else 8192
MULT, ROUGH, SS = 0.125, 0.22, 4
rings = json.load(open(RJ)); cov = np.zeros((S, S), np.float32); rep = {}
for nm, rg in rings.items():
    c = np.array(rg['c']); n = np.array(rg['n']); n /= np.linalg.norm(n); r0, r1 = rg['r_in'], rg['r_out']; hit = 0
    for t in rg['tris']:
        P = np.array(t['p']); U = np.array(t['uv']) * [S, -S] + [0, S]          # texel space
        x0, y0 = np.floor(U.min(0)).astype(int); x1, y1 = np.ceil(U.max(0)).astype(int)
        if x1 - x0 > 600 or y1 - y0 > 600: continue
        xs = (np.arange(x0, x1 + 1)[:, None] + (np.arange(SS) + 0.5) / SS).reshape(-1)
        ys = (np.arange(y0, y1 + 1)[:, None] + (np.arange(SS) + 0.5) / SS).reshape(-1)
        X, Y = np.meshgrid(xs, ys); Q = np.c_[X.ravel(), Y.ravel()]
        T = np.array([[U[1, 0] - U[0, 0], U[2, 0] - U[0, 0]], [U[1, 1] - U[0, 1], U[2, 1] - U[0, 1]]])
        if abs(np.linalg.det(T)) < 1e-12: continue
        bc = np.linalg.solve(T, (Q - U[0]).T).T; w = np.c_[1 - bc.sum(1), bc]
        ins = (w >= -1e-6).all(1)
        if not ins.any(): continue
        Pw = w[ins] @ P; dv = Pw - c; dp = dv - np.outer(dv @ n, n); rr = np.linalg.norm(dp, axis=1)
        inside = (rr >= r0) & (rr <= r1) & (np.abs(dv @ n) < 0.01)          # on the outer skin only (the inner skin is 20 mm in)
        if not inside.any(): continue
        q = Q[ins][inside]; px = np.floor(q[:, 0]).astype(int); py = np.floor(q[:, 1]).astype(int)
        ok = (px >= 0) & (px < S) & (py >= 0) & (py < S)
        np.add.at(cov, (py[ok], px[ok]), 1.0 / (SS * SS)); hit += int(ok.sum())
    rep[nm] = hit / (SS * SS)
cov = np.clip(cov, 0, 1)
ys_, xs_ = np.nonzero(cov > 0)
mult = (1.0 - cov * (1.0 - MULT)); rough = cov * ROUGH
os.makedirs(OUT, exist_ok=True)
Image.fromarray(np.round(mult * 255).astype(np.uint8), 'L').convert('RGB').save(os.path.join(OUT, 'FUSELAGE_pitotring_mult_srgb.png'), optimize=True)
Image.fromarray(np.round(rough * 255).astype(np.uint8), 'L').save(os.path.join(OUT, 'FUSELAGE_pitotring_rough_add.png'), optimize=True)
# per-ring check: texel area vs the annulus area x the local texel density
res = {'texels_per_ring': {k: round(v, 1) for k, v in rep.items()}, 'annulus_m2': round(np.pi * (0.073 ** 2 - 0.058 ** 2), 5),
       'bbox_px': [int(xs_.min()), int(ys_.min()), int(xs_.max()), int(ys_.max())] if len(xs_) else None}
json.dump(res, open(os.path.join(OUT, 'ring_raster.json'), 'w'), indent=1); print(json.dumps(res))
# preview crops around each ring
for nm, rg in rings.items():
    U = np.array([u for t in rg['tris'] for u in t['uv']]) * [S, -S] + [0, S]
    m = cov[max(0, int(U[:, 1].min())):int(U[:, 1].max()), max(0, int(U[:, 0].min())):int(U[:, 0].max())]
    if m.size: Image.fromarray(np.round(255 - m * 255).astype(np.uint8)).save(os.path.join(OUT, 'crop_%s.png' % nm))
