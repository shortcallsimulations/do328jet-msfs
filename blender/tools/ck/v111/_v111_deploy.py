# DO328JET v1.11 deploy - DE-ICE BOOT INFLATION (prepared 2026-10-24; run only after the author's "deploy").
#   Exterior .gltf / .bin from blender\_export_v111b (repo exporter = tools/ck/v111/msfs_export_v111.py: the boots leave the wing /
#   empennage groups as wboot_00 / tboot_00, skinned to scale joints WFX_BOOT_<piece>_<kk> (wing: children of the flex station joints),
#   clips boot_1 .. boot_5; check tools\ck\v111\_v111_check.py), Exterior.xml (make_cfg: components WING_Boots_G1 / G4 / G5,
#   EMP_Boots_G2 / G3 on L:DO328_ICE_STEP, ANIM_LAG 200) + the repo sources (blender/msfs_export.py, cfg/positions.py / .json).
#   Interior, textures, SystemsHost.js (IceLogic already writes L:DO328_ICE_STEP), systems.cfg: md5-checked unchanged (not copied).
# BASE md5 guards (= deployed v1.10 / repo now).  DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v111_backup.
#   run in the live Blender:  g = {'DRY': True, 'NEW_EXT': {...}}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True); NEW_EXT = globals().get('NEW_EXT') or {}
EXP = r"C:\dev\do328jet\blender\_export_v111b"; ST = r"C:\dev\do328jet\_stage\v111"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v111_backup"          # on D: - C: was full on 2026-10-24 (the author: "temporarily switch to D")
CHK = r"C:\dev\do328jet\blender\tools\ck\v111\_v111_check_result.json"
OUT = r"C:\dev\do328jet\blender\tools\ck\v111\_v111_deploy_result%s.json" % ('_dry' if DRY else '')
F = {'DO328JET_Exterior.gltf': '18a1c963148b41baf22b31d4fe8b2998', 'DO328JET_Exterior.bin': 'bc017600a63e8fbb9a08f1b4a00652bb'}   # deployed v1.10
SAME = {MD + r"\DO328JET_Interior.gltf": '76bb8083836a5b4823c430afbbb032fb', MD + r"\DO328JET_Interior.bin": 'da09b09564512955a891c23eeecf3e4b',
        INS + r"\Systems\SystemsHost.js": '27839092ce5762930a7e74da1eeb3385'}
S = {  # stage file: (md5 new, destination, md5 base or None = must not exist)
    r"xml\DO328JET_Exterior.xml": ('e14c3fd967b5ee35176b639aa3f267fd', MD + r"\DO328JET_Exterior.xml", '8a4ee8d8efec1135b26a5f162e32151b'),
    r"repo\msfs_export.py": ('be883faa03164de7e983b2f9b8348155', REPO + r"\blender\msfs_export.py", 'd23226132724f170066ed56f07b7fe16'),
    r"repo\positions.py": ('b96ea84ef95584fe015d11a89417635f', REPO + r"\cfg\positions.py", 'fb53eda6dfdb3ea17b99b1027c25c04f'),
    r"repo\positions.json": ('024e5458e6dbdc454f247212801d60b2', REPO + r"\cfg\positions.json", '21c8dc882c89b61230ccdd76720a4ffb'),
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
    if md5f(p) != m: bad.append('deployed changed since v1.10: ' + os.path.basename(p))
for e in ('.gltf', '.bin'):
    if md5f(os.path.join(EXP, 'DO328JET_Interior' + e)) != SAME[MD + '\\DO328JET_Interior' + e]: bad.append('export interior differs ' + e)
for s, (mn, d, mb) in S.items():
    sp = os.path.join(ST, s); h = md5f(sp) if os.path.exists(sp) else None; R['stage'][s] = h == mn
    if h != mn: bad.append('stage ' + s)
    hb = md5f(d) if os.path.exists(d) else None; R['base'][s] = hb == mb
    if hb != mb: bad.append('base %s (%s)' % (s, (hb or 'missing')[:8]))
# the new XML wires the five boot clips, and every clip it names exists in the new export
g = json.load(open(os.path.join(EXP, 'DO328JET_Exterior.gltf'), encoding='utf-8')); anims = {a['name'] for a in g.get('animations', [])}
xs = open(os.path.join(ST, r"xml\DO328JET_Exterior.xml"), 'rb').read().decode('utf-8', 'replace')
an_x = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs)); R['xml_anims_missing'] = sorted(an_x - anims); R['clips_unwired'] = sorted(anims - an_x)
if R['xml_anims_missing']: bad.append('xml names clips not in the export: ' + ', '.join(R['xml_anims_missing']))
if not {'boot_%d' % i for i in range(1, 6)} <= an_x: bad.append('xml lacks the boot components')
if R['clips_unwired']: bad.append('clips not wired: ' + ', '.join(R['clips_unwired']))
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
