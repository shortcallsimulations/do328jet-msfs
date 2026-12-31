# DO328JET v1.44 deploy - avionics (the author 2026-10-28 list + preview sheet: 'Avionics look good I like the thin text for the FMA'):
#   PFD: CP flight director -> cross-pointer aircraft symbol (L wings + centre square, yellow outline), thinner cross bars on top; FMA mode
#        text in D-DIN Condensed regular (new font file DU\fonts\D-DINCondensed.ttf, family D328DUCR in DuFont.css).
#   MFD: DISPLAY / RADAR / SYSTEM / FMS submenus redraw only the menu text (full blank only on a format change); content squeezed below the
#        26 px bezel overhang.
#   EICAS: menu in the MFD font / spacing, always displayed (the author: 'it should always be there'); content below the bezel overhang.
#   No cfg / XML / model change: Build All + reload the aircraft.  Runs after v1.43 (its interior files are in SAME).
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v144_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v144\du"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"; DU = INS + r"\DU"
BK = r"D:\do328_work\deploy_backups\_deploy_v144_backup"
OUT = REPO + r"\blender\tools\ck\v144\_v144_deploy_result%s.json" % ('_dry' if DRY else '')
F = {DU + r"\Pfd.js": (ST + r"\Pfd.js", 'bda4e0b204993f6ad19b5ff885709dc5', '8323f12378a317b5453459ac9ee69b65'),
     DU + r"\Mfd.js": (ST + r"\Mfd.js", '63647496165bc67fd30b4ed8aaa03825', '1bfaf2dd20239d8b38142af6612fd6ff'),
     DU + r"\Eicas.js": (ST + r"\Eicas.js", '01b7cb4edef2208a6c2c96e7ed679638', '8c118cd7f876d37aca4b04868cc61525'),
     DU + r"\DuFont.css": (ST + r"\DuFont.css", 'ef2ed6c7217ab27001002c8f252740ca', 'c747d72e21209d1933a32090e880e8fc'),
     DU + r"\fonts\D-DINCondensed.ttf": (ST + r"\fonts\D-DINCondensed.ttf", '3913d9c8124e00b27c7c63b747aa0a50', None)}   # new file
SAME = {MD + r"\DO328JET_Interior.gltf": '075576591b507d9c8cb36c3c1369b21e', MD + r"\DO328JET_Interior.bin": '59d2a1c96433a35063d9463d580a71b8',
        DU + r"\Pfd.html": '2d29f408c5867f9173ea25c910e0da1a', DU + r"\Mfd.html": '7b48d5ad43b9892ff1769ab9343394e3',
        DU + r"\Eicas.html": '74c002526f40275ae4b392f94dee69c3',
        INS + r"\Fms\Fms.js": 'd44928c31e98889f8478ec2102697237', INS + r"\Systems\SystemsHost.js": 'abb8fd9dbc74ebeb0ba469be48876b4f'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl: bad.append('the sim is running')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'absent')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.43: ' + os.path.basename(p))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        if mb is None: R['backup'].append((os.path.basename(d), 'new file')); continue
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    for d, (s, mn, mb) in F.items():
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] is True or x[1] == 'new file' for x in R['backup'])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
