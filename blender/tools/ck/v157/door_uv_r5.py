# Gear doors UV r5 (= r3 per door; Lower doors pinned to their Middle door along the shared edge)
# Gear doors UV r3 (2026-11-12, livery r3 round; the author in-sim: door "almost looks like wet paint" + paint-kit check).
# r1 (gd_uv.py) interpolated (STA, angle round the section) -> template UV; the belly bulge makes that angle non-monotonic and vertices
# outside the sample hull fell back to the nearest sample -> the door islands folded over themselves in a zigzag (streaky normals,
# smeared confetti, unpaintable in a kit).
# r3: per door outer skin (M_Blockout faces, closed pose) a Poisson solve: the UV gradient of every door triangle should equal the
# fuselage template's own UV gradient there (inverse-distance mean of the 16 nearest visible template triangles, projected into the door
# triangle's plane), with the door boundary vertices that meet the visible skin (< 12 mm) PINNED to that skin's UV (closest point,
# barycentric).  So the door fills its hole in the template with the template's own scale / direction (also where the template is not
# isotropic, e.g. the belly under the nose) and meets the skin round it exactly.
#   python3 door_uv_r5.py <gd_dump.json> <set_FUS.npz (door-less skin, glTF v down)> <out gd_uv_r3.json>
import sys, json, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import lsqr
DUMP, SET, OUT = sys.argv[1:4]
D = json.load(open(DUMP))['objects']
S = np.load(SET); P = S['P'].astype(np.float64); UV = S['UV'].astype(np.float64); names = S['names'].astype(str); part = S['PART']
pn = names[part]; skin = np.char.startswith(pn, 'fuselage') | (pn == 'nose_00')
def tri_grads(P3, U):
    """per triangle: 3D gradients of u and v (in the triangle plane), singular values of the 3D->UV map (px at 8K)"""
    e1 = P3[:, 1] - P3[:, 0]; e2 = P3[:, 2] - P3[:, 0]; n = np.cross(e1, e2); A = np.linalg.norm(n, axis=1); ok = A > 1e-10
    G = np.zeros((len(P3), 2, 3)); sv = np.zeros((len(P3), 2))
    M = np.stack([e1, e2, n / np.maximum(A[:, None], 1e-12)], 1)            # rows: e1, e2, n
    du = np.stack([U[:, 1, 0] - U[:, 0, 0], U[:, 2, 0] - U[:, 0, 0], np.zeros(len(U))], 1)
    dv = np.stack([U[:, 1, 1] - U[:, 0, 1], U[:, 2, 1] - U[:, 0, 1], np.zeros(len(U))], 1)
    Mi = np.linalg.pinv(M[ok]); G[ok, 0] = (Mi @ du[ok, :, None])[..., 0]; G[ok, 1] = (Mi @ dv[ok, :, None])[..., 0]
    sv[ok] = np.linalg.svd(G[ok] * 8192, compute_uv=False)
    return G, sv, ok
G_all, SV, okg = tri_grads(P, UV)
C_all = P.mean(1); N_all = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
# template triangles that may pin / guide the doors: visible skin at template scale (hidden shrunk islands / bay-edge faces have
# 1-60 px/m, or are stretched far beyond it)
valid = skin & okg & (SV[:, 0] > 150) & (SV[:, 0] < 700) & (SV[:, 1] > 150) & (SV[:, 1] < 700)
# side strips: u = a * STA + b per side (residual 5e-5); a template triangle belongs to this door's strip only if its u fits that rule
Uc_all = UV.mean(1); UFIT = {}
for side, sg_, vr in (('L', 1, (0.0, 0.262)), ('R', -1, (0.245, 0.515))):
    m = skin & (np.sign(C_all[:, 0]) == sg_) & (Uc_all[:, 1] > vr[0]) & (Uc_all[:, 1] < vr[1]) & (np.abs(C_all[:, 0]) > 0.3)
    UFIT[side] = np.linalg.lstsq(np.c_[C_all[m, 1], np.ones(m.sum())], Uc_all[m, 0], rcond=None)[0]
VI = np.nonzero(valid)[0]; kd = cKDTree(C_all[VI])
def closest_on_tri(p, a, b, c):
    ab = b - a; ac = c - a; ap = p - a; d1 = ab @ ap; d2 = ac @ ap
    if d1 <= 0 and d2 <= 0: return a, (1, 0, 0)
    bp = p - b; d3 = ab @ bp; d4 = ac @ bp
    if d3 >= 0 and d4 <= d3: return b, (0, 1, 0)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: v = d1 / (d1 - d3); return a + v * ab, (1 - v, v, 0)
    cp = p - c; d5 = ab @ cp; d6 = ac @ cp
    if d6 >= 0 and d5 <= d6: return c, (0, 0, 1)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: w = d2 / (d2 - d6); return a + w * ac, (1 - w, 0, w)
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return b + w * (c - b), (0, 1 - w, w)
    den = 1.0 / (va + vb + vc); v = vb * den; w = vc * den
    return a + ab * v + ac * w, (1 - v - w, v, w)
