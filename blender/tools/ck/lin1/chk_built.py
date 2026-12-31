"""chk_built.py <built.gltf> [out.json]: per primitive of an ASOBO-optimized (built) glTF, indices past the primitive's own VertexCount
(the package-builder bug that draws the cockpit spikes).  Prints / writes {mesh: [[prim, material, bad_tris, tris, max_idx, VertexCount]]}."""
import json, os, sys
import numpy as np
f = sys.argv[1]; g = json.load(open(f, encoding='utf-8')); buf = open(os.path.join(os.path.dirname(f), g['buffers'][0]['uri']), 'rb').read()
CT = {5123: np.uint16, 5125: np.uint32}
cache = {}
def idx(i):
    if i not in cache:
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        cache[i] = np.frombuffer(buf, CT[a['componentType']], count=a['count'], offset=o).astype(np.int64)
    return cache[i]
out = {}; nprim = 0; nbad = 0
for m in g['meshes']:
    rows = []
    for pi, p in enumerate(m['primitives']):
        x = p.get('extras', {}).get('ASOBO_primitive', {}); vc = x.get('VertexCount')
        if vc is None or 'indices' not in p: continue
        I = idx(p['indices']); s = x.get('StartIndex', 0); k = x.get('PrimitiveCount', 0) * 3; J = I[s:s + k]; nprim += 1
        if not len(J): continue
        T = J.reshape(-1, 3); b = int((T >= vc).any(1).sum())
        rows.append([pi, g['materials'][p['material']]['name'], b, len(T), int(J.max()), vc])
        nbad += b > 0
    out[m.get('name')] = rows
bad = {k: [r for r in v if r[2]] for k, v in out.items() if any(r[2] for r in v)}
res = {'file': f, 'prims': nprim, 'bad_prims': nbad, 'bad': bad, 'ok_meshes': sorted(k for k in out if k not in bad)}
print(json.dumps(res, indent=1))
if len(sys.argv) > 2: json.dump(res, open(sys.argv[2], 'w'), indent=1)
