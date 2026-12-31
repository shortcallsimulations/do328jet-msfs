# DO328JET v1.59 deploy - FUSELAGE door / hatch edge UV fix (paint kit step 1; the author: "Go ahead and deploy as long as you're sure the door is
# fixed" 2026-11-13 on fus_edge_uv_fix_r1.jpg; claude/fus_edge_uv_fix_status.md).
#   main 9066298c -> 2bca28e6 (D:\do328_work\fusuv\fusuv_r1.blend = + 344 wall polygons' UV_TEX snapped onto their own skin edge; fingerprint
#   identical otherwise).  Repo exporter unchanged (187d6803).  Chain tools\ck\v159\_v159_chain_deploy.bat -> _stage\v159\exp159.
#   Only the Exterior .gltf / .bin change; textures unchanged.
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v159_backup\package.  Undo = copy them back (+ main from _main_pre_v159).
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v159"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v159_backup\package"
OUT = REPO + r"\blender\tools\ck\v159\_v159_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp159"
EXP_GLTF, EXP_BIN = '769f3283dc7a43502fa085f9c451e9d3', '6170c542b3af4903f0bba4af6d0c7b90'
F = {r"model\DO328JET_Exterior.gltf": (E + r"\DO328JET_Exterior.gltf", EXP_GLTF, 'ec7beccd504f30349c8cf0fc9cb5cdeb'),
     r"model\DO328JET_Exterior.bin": (E + r"\DO328JET_Exterior.bin", EXP_BIN, '67623225a7ae9799d5c6706b6e022e3a')}
NEW = {}
XML_OK = {}
SAME = {r"model\DO328JET_Exterior.xml": '5dacab28', r"model\DO328JET_Interior.xml": '0241aad1', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"model\DO328JET_Interior.bin": 'b0a5ea95', r"texture\DO328_FUS_ALBD.PNG": 'fe01f567', r"texture\DO328_FUS_COMP.PNG": '6cf05505',
        r"texture\DO328_FUS_NORM.PNG": 'f19f44e1', r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": 'c0d41a32', r"texture\DO328_GBY_ALBD.PNG": '7a208084',
        r"texture\DO328_ENG_ALBD.PNG": 'a7e2c8be', r"texture.MEMPHIS\texture.cfg": None}
NEW_URIS = set()
NEW_MAT_PREFIX = ('@@none@@',)
DOORS = ['MLG_DoorLower_L', 'MLG_DoorMiddle_L', 'MLG_DoorUpper_L', 'MLG_DoorLower_R', 'MLG_DoorMiddle_R', 'MLG_DoorUpper_R',
         'NLG_FrontDoor_L', 'NLG_FrontDoor_R', 'NLG_RearDoor_L', 'NLG_RearDoor_R']
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}, 'new_files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
if '@@' in EXP_GLTF + EXP_BIN: bad.append('export md5s not filled in')
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][rel] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
for rel, (s, mn) in NEW.items():
    d = os.path.join(AC, rel); hs = md5f(s) if os.path.exists(s) else None
    R['new_files'][rel] = (hs or 'missing')[:8]
    if os.path.exists(d): bad.append('new file exists already: ' + rel)
    if mn is not None and hs != mn: bad.append('source ' + rel)
    pass
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if not os.path.exists(p): bad.append('missing: ' + rel); continue
    if m is None:
        if 'fallback.1=..\\texture' not in open(p).read(): bad.append('MEMPHIS texture.cfg has no fallback to texture')
    elif md5f(p)[:8] != m: bad.append('changed since v1.58: ' + rel)
def load(gp):
    return json.load(open(gp, encoding='utf-8'))
def names(g):
    return sorted(n.get('name', '') for n in g['nodes']), sorted(a.get('name', '') for a in g.get('animations', [])), sorted(os.path.basename(i.get('uri', '')) for i in g.get('images', []))
gn = go = None
try:
    gn = load(E + r"\DO328JET_Exterior.gltf"); go = load(MD + r"\DO328JET_Exterior.gltf")
    (nn, an, un), (no, ao, uo) = names(gn), names(go)
    R['ext_nodes'] = (len(no), len(nn)); R['ext_anims'] = (len(ao), len(an))
    if nn != no: bad.append('exterior node names differ: +%s -%s' % (sorted(set(nn) - set(no))[:8], sorted(set(no) - set(nn))[:8]))
    if an != ao: bad.append('exterior animation names differ')
    if set(un) != set(uo) | NEW_URIS: bad.append('exterior texture uris: +%s -%s' % (sorted(set(un) - set(uo)), sorted(set(uo) - set(un))))
