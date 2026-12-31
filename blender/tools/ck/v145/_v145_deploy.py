# DO328JET v1.45 deploy - floor pass (D-CIRJ cockpit + entrance panos, two-view triangulation): cockpit walkway WL 1.76 -> 1.71, step up to
#   the raised floor moved aft to STA 4.303 with two stowage doors (crash axe / extinguisher / smoke hood placards) + metal nosing, raised
#   floor extended over the gap, door threshold flush (1.716), cockpit door bottom +3 cm.  the author: "Go ahead and build the floor fix".
#   - Main .blend 028f4ca8 (v1.43) -> DO328JET_Exterior_v145_new.blend (tools\ck\v145\_v145_build.py; swap with _v112_swap.py after)
#   - Interior export D:\do328_work\export\_export_v145 (-> _stage\v145\exp145); LOD01-04 (cloud) -> _stage\v145\lod145
#   - No cfg / XML change: Build All + reload the aircraft.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v145_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v145"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v145_backup"
OUT = REPO + r"\blender\tools\ck\v145\_v145_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp145"; L = ST + r"\lod145"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', '67fedfacd4a43d527630bb781f343b69', '075576591b507d9c8cb36c3c1369b21e'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', '7c329faf39d15da148f8f8621c3d090e', '59d2a1c96433a35063d9463d580a71b8'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', '94a255f2f57b9b216cbe0a58786ee53b', '6c21699ab0477d4ccd71016ea8c955db'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', '6a61d5cabbda80d8c28fe6e41bf74a2d', 'abb97d0c5f048f0d50a1ca0c55e3252b'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '7724cc28ee30b00f0970330a62849ba3', 'f20c7b88831a5c3a367c14e21e73d501'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '1a231d3191af40d2b0c939f8ec446f3f', '667d58071d03d4c1f993b7e6fb48b1ba'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', 'fd04666a98666c5f091cc05922061f40', '11b5b6d38ee8f94944ebddf219067024'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', 'ae7c5e9ea99c607409e7b30ed4ac0efa', '78a2420dba6d7d89979c1c0477078432'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '2a5b8482d428fc068433feee7e1c06cd', 'b847d10a1f73d2a7e4bcfbc2d97014fa'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '4c7c993fbea6a2c130bdc0bd0aeadd86', '5f7e3bfeee061750dc38a9edd3a89fd8'),
     }
SAME = {MD + r"\DO328JET_Exterior.gltf": '6bca1b39dc38d03d5ee2ffdbefb0b4bc', MD + r"\DO328JET_Exterior.bin": 'be7e08c1bedd57651b985afbc3d91f17',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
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
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.44: ' + os.path.basename(p))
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
