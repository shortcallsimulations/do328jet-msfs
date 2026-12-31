# DO328JET v1.41 deploy - rack r1 (racks to the pano, walkway widened, observer seat moved), overhead box sides widened 27 mm + trim r2f
#   (straight roll ending on the rack fronts), visor rail cut at the rack fronts, visor clip r2 (0 = parked aft at the side window -> 100 = over
#   the windshield, one slide along the rail).  the author 2026-10-27: racks "move as necessary", "Widen overhead sides", "Park aft like the pano".
#   - Main .blend ac35b7cd (v1.40) -> DO328JET_Exterior_v141_new.blend (tools\ck\v141\_v141_build.py; swap with _v112_swap.py after)
#   - Interior export D:\do328_work\export\_export_v141 (-> _stage\v141\exp141); LOD01-04 (cloud) -> _stage\v141\lod141
#   - No cfg / XML change: Build All + reload the aircraft.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v141_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v141"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v141_backup"
OUT = REPO + r"\blender\tools\ck\v141\_v141_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp141"; L = ST + r"\lod141"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', 'e5c2c78fb71d082645f197f5164d2615', '2506153ab23064da54e4e650c86c4cb5'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', 'a76ef49aceabab11d3d72ae0e0c09edd', '18a974cd680a720a86f549c739afb450'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', '87de2dbfb54bf1aa29b5ccb6037d4468', 'ff91553bd6add1f9e3404d58d2aac993'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', 'ef7a558a31096ed86c6c848727241170', 'abcccb5e6cf8d0d31ca434e185b313b1'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', 'c5bd10824b06dd2b993c39082b701d41', '4c5627ca1787ff4bf9e99a87a5e86edf'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', 'f81d3c48c41a80ecc243cb4cd9095993', 'b169ec3eb54c8d9c90161fd680579c09'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', '6f586802b479db08094032b9a2573818', 'a8e53d6059659f859e56c08314f3a0d1'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', '0165319ed74409db2b11012619909a97', '94a0c40f4d8e9752e4c5cbb83f3748b8'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', 'dbee339bdc0f620dabe9fccb7c051f67', '73b82cbb54e59e5420c42f746e185618'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', 'e0c90436403943dcde94c01c629d767b', '2a5e59a3de912995786003fa2948c6f2'),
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.40: ' + os.path.basename(p))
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
