# DO328JET v1.79 model deploy (the author 2026-11-16: "Deploy all. The FA jumpseat will need more work but we can deploy as is").
#   Main 8f29f9bc -> 14898e38 (= D:\do328_work\fa\fa_r3.blend: FA jump seat r1 + cockpit-doorway shift + r3 seat cushions, main-door rail r2,
#   door-jamb trim, de-ice boot roots; swapped first with tools\ck\v112\_v112_swap.py, backup _main_pre_v179).
#   Package: model\DO328JET_Interior.gltf / .bin (_v179_chain_b.bat -> _stage\v179x\int) and model\DO328JET_Exterior.gltf / .bin = the
#   exterior TEST state re-built on the new LOD00 (_v179_ext_chain.py: v1.74 glass ice + boot frost, v1.76 unprotected-LE ice / glass /
#   cabin windows + haze r2 helpers, v1.77 inlet-lip ice, v1.79 G1) -> _stage\v179x\G1 + I4 .bin; checked by _v179_check.py.
#   Repo: blender\msfs_export.py (BOOT_WING inner piece from |x| 0.90 - without it the root extension made 4 new boot nodes).
#   NOT changed: Exterior.xml (the rebuilt haze XML r2 is identical), LOD01-06 exterior / LOD01-04 interior (distance LODs keep the old
#   boot ends / seat - small), textures.
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v179_backup\{package,repo}.  Undo = copy them back (+ main from _main_pre_v179).
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
REPO = r"C:\dev\do328jet"; MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
X = REPO + r"\_stage\v179x"; CK = REPO + r"\blender\tools\ck\v179"
BK = r"D:\do328_work\deploy_backups\_deploy_v179_backup"
OUT = CK + r"\_v179_deploy_result%s.json" % ('_dry' if DRY else '')
CHK = CK + r"\_v179_check_result.json"
MAIN_NEW = '14898e380cc3b039ad2ec441875899fb'
F = {r"model\DO328JET_Interior.gltf": (X + r"\int\DO328JET_Interior.gltf", 'e41c942f', '21dae884'),
     r"model\DO328JET_Interior.bin": (X + r"\int\DO328JET_Interior.bin", '43787c8c', '2cc407de'),
     r"model\DO328JET_Exterior.gltf": (X + r"\G1\DO328JET_Exterior.gltf", 'bb22658e', 'c691f75a'),
     r"model\DO328JET_Exterior.bin": (X + r"\I4\DO328JET_Exterior.bin", '9bb5fd91', 'b0fd893b')}
RF = {r"blender\msfs_export.py": (CK + r"\msfs_export_v179.py", '1d8538c5', '50813634')}
SAME = {r"model\DO328JET_Exterior.xml": '26c0567f', r"model\DO328JET_Interior.xml": '0241aad1', r"model\model.cfg": 'be5d6dfc', r"aircraft.cfg": 'bea50b09',
        r"panel\panel.cfg": 'a8e09aa6', r"systems.cfg": '6cd89174', r"flight_model.cfg": '96d2ec03', r"engines.cfg": 'ea288b7f',
        r"model\DO328JET_Exterior_LOD01.gltf": '2c2eaeb3', r"model\DO328JET_Exterior_LOD01.bin": '62491566',
        r"model\DO328JET_Exterior_LOD02.gltf": 'ddc756c0', r"model\DO328JET_Exterior_LOD02.bin": '764fb092',
        r"model\DO328JET_Exterior_LOD03.gltf": 'e73a2fa9', r"model\DO328JET_Exterior_LOD03.bin": 'ba76acec',
        r"model\DO328JET_Exterior_LOD04.gltf": '0e31cbc3', r"model\DO328JET_Exterior_LOD04.bin": 'a13f1c3f',
        r"model\DO328JET_Exterior_LOD05.gltf": '506a24f5', r"model\DO328JET_Exterior_LOD05.bin": '44bf7bd2',
        r"model\DO328JET_Exterior_LOD06.gltf": '1056a511', r"model\DO328JET_Exterior_LOD06.bin": 'c72b6742',
        r"model\DO328JET_Interior_LOD01.gltf": 'd32ef763', r"model\DO328JET_Interior_LOD01.bin": 'c505beb6',
        r"model\DO328JET_Interior_LOD02.gltf": '82ca92f2', r"model\DO328JET_Interior_LOD02.bin": 'ac38148a',
        r"model\DO328JET_Interior_LOD03.gltf": 'b9ce59b0', r"model\DO328JET_Interior_LOD03.bin": '9ac3f41a',
        r"model\DO328JET_Interior_LOD04.gltf": '9c832aa3', r"model\DO328JET_Interior_LOD04.bin": '807c6e04'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
R = {'dry': DRY, 'files': {}, 'repo': {}, 'notes': []}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
if any('@@' in v[1] for v in F.values()): bad.append('md5s not filled in')
mm = md5f(MAINF); R['main'] = mm[:8]
if mm != MAIN_NEW: bad.append('main is not 14898e38 (fa_r3): %s' % mm[:8])
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs, hd = m8(s), m8(d); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
for rel, (s, mn, mb) in RF.items():
    d = os.path.join(REPO, rel); hs, hd = m8(s), m8(d); R['repo'][rel] = {'new': hs, 'current': hd}
    if hs != mn: bad.append('repo source ' + rel)
    if hd != mb: bad.append('repo base ' + rel)
for rel, m in SAME.items():
    h = m8(os.path.join(AC, rel))
    if h != m: bad.append('changed since the check: %s (%s)' % (rel, h))
try:
    C = json.load(open(CHK)); R['check_problems'] = C.get('problems')
    if C.get('problems'): bad.append('export check problems: %s' % C['problems'][:5])
    want = {'int_new': F[r"model\DO328JET_Interior.gltf"][1], 'int_old': '21dae884', 'ext_new': F[r"model\DO328JET_Exterior.gltf"][1],
            'ext_new_bin': F[r"model\DO328JET_Exterior.bin"][1], 'ext_old': 'c691f75a'}
    for k, v in want.items():
        if C['files'].get(k) != v: bad.append('the export check was run on other files: %s %s' % (k, C['files'].get(k)))
except Exception as _e: bad.append('export check result: %r' % (_e,))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []
    for rel, (s, mn, mb) in F.items():
        b = os.path.join(BK, 'package', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b)
        R['backup'].append((rel, m8(b) == mb))
    for rel, (s, mn, mb) in RF.items():
        b = os.path.join(BK, 'repo', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(REPO, rel), b)
        R['backup'].append((rel, m8(b) == mb))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed: %s' % R['backup'])
    for rel, (s, mn, mb) in F.items(): shutil.copy2(s, os.path.join(AC, rel))
    for rel, (s, mn, mb) in RF.items(): shutil.copy2(s, os.path.join(REPO, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn for rel, (s, mn, mb) in F.items()}
    R['post'].update({rel: m8(os.path.join(REPO, rel)) == mn for rel, (s, mn, mb) in RF.items()})
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1, default=str)
RESULT = R
