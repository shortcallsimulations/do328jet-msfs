# DO328JET v1.11 (de-ice boot inflation) - READ-ONLY check of an export against the deployed v1.10:
#   exterior: the only new nodes are WFX_BOOT_* (inflation joints) and the boot mesh nodes wboot_NN / tboot_NN (the boot objects left
#   the merged wing / empennage nodes); every v1.10 node except merged mesh nodes that only held boots is still there; every v1.10 clip
#   keeps its channels with identical keys; the only new clips are boot_1 .. boot_5; ALL triangles at rest (world, 0.1 mm, every material
#   together) identical - a skinned node is placed by its first joint at rest x inverse bind; materials and emissive unchanged;
#   skins: JOINTS_0 / WEIGHTS_0 on every skinned primitive, weights sum to 1, joint indices in range; interior byte-identical (if present).
#   usage: python3 _v111_check.py <export_dir> <out.json> [<old_dir>]     (also runs in blender -b ... -- args)
import json, os, hashlib, time, sys, re
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
NEW, OUT = a[0], a[1]; OLD = a[2] if len(a) > 2 else r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
T0 = time.time()
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def load(d, stem):
    g = json.load(open(os.path.join(d, stem + '.gltf'), encoding='utf-8')); b = open(os.path.join(d, g['buffers'][0]['uri']), 'rb').read(); return g, b
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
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
    return W, par
RV = np.random.default_rng(7).integers(1, 2 ** 62, size=9, dtype=np.int64)
def place(g, b, W, i):
    n = g['nodes'][i]
    if 'skin' not in n: return W[i]
    sk = g['skins'][n['skin']]; ibm = arr(g, b, sk['inverseBindMatrices'])[0].astype(np.float64).reshape(4, 4).T if 'inverseBindMatrices' in sk else np.eye(4)
    return W[sk['joints'][0]] @ ibm
def tri_keys(g, b):
    W, _ = worlds(g); out = {}
    for i, n in enumerate(g['nodes']):
        if 'mesh' not in n: continue
        M = place(g, b, W, i)
        for p in g['meshes'][n['mesh']]['primitives']:
            if 'material' not in p or 'indices' not in p or p.get('mode', 4) != 4: continue
            P = arr(g, b, p['attributes']['POSITION']).astype(np.float64); I = arr(g, b, p['indices']).reshape(-1).astype(np.int64)
            Pw = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3]
            q = np.round(Pw * 1e4).astype(np.int64)[I].reshape(-1, 9)
            out.setdefault(g['materials'][p['material']]['name'], []).append(q @ RV)
    return {k: np.sort(np.concatenate(v)) for k, v in out.items()}
def anim_sig(g, b, rename=lambda nm: nm):
    S = {}
    for an in g.get('animations', []):
        ch = set()
        for c in an['channels']:
            s = an['samplers'][c['sampler']]
            ch.add((rename(g['nodes'][c['target']['node']]['name']), c['target']['path'], s.get('interpolation'),
                    hashlib.md5(arr(g, b, s['input']).tobytes()).hexdigest()[:10], hashlib.md5(arr(g, b, s['output']).tobytes()).hexdigest()[:10]))
        S[an['name']] = sorted(ch)
    return S
