# DO328JET v0.97 deploy - overhead: lettering as texture (LTX set OH, 935 quads, ILT OVERH), slim push-button bezels (69, main-panel style),
# texture set OH (panel plates navy from the photos + wear on the most-used controls, frames, back plates, Dzus, screws; 4096), and the
# darker dead-front caps (msfs_export LEG_DIM 0.40 -> 0.13, cap body roughness 0.7 -> 0.92).
# the author 10-22: "Let's go with A" (bezels), "Swap it in", "Panels look incredible. Deploy", "Yes you can deploy the dark unlit buttons".
#   Export blender\_export_v097b (main 8e0536d5, msfs_export 8ff8cb8e); check with tools\ck\v097\_v097_check.py.
#   Copies: Interior .gltf / .bin + Interior .xml (the integral-lighting components of the four OVERH lettering nodes that no longer exist
#   removed: ILT_OVERH_misc_01..04 - the overhead lettering is now one node ILT_OVERH_misc_00) + new textures (each .PNG + .PNG.xml):
#   DO328_LTX_OH_ALBD / _EMIS, DO328_OH_ALBD / _COMP.  Interior LODs unchanged.
# BASE md5 guards (v0.96 Interior .gltf/.bin, v0.95 Interior .xml); new texture files must not exist yet.  DRY = True (default): verify
# only.  Backups -> blender\_deploy_v097_backup.
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v097b"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v097_backup"
CK = r"C:\dev\do328jet\blender\tools\ck\v097"
OUT = CK + r"\_v097_deploy_result%s.json" % ('_dry' if DRY else '')
NEW = json.load(open(CK + r"\_v097_deploy_md5.json"))
F = {'DO328JET_Interior.gltf': '0fd0ec15bba06a415e7c0f79e9f33ae3', 'DO328JET_Interior.bin': '605de53dcafde3f9855115a374c64f8d'}
XML_BASE = 'c93eb0ec3ee6e9116b8f668a7290ac1c'; XML_NEW = CK + r"\DO328JET_Interior.xml"
B = r"C:\dev\do328jet\blender\tex"
SRC = {'DO328_LTX_OH_ALBD.PNG': (B + r"\ltx\DO328_LTX_OH_ALBD.png", B + r"\ltx\xml\DO328_LTX_OH_ALBD.PNG.xml"),
       'DO328_LTX_OH_EMIS.PNG': (B + r"\ltx\DO328_LTX_OH_EMIS.png", B + r"\ltx\xml\DO328_LTX_OH_EMIS.PNG.xml"),
       'DO328_OH_ALBD.PNG': (B + r"\oh\DO328_OH_ALBD.PNG", B + r"\oh\DO328_OH_ALBD.PNG.xml"),
       'DO328_OH_COMP.PNG': (B + r"\oh\DO328_OH_COMP.PNG", B + r"\oh\DO328_OH_COMP.PNG.xml")}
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
XD = os.path.join(MD, 'DO328JET_Interior.xml'); R['xml'] = {'deployed': md5f(XD)[:8], 'new': md5f(XML_NEW)[:8]}
if md5f(XD) != XML_BASE: bad.append('base DO328JET_Interior.xml')
if md5f(XML_NEW) != NEW.get('DO328JET_Interior.xml'): bad.append('new DO328JET_Interior.xml')
TEX = []
for nm, (src, xs) in SRC.items():
    for a, b in ((src, os.path.join(TD, nm)), (xs, os.path.join(TD, nm + '.xml'))):
        if not os.path.exists(a): bad.append('missing ' + a)
        if os.path.exists(b): bad.append('exists already ' + b)
        TEX.append((a, b))
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}
for nm in SRC:
    if nm not in uris: bad.append('glTF does not reference ' + nm)
old_uris = set(os.listdir(TD))
for u in sorted(uris):
    if u not in SRC and u not in old_uris: bad.append('glTF references a texture that is not in the package: ' + u)
xml = open(XML_NEW, encoding='utf-8').read()
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xml)) | set(re.findall(r'Node="([^"]+)"', xml)); ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xml))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
mn = sorted(i for i in ids if i not in nodes); ma = sorted(a for a in ans if a not in anims)
if mn: bad.append('xml nodes missing: ' + ', '.join(mn[:10]))
if ma: bad.append('xml anims missing: ' + ', '.join(ma[:10]))
ilt = sorted(n for n in nodes if n.startswith('ILT_')); nolit = [n for n in ilt if n not in ids]
if nolit: bad.append('ILT nodes without an XML component: ' + ', '.join(nolit))
R['xml_ids'] = [len(ids), len(ans)]; R['ilt_nodes'] = ilt; R['textures'] = len(TEX); R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in list(F) + ['DO328JET_Interior.xml']: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    shutil.copy2(XML_NEW, XD)
    for a, b in TEX: shutil.copy2(a, b)
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW[n] for n in F}
    R['post']['DO328JET_Interior.xml'] = md5f(XD) == NEW['DO328JET_Interior.xml']
    for a, b in TEX: R['post'][os.path.basename(b)] = md5f(a) == md5f(b)
    R['ok'] = all(R['post'].values()); R['tex_md5'] = {os.path.basename(b): md5f(b)[:8] for a, b in TEX}
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
