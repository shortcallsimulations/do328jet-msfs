# livery r3 (v1.57 review; the author: "circle around pitot tube looks very low quality" -> "can we redo the pitot rings?"):
# the dark rings painted round the probes in the default FUS colour map are soft / jagged (Painter export, a few texels wide at 2.6 mm).
# Per probe: the dark texels within 12 cm of it are fitted with a circle in the skin's tangent plane; if they form a ring, the ring is
# redrawn as an anti-aliased annulus (edge = the texel's own size) in its own median colour over the median skin colour round it.
#   python3 ring_redraw.py <ALBD in> <ALBD out> <raster prefix> <report.json>
import sys, json, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
A_IN, A_OUT, PRE, REP = sys.argv[1:5]; N = 8192
PROBES = {'PROBE_Pitot_L': (0.99, 3.11, 1.85), 'PROBE_Pitot_R': (-0.99, 3.11, 1.85), 'PROBE_Pitot_STBY': (1.135, 3.31, 2.24),
          'PROBE_AOA_L': (1.115, 3.40, 2.51), 'PROBE_AOA_R': (-1.115, 3.40, 2.51), 'PROBE_IceDetector': (-0.62, 2.365, 1.645), 'PROBE_TAT': (0.50, 2.77, 2.74)}
tid = np.fromfile(PRE + '_tid.i32', np.int32); cov = np.nonzero(tid >= 0)[0]
Pm = np.memmap(PRE + '_pos.f32', np.float32, 'r').reshape(-1, 3)
img = np.array(Image.open(A_IN).convert('RGB')); flat = img.reshape(-1, 3); src = flat.copy()
P = np.asarray(Pm[cov])
rep = {}
for nm, c0 in PROBES.items():
    c0 = np.array(c0); m = np.linalg.norm(P - c0, axis=1) < 0.12
    if m.sum() < 200: rep[nm] = 'no texels'; continue
    idx = cov[m]; X = P[m].astype(np.float64); col = src[idx].astype(np.float64); lum = col.mean(1)
    mu = X.mean(0); _, _, vt = np.linalg.svd(X - mu, full_matrices=False); e1, e2 = vt[0], vt[1]
    q = np.c_[(X - mu) @ e1, (X - mu) @ e2]
    dk = lum < 100
    if dk.sum() < 40: rep[nm] = 'no dark ring (%d dark texels)' % dk.sum(); continue
    A = np.c_[2 * q[dk], np.ones(dk.sum())]; bb = (q[dk] ** 2).sum(1); sol = np.linalg.lstsq(A, bb, rcond=None)[0]
    cc = sol[:2]; R0 = np.sqrt(sol[2] + cc @ cc); d = np.linalg.norm(q - cc, axis=1)
    rin, rout = np.percentile(d[dk], [4, 96]); resid = np.abs(d[dk] - R0)
    ok = (0.02 < R0 < 0.10) and (0.003 < rout - rin < 0.025) and (np.percentile(resid, 90) < 0.012)
    if not ok: rep[nm] = {'ring': False, 'R0': round(R0, 4), 'width': round(rout - rin, 4), 'resid90': round(float(np.percentile(resid, 90)), 4)}; continue
    ring_col = np.median(col[dk & (d > rin) & (d < rout)], 0)
    bgm = (d > rout + 0.012) & (d < rout + 0.03) & (lum > 120)
    bg_col = np.median(col[bgm], 0) if bgm.sum() > 20 else np.median(col[~dk], 0)
    # texel size on the surface: median spacing of neighbouring texel positions
    fw = float(np.median(np.linalg.norm(Pm[idx[:2000] + 1] - Pm[idx[:2000]], axis=1)))
    fw = min(max(fw, 0.0015), 0.006)
    rc = 0.5 * (rin + rout); hw = 0.5 * (rout - rin)
    zone = (d > rin - 0.010) & (d < rout + 0.012)
    a = np.clip(0.5 - (np.abs(d - rc) - hw) / fw, 0, 1)[:, None]
    new = bg_col[None, :] * (1 - a) + ring_col[None, :] * a
    flat[idx[zone]] = np.clip(new[zone] + 0.5, 0, 255).astype(np.uint8)
    rep[nm] = {'ring': True, 'centre': (mu + cc[0] * e1 + cc[1] * e2).round(4).tolist(), 'r_in_mm': round(rin * 1e3, 1), 'r_out_mm': round(rout * 1e3, 1),
               'resid90_mm': round(float(np.percentile(resid, 90)) * 1e3, 2), 'ring_col': ring_col.round().tolist(), 'bg_col': bg_col.round().tolist(),
               'texel_mm': round(fw * 1e3, 2), 'texels_written': int(zone.sum())}
    print(nm, rep[nm], flush=True)
Image.fromarray(flat.reshape(img.shape)).save(A_OUT)
json.dump(rep, open(REP, 'w'), indent=1)
for k, v in rep.items():
    if not (isinstance(v, dict) and v.get('ring')): print(k, v)