def emissive(g): return sorted(m['name'] for m in g['materials'] if any(v > 0 for v in m.get('emissiveFactor', [0, 0, 0])) or 'emissiveTexture' in m)
R = {}
go, bo = load(OLD, 'DO328JET_Exterior'); gn, bn = load(NEW, 'DO328JET_Exterior')
R['ext_md5'] = {'gltf': md5(os.path.join(NEW, 'DO328JET_Exterior.gltf')), 'bin': md5(os.path.join(NEW, 'DO328JET_Exterior.bin')), 'bytes': [len(bo), len(bn)]}
no = [n['name'] for n in go['nodes']]; nn = [n['name'] for n in gn['nodes']]
R['nodes'] = [len(no), len(nn)]
new_nodes = sorted(set(nn) - set(no)); BOOTN = re.compile(r'^(WFX_BOOT_\w+_\d\d|wboot_\d\d|tboot_\d\d)$')
R['new_nodes_all_boot'] = all(BOOTN.match(x) for x in new_nodes); R['n_new_nodes'] = len(new_nodes)
R['new_nodes_other'] = [x for x in new_nodes if not BOOTN.match(x)]; R['new_mesh_nodes'] = [x for x in new_nodes if not x.startswith('WFX_')]
gone = sorted(set(no) - set(nn)); R['nodes_gone'] = gone
R['gone_only_merged_mesh'] = all(re.match(r'^[a-z_]+_\d\d$', x) and 'mesh' in go['nodes'][no.index(x)] and not go['nodes'][no.index(x)].get('children') for x in gone)
R['dup_names'] = len(nn) - len(set(nn))
parts = sorted(gn['nodes'][i]['name'] for i, n in enumerate(gn['nodes']) if 'skin' in n and n.get('skin', 0) > 0)
R['skinned_parts'] = parts
hinge = re.compile(r'^WFX_(%s)_\d\d$' % '|'.join(map(re.escape, parts))) if parts else None
so = anim_sig(go, bo)
sn = anim_sig(gn, bn)                                                   # v1.10 already had the hinge joints: compare by name
R['new_clips'] = sorted(set(sn) - set(so)); R['clips_gone'] = sorted(set(so) - set(sn))
R['old_clips_same'] = all(so[k] == sn.get(k) for k in so)
R['clips_differ'] = [k for k in so if so[k] != sn.get(k)]
to, tn = tri_keys(go, bo), tri_keys(gn, bn)
allo = np.sort(np.concatenate(list(to.values()))); alln = np.sort(np.concatenate(list(tn.values())))
R['all_tris_identical'] = bool(len(allo) == len(alln) and np.array_equal(allo, alln)); R['tri_total'] = [int(len(allo)), int(len(alln))]
R['materials_same'] = sorted(m['name'] for m in go['materials']) == sorted(m['name'] for m in gn['materials'])
R['emissive_same'] = emissive(go) == emissive(gn)
R['images_same'] = sorted(i.get('uri') for i in go.get('images', [])) == sorted(i.get('uri') for i in gn.get('images', []))
sk = {'skins': len(gn.get('skins', [])), 'prims': 0, 'bad_weights': 0, 'bad_idx': 0, 'missing_attr': 0}
for i, n in enumerate(gn['nodes']):
    if 'skin' not in n: continue
    nj = len(gn['skins'][n['skin']]['joints'])
    for p in gn['meshes'][n['mesh']]['primitives']:
        sk['prims'] += 1
        if 'JOINTS_0' not in p['attributes'] or 'WEIGHTS_0' not in p['attributes']: sk['missing_attr'] += 1; continue
        Wt = arr(gn, bn, p['attributes']['WEIGHTS_0']).astype(np.float64); Jt = arr(gn, bn, p['attributes']['JOINTS_0'])
        sk['bad_weights'] += int((np.abs(Wt.sum(1) - 1) > 1e-5).sum()); sk['bad_idx'] += int(((Jt >= nj) & (Wt > 0)).sum())
R['skin'] = sk
ints = {e: (md5(os.path.join(NEW, 'DO328JET_Interior' + e)) == md5(os.path.join(OLD, 'DO328JET_Interior' + e))) if os.path.exists(os.path.join(NEW, 'DO328JET_Interior' + e)) and os.path.exists(os.path.join(OLD, 'DO328JET_Interior' + e)) else 'n/a' for e in ('.gltf', '.bin')}
R['int_same'] = ints
R['ok'] = bool(R['gone_only_merged_mesh'] and R['new_nodes_all_boot'] and R['dup_names'] == 0 and R['new_clips'] == ['boot_%d' % i for i in range(1, 6)] and not R['clips_gone']
               and R['old_clips_same'] and R['all_tris_identical'] and R['materials_same'] and R['emissive_same'] and R['images_same']
               and sk['skins'] >= 1 and sk['missing_attr'] == 0 and sk['bad_weights'] == 0 and sk['bad_idx'] == 0 and all(v is True or v == 'n/a' for v in ints.values())
               and 'WFX_Skin_Boots' in [x.get('name') for x in gn.get('skins', [])])
R['secs'] = round(time.time() - T0, 1)
json.dump(R, open(OUT, 'w'), indent=1, default=list)
print('V111_CHECK_DONE', R['ok'])
