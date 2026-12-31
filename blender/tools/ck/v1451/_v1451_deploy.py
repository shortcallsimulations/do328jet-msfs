# DO328JET v1.45.1 hotfix deploy - degenerate triangles removed from the interior glTF (LOD00 + LOD01).
#   The SDK24 model compiler drew 'misc_00' p9 / 'misc_02' p7 (side-wall lining) as long spikes across the cockpit; both contain triangles
#   whose corners carry identical vertex data (a-b-a after welding).  gltf_sanitize.py drops every such / zero-area triangle (207 in
#   LOD00, 3 in LOD01); nothing else changes.  No .blend change.  the author: Clean All + Build All + reload.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v1451_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v1451"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v1451_backup"
OUT = REPO + r"\blender\tools\ck\v1451\_v1451_deploy_result%s.json" % ('_dry' if DRY else '')
F = {MD + r'\DO328JET_Interior.gltf': (ST + r'\DO328JET_Interior.gltf', '37c034ebd1ec1d559bc57cca8be7a5ae', '67fedfacd4a43d527630bb781f343b69'),
     MD + r'\DO328JET_Interior.bin': (ST + r'\DO328JET_Interior.bin', 'cc13fb512e093068ca6d8525b90a23ea', '7c329faf39d15da148f8f8621c3d090e'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (ST + r'\DO328JET_Interior_LOD01.gltf', '2045d5a82980cc44eb19d3f02ba2cd0d', '94a255f2f57b9b216cbe0a58786ee53b'),
     MD + r'\DO328JET_Interior_LOD01.bin': (ST + r'\DO328JET_Interior_LOD01.bin', '35e1918fef4e2ac678506c7f072994e5', '6a61d5cabbda80d8c28fe6e41bf74a2d')}
SAME = {MD + r"\DO328JET_Interior_LOD02.gltf": '7724cc28ee30b00f0970330a62849ba3', MD + r"\DO328JET_Interior_LOD02.bin": '1a231d3191af40d2b0c939f8ec446f3f',
        MD + r"\DO328JET_Interior_LOD03.gltf": 'fd04666a98666c5f091cc05922061f40', MD + r"\DO328JET_Interior_LOD04.gltf": '2a5b8482d428fc068433feee7e1c06cd',
        MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad', MD + r"\DO328JET_Exterior.gltf": '6bca1b39dc38d03d5ee2ffdbefb0b4bc',
        INS + r"\DU\Pfd.js": 'bda4e0b204993f6ad19b5ff885709dc5', INS + r"\Systems\SystemsHost.js": 'abb8fd9dbc74ebeb0ba469be48876b4f'}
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.45: ' + os.path.basename(p))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    for d, (s, mn, mb) in F.items(): shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
