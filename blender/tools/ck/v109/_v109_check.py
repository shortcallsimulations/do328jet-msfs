# DO328JET v1.09 (WINGS / TAIL / NACELLES paint) - READ-ONLY check of an export against the deployed v1.08:
#   exterior: node names, clips (content) unchanged; ALL triangles (world, 0.1 mm, every material together) identical; the set objects'
#   materials collapse into MX_M_TEX_WINGS / _TAIL / _NACELLES (+ _SS) with base + metallicRoughness + occlusion textures (no normal map)
#   and TEXCOORD_0 in 0..1; emissive materials unchanged; images = v1.08 + the six new maps; interior byte-identical.
#   usage: blender -b --factory-startup --python _v109_check.py -- <export_dir> <out.json>
import json, os, hashlib, time, sys
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [r"C:\dev\do328jet\blender\_export_v109test", r"C:\dev\do328jet\blender\tools\ck\v109\_v109test_check_result.json"]
NEW, OUT = a[0], a[1]
OLD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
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
    a_ = g['accessors'][ai]; bv = g['bufferViews'][a_['bufferView']]; dt = np.dtype(CT[a_['componentType']]); nc = NC[a_['type']]
    s = bv.get('byteOffset', 0) + a_.get('byteOffset', 0); st = bv.get('byteStride') or dt.itemsize * nc
    if st == dt.itemsize * nc: return np.frombuffer(b, dtype=dt, count=a_['count'] * nc, offset=s).reshape(a_['count'], nc)
    raw = np.frombuffer(b, dtype=np.uint8, count=st * (a_['count'] - 1) + dt.itemsize * nc, offset=s)
    return np.lib.stride_tricks.as_strided(raw, (a_['count'], dt.itemsize * nc), (st, 1)).copy().view(dt).reshape(a_['count'], nc)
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
def anim_sig(g, b):
    S = {}
    for an in g.get('animations', []):
        ch = []
        for c in an['channels']:
            s = an['samplers'][c['sampler']]
            ch.append((g['nodes'][c['target']['node']]['name'], c['target']['path'], s.get('interpolation'),
                       hashlib.md5(arr(g, b, s['input']).tobytes()).hexdigest()[:10], hashlib.md5(arr(g, b, s['output']).tobytes()).hexdigest()[:10]))
        S[an['name']] = sorted(ch)
    return S
def emissive(g): return sorted(m['name'] for m in g['materials'] if any(v > 0 for v in m.get('emissiveFactor', [0, 0, 0])) or 'emissiveTexture' in m)
R = {}
go, bo = load(OLD, 'DO328JET_Exterior'); gn, bn = load(NEW, 'DO328JET_Exterior')
R['ext_md5'] = {'gltf': md5(os.path.join(NEW, 'DO328JET_Exterior.gltf')), 'bin': md5(os.path.join(NEW, 'DO328JET_Exterior.bin')), 'bytes': [len(bo), len(bn)]}
R['node_names_same'] = sorted(n['name'] for n in go['nodes']) == sorted(n['name'] for n in gn['nodes']); R['nodes'] = [len(go['nodes']), len(gn['nodes'])]
R['anim_same'] = anim_sig(go, bo) == anim_sig(gn, bn)
to, tn = tri_keys(go, bo), tri_keys(gn, bn)
allo = np.sort(np.concatenate(list(to.values()))); alln = np.sort(np.concatenate(list(tn.values())))
R['all_tris_identical'] = bool(len(allo) == len(alln) and np.array_equal(allo, alln)); R['tri_total'] = [int(len(allo)), int(len(alln))]
mo = {m['name'] for m in go['materials']}; mn = {m['name'] for m in gn['materials']}
R['materials'] = [len(mo), len(mn)]; R['mats_new'] = sorted(mn - mo); R['mats_gone_n'] = len(mo - mn)
R['tris_in_new_mats'] = {k: int(len(tn[k])) for k in sorted(mn - mo) if k in tn}
R['emissive_same'] = emissive(go) == emissive(gn)
img = lambda g, ti: g['images'][g['textures'][ti]['source']].get('uri')
TM = {}
for m in gn['materials']:
    if m['name'].startswith('MX_M_TEX_') and 'FUSELAGE' not in m['name']:
        pb = m.get('pbrMetallicRoughness', {})
        TM[m['name']] = {'base': img(gn, pb['baseColorTexture']['index']) if 'baseColorTexture' in pb else None,
                         'mr': img(gn, pb['metallicRoughnessTexture']['index']) if 'metallicRoughnessTexture' in pb else None,
                         'occ': img(gn, m['occlusionTexture']['index']) if 'occlusionTexture' in m else None, 'normal': 'normalTexture' in m,
                         'ds': m.get('doubleSided', False), 'bcf': pb.get('baseColorFactor'), 'mf': pb.get('metallicFactor'), 'rf': pb.get('roughnessFactor')}
R['tex_mats'] = TM
uvr = {}
for me in gn['meshes']:
    for p in me['primitives']:
        k = gn['materials'][p['material']]['name']
        if k in TM:
            if 'TEXCOORD_0' not in p['attributes']: uvr[k] = 'MISSING'; continue
            U = arr(gn, bn, p['attributes']['TEXCOORD_0']); lo, hi = uvr.get(k, (9.0, -9.0)); uvr[k] = (min(lo, float(U.min())), max(hi, float(U.max())))
R['tex_uv_range'] = uvr
R['images'] = [sorted(i.get('uri') for i in go.get('images', [])), sorted(i.get('uri') for i in gn.get('images', []))]
R['int_same'] = {e: md5(os.path.join(NEW, 'DO328JET_Interior' + e)) == md5(os.path.join(OLD, 'DO328JET_Interior' + e)) for e in ('.gltf', '.bin')}
want = {'../texture/DO328_%s_%s.PNG' % (s, k) for s in ('WNG', 'TAIL', 'NAC') for k in ('ALBD', 'COMP')}
R['ok'] = (R['node_names_same'] and R['anim_same'] and R['all_tris_identical'] and R['emissive_same'] and all(R['int_same'].values())
           and set(R['images'][1]) == set(R['images'][0]) | want and all(isinstance(v, tuple) and v[0] >= 0 and v[1] <= 1 for v in uvr.values())
           and len(TM) >= 3 and all(v['base'] and v['mr'] and v['occ'] and not v['normal'] for v in TM.values()))
R['secs'] = round(time.time() - T0, 1)
json.dump(R, open(OUT, 'w'), indent=1, default=list)
print('V109_CHECK_DONE', R['ok'])
