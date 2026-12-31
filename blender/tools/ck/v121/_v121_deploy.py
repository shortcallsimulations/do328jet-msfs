# DO328JET v1.21 deploy - exterior glTF that MSFS 2024's package builder can finish (the author 2026-10-25, after Build All sat at 50 %:
#   "you're free to problem solve at your discretion and I'll be able to do a test flight when I wake up"; "If the boots take too much
#   resources we don't need them to be animated").  tools\ck\v121\boot_skin_fix.py on the v1.19 export (6df10566 / 0b393aae): the de-ice
#   boot skin (127 joints) folded into the wing-flex skin -> boots still follow the wing flex, no inflation.  Bisect + the fixed file's
#   test build: tools\ck\v121\bisect.md.  Nothing else changes (md5-guarded).
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v121_backup.
#   g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v121"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v121_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v121\_v121_deploy_result%s.json" % ('_dry' if DRY else '')
F = {MD + r"\DO328JET_Exterior.gltf": (ST + r"\DO328JET_Exterior.gltf", '911ba5211ff08e724488cd0762b73ef9', '6df105669f4064638a26933a73ed8411'),
     MD + r"\DO328JET_Exterior.bin": (ST + r"\DO328JET_Exterior.bin", '66a9102f56f5fbfa0ad235dc202a7043', '0b393aaea0749d72b3cd191ca0339081')}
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
if 'flightsimulator2024.exe' in tl or 'fspackagetool.exe' in tl: bad.append('the sim or a package build is running')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if md5f(p) != m: bad.append('changed since v1.20: ' + os.path.basename(p))
g = json.load(open(ST + r"\DO328JET_Exterior.gltf", encoding='utf-8'))
R['skins'] = [s.get('name') for s in g.get('skins', [])]
if 'WFX_Skin_Boots' in R['skins'] or len(R['skins']) != 7: bad.append('skins %s' % R['skins'])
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
