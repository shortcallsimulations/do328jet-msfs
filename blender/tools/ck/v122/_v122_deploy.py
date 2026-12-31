# DO328JET v1.22 deploy - first-load squawks (the author 2026-10-25, screenshots after the v1.21 build: "biggest issues on first load";
#   "the windows are still very dark from afar and parking brake and gust lock didn't set on load in").
#   - Exterior .gltf / .bin = v1.21 export + tools\ck\v122\skin_bind_fix.py (flaps, flap fairings, ground spoilers drawn ~1 m low through
#     the cabin windows: their skins kept hinge-local vertices; baked into bind space) + glass_fix.py (outer window / windshield glass:
#     dielectric instead of a near-black metal).  Verified in the cloud (verify_skin.py): every pose identical to the v1.21 data per the
#     glTF rules, rest pose = the raw vertices; device output = cloud output byte for byte.
#   - SystemsHost.js: SpawnLogic v1.22 (decisions wait for the settled state through the MSFS 2024 loading phase; the spawn undoing
#     PARK / gust lock is put back once).  spawn_bench 16 checks ALL PASS; tsc: no errors in src.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v122_backup.
#   g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v122"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v122_backup"
OUT = REPO + r"\blender\tools\ck\v122\_v122_deploy_result%s.json" % ('_dry' if DRY else '')
F = {MD + r"\DO328JET_Exterior.gltf": (ST + r"\DO328JET_Exterior.gltf", '0031f3a4da505eda40809e6109ac8051', '911ba5211ff08e724488cd0762b73ef9'),
     MD + r"\DO328JET_Exterior.bin": (ST + r"\DO328JET_Exterior.bin", '77072319f58b066bcf9666e7855cc384', '66a9102f56f5fbfa0ad235dc202a7043'),
     INS + r"\Systems\SystemsHost.js": (ST + r"\SystemsHost.js", 'aa9b78b43645e72a64032ff2f7a87849', '95c1c161c3ef53ef9991f38d26c58b46'),
     REPO + r"\gauges\ts\src\systems\SpawnLogic.ts": (ST + r"\SpawnLogic.ts", 'bb0b72c7a42276e326edf6142edbaaf8', 'a45df7d6f0d4082fafe1aa0f4f779b46'),
     REPO + r"\gauges\test\spawn_bench.ts": (ST + r"\spawn_bench.ts", 'd3dd1c9cf9bf077392c49d95b6a6049f', 'e079da104bf0b830135956275a658a4e')}
SAME = {MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\flight_model.cfg": '1b019a339ef7261a3de6b0b680fc7431',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
# ALLOW_SIM: the author builds in his running DevMode session (Project Editor > Build All) - the sim reads Packages, not PackageSources
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl and not globals().get('ALLOW_SIM'): bad.append('the sim is running (set ALLOW_SIM to build in DevMode)')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if md5f(p) != m: bad.append('changed since v1.21: ' + os.path.basename(p))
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
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
