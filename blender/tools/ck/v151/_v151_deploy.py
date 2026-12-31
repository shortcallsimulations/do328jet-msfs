# DO328JET v1.51 deploy - approved proposals on main 601dd258 (v1.50 + v1.50b); the author: "Deploy" (2026-10-30)
#   picto r1  - CAB_PictoStrips: emergency-equipment pictograms (PBE / first aid / extinguisher / flashlight / arrow), texture
#               DO328_CAB_PICTO_ALBD.PNG (M_CabPicto) - aft galley corner at the aisle + FA seat top housing
#   exitpl r1 - both Type III exits: EXIT strip, 4-step pictograms, weight placard and the handle-cover placard as one texture
#               DO328_EXIT_PL_ALBD.PNG (M_ExitPlacards) instead of the cpm5 mesh lettering; HATCH_TypeIII_L/R_CoverText removed
#   binfwd r2 - CAB_BinFwd_R / CAB_BinFwdDetail_R: RH bin carried forward to the partition, inboard side angled; RH hatch lift 29 -> 16 mm
#   binfwd r3 - CAB_PartitionFwdTrim: dark box 88.5 mm lower, trim strip clamped 6 mm under the bin
#   Chain tools\ck\v151\_v151_chain.bat -> _stage\v151\exp151; LOD01-04 (cloud run151, sanitized) -> lod151.
#   NOT included: panel3 r2 (side wall hidden = working state until the side framing is rebuilt).
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v151_backup (new texture files have no backup;
# rolling back = restore the backup and delete the two PNGs + .PNG.xml).
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v151"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v151_backup"
OUT = REPO + r"\blender\tools\ck\v151\_v151_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp151"; L = ST + r"\lod151"; TX = REPO + r"\blender\tex"; CKD = REPO + r"\blender\tools\ck\v151"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', '291d9bac69091cfe1e0806ca5486fdf7', '818204c9760c402b1bdff54e6efe9197'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', '4f9a639a9af0b4018df3618a631a6f17', 'e6a984de700022935cda216db83707a2'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', '4b4bbd849a1508f3ea627bb69bbef954', '2d0674b9fed9b943392057ca6edf1c0e'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', '75d6773a52a79a0fc6054efbe3a1d6b4', '0f1347d7184c40b5fea3c2dc8d448dd5'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '19483959d0a7487c87db1af2ed055a71', '54f96ac1f9707ba771e07adce200cb69'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '5dcb77ee4ca9c15fa418f98a59487134', 'efe7f63aa8b0e833cddeba84495f1766'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', 'd36bd1aee7fcbb51bae7f1eece8e0bfa', '7f16ce303cbb69bce37e15f610edca89'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', 'd17e2e1aea11e628cfecbf0b75121dad', 'd1640a96b2c24c9cb08d152065758a80'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '0838ab5b63dc16a5d3a6927f5b966dda', 'fda5b6061f0a3befde39f6975333e307'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '7a3b1a755a1783bde07c6aa53993bab2', 'da50c9434c572ef3cbfd54b65cafbf1e'),
     MD + r'\DO328JET_Exterior.gltf': (E + r'\DO328JET_Exterior.gltf', '6366f4a4833b8c645ef34ca513837f14', '7491a9a37577c15482a525cee8f93086'),
     MD + r'\DO328JET_Exterior.bin': (E + r'\DO328JET_Exterior.bin', '56bc7ac374fc2031e3d7ce42cc4bc626', 'bdd861380d26c545789da7ff147df6ab'),
     TD + r'\DO328_CAB_PICTO_ALBD.PNG': (TX + r'\DO328_CAB_PICTO_ALBD.PNG', 'f37b00f1ef7c483f32235fc3073aebdb', None),
     TD + r'\DO328_CAB_PICTO_ALBD.PNG.xml': (CKD + r'\DO328_CAB_PICTO_ALBD.PNG.xml', 'a07e77538e59951da9031d2ac3d34b2c', None),
     TD + r'\DO328_EXIT_PL_ALBD.PNG': (TX + r'\DO328_EXIT_PL_ALBD.PNG', 'bf277e4b763cc204a916e68e4b67b99f', None),
     TD + r'\DO328_EXIT_PL_ALBD.PNG.xml': (CKD + r'\DO328_EXIT_PL_ALBD.PNG.xml', 'a07e77538e59951da9031d2ac3d34b2c', None),
     }
