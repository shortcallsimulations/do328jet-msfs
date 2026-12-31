# v1.11 boot inflation: verify the boot skin in an exported glTF (numpy only)
#   python3 boot_verify.py <gltf> <out.json>
# per boot clip at 100 (others 0, flex 50): displacement per piece (max / at the nose band / at the aft edges), boots of other groups
# unmoved; deflated + flex 0 / 100 = the analytic bend (same as the wing); inflated + flex 100 = inflated displacement carried by the bend
import json, sys, os
import numpy as np
GL, OUT = sys.argv[1], sys.argv[2]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flex_verify.py')).read().split("N = g['nodes']; R = {}")[0].replace(
    "GL, OUT = sys.argv[1], sys.argv[2]", "GL, OUT = sys.argv[1], sys.argv[2]"))
N = g['nodes']; anims = {a['name']: a for a in g['animations']}
par = {c: i for i, n in enumerate(N) for c in n.get('children', [])}
def mats(clips):
    M = {}
    for clip, f in clips.items():
        a = anims[clip]; out = {}
        for c in a['channels']:
            s = a['samplers'][c['sampler']]; out.setdefault(c['target']['node'], {})[c['target']['path']] = list(acc(s['output'])[f])
        for ni, d in out.items():
            n = dict(N[ni]); n.update(d); M[ni] = trs(n)
    return M
def world(ni, loc):
    Mx = loc.get(ni, trs(N[ni])); p = par.get(ni)
    return Mx if p is None else world(p, loc) @ Mx
sk_i = [i for i, s in enumerate(g['skins']) if s['name'] == 'WFX_Skin_Boots'][0]; sk = g['skins'][sk_i]; joints = sk['joints']
bn = [i for i, n in enumerate(N) if n.get('skin') == sk_i]
data = []
for ni in bn:
    for p in g['meshes'][N[ni]['mesh']]['primitives']:
        data.append((acc(p['attributes']['POSITION']), acc(p['attributes']['JOINTS_0']).astype(int), acc(p['attributes']['WEIGHTS_0'])))
P = np.vstack([d[0] for d in data]); J = np.vstack([d[1] for d in data]); W = np.vstack([d[2] for d in data])
def lbs(loc):
    JM = np.array([world(j, loc) for j in joints]); Ph = np.c_[P, np.ones(len(P))]; Q = np.zeros_like(P)
    for c in range(4): Q += W[:, c:c + 1] * np.einsum('nij,nj->ni', JM[J[:, c]], Ph)[:, :3]
    return Q
# pieces by position (as the exporter)
def piece(v):
    if abs(v[2]) < 3.0 and abs(v[0]) > 1.2:          # wing (glTF z around the wing)
        ax = abs(v[0]); k = 0 if ax < 2.82 else 1 if ax < 3.55 else 2 if ax < 4.29 else 3 if ax < 6.795 else 4
        return 'W%s%d' % ('L' if v[0] > 0 else 'R', k + 1)
    if abs(v[0]) < 0.12 and v[1] < 4.47: return 'FL' if v[1] < 3.6 else 'FU'
    return ('HL' if v[0] > 0 else 'HR') + ('I' if abs(v[0]) < 1.65 else 'O')
lab = np.array([piece(v) for v in P]); GRP = {'FL': 3, 'FU': 2, 'HLI': 2, 'HLO': 3, 'HRI': 3, 'HRO': 2}
grp = np.array([GRP.get(l, {1: 5, 2: 5, 3: 4, 4: 4, 5: 1}.get(int(l[2]) if l.startswith('W') else 0)) for l in lab])
R = {'verts': int(len(P)), 'weight_sum_err': float(np.abs(W.sum(1) - 1).max()), 'joints': len(joints)}
base = lbs(mats({'wing_flex_l': 50, 'wing_flex_r': 50}))
R['rest_err_m'] = float(np.abs(base - P).max())
R['groups'] = {}
for gi in range(1, 6):
    Q = lbs(mats({'wing_flex_l': 50, 'wing_flex_r': 50, 'boot_%d' % gi: 100})); d = np.linalg.norm(Q - P, axis=1)
    moved = {}
    for pc in sorted(set(lab[grp == gi])):
        m = lab == pc; dz = P[m, 2]; nose = dz > dz.max() - 0.01; aft = dz <= np.percentile(dz, 3)
        moved[pc] = {'max_mm': round(float(d[m].max()) * 1000, 2), 'nose_mm': round(float(np.median(d[m][nose])) * 1000, 2), 'aft_edge_mm': round(float(d[m][aft].max()) * 1000, 2)}
    R['groups'][gi] = {'pieces': moved, 'other_groups_max_mm': round(float(d[grp != gi].max()) * 1000, 4)}
for f in (0, 100):
    dflx = (f - 50) / 50 * FLEX['d_max']
    Qd = lbs(mats({'wing_flex_l': f, 'wing_flex_r': f})); A = bend(P, dflx); wing = np.array([l.startswith('W') for l in lab])
    R['deflated_flex_%d_vs_analytic_mm' % f] = round(float(np.linalg.norm(Qd[wing] - A[wing], axis=1).max()) * 1000, 3)
    R['tail_boots_move_with_flex_mm_%d' % f] = round(float(np.linalg.norm(Qd[~wing] - P[~wing], axis=1).max()) * 1000, 4)
    Qi = lbs(mats({'wing_flex_l': f, 'wing_flex_r': f, 'boot_1': 100, 'boot_4': 100, 'boot_5': 100}))
    R['inflated_disp_with_flex_%d_max_mm' % f] = round(float(np.linalg.norm(Qi[wing] - Qd[wing], axis=1).max()) * 1000, 2)
json.dump(R, open(OUT, 'w'), indent=1); print(json.dumps(R, indent=1))
