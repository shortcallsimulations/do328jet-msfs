# DO328JET v1.60 deploy - exterior sim-painted registration (the author 2026-11-13: "Option A" = rear fuselage both sides 2.4 x 0.6 m; "Memphis should
# use a fixed N328SC reg, the test one can be dynamic").  claude/ext_registration_status.md.
#   main 2bca28e6 -> c8084007 (D:\do328_work\reg1\reg_r1.blend = + REG_Ext_L / _R in EXT_Fuselage, material DO328_Registration_Ext; swapped with
#   tools\ck\v112\_v112_swap.py BEFORE the live run).  Exporter 187d6803 -> b9e82a10 (REG_MAT + DO328_Registration_Ext).  Test export of the review
#   copy: tools\ck\v160\_v160_chain_test.bat -> _stage\v160\exp160.
#   Package: model\DO328JET_Exterior.gltf / .bin; panel\panel.cfg (+ [VPainting02] exterior); NEW panel.noreg\panel.cfg (= panel.cfg without
#   [VPainting02]); aircraft.cfg [FLTSIM.2] panel "noreg", atc_id "N328SC", description; texture.MEMPHIS\DO328_FUS_ALBD.PNG (N328SC painted,
#   REG placeholder box removed).  Repo: blender\msfs_export.py, cfg\make_cfg.py (writes both panel files + FLTSIM.2).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v160_backup\{package,repo}.  Undo = copy them back, delete panel.noreg (+ main from _main_pre_v160).
import os, shutil, hashlib, json, subprocess, re, copy
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v160"; REPO = r"C:\dev\do328jet"; MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v160_backup"
OUT = REPO + r"\blender\tools\ck\v160\_v160_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp160"; P = ST + r"\pkg"
MAIN_NEW = 'c808400705a1c703387772611d94a881'          # reg_r1.blend: the live run needs the main swapped to it first
EXP_GLTF, EXP_BIN = '58841e738adf294703bc48fb0a7133a5', '24153c0d5012cb8d910e29a7f5782a66'
# package files replaced: rel -> (source, new md5, deployed md5)
F = {r"model\DO328JET_Exterior.gltf": (E + r"\DO328JET_Exterior.gltf", EXP_GLTF, '769f3283dc7a43502fa085f9c451e9d3'),
     r"model\DO328JET_Exterior.bin": (E + r"\DO328JET_Exterior.bin", EXP_BIN, '6170c542b3af4903f0bba4af6d0c7b90'),
     r"panel\panel.cfg": (P + r"\panel\panel.cfg", 'a8e09aa6', 'c0a6ec1d'),
     r"aircraft.cfg": (P + r"\aircraft.cfg", 'bea50b09', 'b51e2f7a'),
     r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": (P + r"\texture.MEMPHIS\DO328_FUS_ALBD.PNG", '63710d76', 'c0d41a32')}
NEW = {r"panel.noreg\panel.cfg": (P + r"\panel.noreg\panel.cfg", 'db7f5121')}
# repo files replaced (backed up to BK\repo)
RF = {r"blender\msfs_export.py": (REPO + r"\blender\tools\ck\v160\msfs_export_v160.py", 'b9e82a10', '187d6803'),
      r"cfg\make_cfg.py": (REPO + r"\blender\tools\ck\v160\make_cfg_v160.py", '6811315e', '8a610585')}
SAME = {r"model\DO328JET_Exterior.xml": '5dacab28', r"model\DO328JET_Interior.xml": '0241aad1', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"model\DO328JET_Interior.bin": 'b0a5ea95', r"texture\DO328_FUS_ALBD.PNG": 'fe01f567', r"texture\DO328_FUS_COMP.PNG": '6cf05505',
        r"texture\DO328_FUS_NORM.PNG": 'f19f44e1', r"texture\DO328_GBY_ALBD.PNG": '7a208084', r"texture\DO328_ENG_ALBD.PNG": 'a7e2c8be',
        r"texture.MEMPHIS\texture.cfg": None}
REGM = 'DO328_Registration_Ext'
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
if '@@' in EXP_GLTF + EXP_BIN + RF[r"cfg\make_cfg.py"][2]: bad.append('md5s not filled in')
mm = md5f(MAINF); R['main_md5'] = mm[:8]
if not DRY and mm != MAIN_NEW: bad.append('main is not the swapped reg_r1 (%s): run _v112_swap.py first' % mm[:8])
if DRY and mm not in (MAIN_NEW, '2bca28e690001432eea37a1effe2a21a'): bad.append('main is neither v1.59 nor reg_r1: %s' % mm[:8])
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs = m8(s); hd = m8(d)
    R['files'][rel] = {'new': hs or 'missing', 'deployed': hd or 'missing'}
    if hs != mn[:8]: bad.append('source ' + rel)
    if hd != mb[:8]: bad.append('base ' + rel)
for rel, (s, mn) in NEW.items():
    d = os.path.join(AC, rel); hs = m8(s); R['new_files'][rel] = hs or 'missing'
    if os.path.exists(os.path.dirname(d)): bad.append('new folder exists already: ' + os.path.dirname(rel))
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
    elif md5f(p)[:8] != m: bad.append('changed since v1.59: ' + rel)
# cfg content guards
try:
    pn = open(P + r"\panel\panel.cfg", encoding='utf-8').read(); pr = open(P + r"\panel.noreg\panel.cfg", encoding='utf-8').read()
    po = open(os.path.join(AC, r"panel\panel.cfg"), encoding='utf-8').read()
    secs = lambda t: re.findall(r'(?m)^\[([^\]]+)\]', t)
    if not pn.startswith(po): bad.append('new panel.cfg does not start with the deployed one')
    if secs(pn) != secs(po) + ['VPainting02']: bad.append('panel.cfg sections: %s' % secs(pn)[-3:])
    if secs(pr) != secs(po): bad.append('panel.noreg sections differ from the deployed panel.cfg')
    vp2 = pn[pn.index('[VPainting02]'):]
    for k in ('texture = %s' % REGM, 'location = exterior', 'painting00 = Registration/Registration.html?'):
        if k not in vp2: bad.append('VPainting02 lacks ' + k)
    ac = open(P + r"\aircraft.cfg", encoding='utf-8').read(); s2 = ac[ac.index('[FLTSIM.2]'):]; s2 = s2[:s2.find('\n[', 5) if s2.find('\n[', 5) > 0 else None]
    if 'panel = "noreg"' not in s2 or 'atc_id = "N328SC"' not in s2 or 'texture = "MEMPHIS"' not in s2: bad.append('FLTSIM.2 edits missing')
    a0 = open(os.path.join(AC, 'aircraft.cfg'), encoding='utf-8').read()
    if a0[:a0.index('[FLTSIM.2]')] != ac[:ac.index('[FLTSIM.2]')]: bad.append('aircraft.cfg changed before FLTSIM.2')
    R['cfg'] = {'panel_sections': len(secs(pn)), 'noreg_sections': len(secs(pr))}
except Exception as _e: bad.append('cfg guard failed: %r' % (_e,))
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
    if set(un) != set(uo): bad.append('exterior texture uris differ')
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
    newm = sorted(set(mb) - set(ma)); gone = sorted(set(ma) - set(mb))
    raw = sorted(k for k in set(ma) & set(mb) if ma[k] != mb[k]); chg = [k for k in raw if resolve(go, ma[k]) != resolve(gn, mb[k])]
    R['mat_new'] = newm; R['mat_gone'] = gone; R['mat_index_only'] = [k for k in raw if k not in chg]; R['mat_changed'] = chg
    if chg: bad.append('existing material definitions changed: %s' % chg[:8])
    if newm != [REGM] or gone: bad.append('materials added / removed: +%s -%s' % (newm[:6], gone[:6]))
    rm = mb.get(REGM, {}); ex = rm.get('extensions', {})
    R['reg_material'] = {'ext': sorted(ex), 'pbr': rm.get('pbrMetallicRoughness'), 'alpha': rm.get('alphaMode')}
    if 'ASOBO_material_geometry_decal' not in ex or 'ASOBO_material_draw_order' not in ex: bad.append('%s is not a geometry decal' % REGM)
    if rm.get('pbrMetallicRoughness', {}).get('baseColorFactor') != [1.0, 1.0, 1.0, 1.0]: bad.append('%s base colour not white' % REGM)
    pn_, po_ = node_prims(gn), node_prims(go)
    reg_tris = 0; reg_nodes = []
    for k in sorted(set(pn_) | set(po_)):
        a, b = po_.get(k, []), pn_.get(k, [])
        b_other = [x for x in b if x[0] != REGM]; rg = [x for x in b if x[0] == REGM]
        if rg: reg_nodes.append(k); reg_tris += sum(x[1] for x in rg)
        if any(not x[2] for x in rg): bad.append('node %s: registration primitive without TEXCOORD_0' % k)
        if sorted(a) != sorted(b_other):
            # a group that gained the plates may be re-split by MAXV: compare per group prefix below instead
            R.setdefault('nodes_prims_changed', []).append(k)
    # per static group (node name without the _NN split suffix): primitives other than the registration identical in material + triangle totals
    def grp(d):
        out = {}
        for k, v in d.items():
            gk = re.sub(r'_\d+$', '', k)
            for x in v:
                if x[0] == REGM: continue
                t = out.setdefault(gk, {}); t[(x[0], x[2])] = t.get((x[0], x[2]), 0) + x[1]
        return out
    ga, gb = grp(po_), grp(pn_)
    gd = [k for k in set(ga) | set(gb) if ga.get(k) != gb.get(k)]
    R['groups_changed'] = gd; R['reg_tris'] = reg_tris; R['reg_nodes'] = reg_nodes
    if gd: bad.append('static groups changed beyond the registration plates: %s' % gd[:8])
    if reg_tris != 2 * 2 * 48 * 8: bad.append('registration triangles %d (expected %d)' % (reg_tris, 2 * 2 * 48 * 8))
    other_nodes = [k for k in R.get('nodes_prims_changed', []) if k not in reg_nodes and re.sub(r'_\d+$', '', k) not in {re.sub(r'_\d+$', '', n) for n in reg_nodes}]
    if other_nodes: bad.append('nodes changed outside the registration group: %s' % other_nodes[:8])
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
