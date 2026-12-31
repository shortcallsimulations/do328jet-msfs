# DO328JET v1.47 deploy - crew seats v4 r8 + observer seat v4 (the author 2026-10-29: "Much better, after the other tasks are done you can build
#   and deploy the seats. Nice job."):
#   - Main .blend 60d2d17e (v1.46.2) -> D:\do328_work\seat4\seats_v4_r8_candidate.blend b94d905b (tools\ck\seat4\build_crewseat4.py
#     0d426cff save mode; swap with _v112_swap.py after).  8 objects changed (CKPT_Seat_L/R, CKPT_SeatArm_*, CKPT_Observer*), 4 materials added.
#   - Exporter msfs_export.py 1eb93314 -> 5975e4ba (anim_kind RXS for the armrests: rotate about X, then slide along X).
#   - Interior export D:\do328_work\export\_export_v147 -> gltf_sanitize -> _stage\v147\exp147; LOD01-04 (cloud) sanitized -> _stage\v147\lod147.
#   - No cfg / XML change (node names / clip names unchanged): Build All + restart.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v147_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v147"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v147_backup"
OUT = REPO + r"\blender\tools\ck\v147\_v147_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp147"; L = ST + r"\lod147"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', 'df58d0eb145e91a2ccfe25c9f5094116', 'ed45069969101ea22412807139f09221'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', '5e1c4a1f896cffdb3d4388177a61ccae', 'f465d6b10c7375d742624758fe423572'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', 'f6a4c0304316b6d71db1ae2f88661616', '0593753d7cfc757ab0fa0b6ea8bddc60'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', '4e6e8873b4c2fff08b8fe268c08d7916', 'f78269dc1fe4019e5b2306acf0436c84'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', 'ba2bb140e783397bf060e9179ba23025', '027fd9f55ae3de8e4e3be5618525cf8c'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '53c617205788c50b23ea3d09d3ca61a9', '475dd42a5b6215fe2fbe51bd59ab259d'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', 'cc0e0a520bf9aeba3dcd2b04d66aa525', '9c6780ed1acbef141498b4e892ad2300'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', '2494e6b7b2081585e60bb9679edb3d90', 'b53c2112d98d35a013bcc6cfba1a839d'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '337c448808d8089255a0d1568a374f69', '892771a67b5ba565809e101888f915c6'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '3df7b2bcb98185f75531d6a168404668', 'dbbaffbc2ee19c752bd8eedd96fd9ee3'),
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.46.2: ' + os.path.basename(p))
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
