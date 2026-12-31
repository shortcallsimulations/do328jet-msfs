# r7d decorations on the explicit sill (cloud): 4 vent grilles on the top curve (HQ / UHQ photos: rounded slots with a dark mesh,
# a thin rim, the 4th one aft is new with the sill now running to the window's aft corner), lip along the glass line, screw cap point.
#   python3 deco3.py [out_dir]       (reads pst_sdf3.py's header for the profile)
import numpy as np, json, sys, math
R7 = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/do328/pst/r7d'
sys.argv = [sys.argv[0], '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/r7c/deco_tmp']
src = open('/home/claude/do328/pst/pst_sdf3.py').read().split('# ------------------------------------------------ helpers')[0]
g = {'__name__': 'deco3'}; exec(compile(src, 'pst_sdf3_head', 'exec'), g)
sill_profile = g['sill_profile']; PRM = g['PRM']
NS = 200
def top_curve(y):
    """(points (NS,2) glass -> nose, cumulative arc length) of the sill's top bezier at y"""
    P, inf = sill_profile(y); xn, zn = inf['xn'], inf['zn']
    G = np.array([inf['xg'], inf['zg']]); T0 = np.array([xn + 0.014, zn + 0.006]); d = G - T0
    K = T0 + np.array([PRM['BULGE'][0] * d[0], PRM['BULGE'][1] * d[1]])
    t = np.linspace(0, 1, NS)[:, None]; C = (1 - t) ** 2 * G + 2 * (1 - t) * t * K + t ** 2 * T0
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; return C, L
_cache = {}
def tc(y):
    k = round(y, 5)
    if k not in _cache: _cache[k] = top_curve(y)
    return _cache[k]
def at(y, s, h):
    """3D point on the top surface at STA y, arc length s from the glass edge, h proud along the surface normal (up / inboard)"""
    C, L = tc(y); s = min(max(s, 0.0), L[-1]); i = min(max(int(np.searchsorted(L, s)), 1), NS - 1)
    u = (s - L[i - 1]) / max(L[i] - L[i - 1], 1e-12); p = C[i - 1] * (1 - u) + C[i] * u
    tg = C[i] - C[i - 1]; tg /= np.linalg.norm(tg); n = np.array([tg[1], -tg[0]])
    if n[1] < 0: n = -n
    return np.array([p[0] + n[0] * h, y, p[1] + n[1] * h])
GR = [(3.635, 0.140), (3.800, 0.140), (3.965, 0.140), (4.130, 0.140)]   # r7d: 4th grille aft (HQ shows four)
W, RIM, FC = 0.0135, 0.0016, 0.30
H_FLOOR, H_RIM, H_EDGE = 0.00035, 0.00075, 0.00005
verts, faces, mats, kinds = [], [], [], []
def ring(yc, Lg, Wd, h, n_side=30, n_end=10):
    """closed stadium outline in (y, s) around the band centre, mapped onto the surface at height h (CCW seen from above)"""
    sc = FC * tc(yc)[1][-1]; Lh, Wh = Lg / 2, Wd / 2; a = Lh - Wh; pts = []
    for k in range(n_side): y = yc - a + 2 * a * k / n_side; pts.append((y, -Wh))
    for k in range(n_end): th = -math.pi / 2 + math.pi * k / n_end; pts.append((yc + a + Wh * math.cos(th), Wh * math.sin(th)))
    for k in range(n_side): y = yc + a - 2 * a * k / n_side; pts.append((y, Wh))
    for k in range(n_end): th = math.pi / 2 + math.pi * k / n_end; pts.append((yc - a + Wh * math.cos(th), Wh * math.sin(th)))
    return [at(y, sc + s_, h) for (y, s_) in pts]
def add_ring(r):
    o = len(verts); verts.extend(r); return list(range(o, o + len(r)))
def loft(ra, rb, m, kind=None):
    n = len(ra)
    for k in range(n):
        k2 = (k + 1) % n; faces.append([ra[k], ra[k2], rb[k2], rb[k]]); mats.append(m); kinds.append(kind)
for yc, Lg in GR:
    r_out = add_ring(ring(yc, Lg + 2 * RIM, W + 2 * RIM, H_EDGE))      # rim foot on the sill
    r_top = add_ring(ring(yc, Lg + RIM, W + RIM, H_RIM))               # rim crest
    r_in = add_ring(ring(yc, Lg, W, H_RIM))                            # rim inner edge
    r_fl = add_ring(ring(yc, Lg, W, H_FLOOR))                          # floor edge (mesh)
    loft(r_out, r_top, 0); loft(r_top, r_in, 0); loft(r_in, r_fl, 0, (yc, Lg))
    # floor: strips across the slot (dark grille material)
    sc = FC * tc(yc)[1][-1]; nu, nv = 36, 6; a = Lg / 2 - W / 2; o = len(verts)
    for i in range(nu + 1):
        y = yc - Lg / 2 + Lg * i / nu; dy = abs(y - yc); w = W / 2 if dy <= a else math.sqrt(max(0.0, (W / 2) ** 2 - (dy - a) ** 2))
        for j in range(nv + 1): verts.append(at(y, sc - w + 2 * w * j / nv, H_FLOOR))
    for i in range(nu):
        for j in range(nv):
            q = o + i * (nv + 1) + j; faces.append([q, q + nv + 1, q + nv + 2, q + 1]); mats.append(1); kinds.append(None)
