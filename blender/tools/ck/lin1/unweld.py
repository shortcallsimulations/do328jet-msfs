"""DO328JET - glTF post-export fix for the MSFS 2024 package-builder lining bug (2026-10-29, claude/lining_builder_bug.md).
The builder (DevMode Build All and fspackagetool) corrupts the index data of the big cockpit side-wall lining primitives (misc_00 / misc_02,
MX_M_CkLiner): in its vertex-split step the indices run past the primitive's VertexCount and pull other primitives' vertices -> spikes
across the cockpit.  The damage changes from build to build.  In the 2026-10-29 builder test only the TRIANGLE-SOUP form (every corner
its own vertex, nothing shared) came out clean in all four copies; the builder then keeps the vertices as they are and skips that step.
What it does: each target primitive gets per-corner copies of all its attributes and indices 0..n-1 (new accessors appended to the .bin;
nothing else changes).  Same triangles, same look (flat / smooth shading is in the normals, which are copied per corner).
Run after gltf_sanitize.py on every interior export, then build and run tools/ck/lin1/chk_built.py on the BUILT interior:
    python unweld.py <in.gltf> <out.gltf> [mesh:material,...]   (default misc_00:MX_M_CkLiner,misc_02:MX_M_CkLiner, prims >= 5000 tris)
"""
import json, os, sys
import numpy as np
SRC, DST = sys.argv[1], sys.argv[2]
TGT = [tuple(t.split(':')) for t in (sys.argv[3] if len(sys.argv) > 3 else 'misc_00:MX_M_CkLiner,misc_02:MX_M_CkLiner').split(',')]
MIN_TRIS = 5000
g = json.load(open(SRC, encoding='utf-8')); sdir = os.path.dirname(os.path.abspath(SRC)); ddir = os.path.dirname(os.path.abspath(DST))
uri = g['buffers'][0]['uri']; assert len(g['buffers']) == 1
buf = bytearray(open(os.path.join(sdir, uri), 'rb').read())
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5122: np.int16, 5120: np.int8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; n = NC[a['type']]; dt = np.dtype(CT[a['componentType']])
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', n * dt.itemsize)
    raw = np.frombuffer(bytes(buf), np.uint8, count=st * (a['count'] - 1) + n * dt.itemsize, offset=o)
    return np.lib.stride_tricks.as_strided(raw, shape=(a['count'], n * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(a['count'], n)
def put(arr, like, target):
    global buf
    while len(buf) % 4: buf += b'\0'
    b = np.ascontiguousarray(arr).tobytes()
    g['bufferViews'].append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b), 'target': target}); buf += b
    a = {k: v for k, v in like.items() if k in ('componentType', 'type', 'normalized')}
    a.update(bufferView=len(g['bufferViews']) - 1, count=int(arr.shape[0]))
    if 'min' in like:
        a['min'] = [float(x) for x in arr.min(0)]; a['max'] = [float(x) for x in arr.max(0)]
    g['accessors'].append(a); return len(g['accessors']) - 1
rep = []
for m in g['meshes']:
    for pi, p in enumerate(m['primitives']):
        mat = g['materials'][p['material']]['name'] if 'material' in p else None
        if (m.get('name'), mat) not in TGT or 'indices' not in p: continue
        I = acc(p['indices']).ravel().astype(np.int64)
        if len(I) // 3 < MIN_TRIS: continue
        nv = g['accessors'][p['attributes']['POSITION']]['count']
        new = {}
        for k, ai in p['attributes'].items():
            new[k] = put(acc(ai)[I], g['accessors'][ai], 34962)
        it = np.uint16 if len(I) < 65536 else np.uint32
        ia = put(np.arange(len(I), dtype=it), {'componentType': 5123 if it is np.uint16 else 5125, 'type': 'SCALAR'}, 34963)
        p['attributes'] = new; p['indices'] = ia
        rep.append({'mesh': m.get('name'), 'prim': pi, 'material': mat, 'tris': len(I) // 3, 'verts_before': nv, 'verts_after': len(I)})
found = sorted(set((r['mesh'], r['material']) for r in rep))
if found != sorted(set(TGT)): raise SystemExit('targets not all found: %s (wanted %s)' % (found, TGT))
g['buffers'][0]['byteLength'] = len(buf)
os.makedirs(ddir, exist_ok=True)
json.dump(g, open(DST, 'w', encoding='utf-8'), separators=(',', ':'))
open(os.path.join(ddir, uri), 'wb').write(bytes(buf))
print(json.dumps(rep, indent=1))
