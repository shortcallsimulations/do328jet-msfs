"""DO328JET - build-test glTF for the package-builder lining bug (2026-10-29).
The SDK / DevMode builder scrambles the CkLiner primitive of misc_02 (LH) and misc_00 (RH): its indices run past the primitive's own
VertexCount, so those triangles pull vertices of the neighbouring primitives (spikes across the cockpit).  This file holds:
  - misc_00 / misc_02 as exported (control, in context),
  - CTX_<v>_<side>: copies of the whole misc mesh with only the CkLiner primitive replaced by variant v,
  - SA_<v>_<side>: the variant alone in its own one-primitive mesh.
Variants: V0 as is, V1 needle / tiny triangles dropped (min altitude < 30 um), V2 planar UVs (no zero-area UVs), V3 split into
<= 3000-triangle primitives, V4 exact vertex weld (position + normal + uv), V5 smooth normals recomputed, V6 triangle order shuffled,
V7 = V1 + V2, V8 positions welded on a 0.1 mm grid (+ normal) and collapsed tris dropped, V9 triangle soup (no shared vertices).
Usage: python mk_lintest.py <Interior.gltf> <out dir>   (writes TEST_LIN.gltf / TEST_LIN.bin + TEST_LIN.xml)
"""
import json, os, sys, copy
import numpy as np
SRC, OUT = sys.argv[1], sys.argv[2]
g = json.load(open(SRC, encoding='utf-8')); buf = open(os.path.join(os.path.dirname(SRC), g['buffers'][0]['uri']), 'rb').read()
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; n = NC[a['type']]; dt = np.dtype(CT[a['componentType']])
    if a['count'] == 0: return np.zeros((0, n), dt)
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', n * dt.itemsize)
    raw = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + n * dt.itemsize, offset=o)
    return np.lib.stride_tricks.as_strided(raw, shape=(a['count'], n * dt.itemsize), strides=(st, 1)).copy().view(dt).reshape(a['count'], n)
# new file: copy the needed meshes, re-pack every accessor they use
NG = {'asset': g['asset'], 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [],
      'materials': [], 'buffers': [{'byteLength': 0, 'uri': 'TEST_LIN.bin'}]}
for k in ('extensionsUsed', 'extensionsRequired'):
    if k in g: NG[k] = g[k]
OB = bytearray(); mat_map = {}; tex_map = {}; img_map = {}; smp_map = {}
def put(arr, comp, typ, target, minmax=False):
    global OB
    while len(OB) % 4: OB += b'\0'
    arr = np.ascontiguousarray(arr); b = arr.tobytes()
    NG['bufferViews'].append({'buffer': 0, 'byteOffset': len(OB), 'byteLength': len(b), 'target': target}); OB += b
    a = {'bufferView': len(NG['bufferViews']) - 1, 'componentType': comp, 'count': int(arr.shape[0]), 'type': typ}
    if minmax: a['min'] = [float(x) for x in arr.min(0)]; a['max'] = [float(x) for x in arr.max(0)]
    NG['accessors'].append(a); return len(NG['accessors']) - 1
def remap_tex(info):
    info = copy.deepcopy(info); ti = info['index']
    if ti not in tex_map:
        t = copy.deepcopy(g['textures'][ti])
        for key in ('source',):
            if key in t:
                if t[key] not in img_map: NG.setdefault('images', []).append(copy.deepcopy(g['images'][t[key]])); img_map[t[key]] = len(NG['images']) - 1
                t[key] = img_map[t[key]]
        ext = t.get('extensions', {}).get('MSFT_texture_dds')
        if ext and 'source' in ext:
            if ext['source'] not in img_map: NG.setdefault('images', []).append(copy.deepcopy(g['images'][ext['source']])); img_map[ext['source']] = len(NG['images']) - 1
            ext['source'] = img_map[ext['source']]
        if 'sampler' in t:
            if t['sampler'] not in smp_map: NG.setdefault('samplers', []).append(copy.deepcopy(g['samplers'][t['sampler']])); smp_map[t['sampler']] = len(NG['samplers']) - 1
            t['sampler'] = smp_map[t['sampler']]
        NG.setdefault('textures', []).append(t); tex_map[ti] = len(NG['textures']) - 1
    info['index'] = tex_map[ti]; return info
