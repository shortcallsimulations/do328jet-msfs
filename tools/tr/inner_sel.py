# Triangle reduction option 3 (the author 2026-11-29): FUS_Fuselage is a 20 mm solid shell; its inner layer is only ever seen through the
# windows / doors / cut-outs.  Delete set = inner-layer polygons (normal pointing to the fuselage axis) whose every triangle was never seen
# in the no-interior audit (wn: rest + all clips open, outside cameras, NO cabin occluder = worst case for an interior LOD without walls)
# nor in the earlier passes (w: rest / open with the cabin, gear 30 / 60 %), and that lie > MARGIN from any seen inner triangle and from the
# shell's cut-out rims.   python3 inner_sel.py <FUS_Fuselage npz (sq2 dump)> <out json> [margin_m]
import sys, json, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, '/home/claude/do328/nose')
NPZ, OUT = sys.argv[1:3]; MARGIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15
src = open('/home/claude/do328/skin/raster_r4.py').read(); pre = src[:src.index('# ---- per-texel evaluation')]
_a = sys.argv; sys.argv = ['x', '/home/claude/do328/fus157/fus_tex_v157.npz', '/tmp']; G = {'__name__': 'r4t'}; exec(pre, G); sys.argv = _a; F = G['F']
A = np.load(NPZ); co = A['co']; ls = A['loops']; pst = A['pst']; pn = A['pn']
npoly = len(pst)
# polygon centroid + Newell normal
cen = np.zeros((npoly, 3)); nrm = np.zeros((npoly, 3)); tris = []; tpoly = []
for p, (s, n) in enumerate(zip(pst, pn)):
    v = ls[s:s + n]; P = co[v]; cen[p] = P.mean(0)
    nx = ny = nz = 0.0
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; nx += (a[1] - b[1]) * (a[2] + b[2]); ny += (a[2] - b[2]) * (a[0] + b[0]); nz += (a[0] - b[0]) * (a[1] + b[1])
    nrm[p] = (nx, ny, nz)
    for k in range(1, n - 1): tris.append((v[0], v[k], v[k + 1])); tpoly.append(p)
nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-20)
tris = np.array(tris); tpoly = np.array(tpoly); tcen = co[tris].mean(1)
zc = np.interp(cen[:, 1], F.Y, F.ZC); rad = np.stack([cen[:, 0], np.zeros(npoly), cen[:, 2] - zc], 1); rl = np.linalg.norm(rad, axis=1); radn = rad / np.maximum(rl, 1e-9)[:, None]
cosr = (nrm * radn).sum(1)
inner = cosr < -0.5; rim = np.abs(cosr) < 0.35
print('polys', npoly, 'inner', int(inner.sum()), 'rim (tangential)', int(rim.sum()), flush=True)
# audit triangles of the fuselage nodes (glTF: x = BL, y = WL - 2.5, z = 9.887 - STA) -> Blender world
def audit(W, tags, extra=None):
    sc = json.load(open(W + '/scene.json')); names = sc['names']
    P = np.fromfile(W + '/ext_pos.f32', np.float32).reshape(-1, 3, 3)
    runs0 = sc['ext_runs']; seen = np.zeros(sc['ext_tris'], bool)
    V = {t: np.fromfile('%s/%s_vis.u32' % (W, t), np.uint32) for t in tags}
    RM = {}
    for t in tags:
        if t == 'ext': continue
        rr = sc.get(t + '_runs') or json.load(open(W + '/scene_gear.json'))[t + '_runs']; RM[t] = {(a, b): d for a, b, c, d, e in rr}
    sel = []
    for ni, pi, mi, t0, n in runs0:
        if not names[ni].startswith('fuselage'): continue
        s = V['ext'][t0:t0 + n] > 0
        for t in RM:
            if (ni, pi) in RM[t]: s |= V[t][RM[t][(ni, pi)]:RM[t][(ni, pi)] + n] > 0
        seen[t0:t0 + n] = s; sel.append(np.arange(t0, t0 + n))
    sel = np.concatenate(sel); C = P[sel].mean(1); Cb = np.stack([C[:, 0], 9.887 - C[:, 2], C[:, 1] + 2.5], 1)
    return Cb, seen[sel]
Cn, Sn = audit('/home/claude/do328/audit_ext/wn', ['ext', 'extopen'])
Cw, Sw = audit('/home/claude/do328/audit_ext/w', ['ext', 'extopen', 'gear30', 'gear60'])
# Blender triangles -> nearest audit triangle (centroid within 1 mm); unmatched = treated as seen (keep)
def match(Cx, Sx):
    d, j = cKDTree(Cx).query(tcen); m = d < 1e-3; s = np.ones(len(tcen), bool); s[m] = Sx[j[m]]; return s, m
s_n, m_n = match(Cn, Sn); s_w, m_w = match(Cw, Sw)
tseen = s_n | s_w
pseen = np.zeros(npoly, bool); np.logical_or.at(pseen, tpoly, tseen)
print('triangles matched: noint %.1f %%  earlier %.1f %%' % (100 * m_n.mean(), 100 * m_w.mean()), flush=True)
# margins: from seen inner polygons and from rims
cand = inner & ~pseen
far_seen = np.ones(npoly, bool); far_rim = np.ones(npoly, bool)
si = np.nonzero(inner & pseen)[0]
if len(si): d, _ = cKDTree(cen[si]).query(cen[cand]); far_seen[np.nonzero(cand)[0]] = d > MARGIN
ri = np.nonzero(rim)[0]
if len(ri): d, _ = cKDTree(cen[ri]).query(cen[cand]); far_rim[np.nonzero(cand)[0]] = d > MARGIN
dele = cand & far_seen & far_rim
ntri = np.bincount(tpoly, minlength=npoly)
R = dict(margin_m=MARGIN, polys=int(npoly), tris=int(len(tris)), inner_polys=int(inner.sum()), inner_tris=int(ntri[inner].sum()), inner_seen_polys=int((inner & pseen).sum()),
         delete_polys=int(dele.sum()), delete_tris=int(ntri[dele].sum()),
         delete_sta_hist={str(int(k)): int(v) for k, v in zip(*np.unique(np.floor(cen[dele, 1]), return_counts=True))})
json.dump(dict(R, delete=np.nonzero(dele)[0].tolist(), centroids=np.round(cen[dele], 5).tolist()), open(OUT, 'w')); print(json.dumps(R))
