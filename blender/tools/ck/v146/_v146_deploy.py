# DO328JET v1.46 deploy - cockpit lining rebuilt as one (reviews 1-6; the author: "Build and deploy I'll check it out in the sim"):
#   one-piece window moulding r7n, liner recut, stow walls, navy glareshield lip with rounded D ends, windshield seal trim, doc
#   compartment recess / door / frame, AIRFLOW side plates + navy side / top.
#   - Main .blend a46d0eec (v1.45) -> DO328JET_Exterior_v146_new.blend 697f836f (tools\ck\v146\_v146_build.py; swap with _v112_swap.py after)
#   - Interior export D:\do328_work\export\_export_v146 -> gltf_sanitize (188 welded-degenerate tris in 29 prims removed, re-run 0)
#     -> _stage\v146\exp146; LOD01-04 (cloud, from the sanitized interior) sanitized -> _stage\v146\lod146
#   - No cfg / XML change (every Interior.xml NODE_ID / ANIM_NAME present; 1417 nodes / 631 clips as deployed): Build All + restart.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v146_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v146"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v146_backup"
OUT = REPO + r"\blender\tools\ck\v146\_v146_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp146"; L = ST + r"\lod146"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', 'd8aa7014f742e4f73369b4bd2a9e308d', '37c034ebd1ec1d559bc57cca8be7a5ae'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', 'cfb4bedc0cfe7284671c6cf784644c7a', 'cc13fb512e093068ca6d8525b90a23ea'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', 'c5653f57b0b8f4d8929bc94db98afdc4', '2045d5a82980cc44eb19d3f02ba2cd0d'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', '8f3b3db6f59847978204af5af837c450', '35e1918fef4e2ac678506c7f072994e5'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '5b8febf9068deb9d48abf04e15895aae', '7724cc28ee30b00f0970330a62849ba3'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '00a1e061f37a6857a098227ce288d79c', '1a231d3191af40d2b0c939f8ec446f3f'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', 'e95069aa1031a41a6c4a7141b7bf2ac6', 'fd04666a98666c5f091cc05922061f40'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', '631a9036cf66ce16fb5a31197f4866e8', 'ae7c5e9ea99c607409e7b30ed4ac0efa'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '51f4b2cf183bd890c4dc7ab8b4a8cc60', '2a5b8482d428fc068433feee7e1c06cd'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '4919a1b0eb3af324beea807ff4dab86b', '4c7c993fbea6a2c130bdc0bd0aeadd86'),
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.45.1: ' + os.path.basename(p))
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
