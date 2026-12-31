# DO328JET v0.92 deploy - lettering as texture (LTX) on the GP-300 autopilot panel, both LC-60 chronometers, the CD-850 and the standby
# instruments (ADI OFF flag, compass housing engraving).  the author 10-22: "Looks great! I would like the wordmark kept please. Max realism ...
# You can add the wordmark back in and deploy".
#   Main 2d4dc341 -> 53156a38 (tools/ck/ltx/_ltx_apply.py apply_bg + _ltx_swap.py; backup backups\DO328JET_Exterior_pre_v092.blend).
#   Export blender\_export_v092; _v092_check: Exterior unchanged, Interior no node / clip / ILT node added or removed.
#   Copies: Interior .gltf / .bin + 7 new textures (DO328_LTX_<SET>_ALBD / _EMIS .PNG + .PNG.xml; STBY has no EMIS).  Interior XML / LODs unchanged.
# BASE md5 guards; new texture files must not exist yet.  DRY = True (default): verify only.  Backups -> blender\_deploy_v092_backup.
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v092"; TXS = r"C:\dev\do328jet\blender\tex\ltx"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v092_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\ltx\_v092_deploy_result%s.json" % ('_dry' if DRY else '')
NEW = json.load(open(r"C:\dev\do328jet\blender\tools\ck\ltx\_v092_deploy_md5.json"))
F = {'DO328JET_Interior.gltf': '2dd7c7d9a9fad55be56a5f17af3c5098', 'DO328JET_Interior.bin': 'ee491b23ffd0142c2f0d221f32b814bb'}
NEED = {'FGP': ('ALBD', 'EMIS'), 'CHRONO': ('ALBD', 'EMIS'), 'CDH': ('ALBD', 'EMIS'), 'STBY': ('ALBD',)}   # STBY_D = dark engraving, unlit: no EMIS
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
for t, ks in NEED.items():
    for k in ks:
        nm = 'DO328_LTX_%s_%s.PNG' % (t, k); src = os.path.join(TXS, 'DO328_LTX_%s_%s.png' % (t, k)); xs = os.path.join(TXS, 'xml', nm + '.xml')
        for a, b in ((src, os.path.join(TD, nm)), (xs, os.path.join(TD, nm + '.xml'))):
            if not os.path.exists(a): bad.append('missing ' + a)
            if os.path.exists(b): bad.append('exists already ' + b)
            TEX.append((a, b))
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}
want = {'DO328_LTX_%s_%s.PNG' % (t, k) for t, ks in NEED.items() for k in ks}
for nm in sorted(want - uris): bad.append('glTF does not reference ' + nm)
for nm in sorted({u for u in uris if u.startswith('DO328_LTX_')} - want): bad.append('glTF references an LTX texture not deployed: ' + nm)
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
