# DO328JET v1.62 deploy - DETAILS texture set (antennas, VOR/LOC, wipers, light housings / wells / lamps, wx radar dish, probes, static
# wicks; claude/details_textures_status.md).  Main c8084007 -> 3ee3fbdf (DETAILS UV swap, _main_pre_v162 backup).  Exporter 49e50e2b ->
# 982eea90 (+ M_TEX_DETAILS).  Test export of the main: tools\ck\v162\_v162_chain_test.bat -> _stage\v162\exp162.
#   Package: model\DO328JET_Exterior.gltf / .bin; NEW texture\DO328_DET_ALBD.PNG / DO328_DET_COMP.PNG (+ .PNG.xml = the GBY xmls).
#   Repo: blender\msfs_export.py.
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v162_backup\{package,repo}.  Undo = copy them back + delete the 4 new texture files.
import os, shutil, hashlib, json, subprocess, re, copy
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v162"; REPO = r"C:\dev\do328jet"; MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v162_backup"
OUT = REPO + r"\blender\tools\ck\v162\_v162_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp162"; P = ST + r"\pkg"
MAIN_NEW = '3ee3fbdf3039243c38b5c03868b6fb61'          # main after the DETAILS UV swap (base c8084007)
EXP_GLTF, EXP_BIN = 'b0914df6b9774e04097c94913b73fd5c', '16bc7a51f80120212e60b0cd073412ff'   # the .bin changes: the DETAILS primitives gain TEXCOORD_0
F = {r"model\DO328JET_Exterior.gltf": (E + r"\DO328JET_Exterior.gltf", EXP_GLTF, '417fbf8b658727057bc35e71a453b454'),
     r"model\DO328JET_Exterior.bin": (E + r"\DO328JET_Exterior.bin", EXP_BIN, '24153c0d5012cb8d910e29a7f5782a66')}
NEW = {r"texture\DO328_DET_ALBD.PNG": (P + r"\texture\DO328_DET_ALBD.PNG", '5fe81c9a'), r"texture\DO328_DET_COMP.PNG": (P + r"\texture\DO328_DET_COMP.PNG", '527306ab'),
       r"texture\DO328_DET_ALBD.PNG.xml": (P + r"\texture\DO328_DET_ALBD.PNG.xml", 'a07e7753'), r"texture\DO328_DET_COMP.PNG.xml": (P + r"\texture\DO328_DET_COMP.PNG.xml", 'c69be0e3')}
