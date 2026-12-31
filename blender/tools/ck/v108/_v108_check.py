# DO328JET v1.08 (WINGS / TAIL / NACELLES UV layouts, no texture yet) - READ-ONLY check of blender\_export_v108 against the deployed v1.07:
#   exterior: nodes / animations / materials unchanged, triangle sets per material identical (world, 0.1 mm), the primitives of the three
#   sets gain TEXCOORD_0 (UVs in 0..1), nothing else changes; interior byte-identical.
#   usage: blender -b --factory-startup --python _v108_check.py
import json, os, hashlib, time
import numpy as np
NEW = r"C:\dev\do328jet\blender\_export_v108"
OLD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
OUT = r"C:\dev\do328jet\blender\tools\ck\v108\_v108_check_result.json"
SETS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
WTN = set(SETS['WINGS']['objects'] + SETS['TAIL']['objects'] + SETS['NACELLES']['objects'])
T0 = time.time()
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
def tri_keys(g, b):
    W = worlds(g); out = {}
    for i, n in enumerate(g['nodes']):
        if 'mesh' not in n: continue
        for p in g['meshes'][n['mesh']]['primitives']:
            if 'material' not in p or 'indices' not in p or p.get('mode', 4) != 4: continue
            P = arr(g, b, p['attributes']['POSITION']).astype(np.float64); I = arr(g, b, p['indices']).reshape(-1).astype(np.int64)
            Pw = (np.c_[P, np.ones(len(P))] @ W[i].T)[:, :3]
            q = np.round(Pw * 1e4).astype(np.int64)[I].reshape(-1, 9)
            out.setdefault(g['materials'][p['material']]['name'], []).append(q @ RV)
    return {k: np.sort(np.concatenate(v)) for k, v in out.items()}
R = {}
go, bo = load(OLD, 'DO328JET_Exterior'); gn, bn = load(NEW, 'DO328JET_Exterior')
R['ext_md5'] = {'gltf': md5(os.path.join(NEW, 'DO328JET_Exterior.gltf')), 'bin': md5(os.path.join(NEW, 'DO328JET_Exterior.bin')), 'bytes': [len(bo), len(bn)]}
R['nodes'] = [len(go['nodes']), len(gn['nodes'])]; R['node_names_same'] = sorted(n['name'] for n in go['nodes']) == sorted(n['name'] for n in gn['nodes'])
R['anims'] = [len(go.get('animations', [])), len(gn.get('animations', []))]
def anim_sig(g, b):   # channel targets + sampler data (accessor indices move when accessors are added, so compare content)
    S = {}
    for a in g.get('animations', []):
        ch = []
        for c in a['channels']:
            s = a['samplers'][c['sampler']]
            ch.append((g['nodes'][c['target']['node']]['name'], c['target']['path'], s.get('interpolation'),
                       hashlib.md5(arr(g, b, s['input']).tobytes()).hexdigest()[:10], hashlib.md5(arr(g, b, s['output']).tobytes()).hexdigest()[:10]))
        S[a['name']] = sorted(ch)
    return S
R['anim_same'] = anim_sig(go, bo) == anim_sig(gn, bn)
R['materials_same'] = [json.dumps(m, sort_keys=True) for m in go['materials']] == [json.dumps(m, sort_keys=True) for m in gn['materials']]
R['images'] = [sorted(i.get('uri') for i in go.get('images', [])), sorted(i.get('uri') for i in gn.get('images', []))]
to, tn = tri_keys(go, bo), tri_keys(gn, bn); diff = {}
for k in sorted(set(to) | set(tn)):
    a, c = to.get(k, np.zeros(0, np.int64)), tn.get(k, np.zeros(0, np.int64))
    if not (len(a) == len(c) and np.array_equal(a, c)): diff[k] = [int(len(a)), int(len(c))]
R['tri_sets_changed'] = diff; R['tri_total'] = [int(sum(len(v) for v in to.values())), int(sum(len(v) for v in tn.values()))]
# TEXCOORD_0 on primitives: per node name (static chunks carry merged names -> count by primitive and material)
uvp = {'old': 0, 'new': 0}; uvr = {'old': {}, 'new': {}}
for tag, g, b in (('old', go, bo), ('new', gn, bn)):
    for m in g['meshes']:
        for p in m['primitives']:
            if 'TEXCOORD_0' in p['attributes']:
                uvp[tag] += 1; U = arr(g, b, p['attributes']['TEXCOORD_0']); k = g['materials'][p['material']]['name']
                lo, hi = uvr[tag].get(k, (9.0, -9.0)); uvr[tag][k] = (min(lo, float(U.min())), max(hi, float(U.max())))
oor = {k: v for k, v in uvr['new'].items() if (v[0] < 0 or v[1] > 1) and uvr['old'].get(k) != v}     # out of 0..1 and not as before
R['prims_with_uv'] = uvp; R['uv_out_of_range_new'] = oor; R['uv_out_of_range_preexisting'] = {k: v for k, v in uvr['new'].items() if (v[0] < 0 or v[1] > 1) and k not in oor}
rng = [0, 1] if not oor else [-1, 2]
gi, _ = load(NEW, 'DO328JET_Interior')
R['int_same'] = {e: md5(os.path.join(NEW, 'DO328JET_Interior' + e)) == md5(os.path.join(OLD, 'DO328JET_Interior' + e)) for e in ('.gltf', '.bin')}
R['ok'] = R['node_names_same'] and R['anim_same'] and R['materials_same'] and not diff and all(R['int_same'].values()) and uvp['new'] > uvp['old'] and rng[0] >= 0 and rng[1] <= 1
R['secs'] = round(time.time() - T0, 1)
json.dump(R, open(OUT, 'w'), indent=1)
print('V108_CHECK_DONE', R['ok'])
