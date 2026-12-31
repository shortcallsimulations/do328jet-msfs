# DO328JET v1.04 deploy - r16 LDG EMG full-width finger scoop (the author 10-23: "Yes please it should be full width", then "Deploy").
#   Grip rest 123.0 -> 112.5 deg about the same pivot, pocket widened 116-130 -> 105.5-130 deg = 20 mm scoop forward of the grip,
#   floor ramps to the blank-panel edge; same lever mesh and clip.  Main 6e3bcfbf.  Export blender\_export_v104 (check
#   tools\ck\v104\_v104_check.py).  Interior LODs rebuilt (cloud msfs/lod).  Copies Interior .gltf / .bin + the 8 LOD files only
#   (no texture, no systems.cfg change).
# BASE md5 guards (= deployed v1.03).  DRY = True (default): verify only.  Backups -> blender\_deploy_v104_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v104"; LODS = r"C:\dev\do328jet\_stage\v104_lods"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v104_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v104\_v104_deploy_result%s.json" % ('_dry' if DRY else '')
F = {  # file: (source dir, new md5, deployed md5 now = v1.03)
    'DO328JET_Interior.gltf': (EXP, '529d37bee29f22fca469e97b25a8fe4e', '93c36814f982c205e10addddc3a726c6'),
    'DO328JET_Interior.bin': (EXP, '90d88c76c0c5e847401e4ac60ea7bea3', '81f127a7070f1c7c6b0e3b7e81e4ac82'),
    'DO328JET_Interior_LOD01.gltf': (LODS, '402d39eb71cc7a99273997d5f2bb1900', 'dfc2e8709bd29ee5ef8e966cf596ae69'),
    'DO328JET_Interior_LOD01.bin': (LODS, '8dd6a2ddaf9e37261f4181859e8f7d91', '1f9b6f3a26599a056da596a6b827eba3'),
    'DO328JET_Interior_LOD02.gltf': (LODS, 'b3645c3bbd37a786b8faffc4030055d2', 'c393ab5660777c6903966c785bef5f93'),
    'DO328JET_Interior_LOD02.bin': (LODS, '7faf587ee25c04c25d0b32fd3954985a', '62422e7a40f5416ce1b97237ff659180'),
    'DO328JET_Interior_LOD03.gltf': (LODS, 'f27c48657a2b50345319f913b91da924', '0320470cf9a974f577341f6281703c18'),
    'DO328JET_Interior_LOD03.bin': (LODS, '641faa870721409233c4d807fc638d6f', '1a03f62905fd23195a616df1036d695d'),
    'DO328JET_Interior_LOD04.gltf': (LODS, '602973e5ef1d344484c4fda8f6ab413b', '3a217dd77eaca560a8299e2eb5f76870'),
    'DO328JET_Interior_LOD04.bin': (LODS, 'd089a18d302fa70df61da3bf24cc4060', '364a9e6b809f721271fbbacc27640dc5'),}
SAME = {'DO328JET_Interior.xml': '681d8ba6916d24275123068d83eaed61', 'DO328JET_Exterior.gltf': '9572456265f8f779f0645484fa9c12d3',
        'DO328JET_Exterior.bin': '88e0e0b98cbbc8b2dd42ce69d733f20d'}
SYS = PKG + r"\systems.cfg"; SYS_MD5 = 'b5f8f7dc'  # prefix, v1.03 (unchanged by this deploy)
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
for n, (sd, mn, mb) in F.items():
    s, d = os.path.join(sd, n), os.path.join(MD, n); hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R[n] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('new ' + n)
    if hd != mb: bad.append('base ' + n)
for n, m in SAME.items():
    if md5f(os.path.join(MD, n)) != m: bad.append('changed since the build: ' + n)
for n in ('DO328JET_Exterior.gltf', 'DO328JET_Exterior.bin'):
    if md5f(os.path.join(EXP, n)) != SAME[n]: bad.append('export exterior differs from the deployed one: ' + n)
if not md5f(SYS).startswith(SYS_MD5): bad.append('systems.cfg changed since v1.03')
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; have = set(os.listdir(TD))
miss = sorted(u for u in uris if u not in have)
if miss: bad.append('glTF references textures not in the package: ' + ', '.join(miss[:8]))
xml = open(os.path.join(MD, 'DO328JET_Interior.xml'), encoding='utf-8').read()
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xml)) | set(re.findall(r'Node="([^"]+)"', xml)); ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xml))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
mn_ = sorted(i for i in ids if i not in nodes); ma = sorted(a for a in ans if a not in anims)
if mn_: bad.append('xml nodes missing: ' + ', '.join(mn_[:10]))
if ma: bad.append('xml anims missing: ' + ', '.join(ma[:10]))
ilt = sorted(n for n in nodes if n.startswith('ILT_')); nolit = [n for n in ilt if n not in ids]
if nolit: bad.append('ILT nodes without an XML component: ' + ', '.join(nolit))
lods = re.findall(r'<LOD minSize="([^"]+)" ModelFile="([^"]+)"', xml); R['xml_lods'] = lods
for k in range(1, 5):
    if ('DO328JET_Interior_LOD%02d.gltf' % k) not in [f for _, f in lods]: bad.append('xml <LODS> lacks LOD%02d' % k)
for k in range(1, 5):
    gl = json.load(open(os.path.join(LODS, 'DO328JET_Interior_LOD%02d.gltf' % k), encoding='utf-8'))
    if gl['buffers'][0]['uri'] != 'DO328JET_Interior_LOD%02d.bin' % k: bad.append('LOD%02d buffer uri %s' % (k, gl['buffers'][0]['uri']))
    an = {a['name'] for a in gl.get('animations', [])}
    if an - anims: bad.append('LOD%02d clips not in LOD00: %s' % (k, sorted(an - anims)[:5]))
    em = [m['name'] for m in gl['materials'] if any(x > 0 for x in m.get('emissiveFactor', [0, 0, 0]))]
    if em: bad.append('LOD%02d emissive materials %s' % (k, em[:5]))
    lu = {i.get('uri', '').split('/')[-1] for i in gl.get('images', [])}
    if lu - have: bad.append('LOD%02d textures not in the package %s' % (k, sorted(lu - have)[:5]))
    R['LOD%02d' % k] = {'nodes': len(gl['nodes']), 'materials': len(gl['materials']), 'clips': len(an), 'images': len(gl.get('images', []))}
R['xml_ids'] = [len(ids), len(ans)]; R['ilt_nodes'] = ilt; R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n, (sd, mn, mb) in F.items(): shutil.copy2(os.path.join(sd, n), os.path.join(MD, n))
    R['post'] = {n: md5f(os.path.join(MD, n)) == F[n][1] for n in F}
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
