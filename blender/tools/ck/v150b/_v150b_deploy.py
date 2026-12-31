# DO328JET v1.50b deploy - main door from inside + LH exit cover text (cabin pano audit item 4; 2026-10-29 night; the author asleep - DRY only until "Deploy")
#   tools\ck\door1\fix_flipstep_r1d.py on cab5_r1b -> D:\do328_work\door1\door1_r1d.blend (a224e4ca):
#   - DOOR_MainFlipStep_L: pivot on the R5 riser plane (mid height), stowed 180 deg over the lowest step (was -90 against the riser),
#     door_main keys same frames / easing; deployed pose unchanged
#   - DOOR_MainFlipStepUnder_L: white underside panel + GRIFF ZIEHEN UND TUER DRUECKEN / PULL HANDLE AND PUSH DOOR + red DO NOT TOUCH
#     HANDLE DURING FLIGHT placards (pano 21); DOOR_MainStepRecess_L: R4 riser recess ('air stair.jpg')
#   + tools\ck\door1\fix_hatchL_cover_r1.py -> door1_r1e.blend (601dd258): HATCH_TypeIII_L_CoverText (REMOVE COVER AND PULL HANDLE on the LH
#     exit's handle cover, pano 19; the RH cpm5 text turned 180 deg about z)
#   Chain tools\ck\v150b\_v150b_chain.bat -> _stage\v150b\exp150b (exterior boot fix / skin bind / glass fix / sanitize).
#   Interior: either v1.49.x or v1.50 may be deployed (SAME accepts both), so v1.50 and v1.50b can go in either order.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v150b_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v150b"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v150b_backup"
OUT = REPO + r"\blender\tools\ck\v150b\_v150b_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp150b"
F = {
     MD + r'\DO328JET_Exterior.gltf': (E + r'\DO328JET_Exterior.gltf', '7491a9a37577c15482a525cee8f93086', '76e8594597ceb1286f34e3bdaec4ac77'),
     MD + r'\DO328JET_Exterior.bin': (E + r'\DO328JET_Exterior.bin', 'bdd861380d26c545789da7ff147df6ab', '8a887f83ab6b5a249af4b4608d1ef7ba'),
     }
