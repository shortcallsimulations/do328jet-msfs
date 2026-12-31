# DO328JET v1.24b deploy - glareshield ends (step 1, v3).  the author 2026-10-25: "V3 looks closer. Go ahead and deploy to the sim and I'll let
#   you know what needs changing" (after the 328JET photos: "There's no bend though and the top needs to be smooth instead of sunken").
#   - Main .blend 7e8873e1 -> b14739f4 (tools/ck/v124/_v124_gs.py, background; swapped with _v112_swap.py, backup
#     D:\do328_work\deploy_backups\_main_pre_v124): CKPT_Glareshield trimmed outboard of |BL| 0.462; new CKPT_GSEnd3_L / _R (lip straight from
#     the existing nose at |BL| 0.47 to the A-pillar foot, coaming top profile as before, navy face on the glass to a rounded tip at |BL| 0.60,
#     black bead along its lower edge); closeout bead deleted, tongue -> M_CkLiner; WSFrame bottom trimmed to WL 2.888.
#   - Interior export D:\do328_work\export\_export_v124 (copied to _stage\v124\exp124).  Diff vs the deployed 7a98fb92 (cloud scene124 vs
#     scene123): only glareshield / closeout / WSFrame triangles (the trimmed glareshield is open now -> double-sided materials).
#   - Interior LOD01-04 rebuilt (cloud run124.sh: exp124 + the deployed exterior geometry as occluder, tex113, xml_vis_emis_v117) - tris
#     188,192 / 32,666 / 7,743 / 3,108 (v1.23: 187,593 / 32,766 / 7,868 / 3,234).
#   Interior only - Interior.xml, exterior, systems, flight model unchanged.  Needs Build All + aircraft reload.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v124b_backup.
#   g = {'DRY': True, 'ALLOW_SIM': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v124"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v124b_backup"
OUT = REPO + r"\blender\tools\ck\v124\_v124b_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp124"; L = ST + r"\lod124"
F = {MD + r"\DO328JET_Interior.gltf": (E + r"\DO328JET_Interior.gltf", '858ee8181f152e9afd8af62b346dfc28', '7a98fb92a3e3c5df4b817f765f6d0ce0'),
     MD + r"\DO328JET_Interior.bin": (E + r"\DO328JET_Interior.bin", '14cf797b5f3f59c0173de104faa653c2', 'e48e7805d0a8b773928bf42c076c36c2'),
     MD + r"\DO328JET_Interior_LOD01.gltf": (L + r"\DO328JET_Interior_LOD01.gltf", '5f3f5c21ecfacae337f31f168319c24c', '0c08cc074243a2878c85a3fbd5814d62'),
     MD + r"\DO328JET_Interior_LOD01.bin": (L + r"\DO328JET_Interior_LOD01.bin", '162f35d5ad958c90ce72be5d35b48e78', '7edaee8daf6c8e0cbd663d96d7056955'),
     MD + r"\DO328JET_Interior_LOD02.gltf": (L + r"\DO328JET_Interior_LOD02.gltf", '32feee258ebaaeea76b437405d0d6258', 'bf9a6cecd566b3dce71a1942df2fbcd9'),
     MD + r"\DO328JET_Interior_LOD02.bin": (L + r"\DO328JET_Interior_LOD02.bin", 'e8785983524496154a09be2a442ec724', '84629963a12f6c9f5a714af8beafb935'),
     MD + r"\DO328JET_Interior_LOD03.gltf": (L + r"\DO328JET_Interior_LOD03.gltf", '8bac8a24aaca22ef79e9f68d61a644e4', '3b50e82e982693d141d43c3296534edb'),
     MD + r"\DO328JET_Interior_LOD03.bin": (L + r"\DO328JET_Interior_LOD03.bin", '94990be62bd921780976ed39e00d5ec6', '999cd4a86df4eab96a7a14b888b265b7'),
     MD + r"\DO328JET_Interior_LOD04.gltf": (L + r"\DO328JET_Interior_LOD04.gltf", '4c84c06afc5b3d2e702f4bff4ebe889d', 'bac0b59654a131c0413e261a5b975cc8'),
     MD + r"\DO328JET_Interior_LOD04.bin": (L + r"\DO328JET_Interior_LOD04.bin", 'b5d1d098a48aef25f1d6d8bbb2867c4d', '6bc1162187772ae480c6a22ff50b3a97')}
SAME = {MD + r"\DO328JET_Exterior.gltf": '6bca1b39dc38d03d5ee2ffdbefb0b4bc', MD + r"\DO328JET_Exterior.bin": 'be7e08c1bedd57651b985afbc3d91f17',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\flight_model.cfg": '7c0053b713fb864a6075fabe3e5327bb',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058', INS + r"\Systems\SystemsHost.js": '26f3a97f5a577b597603017def96a779'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl and not globals().get('ALLOW_SIM'): bad.append('the sim is running (set ALLOW_SIM to build in DevMode)')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.24a: ' + os.path.basename(p))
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
