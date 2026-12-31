# Re-solve the TMJ (Fig. 5) photo camera: console points / lines (as cam2b) + wall control heights from the UHQ / blue / lg / capt consensus
import numpy as np, json, math, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam
from scipy.optimize import least_squares
SW = '/home/claude/do328/photosolve/sw/'
GR = json.load(open(SW + 'swd_grid.json')); GX = np.array(GR['X']); GXF = np.array(GR['XF']); GY0, GZ0, GH = GR['Y0'], GR['Z0'], GR['H']
def _bil(G, y, z):
    fy = (y - GY0) / GH; fz = (z - GZ0) / GH
    i = min(max(int(math.floor(fy)), 0), G.shape[0] - 2); j = min(max(int(math.floor(fz)), 0), G.shape[1] - 2)
    ty = min(max(fy - i, 0.0), 1.0); tz = min(max(fz - j, 0.0), 1.0)
    return float(G[i, j] * (1 - ty) * (1 - tz) + G[i + 1, j] * ty * (1 - tz) + G[i, j + 1] * (1 - ty) * tz + G[i + 1, j + 1] * ty * tz)
def sstep(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def FX(y, z):
    s_ = sstep((y - 3.30) / (3.47 - 3.30)); r = _bil(GX, y, z) - 0.001
    return min(s_ * (_bil(GXF, y, z) - 0.040) + (1 - s_) * r, r)
W, H = 1086, 755
import os; PPS = float(os.environ.get("PPS", "10")); K1S = float(os.environ.get("K1S", "0.03"))
PTS = json.load(open(SW + 'pts2.json')); LINES = json.load(open(SW + 'lines2.json'))
WALL = [  # name, (u, v), z0, weight, y0
    ('latch_top', (882.5, 71.7), 2.757, 1.0, 3.40), ('clip_top', (791.7, 11.7), 2.805, 0.6, 3.55),
    ('crease_a', (660, 65), 2.770, 0.4, 3.70), ('crease_b', (760, 55), 2.770, 0.4, 3.58), ('crease_c', (860, 55), 2.770, 0.4, 3.45),
    ('alc_apex', (670, 83), 2.730, 0.7, 3.66)]
if len(sys.argv) > 1 and sys.argv[1] == 'nowall': WALL = []
X = np.array([p[1] for p in PTS]); UV = np.array([p[2] for p in PTS]); Wt = np.array([p[3] for p in PTS])
nl = sum(len(l[3]) for l in LINES); nw = len(WALL)
def lpts(fr):
    out = []; k = 0
    for name, fx, ax, uvs, w in LINES:
        for uv in uvs:
            P = [0, 0, 0]; P['xyz'.index(ax)] = fr[k]
            for a, v in fx.items(): P['xyz'.index(a)] = v
            out.append((P, uv, w)); k += 1
    return out
def wpts(fw): return [((FX(y, z0), y, z0), uv, w) for (n, uv, z0, w, _), y in zip(WALL, fw)]
def res(q):
    p = q[:10]; fr = q[10:10 + nl]; fw = q[10 + nl:]; c = Cam(p, W, H)
    e = ((c.proj(X) - UV) * Wt[:, None]).ravel().tolist()
    for P, uv, w in lpts(fr) + wpts(fw): e += list((c.proj([P])[0] - uv) * w)
    e += [p[7] / PPS, p[8] / PPS, (p[9] + 0.066) / K1S]
    return np.array(e)
p0 = json.load(open(SW + 'cam2b.json'))['p']
best = None
for dc in ([0, 0, 0], [0, 0.1, -0.05], [0, -0.1, -0.08], [0.05, 0, -0.1]):
    q0 = np.r_[np.array(p0[:10]) + np.r_[dc, np.zeros(7)], [3.7] * nl, [w[4] for w in WALL]]
    r = least_squares(res, q0, x_scale='jac', max_nfev=4000)
    if best is None or r.cost < best.cost: best = r
q = best.x; p = q[:10]; c = Cam(p, W, H)
print('C', p[:3].round(3), 'ypr', np.degrees(p[3:6]).round(2), 'f %.0f pp %.1f %.1f k1 %.3f' % (p[6], p[7], p[8], p[9]))
e = c.proj(X) - UV; print('pts rms %.2f' % np.sqrt((e ** 2).sum(1).mean()))
for pt, ee in zip(PTS, e): print('  %-14s %6.1f %6.1f' % (pt[0], *ee))
el = [(c.proj([P])[0] - uv) for P, uv, w in lpts(q[10:10 + nl])]; print('  lines rms %.2f' % np.sqrt((np.array(el) ** 2).sum(1).mean()))
for (n, uv, z0, w, _), y, (P, _, _) in zip(WALL, q[10 + nl:], wpts(q[10 + nl:])):
    print('  wall %-10s y %.3f x %.3f  err %s' % (n, y, P[0], (c.proj([P])[0] - uv).round(1)))
out = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/do328/pst/cam_tmj_r7.json'
json.dump(dict(p=p.tolist(), W=W, H=H), open(out, 'w')); print('->', out)
