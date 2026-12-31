# DO328JET v1.71 deploy - fan repaint at the new UV density (fan-blade unwrap r1b, v1.70).  Textures only: model, XMLs, cfgs unchanged.
# Painter ENGINE_r7.spp (mesh ENGINE_r7.fbx: stacked blades / R fan textured once, occluders ENGINE_occ_r7.fbx) re-baked at 4K ->
# tools\gbe\cloud\paint_gbe.py r2 on the r7 dump + bakes (pipeline reproduced byte-exact from paint_r6b first) -> compose_cloud.py ->
# merged: shipped v1.70 maps everywhere except the new fan islands (+3 px) (the old fan islands keep their paint: LOD01-06 still use them).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v171_backup\package.  Undo = copy them back.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; S = r"C:\dev\do328jet\_stage\fan\tex_r7"
BK = r"D:\do328_work\deploy_backups\_deploy_v171_backup\package"
OUT = r"C:\dev\do328jet\blender\tools\ck\v171\_v171_deploy_result%s.json" % ('_dry' if DRY else '')
F = {r"texture\DO328_ENG_ALBD.PNG": ('DO328_ENG_ALBD.PNG', 'ace0dd03', 'd25f9c36'), r"texture\DO328_ENG_COMP.PNG": ('DO328_ENG_COMP.PNG', '056f201a', '8781566f')}
SAME = {r"model\DO328JET_Exterior.gltf": 'c28b3fc0', r"model\DO328JET_Exterior.bin": 'efeee222', r"model\DO328JET_Exterior.xml": 'd6cf275d',
        r"model\DO328JET_Interior.gltf": '3b1b5338', r"texture\DO328_FUS_ALBD.PNG": 'cff73f3d', r"texture\DO328_GBY_ALBD.PNG": '7a208084',
        r"texture\DO328_ENG_ALBD.PNG.xml": 'any', r"texture\DO328_ENG_COMP.PNG.xml": 'any', r"aircraft.cfg": 'bea50b09'}
def m8(p):
    if not os.path.exists(p): return None
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()[:8]
def ihdr(p):
    b = open(p, 'rb').read(33); return (int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big'), b[24], b[25])
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
for rel, (src, mn, mb) in F.items():
    s = os.path.join(S, src); d = os.path.join(AC, rel); hs, hd = m8(s), m8(d); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
    try:
        if ihdr(s) != ihdr(d): bad.append('PNG header differs: ' + rel)
    except Exception as _e: bad.append('ihdr %s: %r' % (rel, _e))
for rel, mm in SAME.items():
    p = os.path.join(AC, rel)
    if mm == 'any':
        if not os.path.exists(p): bad.append('missing: ' + rel)
    elif m8(p) != mm: bad.append('changed since v1.70: %s (%s)' % (rel, m8(p)))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = {}
    for rel, (src, mn, mb) in F.items():
        b = os.path.join(BK, rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b); R['backup'][rel] = m8(b) == mb
    if not all(R['backup'].values()): raise RuntimeError('backup check failed')
    for rel, (src, mn, mb) in F.items(): shutil.copy2(os.path.join(S, src), os.path.join(AC, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn for rel, (src, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
