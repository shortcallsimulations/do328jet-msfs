"""tri_cmp.py <a.gltf> <b.gltf> <out.json>: world-space triangle sets of two glTFs (source or ASOBO-built), rounded to 0.1 mm;
reports triangles only in A / only in B, binned by region (BL / STA / WL, Blender axes) and by mesh + material."""
import json, os, sys
import numpy as np
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5122: np.int16, 5120: np.int8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def load(path):
    g = json.load(open(path, encoding='utf-8')); buf = open(os.path.join(os.path.dirname(path), g['buffers'][0]['uri']), 'rb').read()
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; n = NC[a['type']]; dt = np.dtype(CT[a['componentType']])
        o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', n * dt.itemsize)
        raw = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + n * dt.itemsize, offset=o)
        x = np.lib.stride_tricks.as_strided(raw, shape=(a['count'], n * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(a['count'], n)
        if a.get('normalized'):
            x = x.astype(float) / float(np.iinfo(dt).max)
        return x
    par = {c: i for i, n in enumerate(g['nodes']) for c in n.get('children', [])}; W = {}
    def q2m(q):
        x, y, z, w = q
        return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    def world(i):
        if i not in W:
            n = g['nodes'][i]
            if 'matrix' in n: m = np.array(n['matrix'], float).reshape(4, 4).T
            else:
                m = np.eye(4); m[:3, :3] = q2m(n.get('rotation', [0, 0, 0, 1])) @ np.diag(n.get('scale', [1, 1, 1])); m[:3, 3] = n.get('translation', [0, 0, 0])
            W[i] = world(par[i]) @ m if i in par else m
        return W[i]
    tris, info = [], []
    for ni, n in enumerate(g['nodes']):
        if 'mesh' not in n: continue
        M = world(ni); me = g['meshes'][n['mesh']]
        for pi, p in enumerate(me['primitives']):
            if 'indices' not in p: continue
            P = acc(p['attributes']['POSITION']).astype(float)
            I = acc(p['indices']).ravel().astype(np.int64)
            x = p.get('extras', {}).get('ASOBO_primitive')
            if x:
                s = x.get('StartIndex', 0); k = x.get('PrimitiveCount', 0) * 3; I = I[s:s + k] + x.get('BaseVertexIndex', 0)
            I = I[:len(I) // 3 * 3]
            if len(I) == 0: continue
            if I.max() >= len(P): I = np.clip(I, 0, len(P) - 1)
            V = P[I] @ M[:3, :3].T + M[:3, 3]
            tris.append(V.reshape(-1, 3, 3)); mat = g['materials'][p['material']]['name'] if 'material' in p else '-'
            info.append((n.get('name'), me.get('name'), pi, mat, len(I) // 3))
    T = np.concatenate(tris); lab = np.concatenate([np.full(r[4], k) for k, r in enumerate(info)])
    # glTF (x=BL, y=WL-2.5, z=9.887-STA) -> Blender axes BL, STA, WL
    B = np.stack([T[..., 0], 9.887 - T[..., 2], T[..., 1] + 2.5], -1)
    return B, lab, info
def keys(B):
    q = np.round(B * 10000).astype(np.int64)                     # 0.1 mm
    q = np.sort(q.reshape(-1, 3, 3).view([('a', np.int64), ('b', np.int64), ('c', np.int64)]).reshape(-1, 3), axis=1)
    return np.array([hash(t.tobytes()) for t in q])
A, la, ia = load(sys.argv[1]); Bt, lb, ib = load(sys.argv[2])
ka, kb = keys(A), keys(Bt)
sa, sb = set(ka.tolist()), set(kb.tolist())
onlyA = np.array([k not in sb for k in ka]); onlyB = np.array([k not in sa for k in kb])
def summ(T, mask, lab, info):
    c = T[mask].mean(1); L = lab[mask]; out = {}
    reg = {}
    for (bl, sta, wl), l in zip(np.round(c, 1).tolist(), L.tolist()):
        key = 'BL%+.1f STA%.1f WL%.1f' % (bl, sta, wl); reg[key] = reg.get(key, 0) + 1
    byobj = {}
    for l in L.tolist():
        r = info[l]; k = '%s | %s p%d | %s' % (r[0], r[1], r[2], r[3]); byobj[k] = byobj.get(k, 0) + 1
    return {'n': int(mask.sum()), 'regions': dict(sorted(reg.items(), key=lambda x: -x[1])[:40]), 'objs': dict(sorted(byobj.items(), key=lambda x: -x[1])[:40])}
R = {'a': sys.argv[1], 'b': sys.argv[2], 'tris': [int(len(ka)), int(len(kb))], 'onlyA': summ(A, onlyA, la, ia), 'onlyB': summ(Bt, onlyB, lb, ib)}
json.dump(R, open(sys.argv[3], 'w'), indent=1); print('TRI_CMP', R['tris'], R['onlyA']['n'], R['onlyB']['n'])
