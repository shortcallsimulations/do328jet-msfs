# DO328JET v1.43 deploy - group 2 squawks (2026-10-28): window lining + A-posts + windshield header + centre post + windshield sill rebuilt as
#   ONE smooth moulding (CKPT_WinMould), ceiling liner cleaned under it, forward sill vents dropped, doc alcove duplicate wall, stow door r2
#   (uniform seam) + clip realigned, panel-wing gap strip, footwell side plate behind the AIRFLOW knob / hand mic.  the author: "Build and deploy".
#   - Main .blend 0f0492ad (v1.42) -> DO328JET_Exterior_v143_new.blend (tools\ck\v143\_v143_build.py; swap with _v112_swap.py after)
#   - Interior export D:\do328_work\export\_export_v143 (-> _stage\v143\exp143); LOD01-04 (cloud) -> _stage\v143\lod143
#   - No cfg / XML change: Build All + reload the aircraft.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v143_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v143"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v143_backup"
OUT = REPO + r"\blender\tools\ck\v143\_v143_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp143"; L = ST + r"\lod143"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', '075576591b507d9c8cb36c3c1369b21e', 'a7b252f447034aee6c5cb3ca156e2f45'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', '59d2a1c96433a35063d9463d580a71b8', 'd6a613716281f37caace61f3e9224289'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', '6c21699ab0477d4ccd71016ea8c955db', '9c23268c03b2a877deb1f59f57b01aa0'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', 'abb97d0c5f048f0d50a1ca0c55e3252b', '976d062c11e816c92aabff9d258dc70f'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', 'f20c7b88831a5c3a367c14e21e73d501', '2ec85f6337a5eb06d2ba07c5daa8e118'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '667d58071d03d4c1f993b7e6fb48b1ba', '4804b2df9a412937f97e509f119b6181'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', '11b5b6d38ee8f94944ebddf219067024', 'e8082c7e1d1385227ccb723a5de8c827'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', '78a2420dba6d7d89979c1c0477078432', '6371964829c3bc735615c18a645c3f47'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', 'b847d10a1f73d2a7e4bcfbc2d97014fa', '5f20d3bacfe1df85e9aa0cd425bff7db'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '5f7e3bfeee061750dc38a9edd3a89fd8', '9beece0d8c2cd1487fc57cfdd59fee46'),
     }
SAME = {MD + r"\DO328JET_Exterior.gltf": '6bca1b39dc38d03d5ee2ffdbefb0b4bc', MD + r"\DO328JET_Exterior.bin": 'be7e08c1bedd57651b985afbc3d91f17',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        AC + r"\systems.cfg": '6cd89174b076cb22add5534ba9a6fe26',
        INS + r"\Fms\Fms.js": 'd44928c31e98889f8478ec2102697237', INS + r"\Systems\SystemsHost.js": 'abb8fd9dbc74ebeb0ba469be48876b4f',
        INS + r"\DU\Pfd.js": '8323f12378a317b5453459ac9ee69b65', INS + r"\DU\Mfd.js": '1bfaf2dd20239d8b38142af6612fd6ff',
        INS + r"\DU\Eicas.js": '8c118cd7f876d37aca4b04868cc61525'}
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.42: ' + os.path.basename(p))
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
