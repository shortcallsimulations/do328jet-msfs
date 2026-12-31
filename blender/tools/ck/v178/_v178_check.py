# DO328JET v1.78 export check (Blender's python.exe; read-only).  Compares the test export of the final review copy with
#   - the DEPLOYED interior (model\DO328JET_Interior.gltf 3b1b5338 = an export of main 8e99b8c2 with the repo exporter), and
#   - the v1.70 export of main 8e99b8c2 (D:\do328_work\v170\exp170, exterior BEFORE the v1.77 patches) -> the exterior must be unaffected
#     (the deployed exterior is the v1.77 variant TEST and is NOT redeployed).
#   python.exe _v178_check.py <out.json>
import json, os, sys, hashlib, copy
import numpy as np
OUT = sys.argv[1]
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
NI = r"C:\dev\do328jet\_stage\v178\exp178\DO328JET_Interior.gltf"; OI = AC + r"\DO328JET_Interior.gltf"
NE = r"D:\do328_work\v178\exp178\DO328JET_Exterior.gltf"; OE = r"D:\do328_work\v170\exp170\DO328JET_Exterior.gltf"
NEWTEX = {'DO328_CAB_DECALS_ALBD.PNG', 'DO328_CAB_DECALS_COMP.PNG', 'DO328_CAB_FLOOR_ALBD.PNG', 'DO328_CAB_FLOOR_COMP.PNG', 'DO328_CAB_CARGO_ALBD.PNG', 'DO328_CAB_CARGO_COMP.PNG'}
SETM = {'MX_M_TEX_CAB_FLOOR': ('DO328_CAB_FLOOR_ALBD.PNG', 'DO328_CAB_FLOOR_COMP.PNG'), 'MX_M_TEX_CAB_CARGO': ('DO328_CAB_CARGO_ALBD.PNG', 'DO328_CAB_CARGO_COMP.PNG'),
        'MX_M_CabDecal': ('DO328_CAB_DECALS_ALBD.PNG', 'DO328_CAB_DECALS_COMP.PNG')}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def base(m):
    x = m[3:] if m.startswith('MX_') else m
    return x[:-3] if x.endswith('_SS') else x
def load(gp): return json.load(open(gp, encoding='utf-8'))
def reader(g, gp):
    buf = open(os.path.join(os.path.dirname(gp), g['buffers'][0]['uri']), 'rb').read()
    CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = NC[a['type']]
        dt = np.dtype(CT[a['componentType']]); st = bv.get('byteStride', 0) or dt.itemsize * n
        if st == dt.itemsize * n: return np.frombuffer(buf, dt, count=a['count'] * n, offset=o).reshape(a['count'], n)
        raw = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=o)
        return np.stack([np.frombuffer(raw[k * st:k * st + dt.itemsize * n].tobytes(), dt) for k in range(a['count'])])
    return acc
def worlds(g):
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
    return world