# lip along the glass line (half-round 2.2 mm), forward of the post corner to 1 cm before the rounded aft end
rings_l = []
for y in np.arange(PRM['Y_SEAM'] - 0.085, PRM['Y_END'] - PRM['END_R'] - 0.004, 0.004):
    C, L = tc(y); G = C[0]; d = (C[3] - C[0]) / np.linalg.norm(C[3] - C[0]); n = np.array([d[1], -d[0]]); n = n if n[1] > 0 else -n
    gg = np.array([G[0] - 0.0004, G[1]])
    rings_l.append([np.array([q[0], y, q[1]]) for q in [gg + d * (0.0024 - 0.0024 * math.cos(a_)) + n * (0.0020 * math.sin(a_)) for a_ in np.linspace(0, math.pi, 7)]])
o = len(verts); m = 7
for sec in rings_l: verts += sec
for i in range(len(rings_l) - 1):
    for j in range(m - 1):
        a_ = o + i * m + j; faces.append([a_, a_ + 1, a_ + m + 1, a_ + m]); mats.append(0); kinds.append(None)
V = np.array(verts); F = np.array(faces)
# orient: every face's normal up / inboard (same side as the surface normal at its centre)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 0]]); cen = V[F].mean(1)
ref = []
for c in cen:
    C, L = tc(c[1]); i = int(np.argmin(np.linalg.norm(C - c[[0, 2]], axis=1))); i = min(max(i, 1), NS - 1)
    tg = C[i] - C[i - 1]; tg /= np.linalg.norm(tg); n = np.array([tg[1], -tg[0]]); n = n if n[1] > 0 else -n; ref.append([n[0], 0.0, n[1]])
ref = np.array(ref)
# inner rim walls (perpendicular to the surface): face the slot's centre line
for k, kd in enumerate(kinds):
    if kd is None: continue
    yc, Lg = kd; c = cen[k]; a = Lg / 2 - W / 2; yq = min(max(c[1], yc - a), yc + a)
    ctr = at(yq, FC * tc(yq)[1][-1], H_FLOOR); ref[k] = ctr - c
flip = (fn * ref).sum(1) < 0; F[flip] = F[flip][:, ::-1]
old = json.load(open('/home/claude/do328/pst/r7c/deco_L.json'))
json.dump({'grilles': GR, 'cap': old['cap'], 'band_f': FC, 'rim': RIM, 'h': [H_FLOOR, H_RIM]}, open(R7 + '/deco_L.json', 'w'), indent=1)
np.savez_compressed(R7 + '/deco_L.npz', V=V.astype(np.float32), F=F.astype(np.int32), M=np.array(mats, np.int32))
print('deco', len(V), len(F), 'flipped', int(flip.sum()))
# r7d: the screw cap re-seated on the (flared) foot: the UHQ / blue mean cap point projected along its normal onto the foot mesh
_d = np.load(R7 + '/foot_L.npz'); _T = _d['V'].astype(float)[_d['F']]
_hs = [v for v in old['cap'].values() if v]; _c = np.mean([h[0] for h in _hs], 0); _n = np.mean([h[1] for h in _hs], 0); _n /= np.linalg.norm(_n)
_o = _c - _n * 0.04; _e1 = _T[:, 1] - _T[:, 0]; _e2 = _T[:, 2] - _T[:, 0]; _p = np.cross(_n, _e2); _det = (_e1 * _p).sum(1); _ok = np.abs(_det) > 1e-14
_inv = np.where(_ok, 1 / np.where(_ok, _det, 1), 0); _s = _o - _T[:, 0]; _u = (_s * _p).sum(1) * _inv; _q = np.cross(_s, _e1); _v = (_q * _n).sum(1) * _inv; _t = (_q * _e2).sum(1) * _inv
_m = _ok & (_u >= 0) & (_v >= 0) & (_u + _v <= 1)
if _m.any():
    _i = np.where(_m)[0][np.argmax(_t[_m])]; _nc = _o + _n * _t[_i]; _fn = np.cross(_e1[_i], _e2[_i]); _fn /= np.linalg.norm(_fn); _fn = _fn if _fn @ _n > 0 else -_fn
    dj = json.load(open(R7 + '/deco_L.json')); dj['cap'] = {'r7d_proj': [_nc.tolist(), _fn.tolist()]}; json.dump(dj, open(R7 + '/deco_L.json', 'w'), indent=1)
    print('cap', np.round(_nc, 4), 'shift mm', round((_t[_i] - 0.04) * 1000, 1))