def uv_area(u):
    e1 = u[:, 1] - u[:, 0]; e2 = u[:, 2] - u[:, 0]; return 0.5 * (e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
def prep(nm, o):
    V4 = np.c_[np.array(o['v']), np.ones(len(o['v']))]; W = (V4 @ np.array(o['closed_raw']).reshape(4, 4).T)[:, :3]
    polys = o['polys']; mats = o['mat']; sg = 1 if nm.endswith('_L') else -1; UF = UFIT[nm[-1]]
    tris = np.array([(p[0], p[k], p[k + 1]) for i, p in enumerate(polys) if mats[i] == 'M_Blockout' for k in range(1, len(p) - 1)])
    vs = np.unique(tris); vid = {v: k for k, v in enumerate(vs)}; T = np.vectorize(vid.get)(tris); X = W[vs]; n = len(X)
    ec = {}
    for t in T:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            k = (min(a, b), max(a, b)); ec[k] = ec.get(k, 0) + 1
    bnd = sorted({v for e, c in ec.items() if c == 1 for v in e})
    fn = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); fa = np.linalg.norm(fn, axis=1); fnu = fn / np.maximum(fa[:, None], 1e-12)
    VN = np.zeros_like(X)
    for j in range(3): np.add.at(VN, T[:, j], fn)
    VN /= np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-12)
    dk = cKDTree(X)
    def usable(ti):   # template triangle on this side, facing like the door, not hidden under it
        c = C_all[ti]
        if abs(Uc_all[ti, 0] - (UF[0] * c[1] + UF[1])) > 0.006: return False      # other strip / other island
        dd, j = dk.query(c)
        if dd < 0.03 and (c - X[j]) @ VN[j] < -0.002: return False
        return N_all[ti] @ VN[j] > 0
    # pins
    pins = {}; dists = []
    for v in bnd:
        p = X[v]; best = None
        for k in kd.query_ball_point(p, 0.08):
            ti = VI[k]; a, b, c = P[ti]; q, bc = closest_on_tri(p, a, b, c); d = np.linalg.norm(q - p)
            if d > 0.012 or (best is not None and d >= best[0]) or not usable(ti): continue
            best = (d, UV[ti][0] * bc[0] + UV[ti][1] * bc[1] + UV[ti][2] * bc[2])
        if best is not None: pins[v] = best[1]; dists.append(best[0])
    if not pins: raise RuntimeError(nm + ': no pins')
    # target gradient field per door triangle: IDW mean of 16 nearest usable template triangles, projected into the door triangle plane
    TC = X[T].mean(1); Gt = np.zeros((len(T), 2, 3)); nfb = 0
    for i, c in enumerate(TC):
        dd, kk = kd.query(c, k=48); cand = [(d_, VI[k_]) for d_, k_ in zip(dd, kk) if usable(VI[k_])][:16]
        if not cand:
            dd, kk = kd.query(c, k=400); cand = [(d_, VI[k_]) for d_, k_ in zip(dd, kk) if usable(VI[k_])][:16]
        if not cand: cand = [(d_, VI[k_]) for d_, k_ in zip(dd[:16], kk[:16])]; nfb += 1
        w = np.array([1.0 / max(d_, 0.01) ** 2 for d_, _ in cand]); g = sum(wi * G_all[ti] for wi, (_, ti) in zip(w, cand)) / w.sum()
        g = g - (g @ fnu[i])[:, None] * fnu[i][None, :]; Gt[i] = g
    return {'X': X, 'T': T, 'bnd': bnd, 'pins': pins, 'dists': dists, 'Gt': Gt, 'fnu': fnu, 'fa': fa, 'vid': vid, 'nfb': nfb}

def build_A(X, T, fnu, fa):
    e1 = X[T[:, 1]] - X[T[:, 0]]; e2 = X[T[:, 2]] - X[T[:, 0]]
    Mi = np.linalg.inv(np.stack([e1, e2, fnu], 1))
    gphi = np.stack([-(Mi[:, :, 0] + Mi[:, :, 1]), Mi[:, :, 0], Mi[:, :, 1]], 1)
    sw = np.sqrt(0.5 * fa)
    rows = np.repeat(np.arange(len(T) * 3), 3); vals = (gphi.transpose(0, 2, 1) * sw[:, None, None]).reshape(-1)
    cols = np.tile(T[:, None, :], (1, 3, 1)).reshape(-1)
    return rows, cols, vals, sw
