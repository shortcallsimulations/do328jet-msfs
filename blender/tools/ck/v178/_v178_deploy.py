# DO328JET v1.78 deploy - cabin placards (CAB_DECALS 4K atlas), cabin floor + cargo compartment texture sets (CAB_FLOOR / CAB_CARGO, 2K),
# entrance floor option A (vestibule at aisle level + brushed-metal threshold plate CAB_MainDoorSill), exit placards redraw r2.
# the author 2026-11-16: "I think that looks much better deploy" (after entrance_floor_r7.jpg / cargo_before_after_r3.jpg; claude/cabdec_status.md).
#   Main 8e99b8c2 -> 8f29f9bc (D:\do328_work\cabdec\cabdec_v178_final.blend = entr_fix A3 + cabdec_build r7 + cargo_build r5 + M_CabDecal
#   tex_base / tex_orm; swapped first with tools\ck\v112\_v112_swap.py, backup _main_pre_v178).
#   Package: model\DO328JET_Interior.gltf / .bin (test export tools\ck\v178\_v178_chain_test.bat -> _stage\v178\exp178, checked by
#   _v178_check.py); texture\DO328_EXIT_PL_ALBD.PNG (r2 redraw, also the exterior hatch trims); NEW texture\DO328_CAB_{DECALS,FLOOR,CARGO}_
#   {ALBD,COMP}.PNG (+ .PNG.xml = the GDR xmls: DECAL0 / METAL_ROUGH_AO, ForceNoAlpha).
#   Repo: blender\msfs_export.py (+ M_TEX_CAB_FLOOR / M_TEX_CAB_CARGO), blender\tools\ext5\texsets_draft.json (+ CAB_FLOOR / CAB_CARGO) - both
#   together: the new exporter needs the entries; blender\tex\DO328_EXIT_PL_ALBD.PNG (r2).
#   NOT deployed: the exterior (deployed = the v1.77 variant TEST; the check shows the export's EXT part = the v1.70 export of main), the
#   interior LOD01-04 (distance views through the windows keep the old flat floor / placards; DO328_CAB_PICTO_ALBD.PNG stays for them).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
#   DRY before the main swap reports 'main swap pending' as a note; live needs the swapped main.
# Backups -> D:\do328_work\deploy_backups\_deploy_v178_backup\{package,repo}.  Undo = copy them back + delete the 12 new texture files
# (and the main from _main_pre_v178 with _v112_swap.py).
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
REPO = r"C:\dev\do328jet"; MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
S = REPO + r"\_stage\v178"; E = S + r"\exp178"; P = S + r"\pkg\texture"; CK = REPO + r"\blender\tools\ck\v178"
BK = r"D:\do328_work\deploy_backups\_deploy_v178_backup"
OUT = CK + r"\_v178_deploy_result%s.json" % ('_dry' if DRY else '')
CHK = CK + r"\_v178_check_result.json"
MAIN_NEW = '8f29f9bc5c3d0978d3fe130dbc59b5f7'; MAIN_OLD = '8e99b8c2f7206dec5081abd2e9158ecd'
INT_GLTF, INT_BIN = '21dae884', '2cc407de'          # _v178_check_result.json: problems [] (check 50db9450)
F = {r"model\DO328JET_Interior.gltf": (E + r"\DO328JET_Interior.gltf", INT_GLTF, '3b1b5338'),
     r"model\DO328JET_Interior.bin": (E + r"\DO328JET_Interior.bin", INT_BIN, 'b0a5ea95'),
     r"texture\DO328_EXIT_PL_ALBD.PNG": (P + r"\DO328_EXIT_PL_ALBD.PNG", 'e5781d38', 'bf277e4b')}
NEW = {}
for _k, _a, _c in (('DECALS', '9ecd356f', 'fea3a0ee'), ('FLOOR', 'bd845f22', '4fedbda3'), ('CARGO', '558260bd', '1ddc9283')):
    for _t, _m in (('ALBD', _a), ('COMP', _c)):
        _f = 'DO328_CAB_%s_%s.PNG' % (_k, _t)
        NEW['texture\\' + _f] = (P + '\\' + _f, _m); NEW['texture\\' + _f + '.xml'] = (P + '\\' + _f + '.xml', 'a07e7753' if _t == 'ALBD' else 'c69be0e3')
RF = {r"blender\msfs_export.py": (CK + r"\msfs_export_v178.py", '50813634', 'e8d678d5'),
      r"blender\tools\ext5\texsets_draft.json": (CK + r"\texsets_v178.json", '1bea8a56', 'e4be869a'),
      r"blender\tex\DO328_EXIT_PL_ALBD.PNG": (REPO + r"\blender\tex\cabdec\DO328_EXIT_PL_ALBD.PNG", 'e5781d38', 'bf277e4b')}
