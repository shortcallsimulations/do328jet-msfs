# DO328JET v1.46.1 deploy - window frame / side-wall seam, rev G (the author: "You can build and deploy for now it can be a placeholder"):
#   window moulding r7g (kept 1.5 mm off the side wall: no torn seam / camo z-fight; frame plate carried down to the main panel where the
#   light deflector sits), liner add-back, glareshield lip shell re-fitted, stow walls trimmed at |BL| 0.725, navy fill plates behind.
#   - Main .blend 697f836f (v1.46) -> DO328JET_Exterior_v1461_new.blend ef351ac1 (tools\ck\v1461\_v1461_build.py; swap with _v112_swap.py after)
#   - Interior export D:\do328_work\export\_export_v1461 -> gltf_sanitize (188 welded-degenerate tris in 29 prims removed, re-run 0)
#     -> _stage\v1461\exp1461; LOD01-04 (cloud, from the sanitized interior) sanitized -> _stage\v1461\lod1461
#   - No cfg / XML change (static meshes only; 1513 nodes / 623 control clips as v1.46): Build All + restart.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v1461_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v1461"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v1461_backup"
OUT = REPO + r"\blender\tools\ck\v1461\_v1461_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp1461"; L = ST + r"\lod1461"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', 'bd7e0f238ce0bf5ec11f2577fefc26bf', 'd8aa7014f742e4f73369b4bd2a9e308d'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', 'b75c7fca36f1f4415bdb927ca92e3a8c', 'cfb4bedc0cfe7284671c6cf784644c7a'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', '24f1c5b0203dcf67ee3bf5b91ef41ff2', 'c5653f57b0b8f4d8929bc94db98afdc4'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', 'e93c963cb4b3a4a8d43185d02c9e52f7', '8f3b3db6f59847978204af5af837c450'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', 'f78dc93fe23fe0c41d8232273d0c1957', '5b8febf9068deb9d48abf04e15895aae'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '14ffdfe234669fd9c2def5298df4e38f', '00a1e061f37a6857a098227ce288d79c'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', '6fb30fa86884bdd9fd25d14f6b5cab35', 'e95069aa1031a41a6c4a7141b7bf2ac6'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', '2ae8b2435375caac1e4476747c44bcf1', '631a9036cf66ce16fb5a31197f4866e8'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '01b7f4361dc09e0007f24481be513ecc', '51f4b2cf183bd890c4dc7ab8b4a8cc60'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', 'e382fc0bcb490c947b2ebe182df11a94', '4919a1b0eb3af324beea807ff4dab86b'),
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.46: ' + os.path.basename(p))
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
