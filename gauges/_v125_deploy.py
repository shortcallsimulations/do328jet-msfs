# DO328JET v1.25 deploy - avionics squawks from the author's real-aircraft frames (2026-10-25 night).
#   - MFD map (du/MapPage.ts): TOC / TOD = white hollow diamond on the path with '*TOC' / '*TOD' (asterisk + name, white) to its left (was a
#     green circle, name right); the profile band shows the same diamond at the TOD and now the TOC (no label).  The whole route line is
#     green (was: active leg green, the rest white; missed approach stays cyan - INFERRED).
#   - MFD (du/MfdInstrument.tsx): SYSTEM 1/3 - 3/3 with no system page selected = blank display (menu only).  Redraw lag after a bezel key
#     (the author's OY-NCW video, 'slow refresh rate'): a menu change blanks everything for 0.5 s, a page change shows the page 0.25 s late.
#   - EICAS (du/EicasPage.ts, also the MFD's reversion EICAS): no 'V/S' label in the cabin block.
#   - PFD + AP (du/PfdPage.ts, systems/ApLogic.ts): VNAV speed advisory only - VFLCH flies the pilot's cyan IAS bug (an unset bug syncs to
#     the present IAS); the FMS speed is the hollow magenta bug only (v0.90's magenta readout off); the sim's IAS var is no longer written.
#   - Mfd.js also carries the source changes not in the deployed 65a4f096: reversion EICAS 'END', shared/Wb.ts seat literals, the
#     profile band clip-path.
#   Gauges only.  Needs Build All + aircraft reload.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v125_backup.
#   g = {'DRY': True, 'ALLOW_SIM': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v125"; REPO = r"C:\dev\do328jet"; SRC = REPO + r"\gauges\ts\src"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v125_backup"
OUT = REPO + r"\gauges\_v125_deploy_result%s.json" % ('_dry' if DRY else '')
F = {INS + r"\DU\Mfd.js": (ST + r"\Mfd.js", '3198190acab03fd4da31b35e6023e1f2', '65a4f09685d519b54a946711a5277b4c'),
     INS + r"\DU\Eicas.js": (ST + r"\Eicas.js", 'aef9c4132d332789650d9d011c916866', '480988ce6631597e89d926c0eb9c3b0a'),
     INS + r"\DU\Pfd.js": (ST + r"\Pfd.js", 'f2f2385716091faf83fa408ccaf8d4d2', '34cf0d8bdb0f8fff0eee1bd42fe662e9'),
     INS + r"\Systems\SystemsHost.js": (ST + r"\SystemsHost.js", 'cd38483f4ca54027a5067ec2f14da14c', '5ceddac6513bb3778830a8501c933086'),
     SRC + r"\du\MapPage.ts": (ST + r"\MapPage.ts", '2d567925908b4ffbf34b3b09521be734', '34fc9bbf1fa31a55f5d8530b090c4043'),
     SRC + r"\du\MfdInstrument.tsx": (ST + r"\MfdInstrument.tsx", 'f363409fc338db3cf525054e3689e6aa', '29238cb23de68f2d526e1d5329bd6dc7'),
     SRC + r"\du\EicasPage.ts": (ST + r"\EicasPage.ts", 'd7e11a920bf2894d8e082d6f758ca972', '67ced13a72328547da0b39dc1d51606b'),
     SRC + r"\du\PfdPage.ts": (ST + r"\PfdPage.ts", 'ace844558a3302bb741f5abae9c834b4', 'dfa22eef9a6b47e80712b557cfdcc761'),
     SRC + r"\systems\ApLogic.ts": (ST + r"\ApLogic.ts", '3150d685363a9ce05cc7eadefc89e371', '32ff50eb807988a6ceabe207e74ada72')}
SAME = {AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\flight_model.cfg": '537ba2ce3ad852d818643cefb7fb63ad',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058', AC + r"\ai.cfg": '107a85923e449bcc496793f594d308d6',
        MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad', INS + r"\Fms\Fms.js": '2047a6f98dd656b1e55ef4244b9d594a'}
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.24e: ' + os.path.basename(p))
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
