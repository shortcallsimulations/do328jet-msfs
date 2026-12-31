# DO328JET v1.24c deploy - EICAS CAS 'END' marker.  the author 2026-10-25 (after the test flight): "Perfect I'm done with the sim now you can deploy".
#   Photos (UHQ cockpit + the author's 5 airliners.net shots): white 'END' centred in the CAS field on the line after the last message; alone on
#   the first line with no messages.  gauges/ts/src/du/EicasPage.ts; bundle rebuilt also carries the shared/Wb.ts seat-layout literals
#   already in the other bundles.  Mfd.js (reversion EICAS) NOT changed.  Needs Build All + aircraft reload.
# DRY = True (default): verify only.  Backup -> D:\do328_work\deploy_backups\_deploy_v124c_backup.
import os, shutil, hashlib, json
DRY = globals().get('DRY', True)
REPO = r"C:\dev\do328jet"; ST = REPO + r"\_stage\v124\eicas\Eicas.js"
DST = r"C:\dev\msfs\DO328-Jet\PackageSources\html_ui\Pages\VCockpit\Instruments\DO328\DU\Eicas.js"
NEW = '480988ce6631597e89d926c0eb9c3b0a'; BASE = 'a7f13add0067892e9926556addfa6b20'
BK = r"D:\do328_work\deploy_backups\_deploy_v124c_backup"
OUT = REPO + r"\gauges\_v124c_deploy_result%s.json" % ('_dry' if DRY else '')
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
hs = md5f(ST) if os.path.exists(ST) else None; hd = md5f(DST) if os.path.exists(DST) else None
R['new'] = (hs or 'missing')[:8]; R['deployed'] = (hd or 'missing')[:8]
if hs != NEW: bad.append('source Eicas.js')
if hd != BASE: bad.append('base Eicas.js')
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); b = os.path.join(BK, 'Eicas.js'); shutil.copy2(DST, b); R['backup_ok'] = md5f(b) == BASE
    shutil.copy2(ST, DST); R['post_ok'] = md5f(DST) == NEW
    R['ok'] = R['backup_ok'] and R['post_ok']
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