def remap_mat(mi):
    if mi not in mat_map:
        m = copy.deepcopy(g['materials'][mi])
        def walk(o):
            if isinstance(o, dict):
                for k, v in list(o.items()):
                    if isinstance(v, dict) and 'index' in v and k.lower().endswith('texture'): o[k] = remap_tex(v)
                    else: walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        walk(m); NG['materials'].append(m); mat_map[mi] = len(NG['materials']) - 1
    return mat_map[mi]
def prim_arrays(p):
    d = {k: acc(v) for k, v in p['attributes'].items()}; d['_I'] = acc(p['indices']).ravel().astype(np.int64); return d
def write_prim(d, mat):
    at = {}
    for k, v in d.items():
        if k == '_I': continue
        typ = {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[v.shape[1]]
        at[k] = put(v.astype(np.float32), 5126, typ, 34962, minmax=(k == 'POSITION'))
    I = d['_I']; it = 5123 if len(d['POSITION']) < 65536 else 5125
    ia = put(I.astype(np.uint16 if it == 5123 else np.uint32), it, 'SCALAR', 34963)
    return {'attributes': at, 'indices': ia, 'material': remap_mat(mat), 'mode': 4}
def add_node(name, prims, matrix=None):
    NG['meshes'].append({'name': name, 'primitives': prims}); n = {'name': name, 'mesh': len(NG['meshes']) - 1}
    if matrix is not None: n['matrix'] = matrix
    NG['nodes'].append(n); NG['scenes'][0]['nodes'].append(len(NG['nodes']) - 1)
# ---- variants
def v_slivers(d, h=3e-5):
    P = d['POSITION'].astype(float); T = d['_I'].reshape(-1, 3)
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; ar = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    e = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1).max(1)
    keep = (2 * ar / np.maximum(e, 1e-30)) >= h; o = dict(d); o['_I'] = T[keep].ravel(); return o, int((~keep).sum())
def v_uv(d):
    o = dict(d); P = d['POSITION'].astype(float)
    U = np.stack([(P[:, 2] - P[:, 2].min()) / max(np.ptp(P[:, 2]), 1e-9), (P[:, 1] - P[:, 1].min()) / max(np.ptp(P[:, 1]), 1e-9)], 1)
    # side walls face +-x: (z, y) projection; faces nearly parallel to x get x mixed in so no triangle has zero UV area
    U[:, 0] += 0.37 * (P[:, 0] - P[:, 0].min()) / max(np.ptp(P[:, 0]), 1e-9)
    o['TEXCOORD_0'] = U.astype(np.float32); return o
def v_split(d, n=3000):
    T = d['_I'].reshape(-1, 3); out = []
    for s in range(0, len(T), n):
        tt = T[s:s + n]; used, inv = np.unique(tt.ravel(), return_inverse=True)
        o = {k: v[used] for k, v in d.items() if k != '_I'}; o['_I'] = inv.astype(np.int64); out.append(o)
    return out
def v_weld(d):
    keys = [d[k].view(np.uint8).reshape(len(d['POSITION']), -1) for k in sorted(d) if k != '_I']
    K = np.concatenate(keys, 1); _, first, inv = np.unique(K, axis=0, return_index=True, return_inverse=True)
    o = {k: v[first] for k, v in d.items() if k != '_I'}; o['_I'] = inv.ravel()[d['_I']]; return o
def v_smooth(d):
    o = dict(d); P = d['POSITION'].astype(float); T = d['_I'].reshape(-1, 3)
    q = np.round(P / 1e-6).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel()
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); acc_n = np.zeros((inv.max() + 1, 3))
    for c in range(3): np.add.at(acc_n, inv[T[:, c]], fn)
    N = acc_n[inv]; ln = np.linalg.norm(N, axis=1, keepdims=True); N = np.where(ln > 1e-20, N / np.maximum(ln, 1e-30), d['NORMAL'])
    o['NORMAL'] = N.astype(np.float32); return o