except Exception as _e: bad.append('exterior names guard failed: %r' % (_e,))
# v1.58 guards: material definitions unchanged for every existing name; new materials only MX_M_TEX_GEAR_BAYS* / MX_M_TEX_ENGINE*; a node's
# material set changes only by gaining one of those (and losing flat colours it no longer uses); per-node triangle totals unchanged;
# every GEAR_BAYS / ENGINE primitive has TEXCOORD_0; FUSELAGE primitives unchanged (triangles per node), doors keep theirs
def node_prims(g):
    out = {}
    for n in g['nodes']:
        if 'mesh' not in n: continue
        for p in g['meshes'][n['mesh']]['primitives']:
            m = g['materials'][p['material']]
            out.setdefault(n['name'], []).append((m['name'], g['accessors'][p['indices']]['count'] // 3, 'TEXCOORD_0' in p['attributes']))
    return out
try:
    ma = {m['name']: m for m in go['materials']}; mb = {m['name']: m for m in gn['materials']}
    import copy
    def resolve(g, m):   # texture index -> image file + sampler (the 4 new images shift the texture indices of every textured material)
        m = copy.deepcopy(m)
        def fix(o):
            if isinstance(o, dict):
                for k, v in list(o.items()):
                    if k == 'index' and isinstance(v, int):
                        t = g['textures'][v]
                        o[k] = {'img': os.path.basename(g['images'][t['source']]['uri']) if 'source' in t else None,
                                'ext': {kk: os.path.basename(g['images'][vv['source']]['uri']) for kk, vv in t.get('extensions', {}).items() if isinstance(vv, dict) and 'source' in vv},
                                'sampler': g['samplers'][t['sampler']] if 'sampler' in t else None}
                    else: fix(v)
            elif isinstance(o, list):
                for x in o: fix(x)
        fix(m); return m
    newm = sorted(set(mb) - set(ma)); gone = sorted(set(ma) - set(mb))
    raw = sorted(k for k in set(ma) & set(mb) if ma[k] != mb[k]); chg = [k for k in raw if resolve(go, ma[k]) != resolve(gn, mb[k])]
    R['mat_new'] = newm; R['mat_gone'] = gone; R['mat_index_only'] = [k for k in raw if k not in chg]; R['mat_changed'] = chg
    if chg: bad.append('existing material definitions changed: %s' % chg[:8])
    if newm or gone: bad.append('materials added / removed: +%s -%s' % (newm[:6], gone[:6]))
    for m in newm:
        pbr = mb[m].get('pbrMetallicRoughness', {})
        if 'baseColorTexture' not in pbr or 'metallicRoughnessTexture' not in pbr: bad.append('%s without base / ORM texture' % m)
    pn, po = node_prims(gn), node_prims(go)
    nchg = []; tex_tris = {'GEAR_BAYS': 0, 'ENGINE': 0}
    for k in sorted(set(pn) | set(po)):
        a, b = po.get(k, []), pn.get(k, [])
        if sum(x[1] for x in a) != sum(x[1] for x in b): bad.append('node %s triangles %d -> %d' % (k, sum(x[1] for x in a), sum(x[1] for x in b)))
        sa, sb = {x[0] for x in a}, {x[0] for x in b}
        if sa != sb:
            nchg.append(k)
            if not any(m.startswith(NEW_MAT_PREFIX) for m in sb - sa) or (sb - sa) - {m for m in sb if m.startswith(NEW_MAT_PREFIX)}:
                bad.append('node %s material set changed unexpectedly: +%s -%s' % (k, sorted(sb - sa), sorted(sa - sb)))
        fa = sorted(x[1] for x in a if x[0].startswith('MX_M_TEX_FUSELAGE')); fb = sorted(x[1] for x in b if x[0].startswith('MX_M_TEX_FUSELAGE'))
        if fa != fb: bad.append('node %s FUSELAGE primitives changed' % k)
        for x in b:
            if x[0].startswith('MX_M_TEX_GEAR_BAYS'): tex_tris['GEAR_BAYS'] += x[1]
            if x[0].startswith('MX_M_TEX_ENGINE'): tex_tris['ENGINE'] += x[1]
            if x[0].startswith(NEW_MAT_PREFIX + ('MX_M_TEX_FUSELAGE',)) and not x[2]: bad.append('node %s: %s primitive without TEXCOORD_0' % (k, x[0]))
    R['nodes_mat_changed'] = len(nchg); R['nodes_mat_changed_list'] = nchg[:60]; R['tex_tris'] = tex_tris
    if nchg: bad.append('per-node material sets changed: %s' % nchg[:8])
    dif = [k for k in set(pn) | set(po) if sorted(pn.get(k, [])) != sorted(po.get(k, []))]
    if dif: bad.append('per-node primitives (material, triangles, uv) changed: %s' % dif[:8])
    for d in DOORS:
        if not any(x[0].startswith('MX_M_TEX_FUSELAGE') for x in pn.get(d, [])): bad.append('door %s lost its FUSELAGE primitive' % d)
except Exception as _e: bad.append('v1.58 guard failed: %r' % (_e,))
# v1.59 guard: FUSELAGE triangles whose UV extent (8K px) exceeds max(300, 800 x 3D extent in m) - the deployed v1.58 has ~672, the fix must
# leave none
def stretched_fus(gp):
    import numpy as np
    g = load(gp); buf = open(os.path.join(os.path.dirname(gp), g['buffers'][0]['uri']), 'rb').read()
    CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = NC[a['type']]
        dt = np.dtype(CT[a['componentType']]); st = bv.get('byteStride', 0) or dt.itemsize * n
        raw = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=o)
        if st == dt.itemsize * n: return np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n)
        return np.stack([np.frombuffer(raw[k * st:k * st + dt.itemsize * n].tobytes(), dt) for k in range(a['count'])])
    tot = 0; bad_n = 0; per = {}
    for nd in g['nodes']:
        if 'mesh' not in nd: continue
        for p in g['meshes'][nd['mesh']]['primitives']:
            if not g['materials'][p['material']].get('name', '').startswith('MX_M_TEX_FUSELAGE') or 'TEXCOORD_0' not in p['attributes']: continue
            P = acc(p['attributes']['POSITION']).astype(float); U = acc(p['attributes']['TEXCOORD_0']).astype(float); I = acc(p['indices']).reshape(-1, 3).astype(np.int64)
            ue = np.ptp(U[I], axis=1).max(1) * 8192; pe = np.ptp(P[I], axis=1).max(1)
            k = int((ue > np.maximum(300.0, 800.0 * pe)).sum()); tot += len(I); bad_n += k
            if k: per[nd['name']] = per.get(nd['name'], 0) + k
    return tot, bad_n, per
