# DO328JET v1.70 deploy - fan-blade unwrap r1b (the author 2026-11-14: "fan looks good" on fan_unwrap_r1b.jpg; claude/fan_unwrap_status.md).
# ENG_Fan_L / _R get one shared layout (17 islands: blades 26 px/cm, spinner / hub 16.9 px/cm); every other ENGINE island unchanged.
# Paint: today's fan paint carried over to the new UVs (tools\fan\cloud\fan_tex_transfer.py), so the look is unchanged; Painter repaint later.
#   model\DO328JET_Exterior.gltf / .bin: export of the review copy fan_review_r1b (tools\ck\v170\_v170_chain.bat) + envelope r3e.
#     Check (_v170_check.py): vs exp164 / the deployed LOD00 only the ENG_Fan_L / _R meshes differ (UVs), all else identical.
#   texture\DO328_ENG_ALBD.PNG / DO328_ENG_COMP.PNG: tex_r1c (blades = median of the 44 shipped blades; hub / spinner from ENG_Fan_L).  LOD01-06 unchanged (shipped fan UVs; those texels are unchanged).
# Independent of v1.69 (weathering): either order.  Main: 1de619b7 -> 8e99b8c2 (review copy) with tools\ck\v112\_v112_swap.py.
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
#   DRY before the main swap reports 'main swap pending' as a note; live needs the swapped main.
# Backups -> D:\do328_work\deploy_backups\_deploy_v170_backup\package.  Undo = copy them back (and the main from _main_pre_v170).
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; S = r"C:\dev\do328jet\_stage\v170\pkg"
BK = r"D:\do328_work\deploy_backups\_deploy_v170_backup\package"
OUT = r"C:\dev\do328jet\blender\tools\ck\v170\_v170_deploy_result%s.json" % ('_dry' if DRY else '')
CHK = r"C:\dev\do328jet\blender\tools\ck\v170\_v170_check_result.json"
MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"; MAIN_NEW = '8e99b8c2'; MAIN_OLD = '1de619b7'
F = {r"model\DO328JET_Exterior.gltf": ('c28b3fc0', '3cad430f'), r"model\DO328JET_Exterior.bin": ('efeee222', 'be4ce8cc'),
     r"texture\DO328_ENG_ALBD.PNG": ('d25f9c36', 'a7e2c8be'), r"texture\DO328_ENG_COMP.PNG": ('8781566f', 'f5c94d27')}
SAME = {r"model\DO328JET_Exterior.xml": 'd6cf275d', r"model\DO328JET_Interior.gltf": '3b1b5338', r"aircraft.cfg": 'bea50b09',
        r"texture\DO328_ENG_ALBD.PNG.xml": 'any', r"texture\DO328_ENG_COMP.PNG.xml": 'any',
        r"model\DO328JET_Exterior_LOD01.gltf": '2c2eaeb3', r"model\DO328JET_Exterior_LOD01.bin": '62491566',
        r"model\DO328JET_Exterior_LOD02.gltf": 'ddc756c0', r"model\DO328JET_Exterior_LOD02.bin": '764fb092',
        r"model\DO328JET_Exterior_LOD03.gltf": 'e73a2fa9', r"model\DO328JET_Exterior_LOD03.bin": 'ba76acec',
        r"model\DO328JET_Exterior_LOD04.gltf": '0e31cbc3', r"model\DO328JET_Exterior_LOD04.bin": 'a13f1c3f',
        r"model\DO328JET_Exterior_LOD05.gltf": '506a24f5', r"model\DO328JET_Exterior_LOD05.bin": '44bf7bd2',
        r"model\DO328JET_Exterior_LOD06.gltf": '1056a511', r"model\DO328JET_Exterior_LOD06.bin": 'c72b6742'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
def ihdr(p):
    b = open(p, 'rb').read(33); return (int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big'), b[24], b[25])
R = {'dry': DRY, 'files': {}, 'notes': []}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
for rel, (mn, mb) in F.items():
    s = os.path.join(S, rel); d = os.path.join(AC, rel); hs, hd = m8(s), m8(d); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
    if rel.endswith('.PNG'):
        try:
            if ihdr(s) != ihdr(d): bad.append('PNG header differs: ' + rel)
        except Exception as _e: bad.append('ihdr %s: %r' % (rel, _e))
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if m == 'any':
        if not os.path.exists(p): bad.append('missing: ' + rel)
    elif m8(p) != m: bad.append('changed since v1.68: %s (%s)' % (rel, m8(p)))
# export check: only the fan meshes differ
try:
    C = json.load(open(CHK)); R['check'] = []
    for pr in C['pairs']:
        flags = {k: v for k, v in pr.items() if k.endswith('_same')}
        if not all(flags.values()): bad.append('check %s: %s' % (pr['tag'], [k for k, v in flags.items() if not v]))
        names = sorted({n for e in pr['mesh_diffs'] for n in e.get('nodes', [])}); added = [e['mesh'] for e in pr['mesh_diffs'] if e.get('added')]
        if names != ['ENG_Fan_L', 'ENG_Fan_R'] or added: bad.append('check %s: meshes differ on %s, added %s' % (pr['tag'], names, added))
        for e in pr['mesh_diffs']:
            if any(not q['same_positions'] for q in e.get('prims', [])): bad.append('check %s: %s positions changed' % (pr['tag'], e['mesh']))
            if any(not (d.endswith('TEXCOORD_0') or d.endswith('indices') or d.endswith('POSITION') or d.endswith('NORMAL') or d.endswith('TANGENT')) for d in e['diffs']): bad.append('check %s: %s %s' % (pr['tag'], e['mesh'], e['diffs']))
        R['check'].append({'tag': pr['tag'], 'fan_nodes': names})
    if not any(pr['tag'] == 'lod00_vs_deployed' and pr['new'].lower().startswith(S.lower()) for pr in C['pairs']): bad.append('check did not compare the staged LOD00 with the deployed one')
except Exception as _e:
    bad.append('export check: %r' % _e)
mm = m8(MAINF); R['main'] = mm
if mm == MAIN_OLD: (bad if not DRY else R['notes']).append('main swap pending (main %s)' % mm)
elif mm != MAIN_NEW: bad.append('main is neither the base nor the review copy: %s' % mm)
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = {}
    for rel, (mn, mb) in F.items():
        b = os.path.join(BK, rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b); R['backup'][rel] = m8(b) == mb
    if not all(R['backup'].values()): raise RuntimeError('backup check failed')
    for rel in F: shutil.copy2(os.path.join(S, rel), os.path.join(AC, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn for rel, (mn, mb) in F.items()}
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
