# DO328JET v1.02 deploy - photo-match r14 (audit item 4; the author 10-23: "Tilt about middle", review pm_audit/5_r14_review -> "Ok and deploy"):
#   windshield head: the visible glass-top edge tilted about the middle of each windshield - outboard corner ~2 cm lower (frame lip, seal,
#   A-post corner, lining moved in the glass plane), BL 0.26-0.40 ~1 cm higher.  Main 2b8f464b.  Export blender\_export_v102 (exterior
#   byte-identical -> not deployed); check tools\ck\v102\_v102_check.py.  Interior LODs rebuilt (cloud msfs/lod, lit-state skip list).
#   Copies Interior .gltf / .bin + the 8 LOD files.
# BASE md5 guards (= deployed v1.01).  DRY = True (default): verify only.  Backups -> blender\_deploy_v102_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v102"; LODS = r"C:\dev\do328jet\_stage\v102_lods"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v102_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v102\_v102_deploy_result%s.json" % ('_dry' if DRY else '')
F = {  # file: (source dir, new md5, deployed md5 now)
    'DO328JET_Interior.gltf': (EXP, 'e0256ff1558b50a5f643888d96c3fc2f', 'd7bf2b011eead94c4d48047ec58ea66e'),
    'DO328JET_Interior.bin': (EXP, '05ec72300056de3d905c98258a775e68', '45975bb0880cc71f9d855ffa9a6102bd'),
    'DO328JET_Interior_LOD01.gltf': (LODS, 'bbafdbac0e0e6f9fa2520e41a692631c', 'fb0b71b87f5d5e24f7b4a2715c8a3720'),
    'DO328JET_Interior_LOD01.bin': (LODS, '993575973d6366ce637976f2545c1b25', '698a413e5c9f9983704c288c82dd2fdc'),
    'DO328JET_Interior_LOD02.gltf': (LODS, 'f5a2961aa2a274bf4203c1fcbe13a54d', '6dab8c1574126e2512c125e3ab79f2b9'),
    'DO328JET_Interior_LOD02.bin': (LODS, 'b222e40ba56a4faa510750a0afc1fe4b', 'f88d256074e499d0ea3cc8a0b157a9f3'),
    'DO328JET_Interior_LOD03.gltf': (LODS, 'b23978203b37e2132478002f6bf13c55', 'd8d6c73000fe64c3e2cc2c7eb0b25e6f'),
    'DO328JET_Interior_LOD03.bin': (LODS, '74c61550902e99a61115a75a5c92589b', 'dd108e94e0a47a907d8c39b4d78705af'),
    'DO328JET_Interior_LOD04.gltf': (LODS, '4c1eadb35fd7a315bbc34945d781befb', '2423cfbd385c824f9ddc399d3f7432da'),
    'DO328JET_Interior_LOD04.bin': (LODS, '733fb4fdaf5a6cdd6fae6c4c612565bd', 'c8b7ee7a05577b8bfe9ead7ee3759a9f'),}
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
