# DO328JET v1.63 deploy - two Memphis fixes from the author's v1.62 sim check:
#  1 blank plate box round the painted N328SC: panel.noreg\panel.cfg gains [VPainting02] painting the exterior plates with a TRANSPARENT
#    registration (font_color=transparent), so the plate decal is fully clear instead of its plain white base (the white livery shows the
#    gauge background is clear).  Repo: cfg\make_cfg.py (writes the same file).
#  2 "splash of purple on the airstairs": texture.MEMPHIS\DO328_FUS_ALBD.PNG with the airstair hardware (stairs, door structure, frame /
#    jamb, flip step, step lights, stowed rails), the baggage / service door arms and the door panels' inside / edge faces back to the
#    default colours (tools\livery\doorfix\cloud\mem_doorfix.py r2; texels shared with any other face untouched).
# No model or main change.
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v163_backup\{package,repo}.  Undo = copy them back.
import os, shutil, hashlib, json, subprocess, re
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v163"; REPO = r"C:\dev\do328jet"; MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
BK = r"D:\do328_work\deploy_backups\_deploy_v163_backup"
OUT = REPO + r"\blender\tools\ck\v163\_v163_deploy_result%s.json" % ('_dry' if DRY else '')
F = {r"panel.noreg\panel.cfg": (ST + r"\pkg\panel.noreg\panel.cfg", 'b3c41371', 'db7f5121'),
     r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": (r"C:\dev\do328jet\_stage\doorfix\r1\DO328_FUS_ALBD.PNG", '14711c33', '63710d76')}
RF = {r"cfg\make_cfg.py": (REPO + r"\blender\tools\ck\v163\make_cfg_v163.py", '14c0e586', '6811315e')}
SAME = {r"panel\panel.cfg": 'a8e09aa6', r"aircraft.cfg": 'bea50b09', r"model\DO328JET_Exterior.gltf": 'b0914df6', r"model\DO328JET_Exterior.bin": '16bc7a51',
        r"texture\DO328_FUS_ALBD.PNG": 'fe01f567', r"texture\DO328_FUS_COMP.PNG": '6cf05505', r"texture.MEMPHIS\texture.cfg": 'any'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
R = {'dry': DRY, 'files': {}, 'repo': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
R['main_md5'] = m8(MAINF)
for rel, (s, mn, mb) in F.items():
    hs, hd = m8(s), m8(os.path.join(AC, rel)); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
for rel, (s, mn, mb) in RF.items():
    hs, hd = m8(s), m8(os.path.join(REPO, rel)); R['repo'][rel] = {'new': hs, 'current': hd}
    if hs != mn: bad.append('repo source ' + rel)
    if hd != mb: bad.append('repo base ' + rel)
for rel, m in SAME.items():
    if m == 'any':
        if not os.path.exists(os.path.join(AC, rel)): bad.append('missing: ' + rel)
    elif m8(os.path.join(AC, rel)) != m: bad.append('changed since v1.62: ' + rel)
# content guard: new noreg = deployed noreg (header comment aside) + one [VPainting02] identical to panel.cfg's except the transparent font
try:
    secs = lambda t: re.findall(r'^\[([^\]]+)\]', t, re.M)
    def sect(t, name):
        m = re.search(r'^\[' + re.escape(name) + r'\]\s*\n(.*?)(?=^\[|\Z)', t, re.M | re.S)
        return [l.strip() for l in m.group(1).splitlines() if l.strip() and not l.strip().startswith(';')] if m else None
    old = open(os.path.join(AC, r"panel.noreg\panel.cfg"), encoding='utf-8').read(); new = open(F[r"panel.noreg\panel.cfg"][0], encoding='utf-8').read()
    pan = open(os.path.join(AC, r"panel\panel.cfg"), encoding='utf-8').read()
    strip = lambda t: [l for l in t.splitlines() if not l.startswith(';')]
    if secs(new) != secs(old) + ['VPainting02']: bad.append('noreg sections: %s' % secs(new)[-3:])
    if secs(new) != secs(pan): bad.append('noreg sections differ from panel.cfg')
    if [l for l in strip(new) if l.strip()][:len([l for l in strip(old) if l.strip()])] != [l for l in strip(old) if l.strip()]: bad.append('noreg body changed before the new section')
    vp_new, vp_pan = sect(new, 'VPainting02'), sect(pan, 'VPainting02')
    R['vp02_noreg'] = vp_new
    if [l.replace('font_color=transparent', 'font_color=black') for l in vp_new] != vp_pan: bad.append('noreg VPainting02 differs from panel.cfg beyond the font colour')
    if not any('font_color=transparent' in l for l in vp_new): bad.append('noreg VPainting02 font is not transparent')
    for s_ in secs(old):
        if sect(new, s_) != sect(old, s_): bad.append('section changed: ' + s_)
except Exception as _e: bad.append('content guard failed: %r' % (_e,))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []
    for rel, (s, mn, mb) in F.items():
        b = os.path.join(BK, 'package', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b); R['backup'].append((rel, m8(b) == mb))
    for rel, (s, mn, mb) in RF.items():
        b = os.path.join(BK, 'repo', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(REPO, rel), b); R['backup'].append((rel, m8(b) == mb))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed')
    for rel, (s, mn, mb) in F.items(): shutil.copy2(s, os.path.join(AC, rel))
    for rel, (s, mn, mb) in RF.items(): shutil.copy2(s, os.path.join(REPO, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn for rel, (s, mn, mb) in F.items()}
    R['post'].update({rel: m8(os.path.join(REPO, rel)) == mn for rel, (s, mn, mb) in RF.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