try:
    tn, sn, pern = stretched_fus(E + r"\DO328JET_Exterior.gltf"); to, so, pero = stretched_fus(MD + r"\DO328JET_Exterior.gltf")
    R['fus_stretched'] = {'deployed': so, 'new': sn, 'deployed_by_node': pero, 'new_by_node': pern, 'fus_tris': (to, tn)}
    if sn: bad.append('FUSELAGE stretched triangles left: %d %s' % (sn, pern))
    if so == 0: bad.append('deployed exterior shows no stretched triangles - check the test')
except Exception as _e: bad.append('stretch guard failed: %r' % (_e,))
# exterior guards (v1.49 / v1.50b / v1.51, unchanged)
def ext_guard(gp):
    import numpy as np
    g = load(gp); out = []
    sk = [s.get('name') for s in g.get('skins', [])]
    if 'WFX_Skin_Boots' in sk: out.append('exterior still has WFX_Skin_Boots (run boot_skin_fix.py)')
    if len(sk) != 7: out.append('exterior has %d skins (expected 7)' % len(sk))
    buf = open(os.path.join(os.path.dirname(gp), g['buffers'][0]['uri']), 'rb').read()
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
    dev = {}
    for s in g.get('skins', []):
        a = g['accessors'][s['inverseBindMatrices']]; bv = g['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        ibm = np.frombuffer(buf, np.float32, count=16 * a['count'], offset=o).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)
        dev[s.get('name')] = max(float(np.abs(world(j) @ ibm[k] - np.eye(4)).max()) for k, j in enumerate(s['joints']))
    for k, v in dev.items():
        if v > 1e-4: out.append('skin %s not in bind space (|J x IBM - I| = %.3f: run skin_bind_fix.py)' % (k, v))
    for m in g['materials']:
        if m.get('name') in ('MX_M_Glass_SS', 'MX_M_WSOut_L_SS', 'MX_M_WSOut_R_SS') and m.get('pbrMetallicRoughness', {}).get('metallicFactor', 1) != 0:
            out.append('outer glass %s is metallic (run glass_fix.py)' % m['name'])
    return out, dev
try:
    _p, _d = ext_guard(E + r"\DO328JET_Exterior.gltf"); bad += _p; R['skin_dev'] = {k: round(v, 6) for k, v in _d.items()}
except Exception as _e: bad.append('exterior guard failed: %r' % (_e,))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []
    for rel, (s, mn, mb) in F.items():
        b = os.path.join(BK, rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b)
        R['backup'].append((rel, md5f(b) == mb))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed')
    for rel, (s, mn, mb) in F.items(): shutil.copy2(s, os.path.join(AC, rel))
    for rel, (s, mn) in NEW.items(): shutil.copy2(s, os.path.join(AC, rel))
    R['post'] = {rel: md5f(os.path.join(AC, rel)) == mn for rel, (s, mn, mb) in F.items()}
    R['post'].update({rel: md5f(os.path.join(AC, rel)) == (mn or md5f(s)) for rel, (s, mn) in NEW.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
