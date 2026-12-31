# Nose lap / FR10 joint re-draw (the author 2026-11-29: "some wavyness in the rivet lines near the nose").  The skin joints were drawn by
# raster_r4 as POINT-SAMPLED Gaussians (sigma 1.4 mm on a 2.6 mm texel) and baked: where a joint runs diagonally across the texels (the
# nose lap from the radome joint to FR10, the curved FR10 joint) the groove is a staircase, which the sim shows as a rope along the lap.
# Here every texel within max(4 sig, 6) + 2 mm of those two polylines is in-painted and the groove re-drawn anti-aliased and WIDER
# (sig 2.8 mm instead of 1.4, depth fitted to the same integrated tilt): h = -A exp(-d^2 / 2 sig^2),
# d measured on the skin per 8 x 8 subsample through the texel's triangle (same metric as raster_r4: (STA, polar angle x local R)),
# normals averaged per texel; the rivets whose domes reach into the band are re-drawn there exactly as riv_d_compose (8 mm, 0.40).
#   python3 riv_f_lap.py <raster prefix> <in NORM png> <out png> <report json> [sigma mm, 2.8]
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, '/home/claude/do328/riv')
PRE, NIN, NOUT, REP = sys.argv[1:5]; SIG = float(sys.argv[5]) if len(sys.argv) > 5 else 2.8
N = 8192; K = 0.97; S = 8; BAND = max(4.0 * SIG, 6.0)
src = open('/home/claude/do328/skin/raster_r4.py').read()
pre = src[:src.index('# ---- per-texel evaluation')]; helpers = src[src.index('# ---- per-texel evaluation'):src.index('def evaluate(')]
_argv = sys.argv; sys.argv = ['x', '/home/claude/do328/fus157/fus_tex_v157.npz', '/tmp']
G = {'__name__': 'r4tables'}; exec(pre + helpers, G); sys.argv = _argv
F, LAPS, POLY_J, poly_dist = G['F'], G['LAPS'], G['POLY_J'], G['poly_dist']
LINES = [LAPS[0], POLY_J[0]]                                     # nose lap (STA 2060-4440), FR10 curved joint (STA 4368-4523)
CL = np.load(PRE + '_class.npy', mmap_mode='r').reshape(-1); POS = np.memmap(PRE + '_pos.f32', np.float32, 'r').reshape(-1, 3)
TID = np.memmap(PRE + '_tid.i32', np.int32, 'r').reshape(-1); TT = np.fromfile(PRE + '_tris.f32', np.float32).reshape(-1, 3, 8)
def sar(P):                                                      # world (m) -> s mm, polar a deg, R mm
    s = P[:, 1] * 1000.0; zc = np.interp(P[:, 1], F.Y, F.ZC); ax = np.abs(P[:, 0]); dz = P[:, 2] - zc
    return s, np.degrees(np.arctan2(ax, dz)), np.hypot(ax, dz) * 1000.0
def dist(P):
    s, a, R = sar(P); d = np.full(len(s), 1e9)
    for pts in LINES:
        m = (s > pts[:, 0].min() - 20) & (s < pts[:, 0].max() + 20)
        if m.any(): d[m] = np.minimum(d[m], poly_dist(s[m], a[m], R[m], pts)[0])
    return d
# ---- band texels
cand = np.nonzero(CL == 1)[0]; Pc = np.asarray(POS[cand], np.float64); sc_ = Pc[:, 1] * 1000
k = (sc_ > 2000) & (sc_ < 4600); cand, Pc = cand[k], Pc[k]
dc = dist(Pc); band = cand[dc < BAND + 2.0]; dband = dc[dc < BAND + 2.0]
ty, tx = band // N, band % N
tri = np.asarray(TID[band]); t = TT[tri]
uv = t[:, :, :2].astype(np.float64) * N - 0.5; Pw = t[:, :, 2:5].astype(np.float64)
Mx = np.linalg.pinv(np.concatenate([uv, np.ones((len(t), 3, 1))], 2)) @ Pw          # world = [x y 1] @ Mx
sub = (np.arange(S) + 0.5) / S - 0.5; sxs, sys_ = np.meshgrid(sub, sub); sxs = sxs.ravel(); sys_ = sys_.ravel()
def world(px, py, i):                                            # px, py: (n_tex, n_sub) pixel coords for texels i
    return (px[..., None] * Mx[i, 0][:, None, :] + py[..., None] * Mx[i, 1][:, None, :] + Mx[i, 2][:, None, :])
