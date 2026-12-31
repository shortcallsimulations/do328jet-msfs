# DO328JET v1.01 deploy - photo-match r13 (audit items 1-3; the author 10-22: sheet pm_audit/4_r13_review -> "Ok and deploy"):
#   1 visor rails rebuilt (raised ~1 cm outboard / ~4 cm inboard, 241 mm shorter, photo end cap), 2 windshield head lip / centre-post
#   flare compressed toward the glass edge + windshield seal raised in the top-inboard corners, 3 side-window forward edge moved forward
#   along the glass (0 at the head .. ~3.2 cm at the sill: seal, frame, A-post aft face, sill + vents, lining).  Main a99d54fc.
#   Export blender\_export_v101 (exterior byte-identical -> not deployed); check tools\ck\v101\_v101_check.py.  Interior LODs rebuilt
#   (cloud msfs/lod, same lit-state skip list as v1.00l; Interior XML unchanged).  Copies Interior .gltf / .bin + the 8 LOD files.
# BASE md5 guards (= deployed v1.00 / v1.00l).  DRY = True (default): verify only.  Backups -> blender\_deploy_v101_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v101"; LODS = r"C:\dev\do328jet\_stage\v101_lods"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v101_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v101\_v101_deploy_result%s.json" % ('_dry' if DRY else '')
F = {  # file: (source dir, new md5, deployed md5 now)
    'DO328JET_Interior.gltf': (EXP, 'd7bf2b011eead94c4d48047ec58ea66e', 'c8347506a22309788d8c59e64386ec45'),
    'DO328JET_Interior.bin': (EXP, '45975bb0880cc71f9d855ffa9a6102bd', '1c966ccd4f09475b5687ac15f06f20aa'),
    'DO328JET_Interior_LOD01.gltf': (LODS, 'fb0b71b87f5d5e24f7b4a2715c8a3720', '5ddfabb8db69aff1340308e3a9485f79'),
    'DO328JET_Interior_LOD01.bin': (LODS, '698a413e5c9f9983704c288c82dd2fdc', '329eeceddc059c70d443d5caf314bcee'),
    'DO328JET_Interior_LOD02.gltf': (LODS, '6dab8c1574126e2512c125e3ab79f2b9', 'bca641088e06235d6b0bb89c82f7cb2c'),
    'DO328JET_Interior_LOD02.bin': (LODS, 'f88d256074e499d0ea3cc8a0b157a9f3', '1139a313c96fd04cdf2a0b6802f3527c'),
    'DO328JET_Interior_LOD03.gltf': (LODS, 'd8d6c73000fe64c3e2cc2c7eb0b25e6f', '137e249e04b845d16fa9174b2649cd4d'),
    'DO328JET_Interior_LOD03.bin': (LODS, 'dd108e94e0a47a907d8c39b4d78705af', 'bdfd0b8f0f0ea43ec63063302f057716'),
    'DO328JET_Interior_LOD04.gltf': (LODS, '2423cfbd385c824f9ddc399d3f7432da', '353c585c698a568919bb1a1649332526'),
    'DO328JET_Interior_LOD04.bin': (LODS, 'c8b7ee7a05577b8bfe9ead7ee3759a9f', 'b9a8bc30b0cacb90a4435bfa4622b486'),}
SAME = {'DO328JET_Interior.xml': '681d8ba6916d24275123068d83eaed61', 'DO328JET_Exterior.gltf': '9572456265f8f779f0645484fa9c12d3',
        'DO328JET_Exterior.bin': '88e0e0b98cbbc8b2dd42ce69d733f20d'}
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
