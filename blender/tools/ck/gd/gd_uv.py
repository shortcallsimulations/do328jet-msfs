# v1.54 gear doors step 2 (2026-11-12): UV_TEX for the door outer skins (M_Blockout faces) in the fuselage livery template, closed pose.
# Template (claude/uvf_fuselage_status.md): u = station, v = arc length round the section, one strip per side (glTF v: LH 0-0.262,
# RH 0.245-0.515). The skin around each door hole gives (STA, phi) -> (u, v) samples (phi = angle round the section centre); the door
# corners are interpolated linearly between them (nearest where outside). Output per object: one UV per loop, Blender convention
# (v_blender = 1 - v_gltf); non-skin faces get a corner texel (they keep their own materials and never sample the texture).
import json, numpy as np
from scipy.interpolate import griddata, LinearNDInterpolator
from scipy.spatial import cKDTree
D = json.load(open('gd_dump.json'))['objects']
d = np.load('/home/claude/do328/liv5/set_FUS.npz'); P = d['P'].astype(np.float64); UV = d['UV'].astype(np.float64); Nn = d['N']; names = d['names']; part = d['PART']
C = P.mean(1); Uc = UV.mean(1); n = Nn.mean(1); pn = names[part].astype(str)
skin = np.char.startswith(pn, 'fuselage') | (pn == 'nose_00')
out = (n[:, 0] * C[:, 0] + n[:, 2] * (C[:, 2] - 2.55)) > 0.3
sb = np.round(C[:, 1] / 0.05).astype(int); wc = {}
for b in np.unique(sb[skin & out]):
    m = skin & out & (sb == b); wc[b] = 0.5 * (C[m, 2].min() + C[m, 2].max())
kb = np.array(sorted(wc)); kv = np.array([wc[b] for b in kb])
def phi(Pts): w = np.interp(Pts[:, 1] / 0.05, kb, kv); return np.degrees(np.arctan2(Pts[:, 2] - w, np.abs(Pts[:, 0])))
# densify samples: all 3 corners of strip triangles (corner UVs exact)
INT = {}
for sg in (1, -1):
    vr = (0.0, 0.262) if sg > 0 else (0.245, 0.515)
    m = skin & out & (np.sign(C[:, 0]) == sg) & (Uc[:, 1] > vr[0]) & (Uc[:, 1] < vr[1])
    Pc = P[m].reshape(-1, 3); Uv = UV[m].reshape(-1, 2)
    X = np.c_[Pc[:, 1], phi(Pc)]
    X, iu = np.unique(np.round(X, 5), axis=0, return_index=True); Uv = Uv[iu]
    INT[sg] = (LinearNDInterpolator(X, Uv), cKDTree(X), Uv)
res = {}; stats = {}
for nm, o in D.items():
    V = np.c_[np.array(o['v']), np.ones(len(o['v']))]; cm = np.array(o['closed_raw']).reshape(4, 4); W = (V @ cm.T)[:, :3]
    sg = 1 if nm.endswith('_L') else -1
    li, tr, Uv = INT[sg]; q = np.c_[W[:, 1], phi(W)]
    uv = li(q); bad = ~np.isfinite(uv).all(1)
    if bad.any(): uv[bad] = Uv[tr.query(q[bad])[1]]
    loops = []
    for poly, mat in zip(o['polys'], o['mat']):
        for vi in poly: loops.append((float(uv[vi, 0]), float(1.0 - uv[vi, 1])) if mat == 'M_Blockout' else (0.9995, 0.0005))
    assert len(loops) == o['nloops'], nm
    res[nm] = loops
    vs = np.unique(np.concatenate([p for p, m in zip(o['polys'], o['mat']) if m == 'M_Blockout']))
    stats[nm] = {'skin_verts': int(len(vs)), 'nearest_fallback': int(bad[vs].sum()), 'uv_min': uv[vs].min(0).round(4).tolist(), 'uv_max': uv[vs].max(0).round(4).tolist()}
json.dump(res, open('gd_uv.json', 'w')); json.dump(stats, open('gd_uv_stats.json', 'w'), indent=1)
for k, v in stats.items(): print(k, v)
