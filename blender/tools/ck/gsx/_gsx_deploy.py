# DO328JET v1.20 deploy - GSX door / passenger-stair audit (the author 2026-10-25: "Are you able to take a look at the gsx door and pax stair
#   locations?").  No model change.  Copies:
#   the author 2026-10-25: "You can deploy and fix the stairs.  I seem to remember having the profile in the package giving an error when I
#   went to build in the sim" -> NOT copied into PackageSources (guard: no gsx.cfg there).
#   - gsx.cfg (embedded stair along the airstair treads to the ground, service door z to its v1.13 sill, baggage door z / ceiling to the
#     loading sill) -> the author's %APPDATA% GSX profile (what GSX loads; old file kept as gsx.cfg.v119bak + backup), repo cfg/gsx.cfg and
#     the project-root copy C:\dev\msfs\DO328-Jet\gsx.cfg (kept in sync).
#   - flight_model.cfg: interactive_point.1 / .2 vertical only (service 1.89 -> 1.76, baggage 1.88 -> 1.82 WL; = make_cfg output lines).
#   - repo cfg/positions.py / .json (the same two ipoints), tools\ck\gsx audit + sheet scripts, flighttest/v1.20_gsx.md.
# Unchanged (md5-guarded): aircraft.cfg, systems.cfg, Exterior.xml, Interior.xml.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v120_backup.
#   g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v120"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
APP = os.path.join(os.environ['APPDATA'], 'Virtuali', 'Airplanes', 'dornier328jet', 'gsx.cfg')
BK = r"D:\do328_work\deploy_backups\_deploy_v120_backup"
OUT = REPO + r"\blender\tools\ck\gsx\_gsx_deploy_result%s.json" % ('_dry' if DRY else '')
GSX_NEW = '3a66933ef14cd4cad6929af58b4af2c4'
F = {  # destination: (source, new md5, deployed md5; None = new file)
    APP: (ST + r"\gsx.cfg", GSX_NEW, '39ff395f6c5e637c9da9e4a4a861add5'),
    REPO + r"\cfg\gsx.cfg": (ST + r"\gsx.cfg", GSX_NEW, '962cc2326160f458c278adbda6e78781'),
    r"C:\dev\msfs\DO328-Jet\gsx.cfg": (ST + r"\gsx.cfg", GSX_NEW, '962cc2326160f458c278adbda6e78781'),
    AC + r"\flight_model.cfg": (ST + r"\flight_model.cfg", '1b019a339ef7261a3de6b0b680fc7431', '476924b581678e6983cd5a4d4038da97'),
    REPO + r"\cfg\positions.py": (ST + r"\positions.py", '2eb2688b6f7b99ff581bc88f81b604be', 'bf4f530a49867feedee46769e36ad0e5'),
    REPO + r"\cfg\positions.json": (ST + r"\positions.json", 'f921d79eb69749c901d6ddf53c5b6fd7', 'e5c8934bf5aad7d2008e85e376310cf4'),
    REPO + r"\flighttest\v1.20_gsx.md": (ST + r"\v1.20_gsx.md", 'a66bd0650033cc0b66a9837d1beab411', None),
}
SAME = {AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad'}
def md5f(p):
    with open(p, 'rb') as f: return hashlib.md5(f.read()).hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
if 'FlightSimulator2024.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq FlightSimulator2024.exe'], capture_output=True, text=True).stdout:
    bad.append('the sim is running')
NEWMD5 = globals().get('NEWMD5') or {}
for d, (s, mn, mb) in F.items():
    mn = mn or NEWMD5.get(os.path.basename(d))
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][d] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if not mn or hs != mn: bad.append('source ' + d)
    if hd != mb: bad.append('base ' + d)
    F[d] = (s, mn, mb)
if os.path.exists(AC + r"\gsx.cfg"): bad.append('a gsx.cfg is in the SimObject source folder (breaks Build All)')
for p, m in SAME.items():
    if md5f(p) != m: bad.append('changed since v1.19: ' + os.path.basename(p))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for i, (d, (s, mn, mb)) in enumerate(F.items()):
        if mb is None: continue
        b = os.path.join(BK, '%02d_%s' % (i, os.path.basename(d))); shutil.copy2(d, b); R['backup'].append((d, md5f(b) == mb))
    if os.path.exists(APP + '.v119bak'): raise RuntimeError('exists: ' + APP + '.v119bak')
    shutil.copy2(APP, APP + '.v119bak')            # the author's old profile, next to the new one
    for d, (s, mn, mb) in F.items():
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d)
    R['post'] = {d: md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
