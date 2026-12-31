# DO328JET v1.57b deploy - straight nose panel lines + rivet rows (the author's squawk "horizontal lines aren't straight" by the pitot tube).
# ONE file: texture\DO328_FUS_NORM.PNG 7f71a015 (v1.57) -> f19f44e1 = the v1.57 map with the 78,000 nose texels of the corrected lines
# taken from the Painter export of FUSELAGE_v157.spp (cloud compose_norm_v157b.py).  Model, colour / COMP maps, Memphis unchanged.
# Sheet outputs/v157b_nose_lines_r1.jpg; notes claude/v157b_nose_lines_status.md.  Waits for the author's "Deploy" (DRY may run before).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
SRC = r"C:\dev\do328jet\_stage\v157b\DO328_FUS_NORM_v157b.PNG"; NEW = 'f19f44e1a8bab3ef90ebe23b2caeeee0'; BASE = '7f71a015ec9da4b91b67589619f8abcc'
TGT = os.path.join(AC, r"texture\DO328_FUS_NORM.PNG")
BK = r"D:\do328_work\deploy_backups\_deploy_v157b_backup\package"
OUT = r"C:\dev\do328jet\blender\tools\ck\v157\_v157b_deploy_result%s.json" % ('_dry' if DRY else '')
SAME = {r"model\DO328JET_Exterior.gltf": '4546b4c3', r"model\DO328JET_Exterior.bin": '804cdb73', r"texture\DO328_FUS_ALBD.PNG": '9f46ae80',
        r"texture\DO328_FUS_COMP.PNG": 'd2e5cdc0', r"texture\DO328_FUS_NORM.PNG.xml": 'c6b76280', r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": 'cdb303cf'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
R['src'] = md5f(SRC) if os.path.exists(SRC) else None; R['deployed'] = md5f(TGT) if os.path.exists(TGT) else None
if R['src'] != NEW: bad.append('source md5 %s' % R['src'])
if R['deployed'] != BASE: bad.append('deployed NORM is not v1.57: %s' % R['deployed'])
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if not os.path.exists(p) or md5f(p)[:8] != m: bad.append('changed since v1.57: ' + rel)
# the new map must keep the deployed one's size / mode (8192 RGB PNG): PNG IHDR
def ihdr(p):
    b = open(p, 'rb').read(33); return (int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big'), b[24], b[25])
try:
    R['ihdr'] = (ihdr(SRC), ihdr(TGT))
    if R['ihdr'][0] != R['ihdr'][1]: bad.append('PNG header differs %s' % (R['ihdr'],))
except Exception as _e: bad.append('ihdr: %r' % (_e,))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    b = os.path.join(BK, r"texture\DO328_FUS_NORM.PNG"); os.makedirs(os.path.dirname(b)); shutil.copy2(TGT, b)
    R['backup'] = md5f(b) == BASE
    if not R['backup']: raise RuntimeError('backup check failed')
    shutil.copy2(SRC, TGT); R['post'] = md5f(TGT) == NEW; R['ok'] = R['post']
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
