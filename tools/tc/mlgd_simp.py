# Triangle cleanup option 2 (the author 2026-11-29: "we'll start with 1 and 2"): MLG_Bay_L / _R (the gear-bay rest - hydraulic lines, clamps,
# fittings; 98k triangles / m2, ~90 % never seen even in gear transit) simplified with the exterior-LOD edge collapser (lodx simp.cpp:
# collapses onto existing vertices, UV-island borders / creases held) at a 0.2 mm geometric error bound.  Per corner: the original custom
# normal and UV_TEX of the kept vertex; per triangle: the material index of its source triangle.  Out: <obj>_simp.npz for mlgd_build.py.
#   python3 mlgd_simp.py <obj.npz> <out.npz> [err_m]
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/lodx')
import lodx_r2 as L
from simp import simplify, set_groups, set_limits, set_anchor, set_lock_border, set_border_amp
SRC, DST = sys.argv[1:3]; ERR = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0002
D = np.load(SRC); co, lv, cn, uv, mi, lt, tp = (D[k] for k in ('co', 'lv', 'cn', 'uv', 'mi', 'lt', 'tp'))
# glTF-style vertices: (blender vertex, corner normal, uv)
L_ = lt.ravel()
key = np.concatenate([lv[L_][:, None].astype(np.float64), np.round(cn[L_].astype(np.float64), 5), np.round(uv[L_].astype(np.float64), 6)], 1)
uk, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
first = np.full(len(uk), -1, np.int64); first[inv[::-1]] = np.arange(len(inv))[::-1]
VI = lv[L_][first]
attrs = {'POSITION': co[VI].astype(np.float32), 'NORMAL': cn[L_][first].astype(np.float32), 'TEXCOORD_0': uv[L_][first].astype(np.float32)}
I = inv.reshape(-1, 3).astype(np.int64)
# = lodx_r2.simplify_islands, also returning each output triangle's source triangle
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
extra = []; newv = {}; ext = 0
for t, k in zip(*np.nonzero(moved)):
    p = int(J[t, k]); o = int(O[t, k]); v = kf.get((p, int(lab_full[o])))
    if v is None:
        kk = (p, int(lab_full[o]))
        if kk not in newv:
            u = ku.get((p, int(lab_uv[o])))
            if u is None:                                   # nearest vertex of the same UV island
                mem = np.nonzero(lab_uv == lab_uv[o])[0]; u = int(mem[np.argmin(np.linalg.norm(P[mem] - Pu[p], axis=1))])
            newv[kk] = n + len(extra); extra.append((Pu[p], attrs['NORMAL'][o], attrs['TEXCOORD_0'][u]))
        v = newv[kk]; ext += 1
    out[t, k] = v
if extra:
    attrs['POSITION'] = np.concatenate([attrs['POSITION'], np.array([x[0] for x in extra], np.float32)])
    attrs['NORMAL'] = np.concatenate([attrs['NORMAL'], np.array([x[1] for x in extra], np.float32)])
    attrs['TEXCOORD_0'] = np.concatenate([attrs['TEXCOORD_0'], np.array([x[2] for x in extra], np.float32)])
    VI = np.concatenate([VI, -1 - np.arange(len(extra))])
good = (out[:, 0] != out[:, 1]) & (out[:, 1] != out[:, 2]) & (out[:, 0] != out[:, 2])
out = out[good]; srct = idx_ok[src][good]
# Blender vertices: the original vertex of each kept corner (original split topology kept); extended ones new
used = np.unique(out); bv = {}; verts = []
for a in used:
    k = int(VI[a]) if VI[a] >= 0 else ('x', int(a))
    if k not in bv: bv[k] = len(verts); verts.append(attrs['POSITION'][a])
F = np.array([[bv[int(VI[a]) if VI[a] >= 0 else ('x', int(a))] for a in t] for t in out], np.int64)
CN = attrs['NORMAL'][out]; CUV = attrs['TEXCOORD_0'][out]; MAT = mi[tp[srct]]
np.savez_compressed(DST, verts=np.array(verts, np.float64), tris=F, cn=CN, uv=CUV, mat=MAT)
R = dict(src=SRC, err_m=ERR, tris_in=int(len(I)), tris_out=int(len(F)), verts_out=len(verts), max_err=float(e), extended=ext, new_verts=len(extra),
         mat_tris_in={int(m): int((mi[tp] == m).sum()) for m in np.unique(mi[tp])}, mat_tris_out={int(m): int((MAT == m).sum()) for m in np.unique(MAT)})
json.dump(R, open(DST + '.json', 'w'), indent=1); print(json.dumps(R))
