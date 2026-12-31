# Triangle reduction option 4 (the author 2026-11-29 "continue with the triangle reduction"): one Blender object's corner data (position, corner
# normal, every UV layer, material) simplified with the exterior-LOD edge collapser (lodx simp.cpp, collapses onto existing vertices; UV
# islands of the first layer / creases held), then every connected part checked both ways against the original surface (trimesh, 200k +
# 200k samples): parts deviating more than TOL keep their original triangles.  Out: <obj>_red.npz (+ .json) for tred_build.py.
#   python3 tred_simp.py <obj.npz> <out.npz> <tol_m> [quadric err_m = tol / 3]
import sys, json, numpy as np, trimesh, collections
sys.path.insert(0, '/home/claude/do328/lodx')
import lodx_r2 as L
from simp import simplify, set_groups, set_limits, set_anchor, set_lock_border, set_border_amp
SRC, DST = sys.argv[1:3]; TOL = float(sys.argv[3]); ERR = float(sys.argv[4]) if len(sys.argv) > 4 else TOL / 3
D = np.load(SRC); co, lv, cn, mi, lt, tp = (D[k] for k in ('co', 'lv', 'cn', 'mi', 'lt', 'tp')); UVN = [str(x) for x in D['uvnames']]
UV = [D['uv_' + n] for n in UVN]
L_ = lt.ravel()
key = np.concatenate([lv[L_][:, None].astype(np.float64), np.round(cn[L_].astype(np.float64), 5)] + [np.round(u[L_].astype(np.float64), 6) for u in UV], 1)
uk, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
first = np.full(len(uk), -1, np.int64); first[inv[::-1]] = np.arange(len(inv))[::-1]
VI = lv[L_][first]
attrs = {'POSITION': co[VI].astype(np.float32), 'NORMAL': cn[L_][first].astype(np.float32)}
for k, u in enumerate(UV): attrs['TEXCOORD_%d' % k] = u[L_][first].astype(np.float32)
I = inv.reshape(-1, 3).astype(np.int64)
P = attrs['POSITION']; n = len(P)
Pu, pid = np.unique(P, axis=0, return_inverse=True); pid = pid.ravel()
lab_full = L.comps(n, I); rep = L.uv_rep(attrs); lab_uv = L.comps(n, rep[I])[rep]
IW = pid[I]; ok = (IW[:, 0] != IW[:, 1]) & (IW[:, 1] != IW[:, 2]) & (IW[:, 0] != IW[:, 2]); idx_ok = np.nonzero(ok)[0]; I1 = I[ok]; IW = IW[ok]
set_groups(lab_uv[I1[:, 0]], 20.0); set_limits(60.0, 40.0); set_anchor(3.0); set_lock_border(False); set_border_amp(25.0)
try: J, e, st, src = simplify(Pu, IW, 0, ERR, with_src=True)
finally: set_groups(None); set_limits(0, 0); set_anchor(0); set_lock_border(False); set_border_amp(1.0)
J = J.astype(np.int64); src = src.astype(np.int64); O = I1[src]; out = O.copy(); moved = pid[O] != J
kf = {}; ku = {}
for v in range(n): kf.setdefault((int(pid[v]), int(lab_full[v])), v); ku.setdefault((int(pid[v]), int(lab_uv[v])), v)
extra = []; newv = {}
for t, k in zip(*np.nonzero(moved)):
    p = int(J[t, k]); o = int(O[t, k]); v = kf.get((p, int(lab_full[o])))
    if v is None:
        kk = (p, int(lab_full[o]))
        if kk not in newv:
            u = ku.get((p, int(lab_uv[o])))
            if u is None:
                mem = np.nonzero(lab_uv == lab_uv[o])[0]; u = int(mem[np.argmin(np.linalg.norm(P[mem] - Pu[p], axis=1))])
            newv[kk] = n + len(extra); extra.append((p, o, u))
        v = newv[kk]
    out[t, k] = v
if extra:
    for kname in list(attrs):
        if kname == 'POSITION': add = [Pu[p] for p, o, u in extra]
        elif kname == 'NORMAL': add = [attrs[kname][o] for p, o, u in extra]
        else: add = [attrs[kname][u] for p, o, u in extra]
        attrs[kname] = np.concatenate([attrs[kname], np.array(add, attrs[kname].dtype)])
    VI = np.concatenate([VI, -1 - np.arange(len(extra))])