SAME = {r"model\DO328JET_Exterior.gltf": 'c71b96b6', r"model\DO328JET_Exterior.bin": 'b0fd893b', r"model\DO328JET_Exterior.xml": '26c0567f',
        r"model\DO328JET_Interior.xml": '0241aad1', r"model\model.cfg": 'be5d6dfc', r"aircraft.cfg": 'bea50b09', r"panel\panel.cfg": 'a8e09aa6',
        r"systems.cfg": '6cd89174', r"texture\DO328_EXIT_PL_ALBD.PNG.xml": 'a07e7753', r"texture\DO328_CAB_PICTO_ALBD.PNG": 'f37b00f1',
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
R = {'dry': DRY, 'files': {}, 'new_files': {}, 'repo': {}, 'notes': []}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
if '@@' in INT_GLTF + INT_BIN: bad.append('md5s not filled in')
mm = md5f(MAINF); R['main'] = mm[:8]
if mm != MAIN_NEW:
    if DRY and mm == MAIN_OLD: R['notes'].append('main swap pending (main is still 8e99b8c2)')
    else: bad.append('main is not the v1.78 review copy: %s' % mm[:8])
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs, hd = m8(s), m8(d); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn[:8]: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
for rel, (s, mn) in NEW.items():
    d = os.path.join(AC, rel); hs = m8(s); R['new_files'][rel] = hs
    if os.path.exists(d): bad.append('new file exists already: ' + rel)
    if hs != mn: bad.append('source ' + rel)
for rel, (s, mn, mb) in RF.items():
    d = os.path.join(REPO, rel); hs, hd = m8(s), m8(d); R['repo'][rel] = {'new': hs, 'current': hd}
    if hs != mn: bad.append('repo source ' + rel)
    if hd != mb: bad.append('repo base ' + rel)
for rel, m in SAME.items():
    h = m8(os.path.join(AC, rel))
    if h != m: bad.append('changed since v1.77: %s (%s)' % (rel, h))
# PNG sanity: plain 8-bit RGB, square power of two, the size the material expects
def ihdr(p):
    b = open(p, 'rb').read(33); return (int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big'), b[24], b[25])
SZ = {'DECALS': 4096, 'FLOOR': 2048, 'CARGO': 2048, 'EXIT': 2048}
for rel, (s, mn) in list(NEW.items()) + [(r"texture\DO328_EXIT_PL_ALBD.PNG", (F[r"texture\DO328_EXIT_PL_ALBD.PNG"][0], None))]:
    if not rel.endswith('.PNG'): continue
    k = [x for x in SZ if x in rel][0]
    try:
        if ihdr(s) != (SZ[k], SZ[k], 8, 2): bad.append('PNG %s header %s' % (rel, ihdr(s)))
    except Exception as _e: bad.append('ihdr %s: %r' % (rel, _e))
# export check (_v178_check.py) must be clean and must be about the files staged here
try:
    C = json.load(open(CHK)); R['check_problems'] = C.get('problems')
    if C.get('problems'): bad.append('export check problems: %s' % C['problems'][:5])
    if tuple(C['files']['new_int']) != (INT_GLTF[:8], INT_BIN[:8]): bad.append('the export check was run on other files: %s' % (C['files']['new_int'],))
    if tuple(C['files']['old_int']) != ('3b1b5338', 'b0a5ea95'): bad.append('the export check compared with another interior: %s' % (C['files']['old_int'],))
    R['check'] = {k: C['int'].get(k) for k in ('nodes', 'anims', 'img_added', 'img_removed', 'mats_added', 'tris', 'tex_tris', 'tex_uv')}
    R['check']['ext'] = {k: C['ext'].get(k) for k in ('bin_same', 'geom_same', 'nodes_same', 'mats_same')}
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
    for rel, (s, mn) in NEW.items(): shutil.copy2(s, os.path.join(AC, rel))
    for rel, (s, mn, mb) in RF.items(): shutil.copy2(s, os.path.join(REPO, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn[:8] for rel, (s, mn, mb) in F.items()}
    R['post'].update({rel: m8(os.path.join(AC, rel)) == mn for rel, (s, mn) in NEW.items()})
    R['post'].update({rel: m8(os.path.join(REPO, rel)) == mn for rel, (s, mn, mb) in RF.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1, default=str)
RESULT = R
