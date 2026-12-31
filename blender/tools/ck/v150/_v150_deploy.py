# DO328JET v1.50 deploy - cabin audit vs the D-CIRJ pano nodes + held interior items (2026-10-29 night; the author asleep - DRY only until "Deploy")
#   cab5_build_r1b.py on main 38b482b3 (v1.49.6) -> D:\do328_work\cab5\cab5_r1b.blend:
#   - CAB_ExitTrimL: LH over-wing exit aft frame - vertical red EXIT strip, 4-step pictograms, EMERGENCY EXIT WEIGHT placard (as the RH
#     forward exit's cpm5 trim, turned 180 deg; position from pano19), conformed to the lining (1.5-2 mm proud, as the RH one on its panel)
#   - CAB_PartitionFwd: outboard edge below the main door's forward corner 4 mm inside the skin (exterior pin-hole, seal fix part 2)
#   - CAB_Frames: stubs at the galley service-door sill lowered under the floor plate
#   Chain tools\ck\v150\_v150_chain.bat -> _stage\v150\exp150 (interior sanitized + unweld); LOD01-04 (cloud run150, sanitized) -> lod150.
#   Exterior / XMLs / cfg / JS unchanged (SAME; the exterior may already be v1.50b - main door flip step).
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v150_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v150"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v150_backup"
OUT = REPO + r"\blender\tools\ck\v150\_v150_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp150"; L = ST + r"\lod150"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', '818204c9760c402b1bdff54e6efe9197', '78cf9ad3f7eeb94266d19297e3146079'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', 'e6a984de700022935cda216db83707a2', '6e2e852e7cb7565c065981d9ab404c25'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', '2d0674b9fed9b943392057ca6edf1c0e', '0e8a63f48f2775e31ad015fce4c8e0a2'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', '0f1347d7184c40b5fea3c2dc8d448dd5', '5d4efc8f0e6409331bf885ff3679ab53'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '54f96ac1f9707ba771e07adce200cb69', '27580778bca09e1f672fd49fcea14123'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', 'efe7f63aa8b0e833cddeba84495f1766', '46384a205c142466a11eaf5373d77af5'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', '7f16ce303cbb69bce37e15f610edca89', '97e1f553fcafe3ea6d2cc4e2a64cf336'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', 'd1640a96b2c24c9cb08d152065758a80', 'ca1debfdca57a695561844e8dfc029ac'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', 'fda5b6061f0a3befde39f6975333e307', '50a39ee792918ca5f2306b4d341c4c0c'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', 'da50c9434c572ef3cbfd54b65cafbf1e', '9dd2c13333f065fea6f6a9445a3d2111'),
     }
SAME = {MD + r"\DO328JET_Exterior.gltf": ('76e8594597ceb1286f34e3bdaec4ac77', '7491a9a37577c15482a525cee8f93086'),   # v1.49.6 or v1.50b
        MD + r"\DO328JET_Exterior.bin": ('8a887f83ab6b5a249af4b4608d1ef7ba', 'bdd861380d26c545789da7ff147df6ab'),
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

for p, m in SAME.items():                     # a value may list several accepted md5s (e.g. the exterior before / after door1)
    _ok = (m,) if isinstance(m, str) else tuple(m)
    if not os.path.exists(p) or md5f(p) not in _ok: bad.append('changed since v1.49.6: ' + os.path.basename(p))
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
