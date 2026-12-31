# DO328JET v0.93 deploy - pedestal units: lettering as texture (LTX set PED: CDU, RMU L/R, audio L/R, reversionary panel) + texture set
# PED (4096).  the author 10-22: "Lettering looks good you can apply it", then "Deploy the pedestal units" (EFB set held back: "iPad material can
# look more like its new").
#   Export blender\_export_v093b (main 68ad6796 = PED lettering + PED texture + knob index lines back on their lit material); check with tools\ck\ltx\_v093_check.py.
#   Copies: Interior .gltf / .bin + new textures (each .PNG + .PNG.xml): DO328_LTX_PED_ALBD / _EMIS, DO328_PED_ALBD / _COMP.  Interior XML / LODs unchanged (XML NODE_ID / ANIM_NAME all present is checked).
# BASE md5 guards (v0.92 Interior); new texture files must not exist yet.  DRY = True (default): verify only.  Backups -> blender\_deploy_v093_backup.
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v093b"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v093_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\ltx\_v093_deploy_result%s.json" % ('_dry' if DRY else '')
NEW = json.load(open(r"C:\dev\do328jet\blender\tools\ck\ltx\_v093_deploy_md5.json"))
F = {'DO328JET_Interior.gltf': '206fae1f2701ac8ceb406693d5ffc28d', 'DO328JET_Interior.bin': 'afa12ddaf154dc16b6c3fa86eba4b6b8'}
B = r"C:\dev\do328jet\blender\tex"
SRC = {'DO328_LTX_PED_ALBD.PNG': (B + r"\ltx\DO328_LTX_PED_ALBD.png", B + r"\ltx\xml\DO328_LTX_PED_ALBD.PNG.xml"),
       'DO328_LTX_PED_EMIS.PNG': (B + r"\ltx\DO328_LTX_PED_EMIS.png", B + r"\ltx\xml\DO328_LTX_PED_EMIS.PNG.xml"),
       'DO328_PED_ALBD.PNG': (B + r"\ped\DO328_PED_ALBD.PNG", B + r"\ped\DO328_PED_ALBD.PNG.xml"),
       'DO328_PED_COMP.PNG': (B + r"\ped\DO328_PED_COMP.PNG", B + r"\ped\DO328_PED_COMP.PNG.xml")}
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
xml = open(os.path.join(MD, 'DO328JET_Interior.xml'), encoding='utf-8').read()
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xml)) | set(re.findall(r'Node="([^"]+)"', xml)); ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xml))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
mn = sorted(i for i in ids if i not in nodes); ma = sorted(a for a in ans if a not in anims)
if mn: bad.append('xml nodes missing: ' + ', '.join(mn[:10]))
if ma: bad.append('xml anims missing: ' + ', '.join(ma[:10]))
R['xml'] = [len(ids), len(ans)]; R['textures'] = len(TEX); R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    for a, b in TEX: shutil.copy2(a, b)
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW[n] for n in F}
    for a, b in TEX: R['post'][os.path.basename(b)] = md5f(a) == md5f(b)
    R['ok'] = all(R['post'].values()); R['tex_md5'] = {os.path.basename(b): md5f(b)[:8] for a, b in TEX}
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
