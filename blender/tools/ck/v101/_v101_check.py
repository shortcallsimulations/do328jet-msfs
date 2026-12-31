# DO328JET v1.01 (photo-match r13: visor rail, windshield head / centre-post top, side-window forward edge) - READ-ONLY check of the
# export blender\_export_v101 (main a99d54fc after the swap) against the deployed models (v1.00): per node what changed, added / removed nodes, animation channels, emissive materials, the LTX
# materials (+ the M_OH_Lit* lamps for comparison), and a per-material triangle comparison in world space (static chunks get re-cut when
# faces move between objects, so node diffs alone over-report: a material whose triangle set is identical did not change).
# Background: blender -b --factory-startup --python _v100_check.py      (or live: g = {}; exec(open(p).read(), g); result = g['RESULT'])
import json, os, hashlib, time
import numpy as np
NEW = r"C:\dev\do328jet\blender\_export_v101"
OLD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
OUT = r"C:\dev\do328jet\blender\tools\ck\v101\_v101_check_result.json"
T0 = time.time()
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def load(d, stem):
    g = json.load(open(os.path.join(d, stem + '.gltf'), encoding='utf-8')); b = open(os.path.join(d, g['buffers'][0]['uri']), 'rb').read(); return g, b
def ah(g, b, ai):
    a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]
    s = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = bv['byteLength'] - a.get('byteOffset', 0)
    return (a['count'], hashlib.md5(b[s:s + n]).hexdigest()[:10])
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
            q = np.round(Pw * 1e4).astype(np.int64)[I].reshape(-1, 9)            # 0.1 mm grid, vertex order kept
            out.setdefault(g['materials'][p['material']]['name'], []).append(q @ RV)
    return {k: np.sort(np.concatenate(v)) for k, v in out.items()}
def sig(g, b):
    out = {}
    for n in g['nodes']:
        s = {'t': [round(x, 5) for x in n.get('translation', [])], 'r': [round(x, 5) for x in n.get('rotation', [])], 's': [round(x, 5) for x in n.get('scale', [])],
             'ch': sorted(g['nodes'][c]['name'] for c in n.get('children', []))}
        if 'mesh' in n:
            s['prims'] = [{'mat': g['materials'][p['material']]['name'] if 'material' in p else None, 'idx': ah(g, b, p['indices']) if 'indices' in p else None,
                           'attr': {k: ah(g, b, v) for k, v in p['attributes'].items()}} for p in g['meshes'][n['mesh']]['primitives']]
        out.setdefault(n['name'], []).append(s)
    return out
def anims(g): return {a['name']: sorted({g['nodes'][c['target']['node']]['name'] + '.' + c['target']['path'] for c in a['channels']}) for a in g.get('animations', [])}
def img(g, ti): return g['images'][g['textures'][ti]['source']].get('uri')
def emissive_mats(g): return sorted(m['name'] for m in g.get('materials', []) if any(v > 0 for v in m.get('emissiveFactor', [0, 0, 0])) or 'emissiveTexture' in m)
def matinfo(g, i, m):
    pb = m.get('pbrMetallicRoughness', {})
    e = {'alpha': m.get('alphaMode'), 'base': img(g, pb['baseColorTexture']['index']) if 'baseColorTexture' in pb else None, 'bcf': pb.get('baseColorFactor'),
         'emis': img(g, m['emissiveTexture']['index']) if 'emissiveTexture' in m else None, 'ef': m.get('emissiveFactor'), 'ext': m.get('extensions', {}),
         'metal': pb.get('metallicFactor'), 'rough': pb.get('roughnessFactor'), 'ds': m.get('doubleSided')}
    e['users'] = sorted({nd['name'] for nd in g['nodes'] if 'mesh' in nd and any(p.get('material') == i for p in g['meshes'][nd['mesh']]['primitives'])})
    e['n_users'] = len(e['users']); e['users'] = e['users'][:6]; return e
