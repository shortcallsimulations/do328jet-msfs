# exterior export equivalence (skinned positions, indices, materials, UV hashes, normals, clips, TRS, hierarchy): python3 ext_equiv.py <a dir> <b dir>
import sys, hashlib, numpy as np, importlib.util
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
spec = importlib.util.spec_from_file_location('ds', '/home/claude/do328/msfs/lod/dump_scene.py'); ds = importlib.util.module_from_spec(spec); spec.loader.exec_module(ds)
ga = Gltf(sys.argv[1] + '/DO328JET_Exterior.gltf'); gb = Gltf(sys.argv[2] + '/DO328JET_Exterior.gltf')
def prims(g):
    out = {}
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
        n = g.j['nodes'][ni]; P = ds.skinned(g, ni, pi, Pl) if 'skin' in n else Pw
        out[(n.get('name'), pi)] = (P, I, g.j['materials'][mi].get('name') if mi >= 0 else None, hashlib.md5(np.ascontiguousarray(uv).tobytes()).hexdigest() if uv is not None else None, Nw)
    return out
A = prims(ga); B = prims(gb); bad = []; worst = 0
for k in A:
    if k not in B: bad.append(k); continue
    Pa, Ia, ma, ua, Na = A[k]; Pb, Ib, mb, ub, Nb = B[k]
    if Pa.shape != Pb.shape or not (Ia == Ib).all() or ma != mb or ua != ub: bad.append(k); continue
    worst = max(worst, float(np.abs(Pa - Pb).max()), float(np.abs(Na - Nb).max()))
def anims(g):
    j = g.j; an = {}
    for a in j.get('animations', []):
        an[a['name']] = sorted((j['nodes'][c['target']['node']].get('name'), c['target']['path'], hashlib.md5(np.ascontiguousarray(g.acc(a['samplers'][c['sampler']]['input'])).tobytes() + np.ascontiguousarray(g.acc(a['samplers'][c['sampler']]['output'])).tobytes()).hexdigest()) for c in a['channels'])
    return an
rest = lambda j: {k: v for k, v in j.items() if k not in ('nodes', 'meshes', 'accessors', 'bufferViews', 'buffers', 'animations', 'skins', 'scenes')}
na = {n.get('name'): {k: v for k, v in n.items() if k not in ('children', 'mesh', 'skin')} for n in ga.j['nodes']}
nb = {n.get('name'): {k: v for k, v in n.items() if k not in ('children', 'mesh', 'skin')} for n in gb.j['nodes']}
ca = {n.get('name'): sorted(ga.j['nodes'][c].get('name') for c in n.get('children', [])) for n in ga.j['nodes']}
cb = {n.get('name'): sorted(gb.j['nodes'][c].get('name') for c in n.get('children', [])) for n in gb.j['nodes']}
ok = set(A) == set(B) and not bad and worst < 1e-5 and rest(ga.j) == rest(gb.j) and anims(ga) == anims(gb) and na == nb and ca == cb
print('keys', set(A) == set(B), 'bad', bad[:5], 'worst', worst, 'rest', rest(ga.j) == rest(gb.j), 'anims', anims(ga) == anims(gb), 'trs', na == nb, 'hier', ca == cb, 'EQUIV', ok)
