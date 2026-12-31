# v1.81 (boot r2 over the pylon): INT vs deployed e41c942f (expected identical), EXT0 vs shipped, EXT vs deployed v1.79 bb22658e.
# DO328JET v1.79 export check (Blender's python.exe; read-only).  main 14898e38 (fa_r3) export vs what is deployed / shipped:
#   INT : _stage\v179x\int  vs deployed model\DO328JET_Interior.gltf 21dae884 (v1.78).  Expected: geometry only in the entrance / cockpit-doorway
#         zone (FA seat r1 + r3 cushions, doorway LH edge, EXIT sign / pictograms); animation data only in the cockpit-door clip (closed key);
#         material changes only the FA seat ones (M_FAStrap / M_FABand new, M_FACushionDark recoloured, M_FAStrapNavy gone).
#   EXT0: _stage\v179x\E0 (raw LOD00) vs the shipped v1.70 LOD00 c28b3fc0 / efeee222 (the base of every exterior test build).  Expected:
#         same nodes / skins / animations / images; geometry only at the main-door rail + jamb and the wing-root boots.
#   EXT : _stage\v179x\G1 (+ I4 .bin) vs the deployed v1.79 G1 c691f75a / b0fd893b.  Expected: the EXT0 changes + the boot frost shell at the
#         root + no unprotected-ice shell where the boots now reach.
# r2 (after the first run): skins compared by joint names + inverse-bind data (accessor indices shift); boot_* clip data may change (the
#   inflation joints are bare nodes since v1.21 - the inner piece is longer now); MX_M_Frost_none_wing may change its UVScale only (shell
#   size); the INT zone includes the whole forward partition plane (its n-gon re-triangulates when the doorway edge moves).
#   python.exe _v179_check.py <out.json>
import json, os, sys, hashlib, copy
import numpy as np
OUT = sys.argv[1]
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"; X = r"C:\dev\do328jet\_stage\v181x"
NI = X + r"\int\DO328JET_Interior.gltf"; OI = AC + r"\DO328JET_Interior.gltf"
NE0 = X + r"\E0\DO328JET_Exterior.gltf"; OE0 = r"C:\dev\do328jet\_stage\v170\pkg\model\DO328JET_Exterior.gltf"
NE = X + r"\G1\DO328JET_Exterior.gltf"; NEB = X + r"\I4\DO328JET_Exterior.bin"; OE = AC + r"\DO328JET_Exterior.gltf"
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def base(m):
    x = m[3:] if m.startswith('MX_') else m
    return x[:-3] if x.endswith('_SS') else x
def load(gp): return json.load(open(gp, encoding='utf-8'))
def reader(g, binp):
    buf = open(binp, 'rb').read()
    CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = NC[a['type']]
        dt = np.dtype(CT[a['componentType']]); st = bv.get('byteStride', 0) or dt.itemsize * n
        if st == dt.itemsize * n: return np.frombuffer(buf, dt, count=a['count'] * n, offset=o).reshape(a['count'], n)
        raw = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=o)
        return np.stack([np.frombuffer(raw[k * st:k * st + dt.itemsize * n].tobytes(), dt) for k in range(a['count'])])
    return acc