SAME = {MD + r"\DO328JET_Interior.gltf": ('78cf9ad3f7eeb94266d19297e3146079', '818204c9760c402b1bdff54e6efe9197'),
        MD + r"\DO328JET_Interior.bin": ('6e2e852e7cb7565c065981d9ab404c25', 'e6a984de700022935cda216db83707a2'),
        MD + r"\DO328JET_Interior_LOD01.gltf": ('0e8a63f48f2775e31ad015fce4c8e0a2', '2d0674b9fed9b943392057ca6edf1c0e'),
        MD + r"\DO328JET_Interior_LOD01.bin": ('5d4efc8f0e6409331bf885ff3679ab53', '0f1347d7184c40b5fea3c2dc8d448dd5'),
        MD + r"\DO328JET_Interior_LOD02.gltf": ('27580778bca09e1f672fd49fcea14123', '54f96ac1f9707ba771e07adce200cb69'),
        MD + r"\DO328JET_Interior_LOD02.bin": ('46384a205c142466a11eaf5373d77af5', 'efe7f63aa8b0e833cddeba84495f1766'),
        MD + r"\DO328JET_Interior_LOD03.gltf": ('97e1f553fcafe3ea6d2cc4e2a64cf336', '7f16ce303cbb69bce37e15f610edca89'),
        MD + r"\DO328JET_Interior_LOD03.bin": ('ca1debfdca57a695561844e8dfc029ac', 'd1640a96b2c24c9cb08d152065758a80'),
        MD + r"\DO328JET_Interior_LOD04.gltf": ('50a39ee792918ca5f2306b4d341c4c0c', 'fda5b6061f0a3befde39f6975333e307'),
        MD + r"\DO328JET_Interior_LOD04.bin": ('9dd2c13333f065fea6f6a9445a3d2111', 'da50c9434c572ef3cbfd54b65cafbf1e'),
        TD + r"\DO328_FUS_NORM.PNG": 'e90610ba0bb97a6518a16e718b89255c', TD + r"\DO328_FUS_ALBD.PNG": '57f2378e8ec7be14dd4ef76db8b176b5',
        TD + r"\DO328_FUS_COMP.PNG": 'e9bf7491f2c31e4a768099350ae13be1',
        MD + r"\DO328JET_Interior.xml": '0241aad1fda5c2cf3a65f6aa0ceede88', MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd',
        AC + r"\systems.cfg": '6cd89174b076cb22add5534ba9a6fe26',
        INS + r"\Fms\Fms.js": 'd44928c31e98889f8478ec2102697237', INS + r"\Systems\SystemsHost.js": 'abb8fd9dbc74ebeb0ba469be48876b4f',
        INS + r"\DU\Pfd.js": 'bda4e0b204993f6ad19b5ff885709dc5', INS + r"\DU\Mfd.js": '63647496165bc67fd30b4ed8aaa03825',
        INS + r"\DU\Eicas.js": '01b7cb4edef2208a6c2c96e7ed679638', INS + r"\DU\DuFont.css": 'ef2ed6c7217ab27001002c8f252740ca'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl: bad.append('the sim is running')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
def ext_guard(gp):
    import numpy as np
    g = json.load(open(gp, encoding='utf-8')); out = []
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
# door1 guard: the flip step node carries the placard materials and door_main starts with it turned 180 deg about local Y
try:
    import numpy as np
    _g = json.load(open(E + r"\DO328JET_Exterior.gltf", encoding='utf-8'))
    _buf = open(os.path.join(E, _g['buffers'][0]['uri']), 'rb').read()
    _ni = [i for i, n in enumerate(_g['nodes']) if n.get('name') == 'DOOR_MainFlipStep_L']
    if len(_ni) != 1: bad.append('flip step node count %d' % len(_ni))
    else:
        _n = _g['nodes'][_ni[0]]; _mats = sorted(_g['materials'][p['material']]['name'] for p in _g['meshes'][_n['mesh']]['primitives'])
        R['flip_mats'] = _mats
        for _need in ('MX_M_PlacardBlack', 'MX_M_PlacardRed', 'MX_M_PlacardWhite'):
            if not any(m.startswith(_need) for m in _mats): bad.append('flip step lacks ' + _need)
        _an = [a for a in _g['animations'] if a.get('name') == 'door_main']; _q0 = None
        for _c in (_an[0]['channels'] if _an else []):
            if _c['target'].get('node') == _ni[0] and _c['target']['path'] == 'rotation':
                _s = _an[0]['samplers'][_c['sampler']]; _a = _g['accessors'][_s['output']]; _bv = _g['bufferViews'][_a['bufferView']]
                _q = np.frombuffer(_buf, np.float32, count=4 * _a['count'], offset=_bv.get('byteOffset', 0) + _a.get('byteOffset', 0)).reshape(-1, 4)
                _q0, _q1 = _q[0].tolist(), _q[-1].tolist()
        if _q0 is None: bad.append('door_main has no flip step rotation channel')
        else:
            R['flip_q_first_last'] = ([round(x, 4) for x in _q0], [round(x, 4) for x in _q1])
            _ang0 = 2 * np.degrees(np.arccos(min(1.0, abs(_q0[3])))); R['flip_stow_deg'] = round(float(_ang0), 2)
            if abs(_ang0 - 180) > 1.0: bad.append('flip step stowed angle %.1f deg (expected 180)' % _ang0)
    _hl = [n for n in _g['nodes'] if n.get('name') == 'HATCH_TypeIII_L']
    _hm = sorted(_g['materials'][p['material']]['name'] for p in _g['meshes'][_hl[0]['mesh']]['primitives']) if _hl and 'mesh' in _hl[0] else []
    R['hatchL_mats'] = _hm
    if not any(m.startswith('MX_M_PSUDark') for m in _hm): bad.append('LH hatch lacks the cover text (MX_M_PSUDark)')
    _ln = [n.get('name') for n in _g['nodes'] if n.get('name', '').startswith('DOOR_MainFlipStepUnder') or n.get('name', '').startswith('DOOR_MainStepRecess') or n.get('name', '').startswith('HATCH_TypeIII_L_CoverText')]
    if _ln: bad.append('door1 children exported as their own nodes: %s' % _ln)
except Exception as _e: bad.append('door1 guard failed: %r' % (_e,))
for p, m in SAME.items():
    _ok = (m,) if isinstance(m, str) else tuple(m)
    if not os.path.exists(p) or md5f(p) not in _ok: bad.append('changed since v1.49.6 / v1.50: ' + os.path.basename(p))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    for d, (s, mn, mb) in F.items():
        shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