R = {}
for stem in ('DO328JET_Exterior', 'DO328JET_Interior'):
    r = {'new': [os.path.getsize(os.path.join(NEW, stem + e)) for e in ('.gltf', '.bin')], 'md5': [md5(os.path.join(NEW, stem + e)) for e in ('.gltf', '.bin')],
         'old_md5': [md5(os.path.join(OLD, stem + e)) for e in ('.gltf', '.bin')]}
    go, bo = load(OLD, stem); gn, bn = load(NEW, stem); so, sn = sig(go, bo), sig(gn, bn)
    r['added'] = sorted(set(sn) - set(so)); r['removed'] = sorted(set(so) - set(sn)); kinds = {}
    for k in sorted(set(so) & set(sn)):
        if so[k] == sn[k]: continue
        o, n = so[k][0], sn[k][0]; why = []
        for f in ('t', 'r', 's', 'ch'):
            if o.get(f) != n.get(f): why.append(f)
        po, pn = o.get('prims', []), n.get('prims', [])
        if len(po) != len(pn): why.append('nprims %d>%d' % (len(po), len(pn)))
        for a, c in zip(po, pn):
            if a['mat'] != c['mat']: why.append('mat')
            if a['idx'] != c['idx']: why.append('idx')
            ka, kc = set(a['attr']), set(c['attr'])
            if ka != kc: why.append('attrs+' + ','.join(sorted(kc - ka)) + '-' + ','.join(sorted(ka - kc)))
            for at in ka & kc:
                if a['attr'][at] != c['attr'][at]: why.append(at)
        kinds[k] = sorted(set(why))
    r['changed'] = kinds; r['n_changed'] = len(kinds)
    ao, an = anims(go), anims(gn)
    r['anims'] = [len(ao), len(an)]; r['anims_added'] = sorted(set(an) - set(ao)); r['anims_removed'] = sorted(set(ao) - set(an))
    r['anims_changed'] = sorted(k for k in set(ao) & set(an) if ao[k] != an[k])
    eo, en = emissive_mats(go), emissive_mats(gn)
    r['emissive_mats_added'] = sorted(set(en) - set(eo)); r['emissive_mats_removed'] = sorted(set(eo) - set(en))
    r['ltx_materials'] = {m['name']: matinfo(gn, i, m) for i, m in enumerate(gn.get('materials', [])) if 'LTX_CAP' in m['name']}
    r['oh_mats_new'] = {m['name']: matinfo(gn, i, m) for i, m in enumerate(gn.get('materials', [])) if m['name'].startswith(('MX_M_OH_Lit', 'MX_M_OH_Leg', 'MX_M_OH_Fire', 'MX_M_OH_Lens', 'MX_M_OH_CapBody'))}
    r['oh_mats_old'] = {m['name']: matinfo(go, i, m) for i, m in enumerate(go.get('materials', [])) if m['name'].startswith(('MX_M_OH_Lit', 'MX_M_OH_Leg', 'MX_M_OH_Fire', 'MX_M_OH_Lens', 'MX_M_OH_CapBody'))}
    for d in (r['oh_mats_new'], r['oh_mats_old']):
        for v in d.values(): v.pop('users', None)
    if stem == 'DO328JET_Interior' or r['n_changed'] or r['added'] or r['removed']:
        to, tn = tri_keys(go, bo), tri_keys(gn, bn); tm = {}
        for k in sorted(set(to) | set(tn)):
            a, c = to.get(k, np.zeros(0, np.int64)), tn.get(k, np.zeros(0, np.int64))
            if len(a) == len(c) and np.array_equal(a, c): continue
            only_old = len(np.setdiff1d(a, c, assume_unique=False)); only_new = len(np.setdiff1d(c, a, assume_unique=False))
            tm[k] = {'old': int(len(a)), 'new': int(len(c)), 'only_old': only_old, 'only_new': only_new}
        r['tri_by_material_changed'] = tm; r['tri_total'] = [int(sum(len(v) for v in to.values())), int(sum(len(v) for v in tn.values()))]
    r['ltx_images'] = sorted({im.get('uri') for im in gn.get('images', []) if 'LTX' in str(im.get('uri'))})
    r['images'] = [len(go.get('images', [])), len(gn.get('images', []))]; r['materials'] = [len(go.get('materials', [])), len(gn.get('materials', []))]
    r['ilt_nodes'] = [sorted(n['name'] for n in go['nodes'] if n['name'].startswith('ILT_')), sorted(n['name'] for n in gn['nodes'] if n['name'].startswith('ILT_'))]
    lit_o = sorted(n['name'] for n in go['nodes'] if n['name'].endswith('_Lit')); lit_n = sorted(n['name'] for n in gn['nodes'] if n['name'].endswith('_Lit'))
    r['lit_nodes'] = [len(lit_o), len(lit_n), sorted(set(lit_o) - set(lit_n))[:20], sorted(set(lit_n) - set(lit_o))[:20]]
    R[stem] = r
R['secs'] = round(time.time() - T0, 1)
json.dump(R, open(OUT, 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
RESULT = R
print('V101_CHECK_DONE', R['secs'])
