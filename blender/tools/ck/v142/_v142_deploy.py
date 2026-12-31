# DO328JET v1.42 deploy - group 1 squawks (2026-10-28): LDG EMG pocket lowered 56 mm onto the pedestal (squawk 1), side CB panels r10
#   (slim 11.5 mm bezel tucked into the wall, 6x9 breakers angled down, traced from TMJ Fig. 5), eye reference indicator r2 (blue-white-blue
#   balls on a shelf, white in front).  the author 2026-10-28: "Ship them now".
#   - Main .blend 302b49d9 (v1.41) -> DO328JET_Exterior_v142_new.blend (tools\ck\v142\_v142_build.py; swap with _v112_swap.py after)
#   - Interior export D:\do328_work\export\_export_v142 (-> _stage\v142\exp142); LOD01-04 (cloud) -> _stage\v142\lod142
#   - No cfg / XML change: Build All + reload the aircraft.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v142_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v142"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v142_backup"
OUT = REPO + r"\blender\tools\ck\v142\_v142_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp142"; L = ST + r"\lod142"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', 'a7b252f447034aee6c5cb3ca156e2f45', 'e5c2c78fb71d082645f197f5164d2615'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', 'd6a613716281f37caace61f3e9224289', 'a76ef49aceabab11d3d72ae0e0c09edd'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', '9c23268c03b2a877deb1f59f57b01aa0', '87de2dbfb54bf1aa29b5ccb6037d4468'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', '976d062c11e816c92aabff9d258dc70f', 'ef7a558a31096ed86c6c848727241170'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '2ec85f6337a5eb06d2ba07c5daa8e118', 'c5bd10824b06dd2b993c39082b701d41'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', '4804b2df9a412937f97e509f119b6181', 'f81d3c48c41a80ecc243cb4cd9095993'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', 'e8082c7e1d1385227ccb723a5de8c827', '6f586802b479db08094032b9a2573818'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', '6371964829c3bc735615c18a645c3f47', '0165319ed74409db2b11012619909a97'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '5f20d3bacfe1df85e9aa0cd425bff7db', 'dbee339bdc0f620dabe9fccb7c051f67'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '9beece0d8c2cd1487fc57cfdd59fee46', 'e0c90436403943dcde94c01c629d767b'),
     }
SAME = {MD + r"\DO328JET_Exterior.gltf": '6bca1b39dc38d03d5ee2ffdbefb0b4bc', MD + r"\DO328JET_Exterior.bin": 'be7e08c1bedd57651b985afbc3d91f17',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        AC + r"\systems.cfg": '6cd89174b076cb22add5534ba9a6fe26',
        INS + r"\Fms\Fms.js": 'd44928c31e98889f8478ec2102697237', INS + r"\Systems\SystemsHost.js": 'abb8fd9dbc74ebeb0ba469be48876b4f'}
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.41: ' + os.path.basename(p))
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
