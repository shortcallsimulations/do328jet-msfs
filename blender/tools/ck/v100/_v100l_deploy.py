# DO328JET v1.00l deploy - interior LODs rebuilt from the v1.00 export (the author 10-22: sheet review/lod_v100_r1 -> "Deploy").
#   Cloud msfs/lod (repo cfg/lod): dump_scene.py with the Interior XML's lit-state nodes left out (tools/ck/lod/xml_vis_emis.json: nodes
#   with Visibility + EmissiveFactor, 308) + vis_pass (1,090 cameras) + make_lods (LOD materials without emissive).  LOD01 149,835 /
#   LOD02 29,995 / LOD03 4,997 / LOD04 909 verts; LOD01 keeps the 33 clips.  Files staged in C:\dev\do328jet\_stage\v100_lods.
#   Copies the 8 LOD files only; Interior .gltf / .bin / .xml (incl. <LODS>) unchanged - verified below.
# BASE md5 guards (= the deployed v0.91p LODs).  DRY = True (default): verify only.  Backups -> blender\_deploy_v100l_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
LODS = r"C:\dev\do328jet\_stage\v100_lods"
MD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
BK = r"C:\dev\do328jet\blender\_deploy_v100l_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v100\_v100l_deploy_result%s.json" % ('_dry' if DRY else '')
F = {  # file: (new md5, deployed md5 now)
    'DO328JET_Interior_LOD01.gltf': ('5ddfabb8db69aff1340308e3a9485f79', '04fd67eb783c675984cf52564f0cc366'),
    'DO328JET_Interior_LOD01.bin': ('329eeceddc059c70d443d5caf314bcee', '69af5df8ab95c74e20f82d03c4de1721'),
    'DO328JET_Interior_LOD02.gltf': ('bca641088e06235d6b0bb89c82f7cb2c', 'b3296808990895f2a9474155457211a2'),
    'DO328JET_Interior_LOD02.bin': ('1139a313c96fd04cdf2a0b6802f3527c', '9ce85e492652ae3db3d0da0ab5b83a6e'),
    'DO328JET_Interior_LOD03.gltf': ('137e249e04b845d16fa9174b2649cd4d', '9ee9abe8f4179ab5f38cf432aa3486e6'),
    'DO328JET_Interior_LOD03.bin': ('bdfd0b8f0f0ea43ec63063302f057716', 'df135bd9a5a4b07718f1d76e7696e192'),
    'DO328JET_Interior_LOD04.gltf': ('353c585c698a568919bb1a1649332526', '7ea452e6e24188943e970db2b34d4635'),
    'DO328JET_Interior_LOD04.bin': ('b9a8bc30b0cacb90a4435bfa4622b486', '59948922b94600d2051510ef75cdb359')}
SAME = {'DO328JET_Interior.gltf': 'c8347506a22309788d8c59e64386ec45', 'DO328JET_Interior.bin': '1c966ccd4f09475b5687ac15f06f20aa',
        'DO328JET_Interior.xml': '681d8ba6916d24275123068d83eaed61'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
for n, (mn, mb) in F.items():
    s, d = os.path.join(LODS, n), os.path.join(MD, n); hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R[n] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('new ' + n)
    if hd != mb: bad.append('base ' + n)
for n, m in SAME.items():
    if md5f(os.path.join(MD, n)) != m: bad.append('interior changed since the build: ' + n)
xml = open(os.path.join(MD, 'DO328JET_Interior.xml'), encoding='utf-8').read()
lods = re.findall(r'<LOD minSize="([^"]+)" ModelFile="([^"]+)"', xml); R['xml_lods'] = lods
for k in range(1, 5):
    if ('DO328JET_Interior_LOD%02d.gltf' % k) not in [f for _, f in lods]: bad.append('xml <LODS> lacks LOD%02d' % k)
g0 = json.load(open(os.path.join(MD, 'DO328JET_Interior.gltf'), encoding='utf-8')); a0 = {a['name'] for a in g0.get('animations', [])}
for k in range(1, 5):
    g = json.load(open(os.path.join(LODS, 'DO328JET_Interior_LOD%02d.gltf' % k), encoding='utf-8'))
    if g['buffers'][0]['uri'] != 'DO328JET_Interior_LOD%02d.bin' % k: bad.append('LOD%02d buffer uri %s' % (k, g['buffers'][0]['uri']))
    an = {a['name'] for a in g.get('animations', [])}
    if an - a0: bad.append('LOD%02d clips not in LOD00: %s' % (k, sorted(an - a0)[:5]))
    em = [m['name'] for m in g['materials'] if any(x > 0 for x in m.get('emissiveFactor', [0, 0, 0]))]
    if em: bad.append('LOD%02d emissive materials %s' % (k, em[:5]))
    R['LOD%02d' % k] = {'nodes': len(g['nodes']), 'materials': len(g['materials']), 'clips': len(an), 'images': len(g.get('images', []))}
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in F: shutil.copy2(os.path.join(LODS, n), os.path.join(MD, n))
    R['post'] = {n: md5f(os.path.join(MD, n)) == F[n][0] for n in F}
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
