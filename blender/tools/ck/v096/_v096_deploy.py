# DO328JET v0.96 deploy - crew seat rails 4.6 -> 2.0 deg (the author 10-22: "Let's go about 2°" after the TMJ 25-8 check: angled tracks).
#   Export blender\_export_v096 (main after seat_rails_bg.py); check with tools\ck\v096\_v096_check.py.
#   Copies: Interior .gltf / .bin only.  BASE md5 guards (v0.95 deployed Interior).  DRY = True (default): verify only.
#   Backups -> blender\_deploy_v096_backup.
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True); EXT = globals().get('EXT', False)
EXP = r"C:\dev\do328jet\blender\_export_v096"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"
BK = r"C:\dev\do328jet\blender\_deploy_v096_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v096\_v096_deploy_result%s.json" % ('_dry' if DRY else '')
NEW = json.load(open(r"C:\dev\do328jet\blender\tools\ck\v096\_v096_deploy_md5.json"))
F = {'DO328JET_Interior.gltf': 'ae65c05a886d1e7e95a8a7e630766b32', 'DO328JET_Interior.bin': '67e2e5fbbde42226a4fdb688c2acf1cf'}
if EXT: F.update({'DO328JET_Exterior.gltf': '9572456265f8f779f0645484fa9c12d3', 'DO328JET_Exterior.bin': '88e0e0b98cbbc8b2dd42ce69d733f20d'})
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
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW[n] for n in F}
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
