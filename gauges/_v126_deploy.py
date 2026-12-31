# DO328JET v1.26 deploy - MFD / PFD artwork pass from the author's OY-NCJ / OY-NCW frames (2026-10-25 night): "on the real MFD some of the text
#   is a little bit larger ... Also groundspeed should be purple and another small box underneath it (where TERR FAIL is displayed)",
#   "Same thing with the PFD ... the cyan solid and magenta hollow speed bug ... are arrows on the outside of the speed tape vs brackets on
#   the inside ... Also same thing with text size", "Same with the altitude selector, during the climb it's pinned to the top until it
#   comes into view".
#   - du/MapPage.ts: data rows / idents / heading box / range labels / profile labels larger (frames rectified onto the raster); GS value
#     magenta; a cyan line under the GS row closes the SAT / TAS / GS box (EGPWS field below it).
#   - du/PfdPage.ts: IAS + FMS speed bugs = triangles outside the tape's right edge, parked at the tape end when off-scale; ALT select bug
#     = triangle outside the tape's left edge, parked top / bottom; selected IAS / ALT, Mach, baro, MDA / DH (now on the baro row), nav
#     source, DME, HDG / CRS and the readout digits larger; the selected-altitude box off; altitude readout box 8 px wider.
#   Mfd.js + Pfd.js only (Eicas.js unchanged).  Needs Build All + aircraft reload.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v126_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v126"; REPO = r"C:\dev\do328jet"; SRC = REPO + r"\gauges\ts\src"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v126_backup"
OUT = REPO + r"\gauges\_v126_deploy_result%s.json" % ('_dry' if DRY else '')
F = {INS + r"\DU\Mfd.js": (ST + r"\Mfd.js", '453a607f740f26bd2a6d993b9315b0b2', '3198190acab03fd4da31b35e6023e1f2'),
     INS + r"\DU\Pfd.js": (ST + r"\Pfd.js", 'ce79031ce454ba007a1eb1d2c8bdfa50', 'f2f2385716091faf83fa408ccaf8d4d2'),
     SRC + r"\du\MapPage.ts": (ST + r"\MapPage.ts", 'efbf96701786b4b516469f0c4c5909cf', '2d567925908b4ffbf34b3b09521be734'),
     SRC + r"\du\PfdPage.ts": (ST + r"\PfdPage.ts", '1640612a1f2fd248834fa2110e6574c7', 'ace844558a3302bb741f5abae9c834b4')}
SAME = {INS + r"\DU\Eicas.js": 'aef9c4132d332789650d9d011c916866', INS + r"\Systems\SystemsHost.js": 'cd38483f4ca54027a5067ec2f14da14c'}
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.25: ' + os.path.basename(p))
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