SAME = {TD + r"\DO328_FUS_NORM.PNG": 'e90610ba0bb97a6518a16e718b89255c', TD + r"\DO328_FUS_ALBD.PNG": '57f2378e8ec7be14dd4ef76db8b176b5',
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
    if hd != mb: bad.append('base ' + os.path.basename(d) + (' (should not exist yet)' if mb is None else ''))
# lining guard (v1.49): the two side-wall lining primitives must be triangle soup (unweld.py)
try:
    _g = json.load(open(E + r"\DO328JET_Interior.gltf", encoding='utf-8')); _rows = []
    for _m in _g['meshes']:
        if _m.get('name') not in ('misc_00', 'misc_02'): continue
        for _p in _m['primitives']:
            if _g['materials'][_p['material']]['name'] != 'MX_M_CkLiner': continue
            _ni = _g['accessors'][_p['indices']]['count']; _nv = _g['accessors'][_p['attributes']['POSITION']]['count']
            if _ni >= 15000: _rows.append((_m['name'], _ni // 3, _nv, _nv == _ni))
    R['lining'] = _rows
    if len(_rows) != 2 or not all(r[3] for r in _rows): bad.append('lining primitives not unwelded (run tools\\ck\\lin1\\unweld.py): %s' % (_rows,))
except Exception as _e: bad.append('lining guard failed: %r' % (_e,))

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
# texture guard: the two new tex_base materials export as baseColor textures ../texture/<PNG> with TEXCOORD_0
def tex_guard(gp, want):
    g = json.load(open(gp, encoding='utf-8')); out = []; rep = {}
    for mname, png in want:
        ms = [i for i, m in enumerate(g['materials']) if m.get('name', '').startswith('MX_' + mname)]
        if not ms: out.append('%s: no %s material' % (os.path.basename(gp), mname)); continue
        uris = set(); prims = 0
        for i in ms:
            bt = g['materials'][i].get('pbrMetallicRoughness', {}).get('baseColorTexture')
            if bt is None: out.append('%s: %s has no baseColorTexture' % (os.path.basename(gp), g['materials'][i]['name'])); continue
            uris.add(g['images'][g['textures'][bt['index']]['source']].get('uri'))
        for me in g['meshes']:
            for p in me['primitives']:
                if p.get('material') in ms:
                    prims += 1
                    if 'TEXCOORD_0' not in p['attributes']: out.append('%s: %s primitive without TEXCOORD_0' % (os.path.basename(gp), mname))
        rep[mname] = {'uris': sorted(u or '' for u in uris), 'prims': prims}
        if uris != {'../texture/' + png}: out.append('%s: %s texture uri %s' % (os.path.basename(gp), mname, sorted(u or '' for u in uris)))
        if prims == 0: out.append('%s: %s used by no primitive' % (os.path.basename(gp), mname))
    return out, rep
try:
    _p, _r = tex_guard(E + r"\DO328JET_Interior.gltf", (('M_CabPicto', 'DO328_CAB_PICTO_ALBD.PNG'), ('M_ExitPlacards', 'DO328_EXIT_PL_ALBD.PNG')))
    bad += _p; R['tex_int'] = _r
    _p, _r = tex_guard(E + r"\DO328JET_Exterior.gltf", (('M_ExitPlacards', 'DO328_EXIT_PL_ALBD.PNG'),))
    bad += _p; R['tex_ext'] = _r
except Exception as _e: bad.append('texture guard failed: %r' % (_e,))
# door1 guard (v1.50b, unchanged): flip step placard materials + stowed 180 deg; exitpl: both hatch nodes carry the placard texture, no CoverText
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
                _q0 = _q[0].tolist()
        if _q0 is None: bad.append('door_main has no flip step rotation channel')
        else:
            _ang0 = 2 * np.degrees(np.arccos(min(1.0, abs(_q0[3])))); R['flip_stow_deg'] = round(float(_ang0), 2)
            if abs(_ang0 - 180) > 1.0: bad.append('flip step stowed angle %.1f deg (expected 180)' % _ang0)
    for _s in ('L', 'R'):
        _hn = [n for n in _g['nodes'] if n.get('name') == 'HATCH_TypeIII_' + _s]
        _hm = sorted(_g['materials'][p['material']]['name'] for p in _g['meshes'][_hn[0]['mesh']]['primitives']) if _hn and 'mesh' in _hn[0] else []
        R['hatch%s_mats' % _s] = _hm
        if not any(m.startswith('MX_M_ExitPlacards') for m in _hm): bad.append('hatch %s lacks MX_M_ExitPlacards (cover placard)' % _s)
    _ln = [n.get('name') for n in _g['nodes'] if n.get('name', '').startswith(('DOOR_MainFlipStepUnder', 'DOOR_MainStepRecess', 'HATCH_TypeIII_L_CoverText', 'HATCH_TypeIII_R_CoverText'))]
    if _ln: bad.append('children exported as their own nodes / CoverText still there: %s' % _ln)
except Exception as _e: bad.append('door1 / hatch guard failed: %r' % (_e,))
for p, m in SAME.items():
    _ok = (m,) if isinstance(m, str) else tuple(m)
    if not os.path.exists(p) or md5f(p) not in _ok: bad.append('changed since v1.50: ' + os.path.basename(p))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        if mb is None: continue
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    json.dump({'new_files': [d for d, (s, mn, mb) in F.items() if mb is None]}, open(os.path.join(BK, '_new_files.json'), 'w'), indent=1)
    for d, (s, mn, mb) in F.items():
        shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