PREP = {}
for nm, o in D.items():
    PREP[nm] = prep(nm, o)
# r5: Upper / Middle / NLG doors solve on their own (clean in r3: template scale, no folds, no overlap); a Lower door's edge against
# its Middle door is then PINNED to the Middle door's UV (closest point, < 20 mm), so the stack meets without overlap.
def solve(nm, extra_pins=None):
    q = PREP[nm]; X, T = q['X'], q['T']; n = len(X)
    rows, cols, vals, sw = build_A(X, T, q['fnu'], q['fa'])
    A = coo_matrix((vals, (rows, cols)), shape=(len(T) * 3, n)).tocsr()
    pins = dict(q['pins']); pins.update(extra_pins or {})
    pinned = np.zeros(n, bool); pv = np.zeros((n, 2))
    for v, uv in pins.items(): pinned[v] = True; pv[v] = uv
    U2 = np.zeros((n, 2))
    for ch in (0, 1):
        b = (q['Gt'][:, ch, :] * sw[:, None]).reshape(-1) - A[:, pinned] @ pv[pinned, ch]
        x = lsqr(A[:, ~pinned], b, atol=1e-14, btol=1e-14, iter_lim=200000)[0]
        U2[:, ch] = pv[:, ch]; U2[~pinned, ch] = x
    return U2, len(pins)
def pins_from(nm, other, U_other, maxd=0.02):
    qa, qb = PREP[nm], PREP[other]; kdb = cKDTree(qb['X'][qb['T']].mean(1)); out = {}
    for v in qa['bnd']:
        if v in qa['pins']: continue
        p = qa['X'][v]; best = None
        for ti in kdb.query_ball_point(p, 0.15):
            t = qb['T'][ti]; q_, bc = closest_on_tri(p, *qb['X'][t]); d = np.linalg.norm(q_ - p)
            if d < maxd and (best is None or d < best[0]): best = (d, U_other[t[0]] * bc[0] + U_other[t[1]] * bc[1] + U_other[t[2]] * bc[2])
        if best is not None: out[v] = best[1]
    return out
SOL = {}; npins = {}
for nm in D:
    if 'Lower' in nm: continue
    SOL[nm], npins[nm] = solve(nm)
for nm in D:
    if 'Lower' not in nm: continue
    mid = nm.replace('Lower', 'Middle'); ex = pins_from(nm, mid, SOL[mid])
    SOL[nm], npins[nm] = solve(nm, ex); print(nm, 'pins from', mid, len(ex))
res = {}; rep = {}
for nm, o in D.items():
    q = PREP[nm]; U2 = SOL[nm]; T = q['T']; n = len(q['X'])
    sa = uv_area(U2[T]); flips = int(min((sa > 0).sum(), (sa < 0).sum())); flip_area = float(np.abs(sa[np.sign(sa) != np.sign(np.median(sa))]).sum() / np.abs(sa).sum())
    G2, sv2, _ = tri_grads(q['X'][T], U2[T])
    loops = []
    for poly, mat in zip(o['polys'], o['mat']):
        for v in poly: loops.append((float(U2[q['vid'][v], 0]), float(1.0 - U2[q['vid'][v], 1])) if mat == 'M_Blockout' else (0.9995, 0.0005))
    assert len(loops) == o['nloops'], nm
    res[nm] = loops
    rep[nm] = {'skin_tris': int(len(T)), 'verts': int(n), 'boundary': len(q['bnd']), 'pinned': npins[nm], 'pin_dist_mm_max': round(max(q['dists']) * 1e3, 2),
               'grad_fallback_tris': q['nfb'], 'flipped_tris': flips, 'flipped_area_frac': round(flip_area, 5),
               'sv1_pctl': np.percentile(sv2[:, 0], [1, 50, 99]).round(0).tolist(), 'sv2_pctl': np.percentile(sv2[:, 1], [1, 50, 99]).round(0).tolist(),
               'uv_min': U2.min(0).round(4).tolist(), 'uv_max': U2.max(0).round(4).tolist()}
    print(nm, rep[nm], flush=True)
json.dump(res, open(OUT, 'w')); json.dump(rep, open(OUT.replace('.json', '_report.json'), 'w'), indent=1)
