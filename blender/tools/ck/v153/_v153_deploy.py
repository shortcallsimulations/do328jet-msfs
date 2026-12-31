# DO328JET v1.53 deploy - squawk fixes after the author's first v1.52 sim look (the author: "Deploy" 2026-11-11, sheet v153_squawk_fixes_r1.jpg)
#   main 99202335 -> v153 (tools\ck\v153 chain a..g + v153_finish.py):
#   a  sw5 r4 boolean cap faces removed (stow walls / moulding; striped artefact outside the nose, dark slot)
#   b  CKPT_WinBacking_L/R behind the side-window surrounds (skin showing through the header gaps)
#   c2 hyd / O2 / LP-air door jambs 1 mm into the bay (door-seam z-fighting)   [EXTERIOR]
#   d2/f2 window moulding off the cockpit glass (frame-edge speckle)
#   g  navy glareshield end faces rebuilt as one surface (seam line)
#   Chain tools\ck\v153\_v153_chain.bat -> _stage\v153\exp153; LOD01-04 cloud run153.sh -> lod153_raw -> gltf_sanitize -> lod153.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v153_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v153"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v153_backup"
OUT = REPO + r"\blender\tools\ck\v153\_v153_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp153"; L = ST + r"\lod153"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', '1677862c03c77ba058daba62183761e4', '1ab0ec326e0fa4aa175c0b938abd2724'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', '443d5a489ad68b2c3f54d00adf23eb61', 'f2861b1e932e9b4551eb390cf2df54a8'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', 'bedd2535ec95316781af07aca33d3194', 'c85d0318b6ea401c394b13b72344107f'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', 'de37d205b69ab5b3b2b7bcfc2533e43a', '512d1e561ad7c1f94c28b8978eff18ea'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '6f46c453189872c14feaae2a8b354c29', '2b258702f0297d27653a1d849547ac9e'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '032a563705313b127073ad9543635066', 'f785a93da9c2e3e40a072672bc239069'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', '1bc6dd728601c11c0aac24fc92501bcf', '5f9066271689f83f49e7a59fe937ab3f'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', '4499ecd56aade0519310c0d5765226f9', 'b30fbba6852ab20976f19e8bd9a8dac2'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '56f43ceb174521afb4a5eb4f8b6ffe6b', 'b9003cd5ece5a3cb04e9eb7e9ce21d78'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '53ac919d36464d6d66cef49b58e142e6', '1a81a94ceda363d6122fd32b56178bd2'),
     MD + r'\DO328JET_Exterior.gltf': (E + r'\DO328JET_Exterior.gltf', '34c856c096212a599c543ee69fa505cc', '755cf46eaf667646ab292e19b0db7748'),
     MD + r'\DO328JET_Exterior.bin': (E + r'\DO328JET_Exterior.bin', '8f8c50f54eb75387ca300626ef9bd5b1', 'eea63e6aa0b66cb54c20982cb356b46d'),
     }
