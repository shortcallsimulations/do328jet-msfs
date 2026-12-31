# DO328JET v1.12 deploy - r19 small exterior items + cabin c2 (the author on pm_audit/22_r19_small_items, 23_cab2_seats_bins,
#   24_cab2_floor_doors: "Nice job. Deploy.").
#   Main candidate D:\do328_work\blend\DO328JET_Exterior_v112_new.blend (28ba2810; tools\ck\v112\_v112_chain.bat: _r19_build.py +
#   _cab2_build.py + _v112_finish.py on main 189ba7b9), export D:\do328_work\export\_export_v112 (exporter tools\ck\r19\msfs_export_v112.py).
#   Copies: Exterior + Interior .gltf / .bin, interior LOD01-04 (cloud make_lods.py on the new interior), Interior.xml (= deployed + a
#   MouseRect on each CAB_BinDoor_Rnn_Lo, same toggle - byte-identical to what the patched make_cfg.py writes for the bins), FUSELAGE
#   ALBD / COMP (Painter _r19_fus_4k: pitot rings painted), repo blender/msfs_export.py (v1.12: GLASS_OVR M_LensClear / M_LensClearTail)
#   and cfg/make_cfg.py (cabin_components: _Lo clicks).  Unchanged (md5-guarded): Exterior.xml, systems.cfg, SystemsHost.js.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v112_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re, subprocess
DRY = globals().get('DRY', True)
EXP = r"D:\do328_work\export\_export_v112"; LODS = r"C:\dev\do328jet\_stage\v112_lods"; ST = r"C:\dev\do328jet\_stage\v112"
TEXS = r"C:\dev\do328jet_tex\export\_r19_fus_4k"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v112_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v112\_v112_deploy_result%s.json" % ('_dry' if DRY else '')
LODMD5 = globals().get('LODMD5') or {}
F = {  # destination: (source, new md5, deployed md5 = v1.11)
    MD + r"\DO328JET_Exterior.gltf": (EXP + r"\DO328JET_Exterior.gltf", 'a8ecfa1118e4540408047ce40f600440', '624571770627388dcc9d41e0d4a0a92c'),
    MD + r"\DO328JET_Exterior.bin": (EXP + r"\DO328JET_Exterior.bin", '5d199b5b916587cbfa01976c3f2e6199', 'cb8e22bffef50fabee8ec71145cf6fea'),
    MD + r"\DO328JET_Interior.gltf": (EXP + r"\DO328JET_Interior.gltf", 'df97e124d4e84aea7f75749fe8ee9e9b', '76bb8083836a5b4823c430afbbb032fb'),
    MD + r"\DO328JET_Interior.bin": (EXP + r"\DO328JET_Interior.bin", 'efbbf778f38c5053b2915f1d8277e96f', 'da09b09564512955a891c23eeecf3e4b'),
    MD + r"\DO328JET_Interior.xml": (ST + r"\xml\DO328JET_Interior.xml", '7393c3a14239bec3de6f1deb4e7b39c4', '72baf8ebcb3e19424741065b1111e189'),
    TD + r"\DO328_FUS_ALBD.PNG": (TEXS + r"\FUSELAGE_hw3_FUSELAGE_BaseColor.1001.png", 'e584453d2e4f1de7fc6930720265b4d6', 'dba7ece33f8d91c438b074fb8202d368'),
    TD + r"\DO328_FUS_COMP.PNG": (TEXS + r"\FUSELAGE_hw3_FUSELAGE_OcclusionRoughnessMetallic.1001.png", '5fc108f9768c5bf7bd575c987642d3a7', '27a8a1a47dbb21222945c411d6eabb2a'),
    REPO + r"\blender\msfs_export.py": (REPO + r"\blender\tools\ck\r19\msfs_export_v112.py", '1eb93314850733e5ecd615168a22a609', 'be883faa03164de7e983b2f9b8348155'),
    REPO + r"\cfg\make_cfg.py": (ST + r"\repo\make_cfg.py", '0aa531e5fe8003f56bf6df26a38f77f8', 'd30bdf653228037cc8b0bfe6574b9cb6'),
}
LOD_BASE = {'LOD01.gltf': '4628ccbfc9517c17f7126e13b2a17013', 'LOD01.bin': '6aa57024904cb719259b13dcbe564a9c', 'LOD02.gltf': 'cc45689f875069f1a979c19aabde0c49',
            'LOD02.bin': 'b1085873328ed20da69a6ad70f4fc525', 'LOD03.gltf': '9959e08b457b7444d5422de4ed7aef66', 'LOD03.bin': 'c88785d62abffd10c2bcb7636fcd70a4',
            'LOD04.gltf': '28ae5864f0f830ef9328558af9d77198', 'LOD04.bin': '343d20fa9a4a608271b20552d5669697'}
