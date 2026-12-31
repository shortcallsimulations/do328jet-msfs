# DO328JET v1.52 deploy - main panel in three parts (panel3 r4) + glareshield coaming flat sections r6 + forward side wall / sill band (sw5 r4)
#   the author: "Deploy" 2026-11-11 after the sw5 r4 review sheet.  Main 69360797 -> 99202335 (tools\ck\sw5\sw5_finish.py + tools\ck\v112\_v112_swap.py,
#   backup D:\do328_work\deploy_backups\_main_pre_v152).  Chain tools\ck\v152\_v152_chain.bat -> _stage\v152\exp152 (interior sanitize + unweld);
#   LOD01-04 cloud run152.sh (cfg\lod, skip list tools\ck\lod\xml_vis_emis.json) -> _stage\v152\lod152_raw -> gltf_sanitize -> lod152.
#   Exterior: the v1.52 export is the deployed v1.51b exterior (bin byte-identical; gltf differs only in the order of the de-icing boot helper
#   nodes, all nodes / animations / skins identical by name) -> NOT deployed, checked in SAME.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v152_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v152"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v152_backup"
OUT = REPO + r"\blender\tools\ck\v152\_v152_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp152"; L = ST + r"\lod152"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', '1ab0ec326e0fa4aa175c0b938abd2724', '291d9bac69091cfe1e0806ca5486fdf7'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', 'f2861b1e932e9b4551eb390cf2df54a8', '4f9a639a9af0b4018df3618a631a6f17'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', 'c85d0318b6ea401c394b13b72344107f', '4b4bbd849a1508f3ea627bb69bbef954'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', '512d1e561ad7c1f94c28b8978eff18ea', '75d6773a52a79a0fc6054efbe3a1d6b4'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '2b258702f0297d27653a1d849547ac9e', '19483959d0a7487c87db1af2ed055a71'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', 'f785a93da9c2e3e40a072672bc239069', '5dcb77ee4ca9c15fa418f98a59487134'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', '5f9066271689f83f49e7a59fe937ab3f', 'd36bd1aee7fcbb51bae7f1eece8e0bfa'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', 'b30fbba6852ab20976f19e8bd9a8dac2', 'd17e2e1aea11e628cfecbf0b75121dad'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', 'b9003cd5ece5a3cb04e9eb7e9ce21d78', '0838ab5b63dc16a5d3a6927f5b966dda'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '1a81a94ceda363d6122fd32b56178bd2', '7a3b1a755a1783bde07c6aa53993bab2'),
     }
SAME = {MD + r"\DO328JET_Exterior.gltf": '755cf46eaf667646ab292e19b0db7748', MD + r"\DO328JET_Exterior.bin": 'eea63e6aa0b66cb54c20982cb356b46d',
        TD + r"\DO328_CAB_PICTO_ALBD.PNG": 'f37b00f1ef7c483f32235fc3073aebdb', TD + r"\DO328_EXIT_PL_ALBD.PNG": 'bf277e4b763cc204a916e68e4b67b99f',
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
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.51b: ' + os.path.basename(p))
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
