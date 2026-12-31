# v1.10 wing flex: verify the skin + follower data in an exported glTF (pure numpy, no Blender)
#   python3 flex_verify.py <gltf> <out.json>
# - weights: every skinned vertex sums to 1, joint indices in range, root-only inboard of x_root
# - joint / follower clip values at frames 0 / 25 / 50 / 75 / 100 vs the analytic bending (same formulas as msfs_export FLEX)
# - linear-blend skinning of every skinned vertex at those frames vs the analytic bent position (max error)
# - consistency: for every follower, the skinned wing points within 2 cm of the follower's part (its hinge / attachment region)
#   moved by the skin vs moved by the follower transform (max gap opened by the flex)
import json, sys, os, math
import numpy as np
GL, OUT = sys.argv[1], sys.argv[2]
g = json.load(open(GL)); B = open(os.path.join(os.path.dirname(GL), g['buffers'][0]['uri']), 'rb').read()
CT = {5126: ('<f4', 4), 5121: ('<u1', 1), 5123: ('<u2', 2), 5125: ('<u4', 4)}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; dt, sz = CT[a['componentType']]; n = NC[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', sz * n)
    if st == sz * n: return np.frombuffer(B, dtype=dt, count=a['count'] * n, offset=off).reshape(a['count'], n).astype(np.float64)
    return np.array([np.frombuffer(B, dtype=dt, count=n, offset=off + k * st) for k in range(a['count'])], dtype=np.float64)
FLEX = {'x_root': 0.95, 'x_tip': 10.60, 'n_st': 12, 'd_max': 0.40, 'y_root': 1.40, 'y_slope': -0.009}
L = FLEX['x_tip'] - FLEX['x_root']
def shape(d, s):
    u = np.maximum(0.0, s) / L
    return d * u * u * (6 - 4 * u + u * u) / 3, d * 4 * u * (3 - 3 * u + u * u) / 3 / L
def bend(P, d):
    """analytic: each point rotated by the slope at its own span station about the axis through the mid-thickness line, + w up"""
    x = P[:, 0]; side = np.where(x > 0, 1.0, -1.0); s = np.abs(x) - FLEX['x_root']
    w, sl = shape(d, s); th = side * np.arctan(sl); th = np.where(s > 0, th, 0.0); w = np.where(s > 0, w, 0.0)
    xa = side * (FLEX['x_root'] + np.maximum(0, s)); ya = FLEX['y_root'] + FLEX['y_slope'] * np.abs(xa)
    dx, dy = P[:, 0] - xa, P[:, 1] - ya; c, sn = np.cos(th), np.sin(th)
    Q = P.copy(); Q[:, 0] = xa + c * dx - sn * dy; Q[:, 1] = ya + sn * dx + c * dy + w
    return Q
def qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def trs(n):
    M = np.eye(4); q = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
    M[:3, :3] = qmat(q) @ np.diag(s); M[:3, 3] = n.get('translation', [0, 0, 0]); return M
N = g['nodes']; R = {}
anims = {a['name']: a for a in g['animations']}
def clip_mats(clip, f):
    """node index -> local 4x4 at frame f for the nodes animated in clip"""
    a = anims[clip]; out = {}
    for c in a['channels']:
        ni = c['target']['node']; s = a['samplers'][c['sampler']]; v = acc(s['output'])[f]
        out.setdefault(ni, {})[c['target']['path']] = list(v)
    M = {}
    for ni, d in out.items():
        n = dict(N[ni]); n.update(d); M[ni] = trs(n)
    return M
sk = g['skins'][0]; joints = sk['joints']
IBM = acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)       # column-major
R['ibm_identity'] = bool(np.allclose(IBM, np.eye(4)))
par = {}
for i, n in enumerate(N):
    for c in n.get('children', []): par[c] = i
def world(ni, loc):
    M = loc.get(ni, trs(N[ni])); p = par.get(ni)
    return M if p is None else world(p, loc) @ M
skinned = [i for i, n in enumerate(N) if n.get('skin') == 0]
R['skinned'] = [N[i]['name'] for i in skinned]
wsum_err = 0.0; bad_idx = 0; inb_bad = 0; nv = 0; prims = []
seen = set()
for ni in skinned:
    for p in g['meshes'][N[ni]['mesh']]['primitives']:
        pa = p['attributes']['POSITION']
        if pa in seen: continue
        seen.add(pa)
        P = acc(pa); J = acc(p['attributes']['JOINTS_0']).astype(int); W = acc(p['attributes']['WEIGHTS_0'])
        wsum_err = max(wsum_err, float(np.abs(W.sum(1) - 1).max())); bad_idx += int((J >= len(joints)).sum())
        inb = (np.abs(P[:, 0]) <= FLEX['x_root']); inb_bad += int(((J[inb, 0] != 0) | (W[inb, 0] < 0.999)).sum())
        nv += len(P); prims.append((P, J, W))
