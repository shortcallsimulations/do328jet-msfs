# DO328JET v1.24a deploy - flight-model batch from the 2026-10-25 sign-off flight (claude/fm_signoff_flight_20261025.md).
#   the author 2026-10-25: balloon "I agree with you and the excessive balloon. I'll go with your suggestion" (hands-off 0 -> 12 at 200 kt about
#   +1,000-1,500 fpm / 3-4 deg); roll "Agreed roll rate could use reduction"; climb / drag "Drag first and climb second sounds good".
#   - flight_model.cfg: FLAPS.0 add aft -2.1 / -2.5 / -2.8 -> -3.6 / -3.8 / -3.8 ft (flap lift further aft: ~75 % of the residual nose-up
#     flap moment removed); [FLIGHT_TUNING] induced_drag_scalar 2.5 -> 3.3 (realised induced k 0.027 -> ~0.036, the v0.25b intent; CD0 left);
#     aileron_effectiveness 0.45 -> 0.30; [AIRPLANE_GEOMETRY] aileron_to_spoileron_gain 1.6 -> 1.05 (roll ~45 -> ~30 deg/s at 200 kt).
#   - ai.cfg: rollPID x 1.5 (= 0.45 / 0.30) so the sim's bank hold under our HDG / LOC / LNAV laws keeps its fitted response.
#   - repo cfg/make_cfg.py: the same values + notes (FLAP_AFT, the three keys).  Climb N1 rating unchanged (predicted chart residual after
#     the drag change +11 / -16 / -3 % at FL225 / 275 / 325 - mixed sign; re-fly at the MAX CLIMB detent first).
#   All ESTIMATED - verified only by the re-test card.  Needs Build All + a full sim restart.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v124a_backup.
#   g = {'DRY': True, 'ALLOW_SIM': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v124"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v124a_backup"
OUT = REPO + r"\blender\tools\ck\v124\_v124a_deploy_result%s.json" % ('_dry' if DRY else '')
N = ST + r"\new"
F = {AC + r"\flight_model.cfg": (N + r"\flight_model.cfg", '7c0053b713fb864a6075fabe3e5327bb', '1b019a339ef7261a3de6b0b680fc7431'),
     AC + r"\ai.cfg": (N + r"\ai.cfg", '489415308a87f515a5e147661083c991', 'af42ea3f002289a1bdd51385d2334781'),
     REPO + r"\cfg\make_cfg.py": (N + r"\make_cfg.py", '5b03869393e7f6f0b0ee5bc2103d6c17', '19e077e23257f569fef827696aabf613')}
SAME = {AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        INS + r"\Systems\SystemsHost.js": '26f3a97f5a577b597603017def96a779'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl and not globals().get('ALLOW_SIM'): bad.append('the sim is running (set ALLOW_SIM to build in DevMode)')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.23b: ' + os.path.basename(p))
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
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