RF = {r"blender\msfs_export.py": (REPO + r"\blender\tools\ck\v162\msfs_export_v162.py", '982eea90', '49e50e2b')}
SAME = {r"model\DO328JET_Exterior.xml": '5dacab28', r"model\DO328JET_Interior.xml": '0241aad1', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"model\DO328JET_Interior.bin": 'b0a5ea95', r"texture\DO328_FUS_ALBD.PNG": 'fe01f567', r"texture\DO328_FUS_COMP.PNG": '6cf05505',
        r"texture\DO328_FUS_NORM.PNG": 'f19f44e1', r"texture\DO328_FUS_NORM.PNG.xml": 'c6b76280', r"panel\panel.cfg": 'a8e09aa6', r"panel.noreg\panel.cfg": 'db7f5121',
        r"aircraft.cfg": 'bea50b09', r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": '63710d76', r"texture.MEMPHIS\texture.cfg": None}
for _k, _m in (('WNG', '4e8c7fa7'), ('TAIL', '2f20af0c'), ('NAC', '9ec6c64f')):
    for _t in ('ALBD', 'COMP'): SAME[r"texture\DO328_%s_%s.PNG" % (_k, _t)] = 'any'
    SAME[r"texture\DO328_%s_NORM.PNG" % _k] = _m; SAME[r"texture\DO328_%s_NORM.PNG.xml" % _k] = 'c6b76280'          # v1.61
for _k in ('GBY', 'ENG'):
    for _t in ('ALBD', 'COMP'): SAME[r"texture\DO328_%s_%s.PNG" % (_k, _t)] = 'any'
WTN = ('MX_M_TEX_WINGS', 'MX_M_TEX_TAIL', 'MX_M_TEX_NACELLES'); NRM_OF = {'MX_M_TEX_WINGS': 'DO328_WNG_NORM.PNG', 'MX_M_TEX_TAIL': 'DO328_TAIL_NORM.PNG', 'MX_M_TEX_NACELLES': 'DO328_NAC_NORM.PNG'}
REGM = 'DO328_Registration_Ext'
DETM = 'MX_M_TEX_DETAILS'; DET_TEX = {'DO328_DET_ALBD.PNG', 'DO328_DET_COMP.PNG'}; DET_TRIS = 38698      # textured triangles of the Painter mesh (DETAILS_r2_fbx.json)
DMATS = {'M_AntWhite', 'M_AntBase', 'M_Antenna', 'M_Alu', 'M_WiperBlack', 'M_WiperRubber', 'M_WiperStrip', 'M_WiperMetal', 'M_Stainless', 'M_LightRed',
         'M_LightBase', 'M_LightBezel', 'M_LightLens', 'M_PortRing', 'M_LampFace', 'M_LampChrome', 'M_LampBody', 'M_LightWell', 'M_Blockout',
         'M_LightReflector', 'M_Chrome', 'M_RadarGrey', 'M_ProbePlate', 'M_ProbeDark', 'M_InletDark', 'M_SteelBrushed', 'M_WickBlack'}   # textured slots of the 43 objects
def mbase(m):
    x = m[3:] if m.startswith('MX_') else m
    return x[:-3] if x.endswith('_SS') else x
DETO = set(json.load(open(REPO + r"\blender\tools\ext5\texsets_draft.json"))['DETAILS']['objects'])
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
R = {'dry': DRY, 'files': {}, 'new_files': {}, 'repo': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
if '@@' in EXP_GLTF + EXP_BIN: bad.append('md5s not filled in')

mm = md5f(MAINF); R['main_md5'] = mm[:8]
if mm != MAIN_NEW: bad.append('main is not the DETAILS swap: %s' % mm[:8])
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs = m8(s); hd = m8(d)
    R['files'][rel] = {'new': hs or 'missing', 'deployed': hd or 'missing'}
    if hs != mn[:8]: bad.append('source ' + rel)
    if hd != mb[:8]: bad.append('base ' + rel)
for rel, (s, mn) in NEW.items():
    d = os.path.join(AC, rel); hs = m8(s); R['new_files'][rel] = hs or 'missing'
    if os.path.exists(d): bad.append('new file exists already: ' + rel)
    if hs != mn: bad.append('source ' + rel)
for rel, (s, mn, mb) in RF.items():
    d = os.path.join(REPO, rel); hs = m8(s); hd = m8(d); R['repo'][rel] = {'new': hs or 'missing', 'current': hd or 'missing'}
    if hs != mn: bad.append('repo source ' + rel)
    if hd != mb: bad.append('repo base ' + rel)
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if not os.path.exists(p): bad.append('missing: ' + rel); continue
    if m is None:
        if 'fallback.1=..\\texture' not in open(p).read(): bad.append('MEMPHIS texture.cfg has no fallback to texture')
    elif m == 'any': R.setdefault('same_any', {})[rel] = md5f(p)[:8]
    elif md5f(p)[:8] != m: bad.append('changed since v1.61: ' + rel)
def load(gp): return json.load(open(gp, encoding='utf-8'))
def names(g):
    return sorted(n.get('name', '') for n in g['nodes']), sorted(a.get('name', '') for a in g.get('animations', [])), sorted(os.path.basename(i.get('uri', '')) for i in g.get('images', []))
gn = go = None
try:
    gn = load(E + r"\DO328JET_Exterior.gltf"); go = load(MD + r"\DO328JET_Exterior.gltf")
    (nn, an, un), (no, ao, uo) = names(gn), names(go)
    R['ext_nodes'] = (len(no), len(nn)); R['ext_anims'] = (len(ao), len(an)); R['nodes_added'] = sorted(set(nn) - set(no)); R['nodes_removed'] = sorted(set(no) - set(nn))
    if set(no) - set(nn): bad.append('exterior nodes removed: %s' % sorted(set(no) - set(nn))[:8])
    if an != ao: bad.append('exterior animation names differ')
    if set(un) != set(uo) | DET_TEX: bad.append('exterior texture uris: +%s -%s' % (sorted(set(un) - set(uo)), sorted(set(uo) - set(un))))
    if nn != no: bad.append('exterior node names differ')
except Exception as _e: bad.append('exterior names guard failed: %r' % (_e,))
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
    def resolve(g, m):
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
    newm = sorted(set(mb) - set(ma)); gone = sorted(set(ma) - set(mb)); R['mats_added'] = newm; R['mats_removed'] = gone
    if [x for x in newm if not x.startswith(DETM)] or not newm: bad.append('materials added: %s' % newm[:8])
    chg = [k for k in sorted(set(ma) & set(mb)) if resolve(go, ma[k]) != resolve(gn, mb[k])]
    R['mat_changed'] = chg
    if chg: bad.append('material definitions changed: %s' % chg[:8])
    for k in newm:
        rb = resolve(gn, mb[k]); pb = rb.get('pbrMetallicRoughness', {}); imgs = json.dumps(rb)
        if 'DO328_DET_ALBD.PNG' not in imgs or 'DO328_DET_COMP.PNG' not in imgs: bad.append('%s does not use the DET maps' % k)
        if 'normalTexture' in rb: bad.append('%s has a normal map' % k)
    R['wtn_normal_mats'] = sorted(k for k in mb if k.startswith(WTN) and 'normalTexture' in mb[k])
    if len(R['wtn_normal_mats']) < 5: bad.append('WTN normal maps: only %s' % R['wtn_normal_mats'])          # v1.61: 5 materials
    # static objects are merged into group nodes (details_00, misc_00, nose_00, wing_00 ...): account per node and material instead of per object.
    # A node may only move triangles from DETAILS materials (M_* used by the 43 objects, incl. their _SS variants) to MX_M_TEX_DETAILS*.
    pn_, po_ = node_prims(gn), node_prims(go)
    dif = sorted(k for k in set(pn_) | set(po_) if sorted(pn_.get(k, [])) != sorted(po_.get(k, [])))
    R['nodes_prims_changed'] = dif; moved = 0
    def per_mat(L):
        out = {}
        for m, t, _ in L: out[m] = out.get(m, 0) + t
        return out
    for k in dif:
        a_, b_ = per_mat(po_.get(k, [])), per_mat(pn_.get(k, []))
        if sum(a_.values()) != sum(b_.values()): bad.append('%s: triangles %d -> %d' % (k, sum(a_.values()), sum(b_.values())))
        gain = 0; loss = 0
        for m in set(a_) | set(b_):
            dd = b_.get(m, 0) - a_.get(m, 0)
            if dd > 0:
                if not m.startswith(DETM): bad.append('%s: %s gained %d triangles' % (k, m, dd))
                gain += dd
            elif dd < 0:
                if mbase(m) not in DMATS: bad.append('%s: non-DETAILS material %s lost %d triangles' % (k, m, -dd))
                loss -= dd
        if gain != loss: bad.append('%s: %d triangles moved to DETAILS, %d left other materials' % (k, gain, loss))
        if any(m.startswith(DETM) and not uv for m, _, uv in pn_.get(k, [])): bad.append('%s: DETAILS primitive without TEXCOORD_0' % k)
        moved += gain
    R['det_tris_moved'] = moved
    if abs(moved - DET_TRIS) > 0.005 * DET_TRIS: bad.append('triangles moved to DETAILS %d, expected %d (Painter mesh)' % (moved, DET_TRIS))
    if [m for m in gone if mbase(m) not in DMATS]: bad.append('materials removed that DETAILS did not use: %s' % [m for m in gone if mbase(m) not in DMATS][:8])
    R['det_nodes_textured'] = sorted(k for k in pn_ if any(m.startswith(DETM) for m, _, _ in pn_[k]))
    def tan_stats(g):
        out = {}
        for nd in g['nodes']:
            if 'mesh' not in nd: continue
            for p in g['meshes'][nd['mesh']]['primitives']:
                mn = g['materials'][p['material']]['name']; key = next((x for x in WTN + ('MX_M_TEX_FUSELAGE', DETM) if mn.startswith(x)), None)
                if key: t = out.setdefault(key, [0, 0]); t[0] += 1; t[1] += 'TANGENT' in p['attributes']
        return out
    R['tangents_new'] = tan_stats(gn)
except Exception as _e: bad.append('material / primitive guard failed: %r' % (_e,))
# geometry of the registration primitives: world positions (MSFS frame: x = BL, y = WL - 2.50, z = -(STA - 9.887)) inside the plate boxes, UVs 0..1
def acc_reader(g, gp):
    import numpy as np
    buf = open(os.path.join(os.path.dirname(gp), g['buffers'][0]['uri']), 'rb').read()
    CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = NC[a['type']]
        dt = np.dtype(CT[a['componentType']]); st = bv.get('byteStride', 0) or dt.itemsize * n
        raw = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=o)
        if st == dt.itemsize * n: return np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n)
        return np.stack([np.frombuffer(raw[k * st:k * st + dt.itemsize * n].tobytes(), dt) for k in range(a['count'])])
    return acc
