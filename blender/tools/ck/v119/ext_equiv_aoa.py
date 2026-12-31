# v1.19 exterior export check: the AOA vanes became animated nodes (PROBE_AOA_L / _R, clips aoa_l / aoa_r). Everything must be the same
# geometry as the v1.18 export: per material, the multiset of world vertex positions (skinned at rest, rounded 0.05 mm) with the two vane
# nodes posed at the middle of their clip (key 50 = the modelled pose) instead of their rest TRS. Also: clips other than aoa_* identical,
# materials identical, every non-vane node's TRS / hierarchy unchanged except the vanes' former owner losing their triangles.
#   python3 ext_equiv_aoa.py <v118 dir> <v119 dir>
import sys, hashlib, numpy as np, importlib.util, collections
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
spec = importlib.util.spec_from_file_location('ds', '/home/claude/do328/msfs/lod/dump_scene.py'); ds = importlib.util.module_from_spec(spec); spec.loader.exec_module(ds)
VANES = ('PROBE_AOA_L', 'PROBE_AOA_R')
ga = Gltf(sys.argv[1] + '/DO328JET_Exterior.gltf'); gb = Gltf(sys.argv[2] + '/DO328JET_Exterior.gltf')
def quat_m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def mid_pose(g, ni):
    """world matrix of node ni at the middle of its clip (sampled channel values at t = (t0 + t1) / 2, linear / slerp-free nearest key)"""
    n = g.j['nodes'][ni]; t = np.array(n.get('translation', [0, 0, 0]), float); r = np.array(n.get('rotation', [0, 0, 0, 1]), float); s = np.array(n.get('scale', [1, 1, 1]), float)
    info = {}
    for a in g.j.get('animations', []):
        for c in a['channels']:
            if c['target']['node'] != ni: continue
            smp = a['samplers'][c['sampler']]; tin = g.acc(smp['input']).ravel(); out = g.acc(smp['output'])
            tm = 0.5 * (tin[0] + tin[-1]); k = int(np.argmin(np.abs(tin - tm))); info[c['target']['path']] = (a['name'], len(tin), float(tin[k]), float(tm))
            v = np.array(out[k], float).ravel()
            if c['target']['path'] == 'translation': t = v
            elif c['target']['path'] == 'rotation': r = v / np.linalg.norm(v)
            elif c['target']['path'] == 'scale': s = v
    M = np.eye(4); M[:3, :3] = quat_m(r) * s[None, :]; M[:3, 3] = t
    par = g.parents(); P = np.eye(4); i = ni
    while i in par: i = par[i]; P = g.world()[i] @ P if False else P
    # parent chain (vanes are roots in practice)
    chain = []; i = ni
    while i in par: i = par[i]; chain.append(i)
    Wp = g.world()[chain[0]] if chain else np.eye(4)
    return Wp @ M, info
def verts(g, posed=None):
    posed = posed or {}; out = collections.defaultdict(list); names = {}
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
        n = g.j['nodes'][ni]; nm = n.get('name')
        if nm in posed:
            M = posed[nm]; P = (np.c_[Pl, np.ones(len(Pl))] @ M.T)[:, :3]
        else:
            P = ds.skinned(g, ni, pi, Pl) if 'skin' in n else Pw
        mat = g.j['materials'][mi].get('name') if mi >= 0 else None
        Ix = np.asarray(I).reshape(-1)
        tri = P[Ix].reshape(-1, 3, 3)                                     # triangles (vertex positions), order-free per material
        q = np.round(tri / 5e-5).astype(np.int64)
        q.sort(axis=1)
        out[mat].append(q.reshape(-1, 9)); names.setdefault(mat, set()).add(nm)
    return {m: np.unique(np.concatenate(v), axis=0, return_counts=True) for m, v in out.items()}, names
nb_idx = {n.get('name'): i for i, n in enumerate(gb.j['nodes'])}
posed = {}; info = {}
for v in VANES:
    if v not in nb_idx: print('MISSING vane node', v); sys.exit(1)
    posed[v], info[v] = mid_pose(gb, nb_idx[v])
A, an = verts(ga); B, bn = verts(gb, posed)
diff = []
for m in sorted(set(A) | set(B), key=str):
    if m not in A or m not in B: diff.append((m, 'material only in one')); continue
    (ua, ca), (ub, cb) = A[m], B[m]
    if ua.shape != ub.shape or not (ua == ub).all() or not (ca == cb).all():
        sa = {tuple(r): c for r, c in zip(map(tuple, ua), ca)}; sb = {tuple(r): c for r, c in zip(map(tuple, ub), cb)}
        only_a = sum(c for r, c in sa.items() if sb.get(r, 0) < c); only_b = sum(c for r, c in sb.items() if sa.get(r, 0) < c)
        diff.append((m, 'tris only in v118 %d / only in v119 %d (of %d / %d)' % (only_a, only_b, ca.sum(), cb.sum())))
def anims(g, skip):
    j = g.j; an = {}
    for a in j.get('animations', []):
        if a['name'] in skip: continue
        an[a['name']] = sorted((j['nodes'][c['target']['node']].get('name'), c['target']['path'], hashlib.md5(np.ascontiguousarray(g.acc(a['samplers'][c['sampler']]['input'])).tobytes() + np.ascontiguousarray(g.acc(a['samplers'][c['sampler']]['output'])).tobytes()).hexdigest()) for c in a['channels'])
    return an
same_anims = anims(ga, ()) == anims(gb, ('aoa_l', 'aoa_r'))
mats_same = {m.get('name'): m for m in ga.j['materials']} == {m.get('name'): m for m in gb.j['materials']}
na = {n.get('name'): {k: v for k, v in n.items() if k not in ('children', 'mesh', 'skin')} for n in ga.j['nodes']}
nb = {n.get('name'): {k: v for k, v in n.items() if k not in ('children', 'mesh', 'skin')} for n in gb.j['nodes'] if n.get('name') not in VANES}
ca = {n.get('name'): sorted(ga.j['nodes'][c].get('name') for c in n.get('children', [])) for n in ga.j['nodes']}
cb = {n.get('name'): sorted(gb.j['nodes'][c].get('name') for c in n.get('children', []) if gb.j['nodes'][c].get('name') not in VANES) for n in gb.j['nodes'] if n.get('name') not in VANES}
vane_mats = sorted({m for m, s in bn.items() if any(x in VANES for x in s)})
ok = not diff and same_anims and mats_same and na == nb and ca == cb
print('vane clip sampling', info)
print('materials used by the vanes', vane_mats)
print('geometry diff', diff[:10])
print('other clips identical', same_anims, 'materials identical', mats_same, 'node TRS (non-vane) identical', na == nb, 'hierarchy (non-vane) identical', ca == cb)
print('EQUIV_EXCEPT_VANES', ok)
