# DO328JET TEST GRID livery deploy (test-only diagnostic livery, FLTSIM.1 / texture.TEST).  Run in the live Blender:
#   g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Adds texture.TEST (8 maps from _stage\tl\maps_r1 + their BitmapConfiguration .xml copied from texture\, texture.cfg falling back to
# ..\texture, thumbnails) and appends [FLTSIM.1] to aircraft.cfg (same lines as cfg/make_cfg.py v1.14 writes); repo cfg/make_cfg.py
# updated.  Guards: sim not running, aircraft.cfg / make_cfg.py md5 = the bases, no FLTSIM.1 yet, texture.TEST absent, source md5s.
# Backups -> D:\do328_work\deploy_backups\_deploy_tl_r1_backup.  Undo = delete texture.TEST + restore aircraft.cfg from the backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\tl"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; TD = AC + r"\texture"; TT = AC + r"\texture.TEST"
BK = r"D:\do328_work\deploy_backups\_deploy_tl_r1_backup"
OUT = REPO + r"\blender\tools\ck\tl\_tl_deploy_result%s.json" % ('_dry' if DRY else '')
MAPS = {'DO328_FUS_ALBD.PNG': '3138fbda3577acf0587225f294cf3fc7', 'DO328_FUS_COMP.PNG': '48166b6aaac6b81d07ac9dba59c5c426',
        'DO328_NAC_ALBD.PNG': '2a3986658aa46b4d388134fd49c074d8', 'DO328_NAC_COMP.PNG': '2703eaedff70bd0c7869ca2cd111c92c',
        'DO328_TAIL_ALBD.PNG': 'd13b54100fdbd45b6585a231314660f5', 'DO328_TAIL_COMP.PNG': 'b7ec3f4e329599639ba50f6fc5bee6a1',
        'DO328_WNG_ALBD.PNG': '0a501944e936db383bf45327a9c07637', 'DO328_WNG_COMP.PNG': '95062ce1aff6588e45e92475625f59cf'}
EXTRA = globals().get('EXTRA') or {}          # {'thumbnail.jpg': md5, 'thumbnail_small.jpg': md5} (staged next to maps_r1)
AC_BASE = '2b752b2bf251cf9fe428680110430739'; MC_BASE = '0aa531e5fe8003f56bf6df26a38f77f8'; MC_NEW = globals().get('MC_NEW')
TEXCFG = b"[fltsim]\r\nfallback.1=..\\texture\r\n"
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
if 'FlightSimulator2024.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq FlightSimulator2024.exe'], capture_output=True, text=True).stdout:
    bad.append('the sim is running')
acb = open(AC + r"\aircraft.cfg", 'rb').read()
if hashlib.md5(acb).hexdigest() != AC_BASE: bad.append('aircraft.cfg changed since v1.13')
if b'[FLTSIM.1]' in acb: bad.append('aircraft.cfg already has FLTSIM.1')
if os.path.exists(TT): bad.append('texture.TEST exists')
mcp = REPO + r"\cfg\make_cfg.py"
if md5f(mcp) != MC_BASE: bad.append('make_cfg.py changed since v1.12')
if not MC_NEW or not os.path.exists(ST + r"\make_cfg.py") or md5f(ST + r"\make_cfg.py") != MC_NEW: bad.append('staged make_cfg.py')
for f, m in MAPS.items():
    p = os.path.join(ST, 'maps_r1', f)
    if not os.path.exists(p) or md5f(p) != m: bad.append('source ' + f)
    if not os.path.exists(os.path.join(TD, f + '.xml')): bad.append('no BitmapConfiguration for ' + f)
for f, m in EXTRA.items():
    if not os.path.exists(os.path.join(ST, f)) or md5f(os.path.join(ST, f)) != m: bad.append('source ' + f)
L = json.load(open(ST + r"\fltsim1.json", encoding='utf-8'))
add = ('\r\n[FLTSIM.1]\r\n' + '\r\n'.join(L) + '\r\n').encode('utf-8')
R['fltsim1_lines'] = len(L); R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); shutil.copy2(AC + r"\aircraft.cfg", BK + r"\aircraft.cfg"); shutil.copy2(mcp, BK + r"\make_cfg.py")
    R['backup'] = md5f(BK + r"\aircraft.cfg") == AC_BASE and md5f(BK + r"\make_cfg.py") == MC_BASE
    os.makedirs(TT)
    for f in MAPS:
        shutil.copy2(os.path.join(ST, 'maps_r1', f), os.path.join(TT, f)); shutil.copy2(os.path.join(TD, f + '.xml'), os.path.join(TT, f + '.xml'))
    for f in EXTRA: shutil.copy2(os.path.join(ST, f), os.path.join(TT, f))
    open(TT + r"\texture.cfg", 'wb').write(TEXCFG)
    open(AC + r"\aircraft.cfg", 'wb').write(acb + add)
    shutil.copy2(ST + r"\make_cfg.py", mcp)
    post = {f: md5f(os.path.join(TT, f)) == m for f, m in list(MAPS.items()) + list(EXTRA.items())}
    post['aircraft.cfg'] = open(AC + r"\aircraft.cfg", 'rb').read() == acb + add; post['make_cfg.py'] = md5f(mcp) == MC_NEW
    R['post'] = post; R['aircraft_cfg_md5'] = md5f(AC + r"\aircraft.cfg"); R['texture_TEST'] = sorted(os.listdir(TT))
    R['ok'] = all(post.values()) and R['backup']
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