def world_mats(g):
    import numpy as np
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
try:
    import numpy as np
    gp = E + r"\DO328JET_Exterior.gltf"; acc = acc_reader(gn, gp); world = world_mats(gn); pts = []; uvs = []
    for ni, nd in enumerate(gn['nodes']):
        if 'mesh' not in nd: continue
        for p in gn['meshes'][nd['mesh']]['primitives']:
            if gn['materials'][p['material']].get('name') != REGM: continue
            if 'JOINTS_0' in p['attributes']: bad.append('registration primitive is skinned (node %s)' % nd['name'])
            Pp = acc(p['attributes']['POSITION']).astype(float); M = world(ni); Pw = Pp @ M[:3, :3].T + M[:3, 3]; pts.append(Pw)
            uvs.append(acc(p['attributes']['TEXCOORD_0']).astype(float))
    Pw = np.concatenate(pts); U = np.concatenate(uvs)
    bl, wl, sta = Pw[:, 0], Pw[:, 1] + 2.50, 9.887 - Pw[:, 2]
    R['reg_geom'] = {'n': int(len(Pw)), 'sta': [round(float(sta.min()), 3), round(float(sta.max()), 3)], 'wl': [round(float(wl.min()), 3), round(float(wl.max()), 3)],
                     'bl_abs': [round(float(np.abs(bl).min()), 3), round(float(np.abs(bl).max()), 3)], 'left': int((bl > 0).sum()), 'right': int((bl < 0).sum()),
                     'uv': [round(float(U.min()), 4), round(float(U.max()), 4)]}
    if not (16.55 < sta.min() and sta.max() < 19.05 and 2.50 < wl.min() and wl.max() < 3.22): bad.append('registration plates outside the expected box: %s' % R['reg_geom'])
    if (bl > 0).sum() != (bl < 0).sum(): bad.append('registration plates not one per side')
    if U.min() < -1e-4 or U.max() > 1 + 1e-4: bad.append('registration UVs outside 0..1')