def soup(g, gp):
    """per material: rows of (9 world coords rounded 0.1 mm, sorted per triangle) + UV rows; also position-only rows"""
    acc = reader(g, gp); world = worlds(g); per = {}; uvs = {}
    for ni, nd in enumerate(g['nodes']):
        if 'mesh' not in nd: continue
        M = world(ni)
        for p in g['meshes'][nd['mesh']]['primitives']:
            mn = g['materials'][p['material']]['name']
            P = acc(p['attributes']['POSITION']).astype(float) @ M[:3, :3].T + M[:3, 3]
            I = acc(p['indices']).reshape(-1, 3).astype(np.int64)
            U = acc(p['attributes']['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(P), 2))
            T = np.round(P[I] * 1e4).astype(np.int64)                  # (n, 3, 3)
            key = T.reshape(len(T), 3, 3)
            idx = np.argsort(key[:, :, 0] * 10**12 + key[:, :, 1] * 10**6 + key[:, :, 2], axis=1)
            key = np.take_along_axis(key, idx[:, :, None], 1).reshape(len(T), 9)
            uv = np.take_along_axis(np.round(U[I] * 1e4).astype(np.int64), idx[:, :, None], 1).reshape(len(T), 6)
            per.setdefault(mn, []).append(key); uvs.setdefault(mn, []).append(uv)
    return {k: np.concatenate(v) for k, v in per.items()}, {k: np.concatenate(v) for k, v in uvs.items()}
def rows(a): return set(map(bytes, np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1)))
def to_sta(P):  # glTF world (x = BL, y = WL - 2.50, z = 9.887 - STA) -> (BL, STA, WL)
    return np.stack([P[:, 0], 9.887 - P[:, 2], P[:, 1] + 2.50], 1)
def resolve(g, m):
    m = copy.deepcopy(m)
    def fix(o):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if k == 'index' and isinstance(v, int):
                    t = g['textures'][v]; o[k] = {'img': os.path.basename(g['images'][t['source']]['uri']) if 'source' in t else None, 'sampler': g['samplers'][t['sampler']] if 'sampler' in t else None}
                else: fix(v)
        elif isinstance(o, list):
            for x in o: fix(x)
    fix(m); return m
R = {'files': {'new_int': (md5f(NI)[:8], md5f(NI[:-5] + '.bin')[:8]), 'old_int': (md5f(OI)[:8], md5f(OI[:-5] + '.bin')[:8])}}; bad = []
gn, go = load(NI), load(OI)
nn = sorted(n.get('name', '') for n in gn['nodes']); no = sorted(n.get('name', '') for n in go['nodes'])
an = sorted(a.get('name', '') for a in gn.get('animations', [])); ao = sorted(a.get('name', '') for a in go.get('animations', []))
un = {os.path.basename(i['uri']) for i in gn.get('images', [])}; uo = {os.path.basename(i['uri']) for i in go.get('images', [])}
R['int'] = {'nodes': (len(no), len(nn)), 'anims': (len(ao), len(an)), 'img_added': sorted(un - uo), 'img_removed': sorted(uo - un)}
if nn != no: bad.append('interior node names differ: +%s -%s' % (sorted(set(nn) - set(no))[:8], sorted(set(no) - set(nn))[:8]))
if an != ao: bad.append('interior animation names differ')
if (un - uo) != NEWTEX: bad.append('interior new images %s' % sorted(un - uo))
if (uo - un) - {'DO328_CAB_PICTO_ALBD.PNG'}: bad.append('interior images removed %s' % sorted(uo - un))
ma = {m['name']: m for m in go['materials']}; mb = {m['name']: m for m in gn['materials']}
R['int']['mats_added'] = sorted(set(mb) - set(ma)); R['int']['mats_removed'] = sorted(set(ma) - set(mb))
# added materials: the three textured ones, or the single-sided twin of an existing material (an object whose rebuilt mesh is now closed
# exports single-sided - closed_outward in the exporter; checked below: same triangles as its double-sided twin lost)
TWIN = [x for x in set(mb) - set(ma) if 'MX_' + base(x) not in SETM]
R['int']['sided_twins'] = sorted(TWIN)
_obase = {base(k) for k in ma}
if [x for x in TWIN if base(x) not in _obase]: bad.append('unexpected materials added: %s' % sorted(x for x in TWIN if base(x) not in _obase))
R['int']['mat_def_changed'] = [k for k in sorted(set(ma) & set(mb)) if resolve(go, ma[k]) != resolve(gn, mb[k])]
if R['int']['mat_def_changed']: bad.append('material definitions changed: %s' % R['int']['mat_def_changed'][:8])
for k in sorted(set(mb) - set(ma)):
    if k in TWIN:
        tw = [x for x in ma if base(x) == base(k)]
        if any(resolve(gn, mb[k]).get('pbrMetallicRoughness') != resolve(go, ma[t]).get('pbrMetallicRoughness') for t in tw): bad.append('%s differs from its twin %s' % (k, tw))
        continue
    r = json.dumps(resolve(gn, mb[k])); want = SETM.get('MX_' + base(k))
    if want is None or not all(w in r for w in want): bad.append('%s does not use %s' % (k, want))
    if 'normalTexture' in r: bad.append('%s has a normal map' % k)
    if 'occlusionTexture' not in r: bad.append('%s has no occlusion map' % k)
# geometry
SN, UN = soup(gn, NI); SO, UO = soup(go, OI)
R['int']['tris'] = (int(sum(len(v) for v in SO.values())), int(sum(len(v) for v in SN.values())))
R['int']['tex_tris'] = {k: int(len(v)) for k, v in SN.items() if 'MX_' + base(k) in SETM}
for k, v in UN.items():
    if 'MX_' + base(k) in SETM:
        lo, hi = float(v.min()) / 1e4, float(v.max()) / 1e4
        R['int'].setdefault('tex_uv', {})[k] = (round(lo, 4), round(hi, 4))
        if lo < -1e-3 or hi > 1.001: bad.append('%s UVs outside 0..1: %s' % (k, (lo, hi)))
# per material: unchanged triangles (positions + UVs) vs moved / changed
chg = {}
for k in sorted(set(SN) | set(SO)):
    a = rows(np.concatenate([SO[k], UO[k]], 1)) if k in SO else set(); b = rows(np.concatenate([SN[k], UN[k]], 1)) if k in SN else set()
    if a != b: chg[k] = {'old': len(a), 'new': len(b), 'lost': len(a - b), 'gained': len(b - a)}
R['int']['mat_tri_changes'] = chg
for k in TWIN:
    tw = [x for x in SO if base(x) == base(k) and x not in SN]
    a = rows(SN[k]); b = set().union(*[rows(SO[t]) for t in tw]) if tw else set()          # positions (the UVs are untextured / UV_TEX now)
    R['int'].setdefault('twin_same', {})[k] = (a == b)
    if a != b: bad.append('%s: triangles are not exactly those of %s' % (k, tw))
# position-only diff (ignores material / UV): where did the GEOMETRY change?
PO = np.concatenate(list(SO.values())); PN = np.concatenate(list(SN.values()))
so_, sn_ = rows(PO), rows(PN)
def where(S, P):
    key = list(map(bytes, np.ascontiguousarray(P).view(np.uint8).reshape(len(P), -1))); m = np.array([x in S for x in key])
    if not m.any(): return {'n': 0}
    Q = to_sta(P[m].reshape(-1, 3, 3).reshape(-1, 3).astype(float) / 1e4)
    h = np.histogram(Q[:, 1], bins=[-5, 3, 4.9, 5.2, 5.6, 6.1, 8, 10, 12, 14, 15.3, 17.9, 30])[0]
    return {'n': int(m.sum()), 'bl': [round(float(Q[:, 0].min()), 3), round(float(Q[:, 0].max()), 3)], 'sta': [round(float(Q[:, 1].min()), 3), round(float(Q[:, 1].max()), 3)],
            'wl': [round(float(Q[:, 2].min()), 3), round(float(Q[:, 2].max()), 3)], 'sta_hist_verts': h.tolist()}
R['int']['geom_removed'] = where(so_ - sn_, PO); R['int']['geom_added'] = where(sn_ - so_, PN)
for k in ('geom_removed', 'geom_added'):
    w = R['int'][k]
    if w['n'] and (w['sta'][0] < 4.9 or w['sta'][1] > 17.95 or w['wl'][0] < 1.6): bad.append('%s outside the cabin: %s' % (k, w))
# lining guard (v1.49): the two side-wall lining primitives stay unwelded
rows_ = []
for m_ in gn['meshes']:
    if m_.get('name') not in ('misc_00', 'misc_02'): continue
    for p in m_['primitives']:
        if gn['materials'][p['material']]['name'] != 'MX_M_CkLiner': continue
        ni = gn['accessors'][p['indices']]['count']; nv = gn['accessors'][p['attributes']['POSITION']]['count']
        if ni >= 15000: rows_.append((m_['name'], ni // 3, nv, nv == ni))
R['int']['lining'] = rows_
if len(rows_) != 2 or not all(r[3] for r in rows_): bad.append('lining not unwelded: %s' % rows_)
# exterior: must equal the v1.70 export of main (same exporter output for EXT)
try:
    R['ext'] = {'bin_same': md5f(NE[:-5] + '.bin') == md5f(OE[:-5] + '.bin'), 'new': (md5f(NE)[:8], md5f(NE[:-5] + '.bin')[:8]), 'old': (md5f(OE)[:8], md5f(OE[:-5] + '.bin')[:8])}
    en, eo = load(NE), load(OE)
    R['ext']['nodes_same'] = sorted(n.get('name', '') for n in en['nodes']) == sorted(n.get('name', '') for n in eo['nodes'])
    R['ext']['anims_same'] = sorted(a.get('name', '') for a in en.get('animations', [])) == sorted(a.get('name', '') for a in eo.get('animations', []))
    me_, mo_ = {m['name']: m for m in en['materials']}, {m['name']: m for m in eo['materials']}
    R['ext']['mats_same'] = set(me_) == set(mo_) and all(resolve(en, me_[k]) == resolve(eo, mo_[k]) for k in me_)
    R['ext']['images_same'] = sorted(i['uri'] for i in en.get('images', [])) == sorted(i['uri'] for i in eo.get('images', []))
    if not R['ext']['bin_same']:
        SEn, UEn = soup(en, NE); SEo, UEo = soup(eo, OE)
        R['ext']['geom_same'] = rows(np.concatenate(list(SEn.values()))) == rows(np.concatenate(list(SEo.values())))
    for k in ('nodes_same', 'anims_same', 'mats_same', 'images_same'):
        if not R['ext'][k]: bad.append('exterior ' + k + ' False')
    if not R['ext']['bin_same'] and not R['ext'].get('geom_same'): bad.append('exterior geometry differs from the v1.70 export')
except Exception as e: bad.append('exterior compare failed: %r' % (e,))
R['problems'] = bad
json.dump(R, open(OUT, 'w'), indent=1, default=str); print('CHECK_DONE', len(bad))
