# v1.18 exterior export check: as tools\ck\v117\ext_equiv.py (skinned positions, indices, materials, UV hashes, normals, clips, TRS,
# hierarchy) but the node(s) named in ALLOW (the RH Type III hatch, which gained the cpm5 cover text) may differ; prints what differs there.
#   python3 ext_equiv_hatch.py <old dir> <new dir> [allow prefix, default HATCH_TypeIII_R]
import sys, hashlib, numpy as np, importlib.util
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
spec = importlib.util.spec_from_file_location('ds', '/home/claude/do328/msfs/lod/dump_scene.py'); ds = importlib.util.module_from_spec(spec); spec.loader.exec_module(ds)
ALLOW = sys.argv[3] if len(sys.argv) > 3 else 'HATCH_TypeIII_R'
ga = Gltf(sys.argv[1] + '/DO328JET_Exterior.gltf'); gb = Gltf(sys.argv[2] + '/DO328JET_Exterior.gltf')
def prims(g):
    out = {}
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
        n = g.j['nodes'][ni]; P = ds.skinned(g, ni, pi, Pl) if 'skin' in n else Pw
        out[(n.get('name'), pi)] = (P, I, g.j['materials'][mi].get('name') if mi >= 0 else None, hashlib.md5(np.ascontiguousarray(uv).tobytes()).hexdigest() if uv is not None else None, Nw)
    return out
A = prims(ga); B = prims(gb); bad = []; allowed = []; worst = 0
for k in sorted(set(A) | set(B), key=str):
    hit = str(k[0]).startswith(ALLOW)
    if k not in A or k not in B:
        (allowed if hit else bad).append((k, 'only in ' + ('new' if k in B else 'old'))); continue
    Pa, Ia, ma, ua, Na = A[k]; Pb, Ib, mb, ub, Nb = B[k]
    same = Pa.shape == Pb.shape and Ia.shape == Ib.shape and (Ia == Ib).all() and ma == mb and ua == ub
    if same: d = max(float(np.abs(Pa - Pb).max()), float(np.abs(Na - Nb).max()))
    if not same or d >= 1e-5:
        (allowed if hit else bad).append((k, 'differs: verts %d -> %d, mat %s -> %s' % (len(Pa), len(Pb), ma, mb))); continue
    worst = max(worst, d)
def anims(g):
    j = g.j; an = {}
    for a in j.get('animations', []):
        an[a['name']] = sorted((j['nodes'][c['target']['node']].get('name'), c['target']['path'], hashlib.md5(np.ascontiguousarray(g.acc(a['samplers'][c['sampler']]['input'])).tobytes() + np.ascontiguousarray(g.acc(a['samplers'][c['sampler']]['output'])).tobytes()).hexdigest()) for c in a['channels'])
    return an
def rest(j):
    r = {k: v for k, v in j.items() if k not in ('nodes', 'meshes', 'accessors', 'bufferViews', 'buffers', 'animations', 'skins', 'scenes', 'materials')}
    return r
ma = {m.get('name'): m for m in ga.j.get('materials', [])}; mb_ = {m.get('name'): m for m in gb.j.get('materials', [])}
mat_changed = sorted(n for n in set(ma) & set(mb_) if ma[n] != mb_[n]); mat_new = sorted(set(mb_) - set(ma)); mat_gone = sorted(set(ma) - set(mb_))
na = {n.get('name'): {k: v for k, v in n.items() if k not in ('children', 'mesh', 'skin')} for n in ga.j['nodes']}
nb = {n.get('name'): {k: v for k, v in n.items() if k not in ('children', 'mesh', 'skin')} for n in gb.j['nodes']}
ca = {n.get('name'): sorted(ga.j['nodes'][c].get('name') for c in n.get('children', [])) for n in ga.j['nodes']}
cb = {n.get('name'): sorted(gb.j['nodes'][c].get('name') for c in n.get('children', [])) for n in gb.j['nodes']}
# new materials may only be used by the allowed node(s)
new_users = sorted({str(k[0]) for k, v in B.items() if v[2] in mat_new})
ok = (not bad and worst < 1e-5 and rest(ga.j) == rest(gb.j) and anims(ga) == anims(gb) and na == nb and ca == cb and not mat_changed and not mat_gone
      and all(u.startswith(ALLOW) for u in new_users))
print('bad', bad[:8]); print('allowed', allowed); print('worst', worst, 'rest', rest(ga.j) == rest(gb.j), 'anims', anims(ga) == anims(gb), 'trs', na == nb, 'hier', ca == cb)
print('materials changed', mat_changed, 'new', mat_new, 'gone', mat_gone, 'new used by', new_users)
print('EQUIV_EXCEPT_HATCH', ok)