def v_shuffle(d):
    o = dict(d); T = d['_I'].reshape(-1, 3); o['_I'] = T[np.random.RandomState(7).permutation(len(T))].ravel(); return o
def v_grid(d, t=1e-4):
    P = d['POSITION'].astype(float); q = np.round(P / t).astype(np.int64)
    nq = np.round(d['NORMAL'].astype(float) * 64).astype(np.int64)
    K = np.concatenate([q, nq], 1); _, first, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    T = inv[d['_I'].reshape(-1, 3)]; keep = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    o = {k: v[first] for k, v in d.items() if k != '_I'}; o['_I'] = T[keep].ravel(); return o, int((~keep).sum())
def v_soup(d):
    I = d['_I']; o = {k: v[I] for k, v in d.items() if k != '_I'}; o['_I'] = np.arange(len(I)); return o
# ---- assemble
rep = {}
for side, mn in (('L', 'misc_02'), ('R', 'misc_00')):
    mi = [i for i, m in enumerate(g['meshes']) if m.get('name') == mn][0]; node = [n for n in g['nodes'] if n.get('mesh') == mi][0]
    M = node.get('matrix')
    prims = g['meshes'][mi]['primitives']
    li = [k for k, p in enumerate(prims) if g['materials'][p['material']]['name'] == 'MX_M_CkLiner' and g['accessors'][p['indices']]['count'] > 15000]
    assert len(li) == 1, li; li = li[0]; lmat = prims[li]['material']
    base = [prim_arrays(p) for p in prims]; D = base[li]
    V = {'V0': [D]}
    s1, nd = v_slivers(D); V['V1'] = [s1]; rep['V1_dropped_' + side] = nd
    V['V2'] = [v_uv(D)]; V['V3'] = v_split(D); V['V4'] = [v_weld(D)]
    s7, _ = v_slivers(v_uv(D)); V['V7'] = [s7]
    V['V5'] = [v_smooth(D)]; V['V6'] = [v_shuffle(D)]
    g8, nd8 = v_grid(D); V['V8'] = [g8]; rep['V8_dropped_' + side] = nd8; rep['V8_verts_' + side] = len(g8['POSITION'])
    V['V9'] = [v_soup(D)]
    rep['V4_verts_' + side] = [len(D['POSITION']), len(V['V4'][0]['POSITION'])]; rep['V3_parts_' + side] = len(V['V3'])
    # control: the misc mesh as exported
    add_node(mn, [write_prim(b, p['material']) for b, p in zip(base, prims)], M)
    for v, parts in V.items():
        add_node('SA_%s_%s' % (v, side), [write_prim(x, lmat) for x in parts], M)
        if v != 'V0':
            pp = []
            for k, (b, p) in enumerate(zip(base, prims)):
                if k == li: pp += [write_prim(x, lmat) for x in parts]
                else: pp.append(write_prim(b, p['material']))
            add_node('CTX_%s_%s' % (v, side), pp, M)
NG['buffers'][0]['byteLength'] = len(OB)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'TEST_LIN.bin'), 'wb').write(bytes(OB))
json.dump(NG, open(os.path.join(OUT, 'TEST_LIN.gltf'), 'w', encoding='utf-8'), indent=0)
open(os.path.join(OUT, 'TEST_LIN.xml'), 'w').write('<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo guid="{3c9b2f1e-7a41-4d6b-9a0e-5f2d8c1b7e43}" version="1.1">\n\t<LODS>\n\t\t<LOD minSize="0" ModelFile="TEST_LIN.gltf"/>\n\t</LODS>\n</ModelInfo>\n')
rep['nodes'] = [n['name'] for n in NG['nodes']]; rep['bytes'] = len(OB)
print(json.dumps(rep, indent=1))
