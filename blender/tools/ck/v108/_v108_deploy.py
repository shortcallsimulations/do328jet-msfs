# DO328JET v1.08 deploy - WINGS / TAIL / NACELLES UV layouts (UV map UV_TEX on 153 objects; no texture yet, nothing visible changes)
#   the author on pm_audit/18_wtn_uv_layout: "It's perfect deploy".  Main = the wtn swap.  Export blender\_export_v108 (check _v108_check.py).
#   Copies the Exterior .gltf / .bin only; interior, XMLs, textures, systems.cfg md5-checked unchanged.  DRY = True (default).
#   run in the live Blender:  g = {'DRY': True, 'NEW_EXT': {...}}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json
DRY = globals().get('DRY', True); NEW_EXT = globals().get('NEW_EXT') or {}
EXP = r"C:\dev\do328jet\blender\_export_v108"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v108_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v108\_v108_deploy_result%s.json" % ('_dry' if DRY else '')
F = {'DO328JET_Exterior.gltf': 'a2d230dcd2865a1e05431d5959373a86', 'DO328JET_Exterior.bin': 'c1297dc433d9b0473f070e4a4dfde5a6'}   # deployed v1.07
SAME = {'DO328JET_Interior.gltf': '76bb8083836a5b4823c430afbbb032fb', 'DO328JET_Interior.bin': 'da09b09564512955a891c23eeecf3e4b',
        'DO328JET_Exterior.xml': '657d33ae55f126b206e24493d5c04680'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
chk = json.load(open(r"C:\dev\do328jet\blender\tools\ck\v108\_v108_check_result.json"))
if not chk.get('ok'): bad.append('check not ok')
for n, m in F.items():
    hd = md5f(os.path.join(MD, n)); hs = md5f(os.path.join(EXP, n)); R[n] = {'deployed': hd[:8], 'new': hs[:8]}
    if hd != m: bad.append('base ' + n)
    if NEW_EXT.get(n) != hs: bad.append('export differs from the checked one: ' + n)
for n, m in SAME.items():
    if md5f(os.path.join(MD, n)) != m: bad.append('deployed changed since v1.07: ' + n)
for n in ('DO328JET_Interior.gltf', 'DO328JET_Interior.bin'):
    if md5f(os.path.join(EXP, n)) != SAME[n]: bad.append('export interior differs: ' + n)
g = json.load(open(os.path.join(EXP, 'DO328JET_Exterior.gltf'), encoding='utf-8'))
miss = [i.get('uri') for i in g.get('images', []) if i.get('uri', '').split('/')[-1] not in set(os.listdir(TD))]
if miss: bad.append('images missing in the package: ' + ', '.join(miss))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW_EXT[n] for n in F}; R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
