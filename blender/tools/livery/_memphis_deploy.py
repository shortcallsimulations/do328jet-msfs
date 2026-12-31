# DO328JET house livery 'Memphis '98' r1 deploy (test livery FLTSIM.2 / texture.MEMPHIS).  Run in the live Blender:
#   g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Adds texture.MEMPHIS (FUS / TAIL / NAC ALBD from _stage\livery5\deploy_r1 + their BitmapConfiguration .xml copied from texture\,
# texture.cfg falling back to ..\texture, thumbnails) and appends [FLTSIM.2] to aircraft.cfg (same lines as the staged cfg/make_cfg.py
# writes); repo cfg/make_cfg.py replaced by the staged one.  Guards: sim / fspackagetool not running, aircraft.cfg and make_cfg.py md5 =
# the bases, no FLTSIM.2 yet, texture.MEMPHIS absent, source md5s.  Backups -> D:\do328_work\deploy_backups\_deploy_memphis_r1_backup.
# Undo = delete texture.MEMPHIS + restore aircraft.cfg and make_cfg.py from the backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\livery5\deploy_r1"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; TD = AC + r"\texture"; TM = AC + r"\texture.MEMPHIS"
BK = r"D:\do328_work\deploy_backups\_deploy_memphis_r1_backup"
OUT = REPO + r"\blender\tools\livery\_memphis_deploy_result%s.json" % ('_dry' if DRY else '')
SRC = globals().get('SRC') or {}            # {file in ST: md5} for the 3 maps + 2 thumbnails (device-side md5s)
AC_BASE = '50f5bc6d99e1d78170605d05a898f84d'; MC_BASE = '56f797fefa22d130e9a8c8e16cc5fc35'; MC_NEW = globals().get('MC_NEW')
MAPS = ('DO328_FUS_ALBD.PNG', 'DO328_TAIL_ALBD.PNG', 'DO328_NAC_ALBD.PNG'); THUMBS = ('thumbnail.jpg', 'thumbnail_small.jpg')
TEXCFG = b"[fltsim]\r\nfallback.1=..\\texture\r\n"
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout
for exe in ('FlightSimulator2024.exe', 'FlightSimulator.exe', 'fspackagetool.exe'):
    if exe.lower() in tl.lower(): bad.append(exe + ' is running')
acb = open(AC + r"\aircraft.cfg", 'rb').read()
if hashlib.md5(acb).hexdigest() != AC_BASE: bad.append('aircraft.cfg changed since the TEST GRID deploy')
if b'[FLTSIM.2]' in acb: bad.append('aircraft.cfg already has FLTSIM.2')
if os.path.exists(TM): bad.append('texture.MEMPHIS exists')
mcp = REPO + r"\cfg\make_cfg.py"
if md5f(mcp) != MC_BASE: bad.append('make_cfg.py changed')
if not MC_NEW or md5f(ST + r"\make_cfg.py") != MC_NEW: bad.append('staged make_cfg.py')
for f in MAPS + THUMBS:
    p = os.path.join(ST, f)
    if f not in SRC or not os.path.exists(p) or md5f(p) != SRC[f]: bad.append('source ' + f)
for f in MAPS:
    if not os.path.exists(os.path.join(TD, f + '.xml')): bad.append('no BitmapConfiguration for ' + f)
L = json.load(open(ST + r"\fltsim2.json", encoding='utf-8'))
nl = b'\r\n' if b'\r\n' in acb else b'\n'
add = nl + b'[FLTSIM.2]' + nl + nl.join(l.encode('utf-8') for l in L) + nl
if not acb.endswith(nl): add = nl + add
R['fltsim2_lines'] = len(L); R['newline'] = 'CRLF' if nl == b'\r\n' else 'LF'; R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); shutil.copy2(AC + r"\aircraft.cfg", BK + r"\aircraft.cfg"); shutil.copy2(mcp, BK + r"\make_cfg.py")
    R['backup'] = md5f(BK + r"\aircraft.cfg") == AC_BASE and md5f(BK + r"\make_cfg.py") == MC_BASE
    os.makedirs(TM)
    for f in MAPS: shutil.copy2(os.path.join(ST, f), os.path.join(TM, f)); shutil.copy2(os.path.join(TD, f + '.xml'), os.path.join(TM, f + '.xml'))
    for f in THUMBS: shutil.copy2(os.path.join(ST, f), os.path.join(TM, f))
    open(TM + r"\texture.cfg", 'wb').write(TEXCFG)
    open(AC + r"\aircraft.cfg", 'wb').write(acb + add)
    shutil.copy2(ST + r"\make_cfg.py", mcp)
    post = {f: md5f(os.path.join(TM, f)) == SRC[f] for f in MAPS + THUMBS}
    post['aircraft.cfg'] = open(AC + r"\aircraft.cfg", 'rb').read() == acb + add; post['make_cfg.py'] = md5f(mcp) == MC_NEW
    R['post'] = post; R['aircraft_cfg_md5'] = md5f(AC + r"\aircraft.cfg"); R['texture_MEMPHIS'] = sorted(os.listdir(TM))
    R['ok'] = all(post.values()) and R['backup']
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
