# DO328JET v1.82 deploy - flight-attendant jump-seat area r4d (the author 2026-11-16: "give the jumpseat area another pass referencing all of the
# pics you can" -> r4 sheet -> "Looking good so far. Right now the seat is a rectangle when the side nearest the cockpit door appears to
# move outward a bit in the pics. Also can we redesign our decals to closer match the photos" -> r4d sheet -> "Deploy").
#   Main c70e7730 -> 0926a63c (= D:\do328_work\fa\fa_r4d.blend; swapped first with tools\ck\v112\_v112_swap.py, backup _main_pre_v182).
#   Package: model\DO328JET_Interior.gltf / .bin (= _v182_chain.bat -> _stage\v182x\int, checked by _v182_check.py) and
#   texture\DO328_CAB_DECALS_ALBD.PNG 9ecd356f -> b7d52409 (pictogram tiles r8, cloud picto_r8.py; COMP / XML unchanged).
#   Exterior: the v1.82 E0 is byte-identical to the v1.81 E0 -> the deployed exterior stays.  Repo: blender\tex\cabdec\DO328_CAB_DECALS_ALBD.PNG
#   (the cabin-decal final) -> b7d52409.  Interior XML unchanged (all node names kept).  LODs unchanged (interior LOD01-04 keep the old seat).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v182_backup\{package,repo}.  Undo = copy back (+ main from _main_pre_v182).
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
REPO = r"C:\dev\do328jet"; MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
X = REPO + r"\_stage\v182x"; CK = REPO + r"\blender\tools\ck\v182"; TX = REPO + r"\_stage\v180\fa4\tex"
BK = r"D:\do328_work\deploy_backups\_deploy_v182_backup"
OUT = CK + r"\_v182_deploy_result%s.json" % ('_dry' if DRY else '')
CHK = CK + r"\_v182_check_result.json"
MAIN_NEW = '0926a63c5421e66aaf447b666a008349'; MAIN_OLD = 'c70e77300a977f6b58a8d1e051a116f3'
F = {r"model\DO328JET_Interior.gltf": (X + r"\int\DO328JET_Interior.gltf", '7df25c2a', 'e41c942f'),
     r"model\DO328JET_Interior.bin": (X + r"\int\DO328JET_Interior.bin", '863a3bd3', '43787c8c'),
     r"texture\DO328_CAB_DECALS_ALBD.PNG": (TX + r"\DO328_CAB_DECALS_ALBD_r8.png", 'b7d52409', '9ecd356f')}
RF = {r"blender\tex\cabdec\DO328_CAB_DECALS_ALBD.PNG": (TX + r"\DO328_CAB_DECALS_ALBD_r8.png", 'b7d52409', '9ecd356f')}
SAME = {r"model\DO328JET_Exterior.gltf": '3dd18ec0', r"model\DO328JET_Exterior.bin": '17302c56', r"texture\DO328_FUS_ALBD.PNG": 'daf329a3',
        r"texture\DO328_CAB_DECALS_COMP.PNG": 'fea3a0ee', r"texture\DO328_CAB_DECALS_ALBD.PNG.xml": 'a07e7753', r"texture\DO328_CAB_DECALS_COMP.PNG.xml": 'c69be0e3',
        r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": 'c9ebd20e', r"model\DO328JET_Exterior.xml": '26c0567f', r"model\DO328JET_Interior.xml": '0241aad1', r"model\model.cfg": 'be5d6dfc', r"aircraft.cfg": 'bea50b09',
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
if mm != MAIN_NEW:
    if DRY and mm == MAIN_OLD: R['notes'].append('main swap pending (main is still c70e7730)')
    else: bad.append('main is not 0926a63c (fa_r4d): %s' % mm[:8])
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs, hd = m8(s), m8(d); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
def ihdr(p):
    b = open(p, 'rb').read(33); return (int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big'), b[24], b[25])
for rel, (s, mn, mb) in F.items():
    if rel.endswith('.PNG') and os.path.exists(s) and os.path.exists(os.path.join(AC, rel)) and ihdr(s) != ihdr(os.path.join(AC, rel)): bad.append('PNG header differs ' + rel)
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
    want = {'int_new': F[r"model\DO328JET_Interior.gltf"][1], 'int_old': 'e41c942f', 'e0_new': 'b2b83efc', 'e0_new_bin': '1f677bd8'}
    for k, v in want.items():
        if C['files'].get(k) != v: bad.append('the export check was run on other files: %s %s' % (k, C['files'].get(k)))
    if not C.get('ext_same'): bad.append('exterior export not identical to v1.81')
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
