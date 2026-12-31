# Remove degenerate triangles from a glTF before it goes to the sim (v1.45.1 hotfix, 2026-10-28).
# The SDK24 model compiler mis-reads a primitive's vertex buffer when it contains triangles whose corners carry byte-identical vertex data
# (it welds them -> index pattern a-b-a): v1.43 / v1.45 'misc_00' p9 / 'misc_02' p7 (side-wall lining, 9-10 such triangles from the gap-6
# strip loft) drew as long spikes across the cockpit; their v1.42 versions had none.  Every triangle that is degenerate after welding
# identical vertices, or has zero area, is dropped.  New index data is appended to the .bin (new bufferView + accessor per changed
# primitive); everything else is byte-identical.
#   gltf_sanitize.py <in.gltf> <out.gltf>     (writes <out>.bin next to it, uri renamed accordingly)
import json, sys, os, numpy as np
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def view(G, B, ai):
    a = G['accessors'][ai]; bv = G['bufferViews'][a['bufferView']]; n = NC[a['type']]; dt = CT[a['componentType']]
    st = bv.get('byteStride', 0); off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); isz = np.dtype(dt).itemsize * n
    if st and st != isz:
        raw = np.frombuffer(B, np.uint8, (a['count'] - 1) * st + isz, off); return np.stack([raw[i * st:i * st + isz] for i in range(a['count'])]).view(dt).reshape(a['count'], n)
    x = np.frombuffer(B, dt, a['count'] * n, off); return x.reshape(a['count'], n) if n > 1 else x
def sanitize(src, dst):
    G = json.load(open(src)); binp = os.path.join(os.path.dirname(src), G['buffers'][0]['uri']); B = open(binp, 'rb').read()
    out = bytearray(B); rep = {'prims_changed': 0, 'tris_removed': 0, 'by_prim': []}
    for mi, m in enumerate(G['meshes']):
        for pi, pr in enumerate(m['primitives']):
            if pr.get('mode', 4) != 4 or 'indices' not in pr: continue
            ia = G['accessors'][pr['indices']]; I = view(G, B, pr['indices']).astype(np.int64).reshape(-1, 3)
            n = G['accessors'][pr['attributes']['POSITION']]['count']
            K = np.concatenate([np.ascontiguousarray(view(G, B, a)).reshape(n, -1).view(np.uint8) for k, a in sorted(pr['attributes'].items())], 1)
            _, inv = np.unique(K, axis=0, return_inverse=True); W = inv.ravel()[I]
            P = view(G, B, pr['attributes']['POSITION']).astype(np.float64); T = P[I]
            area2 = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
            bad = (W[:, 0] == W[:, 1]) | (W[:, 1] == W[:, 2]) | (W[:, 0] == W[:, 2]) | (area2 < 1e-14)
            if not bad.any(): continue
            J = I[~bad].astype(CT[ia['componentType']]).ravel(); data = J.tobytes()
            while len(out) % 4: out.append(0)
            off = len(out); out += data
            G['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data), 'target': 34963})
            na = dict(ia); na['bufferView'] = len(G['bufferViews']) - 1; na.pop('byteOffset', None); na['count'] = int(J.size)
            if J.size: na['min'] = [int(J.min())]; na['max'] = [int(J.max())]
            G['accessors'].append(na); pr['indices'] = len(G['accessors']) - 1
            rep['prims_changed'] += 1; rep['tris_removed'] += int(bad.sum()); rep['by_prim'].append((m.get('name'), pi, int(bad.sum())))
    while len(out) % 4: out.append(0)
    uri = os.path.basename(dst)[:-5] + '.bin'; G['buffers'][0]['uri'] = uri; G['buffers'][0]['byteLength'] = len(out)
    open(os.path.join(os.path.dirname(dst), uri), 'wb').write(bytes(out)); json.dump(G, open(dst, 'w'), separators=(',', ':'))
    return rep
if __name__ == '__main__':
    r = sanitize(sys.argv[1], sys.argv[2]); print(json.dumps({k: v for k, v in r.items() if k != 'by_prim'}), sorted(r['by_prim'], key=lambda x: -x[2])[:10])