def binof(gp, g): return os.path.join(os.path.dirname(gp), g['buffers'][0]['uri'])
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
def soup(g, binp):
    acc = reader(g, binp); world = worlds(g); per = {}; uvs = {}; own = {}
    for ni, nd in enumerate(g['nodes']):
        if 'mesh' not in nd: continue
        M = world(ni)
        for p in g['meshes'][nd['mesh']]['primitives']:
            mn = g['materials'][p['material']]['name'] if 'material' in p else '<none>'
            P = acc(p['attributes']['POSITION']).astype(float) @ M[:3, :3].T + M[:3, 3]
            I = acc(p['indices']).reshape(-1, 3).astype(np.int64)
            U = acc(p['attributes']['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(P), 2))
            key = np.round(P[I] * 1e4).astype(np.int64)
            idx = np.argsort(key[:, :, 0] * 10**12 + key[:, :, 1] * 10**6 + key[:, :, 2], axis=1)
            key = np.take_along_axis(key, idx[:, :, None], 1).reshape(len(I), 9)
            uv = np.take_along_axis(np.round(U[I] * 1e4).astype(np.int64), idx[:, :, None], 1).reshape(len(I), 6)
            per.setdefault(mn, []).append(key); uvs.setdefault(mn, []).append(uv); own.setdefault(mn, set()).add(nd.get('name'))
    return {k: np.concatenate(v) for k, v in per.items()}, {k: np.concatenate(v) for k, v in uvs.items()}, own
def rows(a): return set(map(bytes, np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1)))
def to_sta(P): return np.stack([P[:, 0], 9.887 - P[:, 2], P[:, 1] + 2.50], 1)   # glTF (x BL, y WL-2.5, z 9.887-STA) -> (BL, STA, WL)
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
def where(S, P, mask_only=False):
    key = list(map(bytes, np.ascontiguousarray(P).view(np.uint8).reshape(len(P), -1))); m = np.array([x in S for x in key])
    if not m.any(): return {'n': 0}
    Q = to_sta(P[m].reshape(-1, 3).astype(float) / 1e4)
    return {'n': int(m.sum()), 'bl': [round(float(Q[:, 0].min()), 3), round(float(Q[:, 0].max()), 3)], 'sta': [round(float(Q[:, 1].min()), 3), round(float(Q[:, 1].max()), 3)],
            'wl': [round(float(Q[:, 2].min()), 3), round(float(Q[:, 2].max()), 3)], '_Q': Q}
def boxes_ok(Q, boxes):
    ok = np.zeros(len(Q), bool)
    for (b0, b1), (s0, s1), (w0, w1) in boxes: ok |= (Q[:, 0] >= b0) & (Q[:, 0] <= b1) & (Q[:, 1] >= s0) & (Q[:, 1] <= s1) & (Q[:, 2] >= w0) & (Q[:, 2] <= w1)
    return ok
def anim_data(g, binp):
    acc = reader(g, binp); out = {}
    for a in g.get('animations', []):
        h = hashlib.md5()
        for s in a['samplers']: h.update(acc(s['input']).tobytes()); h.update(acc(s['output']).tobytes())
        for c in a['channels']: h.update(json.dumps([g['nodes'][c['target']['node']].get('name'), c['target']['path']]).encode())
        out[a.get('name', '')] = h.hexdigest()
    return out
def mesh_tri_diff(gn, bn, go, bo, tag, boxes, R, bad, allow_mats):
    SN, UN, ON = soup(gn, bn); SO, UO, OO = soup(go, bo)
    R['tris'] = (int(sum(len(v) for v in SO.values())), int(sum(len(v) for v in SN.values())))
    chg = {}
    for k in sorted(set(SN) | set(SO)):
        a = rows(np.concatenate([SO[k], UO[k]], 1)) if k in SO else set(); b = rows(np.concatenate([SN[k], UN[k]], 1)) if k in SN else set()
        if a != b: chg[k] = {'old': len(a), 'new': len(b), 'lost': len(a - b), 'gained': len(b - a), 'nodes': sorted((ON.get(k, set()) | OO.get(k, set())) - {None})[:6]}
    R['mat_tri_changes'] = chg
    PO = np.concatenate(list(SO.values())); PN = np.concatenate(list(SN.values())); so_, sn_ = rows(PO), rows(PN)
    for nm, S, P in (('geom_removed', so_ - sn_, PO), ('geom_added', sn_ - so_, PN)):
        w = where(S, P); Q = w.pop('_Q', None); R[nm] = w
        if Q is not None:
            out = ~boxes_ok(Q, boxes)
            if out.any():
                bad.append('%s %s: %d vertices outside the expected zones, e.g. %s' % (tag, nm, int(out.sum()), np.round(Q[out][:3], 3).tolist()))
    # UV-only changes (same position, other UV) per material
    for k, v in chg.items():
        if k not in allow_mats and v['lost'] + v['gained'] > 0:
            pass
    return SN, SO
R = {'files': {}}; bad = []
for k, p in (('int_new', NI), ('int_old', OI), ('e0_new', NE0), ('e0_old', OE0), ('ext_new', NE), ('ext_old', OE)): R['files'][k] = md5f(p)[:8]
R['files']['ext_new_bin'] = md5f(NEB)[:8]
# ------------------------------------------------------------------ interior
gn, go = load(NI), load(OI); bn, bo = binof(NI, gn), binof(OI, go); RI = R['int'] = {}
nn = sorted(n.get('name', '') for n in gn['nodes']); no = sorted(n.get('name', '') for n in go['nodes'])
RI['nodes'] = (len(no), len(nn)); RI['nodes_added'] = sorted(set(nn) - set(no)); RI['nodes_removed'] = sorted(set(no) - set(nn))
if nn != no: bad.append('interior node names differ: +%s -%s' % (RI['nodes_added'][:8], RI['nodes_removed'][:8]))
un = {os.path.basename(i['uri']) for i in gn.get('images', [])}; uo = {os.path.basename(i['uri']) for i in go.get('images', [])}
if un != uo: bad.append('interior images differ +%s -%s' % (sorted(un - uo), sorted(uo - un)))
ma = {m['name']: m for m in go['materials']}; mb = {m['name']: m for m in gn['materials']}
RI['mats_added'] = sorted(set(mb) - set(ma)); RI['mats_removed'] = sorted(set(ma) - set(mb))
RI['mat_def_changed'] = [k for k in sorted(set(ma) & set(mb)) if resolve(go, ma[k]) != resolve(gn, mb[k])]
FA = ('FAStrap', 'FABand', 'FACushionDark', 'FAStrapNavy', 'FAUnit', 'SeatSeam', 'RailYellow')
for k in RI['mats_added'] + RI['mats_removed'] + RI['mat_def_changed']:
    if not any(f in k for f in FA): bad.append('interior material change outside the FA seat: ' + k)
AN, AO = anim_data(gn, bn), anim_data(go, bo)
if sorted(AN) != sorted(AO): bad.append('interior animation names differ')
RI['anim_data_changed'] = sorted(k for k in AN if AO.get(k) != AN[k])
if [k for k in RI['anim_data_changed'] if 'fcd' not in k.lower() and 'door' not in k.lower() and 'ck' not in k.lower()]: bad.append('interior animation data changed outside the cockpit door: %s' % RI['anim_data_changed'])
INT_BOX = [((-0.45, 0.95), (4.70, 6.10), (1.55, 3.75)),           # entrance / cockpit-doorway zone
           ((-1.20, 1.20), (4.94, 5.00), (1.55, 3.75))]           # forward partition plane (re-triangulated)
mesh_tri_diff(gn, bn, go, bo, 'INT', INT_BOX, RI, bad, set())
rows_ = []
for m_ in gn['meshes']:
    if m_.get('name') not in ('misc_00', 'misc_02'): continue
    for p in m_['primitives']:
        if gn['materials'][p['material']]['name'] != 'MX_M_CkLiner': continue
        ni_ = gn['accessors'][p['indices']]['count']; nv = gn['accessors'][p['attributes']['POSITION']]['count']
        if ni_ >= 15000: rows_.append((m_['name'], ni_ // 3, nv, nv == ni_))
RI['lining'] = rows_
if len(rows_) != 2 or not all(r[3] for r in rows_): bad.append('lining not unwelded: %s' % rows_)
del gn, go
# ------------------------------------------------------------------ exterior E0 vs shipped LOD00, then final vs deployed
EXT_BOX = [((0.30, 1.35), (4.85, 6.05), (1.55, 3.60)),            # main door: rail + jamb linings (LH = +BL)
           ((-1.45, -0.90), (4.0, 12.0), (3.0, 4.6)), ((0.90, 1.45), (4.0, 12.0), (3.0, 4.6)),    # wing-root boots, both sides
           ((-3.80, -3.30), (8.7, 9.8), (3.5, 4.2)), ((3.30, 3.80), (8.7, 9.8), (3.5, 4.2))]     # v1.81: boot across the pylon gap
for tag, NG, NB, OG in (('EXT0', NE0, None, OE0), ('EXT', NE, NEB, OE)):
    gn, go = load(NG), load(OG); bn = NB or binof(NG, gn); bo = binof(OG, go); RE = R[tag.lower()] = {}
    RE['nodes_same'] = sorted(n.get('name', '') for n in gn['nodes']) == sorted(n.get('name', '') for n in go['nodes'])
    RE['node_order_same'] = [n.get('name') for n in gn['nodes']] == [n.get('name') for n in go['nodes']]
    _an, _ao = reader(gn, bn), reader(go, bo)
    RE['skins_same'] = len(gn['skins']) == len(go['skins']) and all(x.get('name') == y.get('name') and [gn['nodes'][i].get('name') for i in x['joints']] == [go['nodes'][i].get('name') for i in y['joints']]
                                                                   and np.array_equal(_an(x['inverseBindMatrices']), _ao(y['inverseBindMatrices'])) for x, y in zip(gn['skins'], go['skins']))
    RE['scenes_same'] = gn.get('scenes') == go.get('scenes')
    RE['anim_names_same'] = sorted(a.get('name', '') for a in gn.get('animations', [])) == sorted(a.get('name', '') for a in go.get('animations', []))
    AN, AO = anim_data(gn, bn), anim_data(go, bo); RE['anim_data_changed'] = sorted(k for k in AN if AO.get(k) != AN[k])
    RE['images_same'] = sorted(i['uri'] for i in gn.get('images', [])) == sorted(i['uri'] for i in go.get('images', []))
    me_, mo_ = {m['name']: m for m in gn['materials']}, {m['name']: m for m in go['materials']}
    RE['mats_added'] = sorted(set(me_) - set(mo_)); RE['mats_removed'] = sorted(set(mo_) - set(me_))
    RE['mat_def_changed'] = [k for k in sorted(set(me_) & set(mo_)) if resolve(gn, me_[k]) != resolve(go, mo_[k])]
    RE['ext_used'] = (sorted(gn.get('extensionsUsed', [])) == sorted(go.get('extensionsUsed', [])))
    for k in ('nodes_same', 'skins_same', 'anim_names_same', 'images_same', 'scenes_same', 'ext_used'):
        if not RE[k]: bad.append('%s %s False' % (tag, k))
    if [k for k in RE['anim_data_changed'] if not k.startswith('boot_')]: bad.append('%s animation data changed: %s' % (tag, RE['anim_data_changed'][:6]))
    def _uvs_only(k):
        a_, b_ = resolve(gn, me_[k]), resolve(go, mo_[k])
        try: a_['extensions']['ASOBO_material_detail_map'].pop('UVScale'); b_['extensions']['ASOBO_material_detail_map'].pop('UVScale')
        except Exception: return False
        return a_ == b_
    RE['uvscale_only'] = [k for k in RE['mat_def_changed'] if k.startswith('MX_M_Frost_') and _uvs_only(k)]
    if [k for k in RE['mats_added'] + RE['mats_removed'] + RE['mat_def_changed'] if 'RailYellow' not in k and k not in RE['uvscale_only']]: bad.append('%s material changes: +%s -%s ~%s' % (tag, RE['mats_added'], RE['mats_removed'], RE['mat_def_changed']))
    mesh_tri_diff(gn, bn, go, bo, tag, EXT_BOX, RE, bad, set())
    del gn, go
R['problems'] = bad
json.dump(R, open(OUT, 'w'), indent=1, default=str); print('CHECK_DONE', len(bad))
