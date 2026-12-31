# builtcmp.py <src.gltf> <built.gltf> : per mesh, triangles in the BUILT (ASOBO optimized) file longer than any edge in the source mesh
import json, sys, os, numpy as np
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5122: np.int16, 5120: np.int8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def loader(f):
    g = json.load(open(f)); buf = open(os.path.join(os.path.dirname(f), g['buffers'][0]['uri']), 'rb').read()
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; n = NC[a['type']]; dt = np.dtype(CT[a['componentType']])
        if a['count'] == 0: return np.zeros((0, n), dt)
        o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', n * dt.itemsize)
        raw = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + n * dt.itemsize, offset=o)
        x = np.lib.stride_tricks.as_strided(raw, shape=(a['count'], n * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(a['count'], n)
        if a.get('normalized'): x = x.astype(float) / np.iinfo(dt).max
        return x
    return g, acc
gs, As = loader(sys.argv[1]); gb, Ab = loader(sys.argv[2])
src = {}
for m in gs['meshes']:
    e = 0.0
    for p in m['primitives']:
        P = As(p['attributes']['POSITION']).astype(float); I = As(p['indices']).ravel().astype(np.int64)
        if len(I): T = I.reshape(-1, 3); e = max(e, float(np.linalg.norm(P[T[:, [1, 2, 0]]] - P[T], axis=2).max()))
    src[m['name']] = e
print('built accessor types', set((a['componentType'], a['type'], a.get('normalized', False)) for a in gb['accessors']))
bad = []; cache = {}
for m in gb['meshes']:
    for pi, p in enumerate(m['primitives']):
        x = p.get('extras', {}).get('ASOBO_primitive', {})
        pa = p['attributes']['POSITION']
        if pa not in cache: cache[pa] = Ab(pa).astype(float)
        P = cache[pa]
        if p['indices'] not in cache: cache[p['indices']] = Ab(p['indices']).ravel().astype(np.int64)
        I = cache[p['indices']]
        s = x.get('StartIndex', 0); n = x.get('PrimitiveCount', len(I) // 3) * 3; b = x.get('BaseVertexIndex', 0)
        T = (I[s:s + n] + b).reshape(-1, 3)
        if T.size == 0: continue
        if T.max() >= len(P): bad.append(('OOR', m['name'], pi, int(T.max()), len(P))); continue
        e = np.linalg.norm(P[T[:, [1, 2, 0]]] - P[T], axis=2).max(1)
        lim = src.get(m['name'], 0) * 1.05 + 0.01
        k = e > lim
        if k.any(): bad.append(('LONG', m['name'], pi, gb['materials'][p['material']]['name'], int(k.sum()), round(float(e.max()), 3), round(lim, 3)))
print(len(bad))
for r in sorted(bad, key=lambda r: -r[4] if r[0] == 'LONG' else 0)[:50]: print(r)
