# DO328JET v1.69 deploy - light weathering (option B, x1.0; the author 2026-11-14 "light weathering sounds good"; review sheets
# weathering_light_r2.jpg, weathering_strength_memphis_r3.jpg).  Textures only: model, XMLs, cfgs unchanged.
#  default livery: FUS / NAC / WNG ALBD + COMP (tools\wx\cloud wx_compose.py r2: belly / lower-side grime, rain streaks under the windows,
#  exits and doors, nose dust, nacelle exhaust soot, flap-underside soot, wing-root walkway scuffs; grime areas ~10 % rougher).
#  Memphis '98: FUS / NAC ALBD with the same masks (wx_apply.py x1.0); its COMP falls back to the default (weathered) COMP.
#  TAIL left as is (tone only, <= 5 levels).
# VARIANT 'K10' (default, x1.0 as reviewed) or 'K15' (x1.5: wx_compose.py r2 strength 1.5 = tools\wx\cloud def_k15; Memphis wx_apply.py 1.5).
# Run in the live Blender:  g = {'DRY': True, 'VARIANT': 'K10'}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v169_backup\package.  Undo = copy them back.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True); VARIANT = globals().get('VARIANT', 'K10')
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; S = {'K10': r"C:\dev\do328jet\_stage\v169\pkg", 'K15': r"C:\dev\do328jet\_stage\v169\pkg_k15"}[VARIANT]
BK = r"D:\do328_work\deploy_backups\_deploy_v169_backup\package"
OUT = r"C:\dev\do328jet\blender\tools\ck\v169\_v169_deploy_result%s%s.json" % ('_k15' if VARIANT == 'K15' else '', '_dry' if DRY else '')
F = {r"texture\DO328_FUS_ALBD.PNG": ('cff73f3d', 'fe01f567'), r"texture\DO328_FUS_COMP.PNG": ('548abb33', '6cf05505'),
     r"texture\DO328_NAC_ALBD.PNG": ('6edc7e3f', 'a95deed3'), r"texture\DO328_NAC_COMP.PNG": ('a4bd4b4c', '607b01ed'),
     r"texture\DO328_WNG_ALBD.PNG": ('e78d19b1', '14245240'), r"texture\DO328_WNG_COMP.PNG": ('5122826f', 'b6d0b4a9'),
     r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": ('3ab632cb', '14711c33'), r"texture.MEMPHIS\DO328_NAC_ALBD.PNG": ('0b415c70', 'e81726cb')}
if VARIANT == 'K15':
    NEW15 = {r"texture\DO328_FUS_ALBD.PNG": '4930b9f1', r"texture\DO328_FUS_COMP.PNG": 'f8449ac5', r"texture\DO328_NAC_ALBD.PNG": '6266d4a7',
             r"texture\DO328_NAC_COMP.PNG": 'f16aacbd', r"texture\DO328_WNG_ALBD.PNG": '034e2270', r"texture\DO328_WNG_COMP.PNG": 'b68c82df',
             r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": '2c45c824', r"texture.MEMPHIS\DO328_NAC_ALBD.PNG": '2fe101b3'}
    F = {k: (NEW15[k], v[1]) for k, v in F.items()}
SAME = {r"model\DO328JET_Exterior.gltf": '3cad430f', r"model\DO328JET_Exterior.bin": 'be4ce8cc', r"model\DO328JET_Exterior.xml": 'd6cf275d',
        r"model\DO328JET_Interior.gltf": '3b1b5338', r"texture\DO328_TAIL_ALBD.PNG": '7504575d', r"texture\DO328_TAIL_COMP.PNG": '847095fa',
        r"texture\DO328_FUS_NORM.PNG": 'f19f44e1', r"texture.MEMPHIS\DO328_TAIL_ALBD.PNG": '06fb29cc', r"texture.MEMPHIS\texture.cfg": 'any',
        r"panel\panel.cfg": 'a8e09aa6', r"panel.noreg\panel.cfg": 'b3c41371', r"panel.whitereg\panel.cfg": '2a7af306', r"aircraft.cfg": 'bea50b09'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
def ihdr(p):
    b = open(p, 'rb').read(33); return (int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big'), b[24], b[25])
R = {'dry': DRY, 'variant': VARIANT, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
for rel, (mn, mb) in F.items():
    s = os.path.join(S, rel); d = os.path.join(AC, rel); hs, hd = m8(s), m8(d); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
    try:
        if ihdr(s) != ihdr(d): bad.append('PNG header differs: %s %s %s' % (rel, ihdr(s), ihdr(d)))
    except Exception as _e: bad.append('ihdr %s: %r' % (rel, _e))
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if m == 'any':
        if not os.path.exists(p): bad.append('missing: ' + rel)
    elif m8(p) != m: bad.append('changed since v1.68: %s (%s)' % (rel, m8(p)))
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
