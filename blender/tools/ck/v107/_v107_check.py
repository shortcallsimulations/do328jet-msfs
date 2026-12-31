# DO328JET v1.07 (FUSELAGE paint set) - READ-ONLY check of the test export blender\_export_v107test against the deployed models (v1.06).
#   Exterior: triangle sets (all materials together, world space, 0.1 mm) -> only the exit-hatch panes may differ; the FUSELAGE flat
#   materials collapse into MX_M_TEX_FUSELAGE(_SS) with base / COMP / normal textures and TEXCOORD_0 in 0..1; nodes and animations kept.
#   Interior: byte-compare.
import json, os, hashlib, time, sys
import numpy as np
NEW = r"C:\dev\do328jet\blender\_export_v107test"
OLD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
OUT = r"C:\dev\do328jet\blender\tools\ck\v107\_v107_check_result.json"
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def load(d, stem):
    g = json.load(open(os.path.join(d, stem + '.gltf'), encoding='utf-8')); b = open(os.path.join(d, g['buffers'][0]['uri']), 'rb').read(); return g, b
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def arr(g, b, ai):
    a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); nc = NC[a['type']]
    s = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride') or dt.itemsize * nc
    if st == dt.itemsize * nc: return np.frombuffer(b, dtype=dt, count=a['count'] * nc, offset=s).reshape(a['count'], nc)
    raw = np.frombuffer(b, dtype=np.uint8, count=st * (a['count'] - 1) + dt.itemsize * nc, offset=s)
    return np.lib.stride_tricks.as_strided(raw, (a['count'], dt.itemsize * nc), (st, 1)).copy().view(dt).reshape(a['count'], nc)
def trs(n):
    if 'matrix' in n: return np.array(n['matrix'], dtype=np.float64).reshape(4, 4).T
    M = np.eye(4); t = n.get('translation', [0, 0, 0]); x, y, z, w = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * np.array(s); M[:3, 3] = t; return M
def worlds(g):
    par = {}
    for i, n in enumerate(g['nodes']):
        for c in n.get('children', []): par[c] = i
    W = {}
    def w(i):
        if i not in W: W[i] = (w(par[i]) if i in par else np.eye(4)) @ trs(g['nodes'][i])
        return W[i]
    for i in range(len(g['nodes'])): w(i)
    return W
RV = np.random.default_rng(7).integers(1, 2 ** 62, size=9, dtype=np.int64)
def tris(g, b):
    W = worlds(g); keys = []; cent = []; mats = {}; uv = {}
    for i, n in enumerate(g['nodes']):
        if 'mesh' not in n: continue
        for p in g['meshes'][n['mesh']]['primitives']:
            if 'indices' not in p or p.get('mode', 4) != 4: continue
            P = arr(g, b, p['attributes']['POSITION']).astype(np.float64); I = arr(g, b, p['indices']).reshape(-1).astype(np.int64)
            Pw = (np.c_[P, np.ones(len(P))] @ W[i].T)[:, :3]; q = np.round(Pw * 1e4).astype(np.int64)[I].reshape(-1, 9)
            # order-independent per triangle: sort the 3 vertices
            v = q.reshape(-1, 3, 3); h = np.sort(v @ RV[:3], axis=1)        # vertex hashes, sorted: order-independent triangle key
            keys.append(h @ RV[3:6]); cent.append(Pw[I].reshape(-1, 3, 3).mean(1))
            mn = g['materials'][p['material']]['name'] if 'material' in p else '-'; mats[mn] = mats.get(mn, 0) + len(I) // 3
            if mn.startswith('MX_M_TEX_'):
                if 'TEXCOORD_0' not in p['attributes']: uv[mn] = 'MISSING'
                else:
                    U = arr(g, b, p['attributes']['TEXCOORD_0']); r = uv.get(mn, [9, 9, -9, -9])
                    if r != 'MISSING': uv[mn] = [min(r[0], float(U[:, 0].min())), min(r[1], float(U[:, 1].min())), max(r[2], float(U[:, 0].max())), max(r[3], float(U[:, 1].max()))]
    return np.concatenate(keys), np.concatenate(cent), mats, uv
R = {'t0': time.strftime('%H:%M:%S')}
gn, bn = load(NEW, 'DO328JET_Exterior'); go, bo = load(OLD, 'DO328JET_Exterior')
kn, cn, mn, uvn = tris(gn, bn); ko, co, mo, _ = tris(go, bo)
add = ~np.isin(kn, ko); rem = ~np.isin(ko, kn)
R['ext_tris'] = [int(len(ko)), int(len(kn))]; R['ext_added'] = int(add.sum()); R['ext_removed'] = int(rem.sum())
def bb(c): return [round(float(x), 3) for x in np.concatenate([c.min(0), c.max(0)])] if len(c) else None
R['added_bbox'] = bb(cn[add]); R['removed_bbox'] = bb(co[rem])
R['added_clusters_y'] = sorted(set(round(float(y), 1) for y in cn[add][:, 2])) [:20] if add.any() else []
R['mats_new_not_old'] = {k: v for k, v in mn.items() if k not in mo}; R['mats_gone'] = {k: v for k, v in mo.items() if k not in mn}
R['tex_uv_range'] = uvn
tm = [m for m in gn['materials'] if m['name'].startswith('MX_M_TEX_')]
R['tex_mats'] = [{'name': m['name'], 'pbr': m.get('pbrMetallicRoughness'), 'normal': m.get('normalTexture'), 'occ': m.get('occlusionTexture'),
                  'doubleSided': m.get('doubleSided', False)} for m in tm]
R['images'] = [i.get('uri') for i in gn.get('images', [])]
R['nodes'] = [len(go['nodes']), len(gn['nodes'])]; R['node_names_same'] = sorted(n.get('name', '') for n in go['nodes']) == sorted(n.get('name', '') for n in gn['nodes'])
R['anims'] = [len(go.get('animations', [])), len(gn.get('animations', []))]
R['anim_names_same'] = sorted(a['name'] for a in go.get('animations', [])) == sorted(a['name'] for a in gn.get('animations', []))
R['ext_md5'] = {'gltf': md5(os.path.join(NEW, 'DO328JET_Exterior.gltf')), 'bin': md5(os.path.join(NEW, 'DO328JET_Exterior.bin')),
                'bytes': [os.path.getsize(os.path.join(OLD, 'DO328JET_Exterior.bin')), os.path.getsize(os.path.join(NEW, 'DO328JET_Exterior.bin'))]}
R['int_same'] = {s: md5(os.path.join(NEW, 'DO328JET_Interior' + s)) == md5(os.path.join(OLD, 'DO328JET_Interior' + s)) for s in ('.gltf', '.bin')}
R['mat_count'] = [len(go['materials']), len(gn['materials'])]
json.dump(R, open(OUT, 'w'), indent=1, default=str); print('V107_CHECK_DONE')
