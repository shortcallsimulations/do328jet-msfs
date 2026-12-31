# DO328JET v0.98 deploy - overhead Dzus fasteners sunk in panel-edge notches (36: U-notch r 4.7 mm open to the nearest panel edge, head
# top 0.3 mm below the face on a dark rail, receptacle rings removed), slots turned 90 deg (fore-aft, squawk #10), texture set OH
# re-unwrapped / re-baked round the notches (tex/oh/n1).  the author 10-22: "I believe the dzus fasteners have a cut out for every panel on the
# overhead like they do on the pedestal", sheet review/oh_dzus_notch_r1 -> "Deploy"; "Fasteners need to be rotated 90°".
#   Export blender\_export_v098; check with tools\ck\v098\_v098_check.py.
#   Copies: Interior .gltf / .bin + DO328_OH_ALBD / _COMP (replacing the v0.97 maps; their .xml unchanged).  Interior XML / LODs unchanged
#   (NODE_ID / ANIM_NAME present and every ILT node has its component - checked).
# BASE md5 guards (v0.97 deployed files).  DRY = True (default): verify only.  Backups -> blender\_deploy_v098_backup.
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v098"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v098_backup"
CK = r"C:\dev\do328jet\blender\tools\ck\v098"
OUT = CK + r"\_v098_deploy_result%s.json" % ('_dry' if DRY else '')
NEW = json.load(open(CK + r"\_v098_deploy_md5.json"))
F = {'DO328JET_Interior.gltf': 'd92f23714ebc981e12f506f6453ac31a', 'DO328JET_Interior.bin': '53c8c00e8dc5115fb42a730fa1d85871'}
TB = {'DO328_OH_ALBD.PNG': '6161534f6185b0224422ff8725d6741b', 'DO328_OH_COMP.PNG': '5ce6fc58ca43440a18742aad4b7e0daa'}
TS = r"C:\dev\do328jet\blender\tex\oh"
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
for n, mb in F.items():
    s, d = os.path.join(EXP, n), os.path.join(MD, n); hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R[n] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs is None or hs != NEW.get(n): bad.append('new ' + n)
    if hd != mb: bad.append('base ' + n)
for n, mb in TB.items():
    s, d = os.path.join(TS, n), os.path.join(TD, n); hs = md5f(s); hd = md5f(d)
    R[n] = {'new': hs[:8], 'deployed': hd[:8]}
    if hs != NEW.get(n): bad.append('new ' + n)
    if hd != mb: bad.append('base ' + n)
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}
old_uris = set(os.listdir(TD))
for u in sorted(uris):
    if u not in old_uris: bad.append('glTF references a texture that is not in the package: ' + u)
xml = open(os.path.join(MD, 'DO328JET_Interior.xml'), encoding='utf-8').read()
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xml)) | set(re.findall(r'Node="([^"]+)"', xml)); ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xml))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
mn = sorted(i for i in ids if i not in nodes); ma = sorted(a for a in ans if a not in anims)
if mn: bad.append('xml nodes missing: ' + ', '.join(mn[:10]))
if ma: bad.append('xml anims missing: ' + ', '.join(ma[:10]))
ilt = sorted(n for n in nodes if n.startswith('ILT_')); nolit = [n for n in ilt if n not in ids]
if nolit: bad.append('ILT nodes without an XML component: ' + ', '.join(nolit))
R['xml_ids'] = [len(ids), len(ans)]; R['ilt_nodes'] = ilt; R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in TB: shutil.copy2(os.path.join(TD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    for n in TB: shutil.copy2(os.path.join(TS, n), os.path.join(TD, n))
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW[n] for n in F}
    for n in TB: R['post'][n] = md5f(os.path.join(TD, n)) == NEW[n]
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
