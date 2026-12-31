# DO328JET v1.15 deploy - cabin fix batch cpm3 (the author 2026-10-24 on sheets 30a / 30b: "Deploy"): galley v2 (coffee-maker bay with two
#   coffee makers + pots, switch / lamp strip with speaker, drawer row over smaller containers, coiled handset cord, aluminium trolley
#   doors, black anti-slip floor plate to the lav front) and MAX LOAD placards inside the 8 RH bins.
#   Main candidate D:\do328_work\blend\DO328JET_Exterior_v115_new.blend (tools\ck\v115\_v115_chain.bat: _v115_finish.py on the cpm3 r2
#   build of main 029dc543), export D:\do328_work\export\_export_v115 (repo exporter, unchanged since v1.12).
#   Copies: Interior .gltf / .bin, interior LOD01-04 (cloud make_lods, cfg/lod/run115.sh).  EXTERIOR only if its export differs from v1.14
#   beyond the boot-skin joint order (EXT_COPY).
#   Unchanged (md5-guarded): Exterior.xml, Interior.xml, aircraft.cfg (with the TEST GRID FLTSIM.1), systems.cfg.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v115_backup.
#   run in the live Blender:  g = {'DRY': True, 'NEWMD5': {...}, 'LODMD5': {...}, 'EXT_COPY': False}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re, subprocess
DRY = globals().get('DRY', True)
EXP = r"D:\do328_work\export\_export_v115"; LODS = r"C:\dev\do328jet\_stage\v115_lods"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
BK = r"D:\do328_work\deploy_backups\_deploy_v115_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v115\_v115_deploy_result%s.json" % ('_dry' if DRY else '')
NEWMD5 = globals().get('NEWMD5') or {}; LODMD5 = globals().get('LODMD5') or {}; EXT_COPY = bool(globals().get('EXT_COPY', False))
BASE = {'DO328JET_Interior.gltf': 'b9ecf9f80259bf246373da83272757c6', 'DO328JET_Interior.bin': 'fb8c88f3d3e730aae0bc36aefceba2ac',
        'DO328JET_Exterior.gltf': '8d948e06fdde1d542c10972295be4281', 'DO328JET_Exterior.bin': 'fd67e6cd1b518d17bc56f01ea4743270',
        'DO328JET_Interior_LOD01.gltf': '67ab843b961abb20b28cc93bc4e2e8b8', 'DO328JET_Interior_LOD01.bin': 'ff5ce698eb7f0b122892440e6d7dbf67',
        'DO328JET_Interior_LOD02.gltf': '90ca455e4c7c4d5de9fde3a61de77f24', 'DO328JET_Interior_LOD02.bin': 'c1babe1eec92e63d58dd22f5a4071f49',
        'DO328JET_Interior_LOD03.gltf': 'ca05591491f48d42165eb2ac8d3261a9', 'DO328JET_Interior_LOD03.bin': '0a73c957df55cab0229b8b47588eb0e0',
        'DO328JET_Interior_LOD04.gltf': '9890171df487d264ffb2737b3b39080d', 'DO328JET_Interior_LOD04.bin': 'cd38d3e15eb97c68ee4dd1314dcaa9c9'}
F = {}
for n in ('DO328JET_Interior.gltf', 'DO328JET_Interior.bin') + (('DO328JET_Exterior.gltf', 'DO328JET_Exterior.bin') if EXT_COPY else ()):
    F[MD + '\\' + n] = (EXP + '\\' + n, NEWMD5.get(n), BASE[n])
for k in range(1, 5):
    for e in ('gltf', 'bin'):
        n = 'DO328JET_Interior_LOD0%d.%s' % (k, e); F[MD + '\\' + n] = (LODS + '\\' + n, LODMD5.get(n), BASE[n])
SAME = {MD + r"\DO328JET_Exterior.xml": 'e14c3fd967b5ee35176b639aa3f267fd', MD + r"\DO328JET_Interior.xml": '7393c3a14239bec3de6f1deb4e7b39c4',
        AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058'}
if not EXT_COPY:
    SAME[MD + r"\DO328JET_Exterior.gltf"] = BASE['DO328JET_Exterior.gltf']; SAME[MD + r"\DO328JET_Exterior.bin"] = BASE['DO328JET_Exterior.bin']
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'ext_copy': EXT_COPY, 'files': {}}; bad = []
if 'FlightSimulator2024.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq FlightSimulator2024.exe'], capture_output=True, text=True).stdout:
    bad.append('the sim is running')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if not mn or hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if md5f(p) != m: bad.append('changed since v1.14: ' + os.path.basename(p))