except Exception as _e: bad.append('registration geometry guard failed: %r' % (_e,))
# v1.62: DETAILS UVs inside 0..1
try:
    import numpy as np
    gp = E + r"\DO328JET_Exterior.gltf"; acc = acc_reader(gn, gp); lo, hi, nprim = 9.0, -9.0, 0
    for nd in gn['nodes']:
        if 'mesh' not in nd: continue
        for p in gn['meshes'][nd['mesh']]['primitives']:
            if not gn['materials'][p['material']].get('name', '').startswith(DETM): continue
            U = acc(p['attributes']['TEXCOORD_0']).astype(float); lo = min(lo, float(U.min())); hi = max(hi, float(U.max())); nprim += 1
    R['det_uv'] = {'prims': nprim, 'min': round(lo, 4), 'max': round(hi, 4)}
    if nprim == 0 or lo < -1e-4 or hi > 1 + 1e-4: bad.append('DETAILS UVs: %s' % R['det_uv'])
except Exception as _e: bad.append('DETAILS UV guard failed: %r' % (_e,))
# v1.59 guard: no stretched FUSELAGE triangles
def stretched_fus(gp):
    import numpy as np
    g = load(gp); acc = acc_reader(g, gp); tot = 0; bad_n = 0
    for nd in g['nodes']:
        if 'mesh' not in nd: continue
        for p in g['meshes'][nd['mesh']]['primitives']:
            if not g['materials'][p['material']].get('name', '').startswith('MX_M_TEX_FUSELAGE') or 'TEXCOORD_0' not in p['attributes']: continue
            Pp = acc(p['attributes']['POSITION']).astype(float); U = acc(p['attributes']['TEXCOORD_0']).astype(float); I = acc(p['indices']).reshape(-1, 3).astype(np.int64)
            ue = np.ptp(U[I], axis=1).max(1) * 8192; pe = np.ptp(Pp[I], axis=1).max(1)
            bad_n += int((ue > np.maximum(300.0, 800.0 * pe)).sum()); tot += len(I)
    return tot, bad_n