SAME = {TD + r"\DO328_CAB_PICTO_ALBD.PNG": 'f37b00f1ef7c483f32235fc3073aebdb', TD + r"\DO328_EXIT_PL_ALBD.PNG": 'bf277e4b763cc204a916e68e4b67b99f',
        TD + r"\DO328_CAB_PICTO_ALBD.PNG.xml": 'a07e77538e59951da9031d2ac3d34b2c', TD + r"\DO328_EXIT_PL_ALBD.PNG.xml": 'a07e77538e59951da9031d2ac3d34b2c',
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
# interior names guard: same node / animation names as the deployed v1.51b interior (v1.52 changes geometry only); textures as v1.51
def names(gp):
    g = json.load(open(gp, encoding='utf-8'))
    return g, sorted(n.get('name', '') for n in g['nodes']), sorted(a.get('name', '') for a in g.get('animations', []))
try:
    _gn, _nn, _an = names(E + r"\DO328JET_Interior.gltf"); _go, _no, _ao = names(MD + r"\DO328JET_Interior.gltf")
    R['int_nodes'] = (len(_no), len(_nn)); R['int_anims'] = (len(_ao), len(_an))
    if _nn != _no: bad.append('interior node names differ from the deployed interior: +%s -%s' % (sorted(set(_nn) - set(_no))[:8], sorted(set(_no) - set(_nn))[:8]))
    if _an != _ao: bad.append('interior animation names differ from the deployed interior')
    _uo = sorted(i.get('uri', '') for i in _go.get('images', [])); _un = sorted(i.get('uri', '') for i in _gn.get('images', []))
    if _uo != _un: bad.append('interior texture uris differ: +%s -%s' % (sorted(set(_un) - set(_uo)), sorted(set(_uo) - set(_un))))
    _anim00 = set(_an)
except Exception as _e: bad.append('interior names guard failed: %r' % (_e,)); _anim00 = set()
# LOD guard (v1.00l): own .bin, no emissive LOD materials, LOD01 clips are LOD00 clips, LOD01 keeps the moving parts' clips
try:
    R['lods'] = {}
    for _k in ('01', '02', '03', '04'):
        _p = L + r"\DO328JET_Interior_LOD%s.gltf" % _k; _g = json.load(open(_p, encoding='utf-8'))
        _uris = [b.get('uri') for b in _g['buffers']]
        if _uris != ['DO328JET_Interior_LOD%s.bin' % _k]: bad.append('LOD%s buffer uris %s' % (_k, _uris))
        _em = [m.get('name') for m in _g['materials'] if any(m.get('emissiveFactor', [0, 0, 0])) or 'ASOBO_material_emissive' in m.get('extensions', {})]
        if _em: bad.append('LOD%s emissive materials %s' % (_k, _em[:5]))
        _cl = set(a.get('name', '') for a in _g.get('animations', []))
        if not _cl <= _anim00: bad.append('LOD%s clips not in LOD00: %s' % (_k, sorted(_cl - _anim00)[:8]))
        _nv = sum(_g['accessors'][p['attributes']['POSITION']]['count'] for m in _g['meshes'] for p in m['primitives'])
        R['lods'][_k] = {'verts': _nv, 'clips': len(_cl), 'mats': len(_g['materials'])}
    if R['lods']['01']['clips'] < 30: bad.append('LOD01 lost clips (%d)' % R['lods']['01']['clips'])
except Exception as _e: bad.append('LOD guard failed: %r' % (_e,))
# texture guard (v1.51): the pictogram / placard materials still export as baseColor textures ../texture/<PNG> with TEXCOORD_0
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
except Exception as _e: bad.append('texture guard failed: %r' % (_e,))

# ---- exterior guards (v1.49 / v1.50b / v1.51, unchanged) ----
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
try:
    _p, _r = tex_guard(E + r"\DO328JET_Exterior.gltf", (('M_ExitPlacards', 'DO328_EXIT_PL_ALBD.PNG'),))
    bad += _p; R['tex_ext'] = _r
except Exception as _e: bad.append('exterior texture guard failed: %r' % (_e,))
# exterior names guard: same node / clip names and texture uris as the deployed exterior (v1.53 changes the door jambs' geometry only)
try:
    _gn, _nn, _an = names(E + r"\DO328JET_Exterior.gltf"); _go, _no, _ao = names(MD + r"\DO328JET_Exterior.gltf")
    R['ext_nodes'] = (len(_no), len(_nn)); R['ext_anims'] = (len(_ao), len(_an))
    if _nn != _no: bad.append('exterior node names differ: +%s -%s' % (sorted(set(_nn) - set(_no))[:8], sorted(set(_no) - set(_nn))[:8]))
    if _an != _ao: bad.append('exterior animation names differ')
    if sorted(i.get('uri', '') for i in _go.get('images', [])) != sorted(i.get('uri', '') for i in _gn.get('images', [])): bad.append('exterior texture uris differ')
except Exception as _e: bad.append('exterior names guard failed: %r' % (_e,))
# door1 guard (v1.50b, unchanged): flip step placard materials + stowed 180 deg; both hatch nodes carry the placard texture, no CoverText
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
        _an2 = [a for a in _g['animations'] if a.get('name') == 'door_main']; _q0 = None
        for _c in (_an2[0]['channels'] if _an2 else []):
            if _c['target'].get('node') == _ni[0] and _c['target']['path'] == 'rotation':
                _s = _an2[0]['samplers'][_c['sampler']]; _a = _g['accessors'][_s['output']]; _bv = _g['bufferViews'][_a['bufferView']]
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.52: ' + os.path.basename(p))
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
