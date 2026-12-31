# Test livery step 1: per texture set, every exterior triangle drawn with that set's ALBD (exported glTF, rest pose) ->
# npz: UV (m,3,2) glTF convention (v down), P (m,3,3) Blender axes (BL +left, STA aft, WL up), N (m,3,3), PART (m,) node index, names.
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
G = Gltf(sys.argv[1]); OUT = sys.argv[2]; j = G.j
imgs = [i['uri'].split('/')[-1] for i in j['images']]
MT = {}
for mi, m in enumerate(j['materials']):
    b = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
    if b:
        assert b.get('texCoord', 0) == 0
        MT[mi] = imgs[j['textures'][b['index']]['source']].replace('_ALBD.PNG', '').replace('DO328_', '')
acc = {}
def tob(P):  # glTF (x = BL, y = WL - 2.5, z = 9.887 - STA) -> (BL, STA, WL)
    return np.stack([P[..., 0], 9.887 - P[..., 2], P[..., 1] + 2.5], -1)
def tobn(N): return np.stack([N[..., 0], -N[..., 2], N[..., 1]], -1)
for ni, pi, mi, Pw, Nw, I, uv, P, N in G.prims():
    if mi not in MT or uv is None: continue
    a = acc.setdefault(MT[mi], {'UV': [], 'P': [], 'N': [], 'PART': [], 'SS': []})
    a['UV'].append(uv[I].astype(np.float32)); a['P'].append(tob(Pw[I]).astype(np.float32)); a['N'].append(tobn(Nw[I]).astype(np.float32))
    a['PART'].append(np.full(len(I), ni, np.int32)); a['SS'].append(np.full(len(I), j['materials'][mi]['name'].endswith('_SS'), bool))
names = np.array([n.get('name', '') for n in j['nodes']])
for k, a in acc.items():
    d = {x: np.concatenate(a[x]) for x in a}
    np.savez_compressed('%s/set_%s.npz' % (OUT, k), names=names, **d)
    print(k, len(d['UV']), 'uv range', d['UV'].reshape(-1, 2).min(0), d['UV'].reshape(-1, 2).max(0), 'P min', d['P'].reshape(-1, 3).min(0).round(2), 'max', d['P'].reshape(-1, 3).max(0).round(2))