try:
    tn, sn = stretched_fus(E + r"\DO328JET_Exterior.gltf"); R['fus_stretched'] = sn; R['fus_tris'] = tn
    if sn: bad.append('FUSELAGE stretched triangles: %d' % sn)
except Exception as _e: bad.append('stretch guard failed: %r' % (_e,))
# exterior guards (v1.49 / v1.50b / v1.51, unchanged)
def ext_guard(gp):
    import numpy as np
    g = load(gp); out = []; world = world_mats(g); acc = acc_reader(g, gp)
    sk = [s.get('name') for s in g.get('skins', [])]
    if 'WFX_Skin_Boots' in sk: out.append('exterior still has WFX_Skin_Boots (run boot_skin_fix.py)')
    if len(sk) != 7: out.append('exterior has %d skins (expected 7)' % len(sk))
    dev = {}
    for s in g.get('skins', []):
        ibm = acc(s['inverseBindMatrices']).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)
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
# the test export's interior must equal the deployed interior (only the exterior is deployed)
try:
    R['interior_export_same'] = (m8(E + r"\DO328JET_Interior.gltf"), m8(E + r"\DO328JET_Interior.bin"))
except Exception: pass
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []
    for rel, (s, mn, mb) in F.items():
        b = os.path.join(BK, 'package', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b)
        R['backup'].append((rel, md5f(b)[:8] == mb[:8]))
    for rel, (s, mn, mb) in RF.items():
        b = os.path.join(BK, 'repo', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(REPO, rel), b)
        R['backup'].append((rel, md5f(b)[:8] == mb[:8]))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed')
    for rel, (s, mn, mb) in F.items(): shutil.copy2(s, os.path.join(AC, rel))
    for rel, (s, mn) in NEW.items():
        os.makedirs(os.path.dirname(os.path.join(AC, rel)), exist_ok=True); shutil.copy2(s, os.path.join(AC, rel))
    for rel, (s, mn, mb) in RF.items(): shutil.copy2(s, os.path.join(REPO, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn[:8] for rel, (s, mn, mb) in F.items()}
    R['post'].update({rel: m8(os.path.join(AC, rel)) == mn for rel, (s, mn) in NEW.items()})
    R['post'].update({rel: m8(os.path.join(REPO, rel)) == mn for rel, (s, mn, mb) in RF.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
