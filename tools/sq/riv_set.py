# Rivet re-draw for a 4K set (WNG / TAIL / NAC): rivets detected in the deployed normal map itself (small round bumps: divergence peak,
# isotropic, radial tilt pattern), old bump in-painted, every rivet re-drawn as a DIA mm anti-aliased dome sized on the skin through the
# triangle Jacobian of the set raster (set_raster.py) - same tangent convention as the map (n_xy = -K dh/dpx, verified: centre dnx/dx,
# dny/dy > 0 on 97 % of the bumps).   python3 riv_set.py <NORM in> <raster prefix> <N> <out png> <report json> [DIA AMP]
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
NIN, PRE, N, NOUT, REP = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
DIA = float(sys.argv[6]) if len(sys.argv) > 6 else 8.0; AMP = float(sys.argv[7]) if len(sys.argv) > 7 else 0.40
K = 0.97; S = 8; Rm = DIA / 2
NI = np.asarray(Image.open(NIN).convert('RGB')); V = NI.astype(np.float32) / 127.5 - 1
nx, ny = V[..., 0], V[..., 1]
TID = np.fromfile(PRE + '_tid.i32', np.int32).reshape(N, N); TT = np.fromfile(PRE + '_tris.f32', np.float32).reshape(-1, 3, 8)
cov = TID >= 0
dxx = np.zeros_like(nx); dyy = np.zeros_like(ny); dxx[:, 1:-1] = (nx[:, 2:] - nx[:, :-2]) / 2; dyy[1:-1, :] = (ny[2:, :] - ny[:-2, :]) / 2
Dv = dxx + dyy
pk = (Dv == ndimage.maximum_filter(Dv, size=3)) & (Dv > 0.08) & cov
iso = np.minimum(dxx, dyy) / np.maximum(np.maximum(dxx, dyy), 1e-6) > 0.35
# radial pattern in a 5x5 window: tilt vectors point away from the centre
oy, ox = np.mgrid[-2:3, -2:3]; rr = np.hypot(ox, oy); rr[2, 2] = 1
ys, xs = np.nonzero(pk & iso)
keep = []
for y, x in zip(ys, xs):
    if y < 3 or x < 3 or y > N - 4 or x > N - 4: continue
    wx = nx[y - 2:y + 3, x - 2:x + 3]; wy = ny[y - 2:y + 3, x - 2:x + 3]
    rad = (wx * ox + wy * oy) / rr; tang = np.abs(wx * oy - wy * ox) / rr
    ring = (rr >= 1) & (rr <= 2.3)
    mag = np.hypot(wx, wy)[ring]
    if rad[ring].mean() > 0.03 and rad[ring].mean() > 1.5 * tang[ring].mean() and (np.hypot(wx, wy)[rr > 2.3] < 0.5 * mag.max()).all():
        keep.append((y, x))
keep = np.array(keep)
print('candidates', len(ys), 'rivets', len(keep), flush=True)
# sub-pixel centre: D-weighted centroid in 3x3
C = []
for y, x in keep:
    w = np.clip(Dv[y - 1:y + 2, x - 1:x + 2], 0, None); s = w.sum()
    C.append((x + (w.sum(0) @ np.array([-1, 0, 1])) / s, y + (w.sum(1) @ np.array([-1, 0, 1])) / s))
C = np.array(C)
# triangle Jacobian (world mm per px) at each centre
tri = TID[keep[:, 0], keep[:, 1]]; t = TT[tri]; uv = t[:, :, :2].astype(np.float64) * N - 0.5; Pw = t[:, :, 2:5].astype(np.float64) * 1000
Mx = np.linalg.pinv(np.concatenate([uv, np.ones((len(t), 3, 1))], 2)) @ Pw
JX, JY = Mx[:, 0], Mx[:, 1]
mmpx = np.sqrt(np.abs(np.linalg.norm(np.cross(JX, JY), axis=1)))
# in-paint the old bumps (texels within 2.2 px of a centre), then add the domes
mask = np.zeros((N, N), bool)
for (y, x) in keep: mask[max(0, y - 2):y + 3, max(0, x - 2):x + 3] |= (np.hypot(*np.mgrid[-2:3, -2:3]) <= 2.3)[:min(y + 3, N) - max(0, y - 2), :min(x + 3, N) - max(0, x - 2)]
mask &= cov
w = ((~mask) & cov).astype(np.float32)
num = np.stack([ndimage.gaussian_filter(V[..., c] * w, 1.5) for c in range(3)], -1); den = ndimage.gaussian_filter(w, 1.5)
base = V.copy(); fill = num / np.maximum(den, 1e-6)[..., None]; base[mask] = fill[mask]
dev = np.zeros_like(V); hit = np.zeros((N, N), bool)
sub = (np.arange(S) + 0.5) / S - 0.5; sx, sy = np.meshgrid(sub, sub); sx = sx.ravel(); sy = sy.ravel()
for i in range(len(C)):
    jx, jy = JX[i], JY[i]; G = np.array([[jx @ jx, jx @ jy], [jx @ jy, jy @ jy]])
    if abs(np.linalg.det(G)) < 1e-9: continue
    ext = np.sqrt(np.diag(np.linalg.inv(G))) * Rm
    for ty in range(int(np.floor(C[i, 1] - ext[1])) - 1, int(np.ceil(C[i, 1] + ext[1])) + 2):
        for tx in range(int(np.floor(C[i, 0] - ext[0])) - 1, int(np.ceil(C[i, 0] + ext[0])) + 2):
            if not (0 <= ty < N and 0 <= tx < N) or not cov[ty, tx]: continue
            dx = tx + sx - C[i, 0]; dy = ty + sy - C[i, 1]
            wv = np.outer(dx, jx) + np.outer(dy, jy); d2 = (wv * wv).sum(1); q = 1 - d2 / (Rm * Rm); m = q > 0
            if not m.any(): continue
            f = np.where(m, -4 * AMP * q / (Rm * Rm), 0.0); gx = f * (wv @ jx); gy = f * (wv @ jy)
            n = np.stack([-K * gx, -K * gy, np.ones_like(gx)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
            dev[ty, tx] += n.mean(0) - np.array([0, 0, 1.0]); hit[ty, tx] = True
out = base + dev; out /= np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-9)
o8 = np.clip(np.round((out + 1) * 127.5), 0, 255).astype(np.uint8)
NO = NI.copy(); upd = mask | hit; NO[upd] = o8[upd]
Image.fromarray(NO).save(NOUT)
rep = dict(rivets=int(len(C)), candidates=int(len(ys)), mm_per_px_p50=float(np.median(mmpx)), texels_changed=int(upd.sum()), dia_mm=DIA, amp=AMP)
np.save(NOUT + '.centres.npy', C)
json.dump(rep, open(REP, 'w'), indent=1); print(rep)
