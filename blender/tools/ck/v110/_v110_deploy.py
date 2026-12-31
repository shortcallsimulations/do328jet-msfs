# DO328JET v1.10 deploy - WING FLEX (the author on pm_audit/20_wing_flex: "looks great deploy").
#   Exterior .gltf / .bin from blender\_export_v110 (repo exporter = tools/ck/v110/msfs_export_v110.py: flex_wire skins the static wing
#   groups + flaps / ground spoilers to spanwise joints, follower nodes for the other moving wing parts, clips wing_flex_l / _r; check
#   tools\ck\v110\_v110_check.py), Exterior.xml (make_cfg: components WING_Flex_L / _R), SystemsHost.js (WingFlexLogic + recorder
#   columns) + the repo sources (WingFlexLogic.ts new, LVars.ts, SystemsHost.tsx, FtRecorder.ts, cfg/positions.py, cfg/positions.json).
#   Interior, textures, systems.cfg: md5-checked unchanged (not copied).
# BASE md5 guards (= deployed v1.09 / repo now).  DRY = True (default): verify only.  Backups -> blender\_deploy_v110_backup.
#   run in the live Blender:  g = {'DRY': True, 'NEW_EXT': {...}}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True); NEW_EXT = globals().get('NEW_EXT') or {}
EXP = r"C:\dev\do328jet\blender\_export_v110"; ST = r"C:\dev\do328jet\_stage\v110"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"C:\dev\do328jet\blender\_deploy_v110_backup"
CHK = r"C:\dev\do328jet\blender\tools\ck\v110\_v110_check_result.json"
OUT = r"C:\dev\do328jet\blender\tools\ck\v110\_v110_deploy_result%s.json" % ('_dry' if DRY else '')
F = {'DO328JET_Exterior.gltf': '05c38b5b1c70ce1e91b6a98c39de0a61', 'DO328JET_Exterior.bin': '706d1413cb55fcf4be8ef55081db6ac2'}   # deployed v1.09
SAME = {MD + r"\DO328JET_Interior.gltf": '76bb8083836a5b4823c430afbbb032fb', MD + r"\DO328JET_Interior.bin": 'da09b09564512955a891c23eeecf3e4b'}
S = {  # stage file: (md5 new, destination, md5 base or None = must not exist)
    r"xml\DO328JET_Exterior.xml": ('8a4ee8d8efec1135b26a5f162e32151b', MD + r"\DO328JET_Exterior.xml", '657d33ae55f126b206e24493d5c04680'),
    r"js\SystemsHost.js": ('27839092ce5762930a7e74da1eeb3385', INS + r"\Systems\SystemsHost.js", '16c692a63e2809e52c8fe88ce0f92fab'),
    r"repo\WingFlexLogic.ts": ('00f7ebde3084c5a08ebefbd29dde66e4', REPO + r"\gauges\ts\src\systems\WingFlexLogic.ts", None),
    r"repo\LVars.ts": ('62567bf86a5449cd09b6135e2d496a13', REPO + r"\gauges\ts\src\shared\LVars.ts", '47b5f0bd7a2bee141041994aa2246c86'),
    r"repo\SystemsHost.tsx": ('5c1bd9f9d54a856634cec2a32bdc824f', REPO + r"\gauges\ts\src\systems\SystemsHost.tsx", '81d5a5b0ec2a63a38aff3852300440f7'),
    r"repo\FtRecorder.ts": ('305db206d28422eb3ed5aa01e457ba03', REPO + r"\gauges\ts\src\systems\FtRecorder.ts", '6fb5fcfdf2f05789270aa3efbbcf71b6'),
    r"repo\positions.py": ('fb53eda6dfdb3ea17b99b1027c25c04f', REPO + r"\cfg\positions.py", '2a570fc90f7ef6ea39c3d0d37c6fc354'),
    r"repo\positions.json": ('21c8dc882c89b61230ccdd76720a4ffb', REPO + r"\cfg\positions.json", '9f9e408375f52e2c1f02615453622742'),
}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'stage': {}, 'base': {}}; bad = []
chk = json.load(open(CHK))
if not chk.get('ok'): bad.append('check not ok')
if chk.get('ext_md5', {}).get('gltf') != NEW_EXT.get('DO328JET_Exterior.gltf') or chk.get('ext_md5', {}).get('bin') != NEW_EXT.get('DO328JET_Exterior.bin'):
    bad.append('check ran on a different export')
for n, m in F.items():
    hd = md5f(os.path.join(MD, n)); hs = md5f(os.path.join(EXP, n)); R[n] = {'deployed': hd[:8], 'new': hs[:8]}
    if hd != m: bad.append('base ' + n)
    if NEW_EXT.get(n) != hs: bad.append('export differs from the checked one: ' + n)
for p, m in SAME.items():
    if md5f(p) != m: bad.append('deployed changed since v1.09: ' + os.path.basename(p))
for e in ('.gltf', '.bin'):
    if md5f(os.path.join(EXP, 'DO328JET_Interior' + e)) != SAME[MD + '\\DO328JET_Interior' + e]: bad.append('export interior differs ' + e)
for s, (mn, d, mb) in S.items():
    sp = os.path.join(ST, s); h = md5f(sp) if os.path.exists(sp) else None; R['stage'][s] = h == mn
    if h != mn: bad.append('stage ' + s)
    hb = md5f(d) if os.path.exists(d) else None; R['base'][s] = hb == mb
    if hb != mb: bad.append('base %s (%s)' % (s, (hb or 'missing')[:8]))
# the new XML wires exactly the two new clips, and every clip it names exists in the new export
g = json.load(open(os.path.join(EXP, 'DO328JET_Exterior.gltf'), encoding='utf-8')); anims = {a['name'] for a in g.get('animations', [])}
xs = open(os.path.join(ST, r"xml\DO328JET_Exterior.xml"), 'rb').read().decode('utf-8', 'replace')
an_x = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs)); R['xml_anims_missing'] = sorted(an_x - anims); R['clips_unwired'] = sorted(anims - an_x)
if R['xml_anims_missing']: bad.append('xml names clips not in the export: ' + ', '.join(R['xml_anims_missing']))
if not {'wing_flex_l', 'wing_flex_r'} <= an_x: bad.append('xml lacks the wing flex components')
nodes = {n['name'] for n in g['nodes']}
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xs)) | set(re.findall(r'Node="([^"]+)"', xs))
mn_ = sorted(i for i in ids if i not in nodes and not i.startswith('#')); R['xml_nodes_missing'] = mn_
if mn_: bad.append('xml nodes missing: ' + ', '.join(mn_[:10]))
uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; miss = sorted(u for u in uris if u not in set(os.listdir(AC + r"\texture")))
if miss: bad.append('images missing in the package: ' + ', '.join(miss))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for s, (mn, d, mb) in S.items():
        if mb is not None: b = os.path.join(BK, s.replace('\\', '_')); shutil.copy2(d, b); R['backup'].append((s, md5f(b)[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    for s, (mn, d, mb) in S.items(): shutil.copy2(os.path.join(ST, s), d)
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW_EXT[n] for n in F}
    for s, (mn, d, mb) in S.items(): R['post'][s] = md5f(d) == mn
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