for k, mb in LOD_BASE.items():
    n = 'DO328JET_Interior_' + k; F[MD + '\\' + n] = (LODS + '\\' + n, LODMD5.get(n), mb)
SAME = {MD + r"\DO328JET_Exterior.xml": 'e14c3fd967b5ee35176b639aa3f267fd', AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058',
        INS + r"\Systems\SystemsHost.js": '27839092ce5762930a7e74da1eeb3385'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
if 'FlightSimulator2024.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq FlightSimulator2024.exe'], capture_output=True, text=True).stdout:
    bad.append('the sim is running')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if not mn or hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if md5f(p) != m: bad.append('changed since v1.11: ' + os.path.basename(p))
# XML <-> model cross-checks
def gl(p): return json.load(open(p, encoding='utf-8'))
def xml_ids(xs): return set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xs)) | set(re.findall(r'Node="([^"]+)"', xs))
for kind, xp in (('Interior', F[MD + r"\DO328JET_Interior.xml"][0]), ('Exterior', MD + r"\DO328JET_Exterior.xml")):
    g = gl(EXP + r"\DO328JET_%s.gltf" % kind); xs = open(xp, 'rb').read().decode('utf-8', 'replace')
    nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
    an_x = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs))
    miss_n = sorted(i for i in xml_ids(xs) if i not in nodes and not i.startswith('#')); miss_a = sorted(an_x - anims)
    R[kind] = {'xml_nodes_missing': miss_n[:20], 'xml_anims_missing': miss_a[:20], 'clips_unwired': sorted(anims - an_x)[:30]}
    if miss_n: bad.append('%s xml nodes missing: %s' % (kind, ', '.join(miss_n[:8])))
    if miss_a: bad.append('%s xml clips missing: %s' % (kind, ', '.join(miss_a[:8])))
    uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; mi = sorted(u for u in uris if u not in set(os.listdir(TD)))
    if mi: bad.append('%s images missing in the package: %s' % (kind, ', '.join(mi)))
xi = open(F[MD + r"\DO328JET_Interior.xml"][0], 'rb').read().decode('utf-8', 'replace')
R['lo_clicks'] = len(re.findall(r'<NODE_ID>CAB_BinDoor_R0\d_Lo</NODE_ID>', xi))
if R['lo_clicks'] != 8: bad.append('lower-panel clicks %d' % R['lo_clicks'])
# LOD01 keeps the bi-fold clips on both panels
try:
    g1 = gl(LODS + r"\DO328JET_Interior_LOD01.gltf"); n1 = [n.get('name') for n in g1['nodes']]
    b1 = {a['name']: sorted({n1[c['target']['node']] for c in a['channels']}) for a in g1.get('animations', []) if a['name'].startswith('bin_r')}
    R['lod01_bins'] = {k: v for k, v in list(b1.items())[:2]}
    if len(b1) != 8 or any(len(v) != 2 for v in b1.values()): bad.append('LOD01 bin clips %s' % b1)
except Exception as e:
    bad.append('LOD01 check: %s' % e)
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        b = os.path.join(BK, d.replace(':', '').replace('\\', '_')[-120:]); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    for d, (s, mn, mb) in F.items(): shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
