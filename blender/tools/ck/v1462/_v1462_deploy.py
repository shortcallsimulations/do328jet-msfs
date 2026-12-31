# DO328JET v1.46.2 deploy - pedestal flood light 2LA006672-00 rev C (the author: "Build and deploy nice job"):
#   unit recessed in a black pocket (lens head's knob-side edge flush with the overhead), knob centred on the datasheet collar, OFF label,
#   navy faceplate + screws, wedge lens head (15.5 deg beam), OH_Console back plate opened behind the pocket.
#   - Main .blend ef351ac1 (v1.46.1) -> DO328JET_Exterior_v1462_new.blend 60d2d17e (tools\ck\v1462\_v1462_build.py; swap with _v112_swap.py after)
#   - Interior export D:\do328_work\export\_export_v1462 -> gltf_sanitize (188 pre-existing welded-degenerate tris / 30 prims removed, re-run 0)
#     -> _stage\v1462\exp1462; LOD01-04 (cloud, from the sanitized interior) sanitized -> _stage\v1462\lod1462
#   - No cfg / XML change (node names / clips unchanged: 1513 nodes / 623 control clips as v1.46.1): Build All + restart.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v1462_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v1462"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v1462_backup"
OUT = REPO + r"\blender\tools\ck\v1462\_v1462_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp1462"; L = ST + r"\lod1462"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', 'ed45069969101ea22412807139f09221', 'bd7e0f238ce0bf5ec11f2577fefc26bf'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', 'f465d6b10c7375d742624758fe423572', 'b75c7fca36f1f4415bdb927ca92e3a8c'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', '0593753d7cfc757ab0fa0b6ea8bddc60', '24f1c5b0203dcf67ee3bf5b91ef41ff2'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', 'f78269dc1fe4019e5b2306acf0436c84', 'e93c963cb4b3a4a8d43185d02c9e52f7'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '027fd9f55ae3de8e4e3be5618525cf8c', 'f78dc93fe23fe0c41d8232273d0c1957'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '475dd42a5b6215fe2fbe51bd59ab259d', '14ffdfe234669fd9c2def5298df4e38f'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', '9c6780ed1acbef141498b4e892ad2300', '6fb30fa86884bdd9fd25d14f6b5cab35'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', 'b53c2112d98d35a013bcc6cfba1a839d', '2ae8b2435375caac1e4476747c44bcf1'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '892771a67b5ba565809e101888f915c6', '01b7f4361dc09e0007f24481be513ecc'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', 'dbbaffbc2ee19c752bd8eedd96fd9ee3', 'e382fc0bcb490c947b2ebe182df11a94'),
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.46.1: ' + os.path.basename(p))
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