# XML <-> model cross-checks (both XMLs unchanged; the new exports must still carry every node / clip they name)
def gl(p): return json.load(open(p, encoding='utf-8'))
def xml_ids(xs): return set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xs)) | set(re.findall(r'Node="([^"]+)"', xs))
for kind in ('Interior', 'Exterior'):
    g = gl(EXP + r"\DO328JET_%s.gltf" % kind); xs = open(MD + r"\DO328JET_%s.xml" % kind, 'rb').read().decode('utf-8', 'replace')
    nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
    an_x = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs))
    miss_n = sorted(i for i in xml_ids(xs) if i not in nodes and not i.startswith('#')); miss_a = sorted(an_x - anims)
    R[kind] = {'nodes': len(nodes), 'clips': len(anims), 'xml_nodes_missing': miss_n[:20], 'xml_anims_missing': miss_a[:20],
               'clips_unwired': sorted(anims - an_x)[:30]}
    if miss_n: bad.append('%s xml nodes missing: %s' % (kind, ', '.join(miss_n[:8])))
    if miss_a: bad.append('%s xml clips missing: %s' % (kind, ', '.join(miss_a[:8])))
    uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; mi = sorted(u for u in uris if u not in set(os.listdir(TD)))
    if mi: bad.append('%s images missing in the package: %s' % (kind, ', '.join(mi)))
# cpm3 content in the interior: new materials, galley / bin nodes still carried, shade clips and PSU nodes as v1.14
gi = gl(EXP + r"\DO328JET_Interior.gltf"); mats = {m.get('name') for m in gi.get('materials', [])}; ni = [n.get('name') for n in gi['nodes']]
need = [m for m in ('M_TrolleyPanel', 'M_AntiSlip', 'M_GalleyLampGreen', 'M_GalleyLampAmber', 'M_GalleyLampRed', 'M_PlacardSilver', 'M_SeatSeam', 'M_PSUFrost')
        if not any(m in x for x in mats if x)]
R['cpm3_mats_missing'] = need
if need: bad.append('interior materials missing: %s' % need)
R['navy_left'] = [x for x in mats if x and 'TrolleyNavy' in x]
if R['navy_left']: bad.append('navy trolley material still exported: %s' % R['navy_left'])
sh = {a['name']: sorted({ni[c['target']['node']] for c in a['channels']}) for a in gi.get('animations', []) if a['name'].startswith('shade_')}
R['shade_clips'] = len(sh)
if len(sh) != 19 or any(len(v) != 1 for v in sh.values()): bad.append('shade clips %s' % list(sh.items())[:3])
R['psu_lit_nodes'] = {k: sum(1 for n in ni if n and n.startswith(k)) for k in ('CAB_PSU_RdgLit_', 'CAB_PSU_CallLit_', 'CAB_PSU_RdgClick_', 'CAB_PSU_CallClick_')}
if R['psu_lit_nodes'] != {'CAB_PSU_RdgLit_': 31, 'CAB_PSU_CallLit_': 21, 'CAB_PSU_RdgClick_': 31, 'CAB_PSU_CallClick_': 21}: bad.append('psu nodes %s' % R['psu_lit_nodes'])
# LOD01 keeps the bi-fold bin clips on both panels (v1.12 check)
try:
    g1 = gl(LODS + r"\DO328JET_Interior_LOD01.gltf"); n1 = [n.get('name') for n in g1['nodes']]
    b1 = {a['name']: sorted({n1[c['target']['node']] for c in a['channels']}) for a in g1.get('animations', []) if a['name'].startswith('bin_r')}
    R['lod01_bins'] = {k: v for k, v in list(b1.items())[:2]}
    if len(b1) != 8 or any(len(v) != 2 for v in b1.values()): bad.append('LOD01 bin clips %s' % b1)
    em = [m.get('name') for m in g1.get('materials', []) if m.get('emissiveFactor') or 'ASOBO_material_emissive' in m.get('extensions', {})]
    if em: bad.append('LOD01 emissive materials %s' % em[:5])
except Exception as e:
    bad.append('LOD01 check: %s' % e)
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    for d, (s, mn, mb) in F.items(): shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
