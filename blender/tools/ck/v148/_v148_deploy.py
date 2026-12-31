# DO328JET v1.48 deploy - exterior door handles v1 (the author 2026-10-29: "Go for the audit fixes and handle nice job"):
#   - Main .blend b94d905b (v1.47) -> D:\do328_work\dh1\dh1_r4_candidate.blend 2871fd12 (tools\ext\dh1\build_handles1.py r4 0667ac48 save
#     mode on a copy of main; swap with _v112_swap.py after).  13 objects changed (doors / hatches + their handles), 2 materials added
#     (M_HandleScrew, M_HandleLens).  Main-door lever pops out 12 deg (was 8) before it turns.
#   - Exterior export D:\do328_work\export\_export_v148c -> gltf_sanitize (887 welded-degenerate tris removed, mostly MLG legs) ->
#     _stage\v148\exp148c.  Interior export identical to v1.47 (not redeployed, LODs unchanged).
#   - tools\ext5\texsets_draft.json: DOOR_MainHandleLever_L / DOOR_MainHandle_L out of the FUSELAGE texture set (own materials).
#   - No cfg / XML change (node + clip names unchanged): Build All + restart.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v148_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v148"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v148_backup"
OUT = REPO + r"\blender\tools\ck\v148\_v148_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp148c"
F = {
     MD + r'\DO328JET_Exterior.gltf': (E + r'\DO328JET_Exterior.gltf', '5fafa58557db1c8586f686e5e1f52700', '6bca1b39dc38d03d5ee2ffdbefb0b4bc'),
     MD + r'\DO328JET_Exterior.bin': (E + r'\DO328JET_Exterior.bin', '77ba64374e2fb3d0449b0ce5a9e8a000', 'be7e08c1bedd57651b985afbc3d91f17'),
     }
SAME = {MD + r"\DO328JET_Interior.bin": '5e1c4a1f896cffdb3d4388177a61ccae',
        MD + r"\DO328JET_Interior.gltf": 'df58d0eb145e91a2ccfe25c9f5094116',
        MD + r"\DO328JET_Interior_LOD01.bin": '4e6e8873b4c2fff08b8fe268c08d7916',
        MD + r"\DO328JET_Interior_LOD01.gltf": 'f6a4c0304316b6d71db1ae2f88661616',
        MD + r"\DO328JET_Interior_LOD02.bin": '53c617205788c50b23ea3d09d3ca61a9',
        MD + r"\DO328JET_Interior_LOD02.gltf": 'ba2bb140e783397bf060e9179ba23025',
        MD + r"\DO328JET_Interior_LOD03.bin": '2494e6b7b2081585e60bb9679edb3d90',
        MD + r"\DO328JET_Interior_LOD03.gltf": 'cc0e0a520bf9aeba3dcd2b04d66aa525',
        MD + r"\DO328JET_Interior_LOD04.bin": '3df7b2bcb98185f75531d6a168404668',
        MD + r"\DO328JET_Interior_LOD04.gltf": '337c448808d8089255a0d1568a374f69',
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
