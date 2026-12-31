# DO328JET v1.65 deploy - de-ice boot texture r2b (black rubber, tube lines toned down to 55 % (the author: 'slightly more lowkey'), spanwise tube lines, grey spanwise scuffs, worn leading edge; claude/boots_texture_status.md).
# the author on r1 + his reference photos (328 prop): spanwise confirmed, "for all of ours let's do black".  Texture-only: model, FUS / NAC / GDR / DET unchanged.
# 7 package files (sources _stage\boots\out_r2b, made by tools\boots\cloud\boots_tex.py r2b: 0.028 40,40,42 0.55 on the shipped maps; only boot texels + their 8 px padding change).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v165_backup\package.  Undo = copy them back.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; S = r"C:\dev\do328jet\_stage\boots\out_r2b"
BK = r"D:\do328_work\deploy_backups\_deploy_v165_backup\package"
OUT = r"C:\dev\do328jet\blender\tools\ck\v165\_v165_deploy_result%s.json" % ('_dry' if DRY else '')
F = {r"texture\DO328_WNG_ALBD.PNG": ('DO328_WNG_ALBD.PNG', '14245240', '3a036e38'), r"texture\DO328_WNG_COMP.PNG": ('DO328_WNG_COMP.PNG', 'b6d0b4a9', 'aff0202b'),
     r"texture\DO328_WNG_NORM.PNG": ('DO328_WNG_NORM.PNG', '730af12b', '4e8c7fa7'), r"texture\DO328_TAIL_ALBD.PNG": ('DO328_TAIL_ALBD.PNG', '7504575d', '0bb23b05'),
     r"texture\DO328_TAIL_COMP.PNG": ('DO328_TAIL_COMP.PNG', '847095fa', '8c5af336'), r"texture\DO328_TAIL_NORM.PNG": ('DO328_TAIL_NORM.PNG', '7ffb97ce', '2f20af0c'),
     r"texture.MEMPHIS\DO328_TAIL_ALBD.PNG": ('mem_DO328_TAIL_ALBD.PNG', '06fb29cc', 'e412131b')}
SAME = {r"model\DO328JET_Exterior.gltf": '71a8d1e4', r"model\DO328JET_Exterior.bin": '54b5c16e', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"texture\DO328_NAC_ALBD.PNG": 'a95deed3', r"texture\DO328_NAC_COMP.PNG": '607b01ed', r"texture\DO328_NAC_NORM.PNG": '9ec6c64f',
        r"texture\DO328_FUS_ALBD.PNG": 'fe01f567', r"texture\DO328_FUS_COMP.PNG": '6cf05505', r"texture\DO328_FUS_NORM.PNG": 'f19f44e1',
        r"texture\DO328_GDR_ALBD.PNG": 'ffd29404', r"texture\DO328_DET_ALBD.PNG": '5fe81c9a', r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": '14711c33',
        r"texture.MEMPHIS\DO328_NAC_ALBD.PNG": 'e81726cb', r"texture\DO328_WNG_NORM.PNG.xml": 'c6b76280', r"texture\DO328_TAIL_NORM.PNG.xml": 'c6b76280',
        r"panel\panel.cfg": 'a8e09aa6', r"panel.noreg\panel.cfg": 'b3c41371', r"aircraft.cfg": 'bea50b09'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
def ihdr(p):
    b = open(p, 'rb').read(33); return (int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big'), b[24], b[25])
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
for rel, (src, mn, mb) in F.items():
    s = os.path.join(S, src); d = os.path.join(AC, rel); hs, hd = m8(s), m8(d)
    R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
    try:
        if ihdr(s) != ihdr(d): bad.append('PNG header differs: %s %s %s' % (rel, ihdr(s), ihdr(d)))
    except Exception as _e: bad.append('ihdr %s: %r' % (rel, _e))
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if m8(p) != m: bad.append('changed since v1.64: %s (%s)' % (rel, m8(p)))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = {}
    for rel, (src, mn, mb) in F.items():
        b = os.path.join(BK, rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b); R['backup'][rel] = m8(b) == mb
    if not all(R['backup'].values()): raise RuntimeError('backup check failed')
    for rel, (src, mn, mb) in F.items(): shutil.copy2(os.path.join(S, src), os.path.join(AC, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn for rel, (src, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