EPS = 0.05
def groove_tilt(A, chunk=4000):
    """per band texel: mean over subsamples of (n - z) for the groove with depth A mm"""
    out = np.zeros((len(band), 3))
    for c0 in range(0, len(band), chunk):
        i = np.arange(c0, min(c0 + chunk, len(band)))
        px = tx[i][:, None] + sxs[None]; py = ty[i][:, None] + sys_[None]
        def h(px_, py_):
            W = world(px_, py_, i).reshape(-1, 3); d = dist(W).reshape(px_.shape); return -A * np.exp(-0.5 * (d / SIG) ** 2)
        h0 = h(px, py); hx = (h(px + EPS, py) - h0) / EPS; hy = (h(px, py + EPS) - h0) / EPS
        n = np.stack([-K * hx, -K * hy, np.ones_like(hx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        out[i] = n.mean(1) - np.array([0, 0, 1.0])
    return out
# ---- rivets (as riv_d_compose) whose domes reach the band
E = {}; exec(open('/home/claude/do328/riv/riv_e_sim.py').read().split('def base(')[0], E)
X, Y, JX, JY, SM = E['rivets']()
bset = {int(b): j for j, b in enumerate(band)}
rdev = np.zeros((len(band), 3)); rfoot = np.zeros(N * N, bool) if False else None
foot = set()
near = cKDTree(np.stack([tx, ty], 1)).query_ball_point(np.stack([X, Y], 1), 6.0)
Rm = 4.0; AMP = 0.40
for r_i, lst in enumerate(near):
    if not lst: continue
    jx, jy = JX[r_i], JY[r_i]; Gm = np.array([[jx @ jx, jx @ jy], [jx @ jy, jy @ jy]]); ext = np.sqrt(np.diag(np.linalg.inv(Gm))) * Rm
    for yy in range(int(np.floor(Y[r_i] - ext[1])) - 1, int(np.ceil(Y[r_i] + ext[1])) + 2):
        for xx in range(int(np.floor(X[r_i] - ext[0])) - 1, int(np.ceil(X[r_i] + ext[0])) + 2):
            g = yy * N + xx; foot.add(g)
            j = bset.get(g)
            if j is None: continue
            dx = xx + sxs - X[r_i]; dy = yy + sys_ - Y[r_i]
            wv = np.outer(dx, jx) + np.outer(dy, jy); d2 = (wv * wv).sum(1); q = 1 - d2 / (Rm * Rm); m = q > 0
            if not m.any(): continue
            f = np.where(m, -4 * AMP * q / (Rm * Rm), 0.0); gx = f * (wv @ jx); gy = f * (wv @ jy)
            n = np.stack([-K * gx, -K * gy, np.ones_like(gx)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
            rdev[j] += n.mean(0) - np.array([0, 0, 1.0])
# ---- in-paint the band (weights: skin texels outside the band and outside every rivet footprint)
NI = np.asarray(Image.open(NIN).convert('RGB')); NO = NI.copy()
y0, y1 = int(ty.min()) - 8, int(ty.max()) + 9; x0, x1 = int(tx.min()) - 8, int(tx.max()) + 9
v = NI[y0:y1, x0:x1].astype(np.float32) / 127.5 - 1.0
cl = np.asarray(CL.reshape(N, N)[y0:y1, x0:x1])
bm = np.zeros(cl.shape, bool); bm[ty - y0, tx - x0] = True
fm = np.zeros(cl.shape, bool)
for g in foot:
    yy, xx = divmod(g, N)
    if y0 <= yy < y1 and x0 <= xx < x1: fm[yy - y0, xx - x0] = True
w = ((~bm) & (~fm) & (cl == 1)).astype(np.float32)
fill = np.stack([ndimage.gaussian_filter(v[..., c] * w, 2.0) for c in range(3)], -1) / np.maximum(ndimage.gaussian_filter(w, 2.0), 1e-6)[..., None]
base = fill[ty - y0, tx - x0]
old = v[ty - y0, tx - x0]
# ---- depth: match the old groove's integrated tilt (sum of |n_xy| over the band, rivet texels excluded) - same line strength, wider
#      (the 1.4 mm groove is narrower than a texel: any 1-texel line steps along a diagonal; sigma >= ~1 texel does not)
clean = np.array([int(b) not in foot for b in band])
g1 = groove_tilt(1.0)
e_old = np.linalg.norm((old - base)[clean][:, :2], axis=1).sum(); e_mod = np.linalg.norm(g1[clean][:, :2], axis=1).sum()
A = float(e_old / max(e_mod, 1e-9))
gA = groove_tilt(A)
new = base + gA + rdev; new /= np.linalg.norm(new, axis=1, keepdims=True)
o8 = np.clip(np.round((new + 1.0) * 127.5), 0, 255).astype(np.uint8)
NO[ty, tx] = o8
Image.fromarray(NO).save(NOUT, optimize=False)
rep = dict(lines=['LAPS[0] nose lap STA %.0f-%.0f' % (LINES[0][:, 0].min(), LINES[0][:, 0].max()), 'POLY_J[0] FR10 joint'], band_texels=int(len(band)),
           rivet_texels_in_band=int((~clean).sum()), sigma_mm=SIG, depth_fit_mm=round(A, 4), energy_old=float(e_old), energy_model_A1=float(e_mod),
           max_change=int(np.abs(o8.astype(int) - NI[ty, tx].astype(int)).max()))
json.dump(rep, open(REP, 'w'), indent=1); print(rep)
