# DO328JET v1.68 deploy - paint kit extras: a WHITE sim-painted registration for dark liveries (panel = "whitereg").
#  New file panel.whitereg\panel.cfg = panel\panel.cfg with [VPainting02] painting the exterior registration in white (the cockpit
#  placard, VPainting01, stays black on its white label).  No livery uses it yet; the livery-package test (tools\ck\v168\livery_test)
#  does.  Repo: cfg\make_cfg.py writes it with the other two panels.  Runs after v1.67 (repo chain); the package part is independent.
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
#   (DRY with g['PRE167'] = True checks the repo step against the staged v1.67 make_cfg, as if v1.66 / v1.67 were deployed)
# Backups -> D:\do328_work\deploy_backups\_deploy_v168_backup\repo.  Undo = copy it back + delete panel.whitereg.
import os, shutil, hashlib, json, subprocess, re
DRY = globals().get('DRY', True); PRE167 = globals().get('PRE167', False); assert DRY or not PRE167
ST = r"C:\dev\do328jet\_stage\v168\pkg"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
BK = r"D:\do328_work\deploy_backups\_deploy_v168_backup"
OUT = REPO + r"\blender\tools\ck\v168\_v168_deploy_result%s.json" % (('_dry_pre167' if PRE167 else '_dry') if DRY else '')
F = {r"panel.whitereg\panel.cfg": ('2a7af306', None)}
RF = {r"cfg\make_cfg.py": (REPO + r"\blender\tools\ck\v168\make_cfg_v168.py", '723bfc26', 'f48edd58')}
SAME = {r"panel\panel.cfg": 'a8e09aa6', r"panel.noreg\panel.cfg": 'b3c41371', r"aircraft.cfg": 'bea50b09'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
R = {'dry': DRY, 'files': {}, 'repo': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
for rel, (mn, mb) in F.items():
    hs, hd = m8(os.path.join(ST, rel)), m8(os.path.join(AC, rel)); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel + (' (exists already)' if mb is None else ''))
for rel, (s, mn, mb) in RF.items():
    cur = REPO + r"\blender\tools\ck\v167\make_cfg_v167.py" if PRE167 else os.path.join(REPO, rel)
    hs, hd = m8(s), m8(cur); R['repo'][rel] = {'new': hs, 'current': hd}
    if hs != mn: bad.append('repo source ' + rel)
    if hd != mb: bad.append('repo base ' + rel + (' (v1.67 not deployed yet?)' if not PRE167 else ''))
for rel, m in SAME.items():
    if m8(os.path.join(AC, rel)) != m: bad.append('changed: %s (%s)' % (rel, m8(os.path.join(AC, rel))))
# content guard: whitereg = panel.cfg + 2 header comment lines, [VPainting02] identical except font white and its 2 comment lines
try:
    secs = lambda t: re.findall(r'^\[([^\]]+)\]', t, re.M)
    def sect(t, name):
        m = re.search(r'^\[' + re.escape(name) + r'\]\s*\n(.*?)(?=^\[|^;|\Z)', t, re.M | re.S)
        return [l.strip() for l in m.group(1).splitlines() if l.strip()] if m else None
    pan = open(os.path.join(AC, r"panel\panel.cfg"), encoding='utf-8', newline='').read()
    new = open(os.path.join(ST, r"panel.whitereg\panel.cfg"), encoding='utf-8', newline='').read()
    if secs(new) != secs(pan): bad.append('whitereg sections differ from panel.cfg')
    for s_ in secs(pan):
        a, b = sect(pan, s_), sect(new, s_)
        if s_ == 'VPainting02': b = [l.replace('font_color=white', 'font_color=black') for l in b]
        if a != b: bad.append('section differs: ' + s_)
    R['vp02'] = sect(new, 'VPainting02')
    if sum('font_color=white' in l for l in new.splitlines()) != 1: bad.append('white font count')
    nc = lambda t: [l for l in t.splitlines() if not l.startswith(';')]
    if nc(new) != [l.replace('font_color=black, 0, 0, 2048', 'font_color=white, 0, 0, 2048') for l in nc(pan)]: bad.append('non-comment lines differ beyond the font')
    if '\r\n' not in new or new.count('\n') != new.count('\r\n'): bad.append('line endings')
except Exception as _e: bad.append('content guard failed: %r' % (_e,))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []; R['created'] = []
    for rel, (s, mn, mb) in RF.items():
        b = os.path.join(BK, 'repo', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(REPO, rel), b); R['backup'].append((rel, m8(b) == mb))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed')
    for rel, (mn, mb) in F.items():
        d = os.path.join(AC, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(ST, rel), d); R['created'].append(rel)
    for rel, (s, mn, mb) in RF.items(): shutil.copy2(s, os.path.join(REPO, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn for rel, (mn, mb) in F.items()}
    R['post'].update({rel: m8(os.path.join(REPO, rel)) == mn for rel, (s, mn, mb) in RF.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
