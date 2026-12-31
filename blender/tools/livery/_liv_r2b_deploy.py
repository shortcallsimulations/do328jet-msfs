# DO328JET livery r2b deploy (2026-11-12): sharper Memphis maps (8K fuselage), painted pylons, grey heated inlet lips on both liveries,
# default fuselage colour map at 8K; r2b = r2 with the Memphis tail re-baked on a neutral rudder (RH fin 'SC' was broken: the
# exported rest pose has the rudder at 24 deg, so its RH skin took the LH artwork). Supersedes _liv_r2_deploy.py (never run live).  Run in the live Blender:
#   g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Replaces 6 maps (BitmapConfiguration .xml files unchanged):
#   texture\DO328_FUS_ALBD.PNG  57f2378e -> d2_FUS (8192, = deployed look at 2x)     texture\DO328_NAC_ALBD.PNG  e63d5705 -> d2_NAC (lips)
#   texture\DO328_NAC_COMP.PNG  799d4a7a -> d2_NACCOMP (lip roughness / metallic, shared by every livery)
#   texture.MEMPHIS\DO328_FUS_ALBD.PNG 81bd9ded -> m2_FUS (8192)   TAIL b18c9bc8 -> m2b_TAIL   NAC 6e1cc399 -> m2_NAC
# Guards: sim / fspackagetool not running, every target = its expected base (8-char md5 prefix), every source = its staged md5.
# Backups -> D:\do328_work\deploy_backups\_deploy_livery_r2b_backup (same relative paths).  Undo = copy the backup files back.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\livery6\r2"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
BK = r"D:\do328_work\deploy_backups\_deploy_livery_r2b_backup"
OUT = REPO + r"\blender\tools\livery\_liv_r2b_deploy_result%s.json" % ('_dry' if DRY else '')
F = {r"texture\DO328_FUS_ALBD.PNG": ('d2_FUS.PNG', '36902530', '57f2378e'),
     r"texture\DO328_NAC_ALBD.PNG": ('d2_NAC.PNG', 'a95deed3', 'e63d5705'),
     r"texture\DO328_NAC_COMP.PNG": ('d2_NACCOMP.PNG', '607b01ed', '799d4a7a'),
     r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": ('m2_FUS.PNG', '32912bb1', '81bd9ded'),
     r"texture.MEMPHIS\DO328_TAIL_ALBD.PNG": ('m2b_TAIL.PNG', '50b191ef', 'b18c9bc8'),
     r"texture.MEMPHIS\DO328_NAC_ALBD.PNG": ('m2_NAC.PNG', '665bc99f', '6e1cc399')}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
for exe in ('flightsimulator2024.exe', 'flightsimulator.exe', 'fspackagetool.exe'):
    if exe in tl: bad.append(exe + ' is running')
for rel, (src, sm, bm) in F.items():
    d = os.path.join(AC, rel); s = os.path.join(ST, src)
    hd = md5f(d)[:8] if os.path.exists(d) else 'missing'; hs = md5f(s)[:8] if os.path.exists(s) else 'missing'
    R['files'][rel] = {'deployed': hd, 'new': hs}
    if hd != bm: bad.append('target %s is %s, expected %s' % (rel, hd, bm))
    if hs != sm: bad.append('source %s is %s, expected %s' % (src, hs, sm))
    if not os.path.exists(d + '.xml'): bad.append('no BitmapConfiguration for ' + rel)
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    for rel in F:
        b = os.path.join(BK, rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b)
    R['backup'] = all(md5f(os.path.join(BK, rel))[:8] == F[rel][2] for rel in F)
    if not R['backup']: raise RuntimeError('backup check failed')
    for rel, (src, sm, bm) in F.items(): shutil.copy2(os.path.join(ST, src), os.path.join(AC, rel))
    R['post'] = {rel: md5f(os.path.join(AC, rel))[:8] == F[rel][1] for rel in F}
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