good = (out[:, 0] != out[:, 1]) & (out[:, 1] != out[:, 2]) & (out[:, 0] != out[:, 2]); out = out[good]; srct = idx_ok[src][good]
# ---- per-part acceptance
TA = lv[lt]; mA = trimesh.Trimesh(co, TA, process=False)
cc = trimesh.graph.connected_component_labels(mA.face_adjacency, node_count=len(TA))
partB = cc[tp.argsort().argsort()[0:0]] if False else cc[srct]            # part of each simplified triangle = part of its source triangle
mB = trimesh.Trimesh(attrs['POSITION'].astype(np.float64), out, process=False)
pA, fA = trimesh.sample.sample_surface(mA, 200000, seed=3); _, dBA, _ = trimesh.proximity.closest_point(mB, pA)
pB, fB = trimesh.sample.sample_surface(mB, 200000, seed=4); _, dAB, _ = trimesh.proximity.closest_point(mA, pB)
dev = collections.defaultdict(float)
for p_, d_ in zip(cc[fA], dBA): dev[p_] = max(dev[p_], d_)
for p_, d_ in zip(partB[fB], dAB): dev[p_] = max(dev[p_], d_)
bad = np.array(sorted(p_ for p_, d_ in dev.items() if d_ > TOL), np.int64)
keepB = ~np.isin(partB, bad); restoreA = np.isin(cc, bad)
# Blender vertices: original vertex per kept corner (split topology kept); extended ones new; restored parts = original verts
used = np.unique(out[keepB]); bv = {}; verts = []
for a in used:
    k = int(VI[a]) if VI[a] >= 0 else ('x', int(a))
    if k not in bv: bv[k] = len(verts); verts.append(attrs['POSITION'][a].astype(np.float64))
FB_ = np.array([[bv[int(VI[a]) if VI[a] >= 0 else ('x', int(a))] for a in t] for t in out[keepB]], np.int64).reshape(-1, 3)
ra = np.nonzero(restoreA)[0]; rv = np.unique(TA[ra])
for vv in rv:
    if int(vv) not in bv: bv[int(vv)] = len(verts); verts.append(co[vv])
FA_ = np.array([[bv[int(x)] for x in TA[t]] for t in ra], np.int64).reshape(-1, 3)
F = np.concatenate([FB_, FA_]); V = np.array(verts)
CN = np.concatenate([attrs['NORMAL'][out[keepB]], cn[lt[ra]]])
UVo = [np.concatenate([attrs['TEXCOORD_%d' % k][out[keepB]], UV[k][lt[ra]]]) for k in range(len(UV))]
MAT = np.concatenate([mi[tp[srct[keepB]]], mi[tp[ra]]])
mC = trimesh.Trimesh(V, F, process=False)
pC, _ = trimesh.sample.sample_surface(mC, 200000, seed=5); _, d1, _ = trimesh.proximity.closest_point(mA, pC); _, d2, _ = trimesh.proximity.closest_point(mC, pA)
np.savez_compressed(DST, verts=V, tris=F, cn=CN, mat=MAT, uvnames=np.array(UVN), **{'uv_' + UVN[k]: UVo[k] for k in range(len(UV))})
R = dict(src=SRC, tol_mm=TOL * 1e3, err_mm=ERR * 1e3, tris_in=int(len(TA)), tris_simp=int(len(out)), tris_out=int(len(F)), parts=int(cc.max() + 1), parts_restored=int(len(bad)),
         hausdorff_mm=[round(float(d1.max()) * 1e3, 3), round(float(d2.max()) * 1e3, 3)], p999_mm=[round(float(np.quantile(d1, .999)) * 1e3, 3), round(float(np.quantile(d2, .999)) * 1e3, 3)],
         mats_in={int(m): int((mi[tp] == m).sum()) for m in np.unique(mi[tp])}, mats_out={int(m): int((MAT == m).sum()) for m in np.unique(MAT)})
json.dump(R, open(DST + '.json', 'w'), indent=1); print(json.dumps({k: R[k] for k in ('src', 'tol_mm', 'tris_in', 'tris_out', 'parts_restored', 'hausdorff_mm')}))
