# DO328JET v0.95 deploy - LH/RH side consoles: tiller 90 deg rest heading + r8 shape + placard text, console light pocket r2 (lamp under the
# lip, dimmer set moved with it), side CB panels r9 (zigzag strips, breakers 45 deg down), console-light emitters moved under the new lens,
# LTX lettering quads lifted to 0.5 mm (squawk: "new textured text flickers in the sim").
# the author 10-22: "That all looks much better. Deploy push commit", then on the flicker fix "Sounds great you are good to deploy".
#   Export blender\_export_v095 (main after the ltp r2 + cb r9 swaps + LTX lift); check with tools\ck\v095\_v095_check.py.
#   Copies: Interior .gltf / .bin (+ Exterior if EXT) ; systems.cfg: ONLY lightdef.20 / .21 lines replaced (console lights 7LR / 8LR).
# BASE md5 guards (v0.94 deployed files).  DRY = True (default): verify only.  Backups -> blender\_deploy_v095_backup.
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True); EXT = globals().get('EXT', False)
EXP = r"C:\dev\do328jet\blender\_export_v095b"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"
BK = r"C:\dev\do328jet\blender\_deploy_v095_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v095\_v095_deploy_result%s.json" % ('_dry' if DRY else '')
NEW = json.load(open(r"C:\dev\do328jet\blender\tools\ck\v095\_v095_deploy_md5.json"))
F = {'DO328JET_Interior.gltf': 'd921e6717f21eb2012516b52aaa18824', 'DO328JET_Interior.bin': '0ebb8a2608bf8d26fd51003e9e71fb26'}
if EXT: F.update({'DO328JET_Exterior.gltf': '9572456265f8f779f0645484fa9c12d3', 'DO328JET_Exterior.bin': '88e0e0b98cbbc8b2dd42ce69d733f20d'})
SYS = PKG + r"\systems.cfg"; SYS_BASE = '846779ca57cbacadcd2cf700780da74d'
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'ext': EXT}; bad = []
for n, mb in F.items():
    s, d = os.path.join(EXP, n), os.path.join(MD, n); hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R[n] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs is None or hs != NEW.get(n): bad.append('new ' + n)
    if hd != mb: bad.append('base ' + n)
# systems.cfg: replace exactly the two console lightdef lines
raw = open(SYS, 'rb').read(); txt = raw.decode('utf-8')
if hashlib.md5(raw).hexdigest() != SYS_BASE: bad.append('base systems.cfg')
newtxt = txt
for k, line in NEW['lightdefs'].items():
    pat = re.compile(r'^lightdef\.%s = [^\r\n]*(?=\r?$)' % k, re.M); m = pat.findall(newtxt)
    if len(m) != 1: bad.append('lightdef.%s found %d times' % (k, len(m))); continue
    R['lightdef.%s' % k] = {'old': m[0], 'new': line}
    newtxt = pat.sub(lambda _m, _l=line: _l, newtxt)
dl = [(a, b) for a, b in zip(txt.splitlines(), newtxt.splitlines()) if a != b]
if len(dl) != len(NEW['lightdefs']) or len(txt.splitlines()) != len(newtxt.splitlines()): bad.append('systems.cfg diff is not just the lightdef lines: %d' % len(dl))
R['sys_diff_lines'] = len(dl)
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
old_uris = set(os.listdir(PKG + r"\texture"))
for u in sorted({i.get('uri', '').split('/')[-1] for i in g.get('images', [])}):
    if u not in old_uris: bad.append('glTF references a texture that is not in the package: ' + u)
xml = open(os.path.join(MD, 'DO328JET_Interior.xml'), encoding='utf-8').read()
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xml)) | set(re.findall(r'Node="([^"]+)"', xml)); ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xml))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
mn = sorted(i for i in ids if i not in nodes); ma = sorted(a for a in ans if a not in anims)
if mn: bad.append('xml nodes missing: ' + ', '.join(mn[:10]))
if ma: bad.append('xml anims missing: ' + ', '.join(ma[:10]))
R['xml'] = [len(ids), len(ans)]; R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    shutil.copy2(SYS, os.path.join(BK, 'systems.cfg')); R['backup'].append(('systems.cfg', md5f(os.path.join(BK, 'systems.cfg'))[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    open(SYS, 'wb').write(newtxt.encode('utf-8'))
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW[n] for n in F}
    R['post']['systems.cfg'] = open(SYS, 'rb').read().decode('utf-8') == newtxt; R['sys_md5'] = md5f(SYS)[:8]
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