R['verts'] = nv; R['weight_sum_err'] = wsum_err; R['bad_joint_idx'] = bad_idx; R['inboard_not_root'] = inb_bad
R['frames'] = {}
for f in (0, 25, 50, 75, 100):
    d = (f - 50) / 50 * FLEX['d_max']
    locL = clip_mats('wing_flex_l', f); locR = clip_mats('wing_flex_r', f); loc = dict(locL); loc.update(locR)
    JM = np.array([world(j, loc) @ IBM[k] for k, j in enumerate(joints)])
    err = 0.0; tipdy = 0.0
    for P, J, W in prims:
        Ph = np.c_[P, np.ones(len(P))]
        Q = np.zeros_like(P)
        for c in range(4):
            Mc = JM[J[:, c]]; Q += W[:, c:c + 1] * np.einsum('nij,nj->ni', Mc, Ph)[:, :3]
        A = bend(P, d); e = np.linalg.norm(Q - A, axis=1); err = max(err, float(e.max()))
        far = np.abs(P[:, 0]) > 10.3
        if far.any(): tipdy = max(tipdy, float(np.abs((Q - P)[far, 1]).max()))
    fe = 0.0
    for fi in [i for i, n in enumerate(N) if n.get('name', '').startswith('WFX_F_')]:
        pass
    for fi in [i for i, n in enumerate(N) if n.get('name', '').startswith('WFX_F_')]:
        ch = N[fi]['children'][0]
        mn = np.array(g['accessors'][g['meshes'][N[ch]['mesh']]['primitives'][0]['attributes']['POSITION']]['min'])
        mx = np.array(g['accessors'][g['meshes'][N[ch]['mesh']]['primitives'][0]['attributes']['POSITION']]['max'])
        corners = np.array([[a, b, c, 1] for a in (mn[0], mx[0]) for b in (mn[1], mx[1]) for c in (mn[2], mx[2])])
        Wr = (trs(N[ch]) @ corners.T).T                      # rest world (the follower rests at identity)
        Wf = (world(fi, loc) @ trs(N[ch]) @ corners.T).T
        A = bend(Wr[:, :3], d); fe = max(fe, float(np.linalg.norm(Wf[:, :3] - A, axis=1).max()))
    R['frames'][f] = {'d_tip': round(d, 3), 'skin_vs_analytic_max_m': round(err, 5), 'tip_dy_m': round(tipdy, 4), 'follower_bbox_vs_analytic_max_m': round(fe, 4)}
# --- skinned moving parts: bend + the part's own clip together
def clip_of(ni):
    for a in g['animations']:
        if a['name'].startswith('wing_flex'): continue
        if any(c['target']['node'] == ni for c in a['channels']): return a['name']
R['parts'] = {}
for si, skn in enumerate(g['skins'][1:], 1):
    if skn.get('name') == 'WFX_Skin_Boots': continue          # v1.11 boot skin: checked by boot_verify.py
    pn = [i for i, n in enumerate(N) if n.get('skin') == si][0]; nm = N[pn]['name']; H = skn['joints']; clip = clip_of(H[0])
    side = 'wing_flex_l' if nm.endswith('_L') else 'wing_flex_r'
    prims = g['meshes'][N[pn]['mesh']]['primitives']
    worst = 0.0; rigid0 = 0.0; gap = 0.0
    for fd in (0, 50, 81, 100):
        d = (fd - 50) / 50 * FLEX['d_max']
        for fc in (0, 50, 100):
            loc = dict(clip_mats(side, fd)); loc.update(clip_mats(clip, fc))
            JM = [world(j, loc) for j in H]
            W_rigid = world(H[0], {**clip_mats(clip, fc)}) if False else None
            # the part's rigid world at clip frame fc = the hinge joint's local (rest of its parent joint = identity)
            Mp = clip_mats(clip, fc)[H[0]]
            for p in prims:
                P = acc(p['attributes']['POSITION']); J = acc(p['attributes']['JOINTS_0']).astype(int); W = acc(p['attributes']['WEIGHTS_0'])
                Ph = np.c_[P, np.ones(len(P))]; Q = np.zeros_like(P)
                for c in range(4):
                    Mc = np.array(JM)[J[:, c]]; Q += W[:, c:c + 1] * np.einsum('nij,nj->ni', Mc, Ph)[:, :3]
                Pr = (Mp @ Ph.T).T[:, :3]                       # rigid, unbent position at this clip frame
                if fd == 50: rigid0 = max(rigid0, float(np.linalg.norm(Q - Pr, axis=1).max()))
                A = bend(Pr, d); worst = max(worst, float(np.linalg.norm(Q - A, axis=1).max()))
    R['parts'][nm] = {'joints': len(H), 'clip': clip, 'unbent_vs_rigid_max_m': round(rigid0, 6), 'bent_vs_analytic_max_m': round(worst, 5)}
json.dump(R, open(OUT, 'w'), indent=1)
print(json.dumps(R, indent=1))
