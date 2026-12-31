# DO328JET v1.18 deploy - cabin fix batch cpm5: forward partition + door area (the author 2026-10-25: "Yup go for the partition and door area";
#   sheets 33a-c -> "Deploy you can close painter"; then "That curtain can be removed the placement will need much more work" -> the curtain
#   is taken out by _v118_finish.py).  Main candidate D:\do328_work\blend\DO328JET_Exterior_v118_new.blend (tools\ck\v118\_v118_chain.bat:
#   _v118_finish.py on the cpm5 r2 build of main fb9e9521), export D:\do328_work\export\_export_v118 (repo exporter, unchanged since v1.12).
#   Copies: Interior .gltf / .bin, interior LOD01-04 (cloud make_lods, cfg/lod/run118.sh), and the EXTERIOR .gltf / .bin (EXT_COPY: the RH
#   Type III hatch gained the cover text; tools\ck\v118\ext_equiv_hatch.py: everything else equivalent to the v1.17 export).
#   Unchanged (md5-guarded): Interior.xml, Exterior.xml, aircraft.cfg, systems.cfg, Efb.js, SystemsHost.js.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v118_backup.
#   run in the live Blender:  g = {'DRY': True, 'NEWMD5': {...}, 'LODMD5': {...}, 'EXT_COPY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re, subprocess
DRY = globals().get('DRY', True)
EXP = r"D:\do328_work\export\_export_v118"; EXP_PREV = r"D:\do328_work\export\_export_v117"; LODS = r"C:\dev\do328jet\_stage\v118_lods"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v118_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v118\_v118_deploy_result%s.json" % ('_dry' if DRY else '')
NEWMD5 = globals().get('NEWMD5') or {}; LODMD5 = globals().get('LODMD5') or {}; EXT_COPY = bool(globals().get('EXT_COPY', False))
BASE = {'DO328JET_Interior.gltf': 'a465f96eaf7f77daf7fe6a88fdfb6642', 'DO328JET_Interior.bin': 'c5721b57c5b4589684a0ca11f769a5a7',
        'DO328JET_Exterior.gltf': '8d948e06fdde1d542c10972295be4281', 'DO328JET_Exterior.bin': 'fd67e6cd1b518d17bc56f01ea4743270',
        'DO328JET_Interior_LOD01.gltf': 'e30a3564f140cc7f0463d446edc4b2a0', 'DO328JET_Interior_LOD01.bin': '8354f1b25401ec1d1fa18fb2a4ddeaca',
        'DO328JET_Interior_LOD02.gltf': '88b2adb50d02f2e06c3d1cc56b73bad6', 'DO328JET_Interior_LOD02.bin': '683f65b34f40eb1fae7996c8327bec69',
        'DO328JET_Interior_LOD03.gltf': '3537de16ce447a56fc6d6d70601ef444', 'DO328JET_Interior_LOD03.bin': '2a94f553a556ae3b11b998c89541dbaa',
        'DO328JET_Interior_LOD04.gltf': 'eb7cee036dffd892cac5ea01006f2b09', 'DO328JET_Interior_LOD04.bin': '30cad6e5b1bb989048f62a22cc930006'}
F = {}  # destination: (source, new md5, deployed md5)
for n in ('DO328JET_Interior.gltf', 'DO328JET_Interior.bin') + (('DO328JET_Exterior.gltf', 'DO328JET_Exterior.bin') if EXT_COPY else ()):
    F[MD + '\\' + n] = (EXP + '\\' + n, NEWMD5.get(n), BASE[n])
for k in range(1, 5):
    for e in ('gltf', 'bin'):
        n = 'DO328JET_Interior_LOD0%d.%s' % (k, e); F[MD + '\\' + n] = (LODS + '\\' + n, LODMD5.get(n), BASE[n])
SAME = {MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad', MD + r"\DO328JET_Exterior.xml": 'e14c3fd967b5ee35176b639aa3f267fd',
        AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058',
        INS + r"\EFB\Efb.js": '23f266ee5e93507fac963c687760f417', INS + r"\Systems\SystemsHost.js": 'dfa365909d3725c3c7ad54ea16cdb56d'}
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
    if md5f(p) != m: bad.append('changed since v1.17: ' + os.path.basename(p))
def gl(p): return json.load(open(p, encoding='utf-8'))
def xml_ids(xs): return set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xs)) | set(re.findall(r'Node="([^"]+)"', xs))
# XML <-> model cross-checks (both XMLs unchanged) + the node / clip sets against the v1.17 export (cpm5 adds no nodes or clips)
for kind in ('Interior', 'Exterior'):
    g = gl(EXP + r"\DO328JET_%s.gltf" % kind); gp = gl(EXP_PREV + r"\DO328JET_%s.gltf" % kind)
    xs = open(MD + r"\DO328JET_%s.xml" % kind, 'rb').read().decode('utf-8', 'replace')
    nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
    nodes_p = {n['name'] for n in gp['nodes']}; anims_p = {a['name'] for a in gp.get('animations', [])}
    an_x = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs))
    miss_n = sorted(i for i in xml_ids(xs) if i not in nodes and not i.startswith('#')); miss_a = sorted(an_x - anims)
    R[kind] = {'nodes': len(nodes), 'clips': len(anims), 'xml_nodes_missing': miss_n[:20], 'xml_anims_missing': miss_a[:20],
               'nodes_vs_v117': {'new': sorted(nodes - nodes_p)[:20], 'gone': sorted(nodes_p - nodes)[:20]},
               'clips_vs_v117': {'new': sorted(anims - anims_p)[:20], 'gone': sorted(anims_p - anims)[:20]},
               'materials': len(g.get('materials', []))}
    if miss_n: bad.append('%s xml nodes missing: %s' % (kind, ', '.join(miss_n[:8])))
    if miss_a: bad.append('%s xml clips missing: %s' % (kind, ', '.join(miss_a[:8])))
    if nodes != nodes_p or anims != anims_p: bad.append('%s node / clip set differs from v1.17' % kind)
    uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; mi = sorted(u for u in uris if u not in set(os.listdir(TD)))
    if mi: bad.append('%s images missing in the package: %s' % (kind, ', '.join(mi)))
# cpm5 content: new materials in, the curtain out
gi = gl(EXP + r"\DO328JET_Interior.gltf"); mats_i = [m.get('name', '') for m in gi.get('materials', [])]
ge = gl(EXP + r"\DO328JET_Exterior.gltf"); mats_e = [m.get('name', '') for m in ge.get('materials', [])]
R['cpm5_materials'] = {k: [m for m in mats_i if k in m] for k in ('PlacardRed', 'PictoOrange', 'FACushionDark', 'FAStrapNavy', 'CurtainBronze', 'FALeather', 'FAStrap')}
for k in ('PlacardRed', 'PictoOrange', 'FACushionDark', 'FAStrapNavy'):
    if not R['cpm5_materials'][k]: bad.append('interior export has no %s material' % k)
if R['cpm5_materials']['CurtainBronze']: bad.append('curtain material still in the interior export')
if any('CurtainBronze' in m for m in mats_e): bad.append('curtain material in the exterior export')
# regression checks carried from v1.17 (seat layouts)
ni = [n.get('name') for n in gi['nodes']]
R['psu_lit_nodes'] = {k: sum(1 for n in ni if n and n.startswith(k)) for k in ('CAB_PSU_RdgLit_', 'CAB_PSU_CallLit_', 'CAB_PSU_RdgClick_', 'CAB_PSU_CallClick_')}
if R['psu_lit_nodes'] != {'CAB_PSU_RdgLit_': 37, 'CAB_PSU_CallLit_': 26, 'CAB_PSU_RdgClick_': 37, 'CAB_PSU_CallClick_': 26}: bad.append('psu nodes %s' % R['psu_lit_nodes'])
sh = {a['name']: sorted({ni[c['target']['node']] for c in a['channels']}) for a in gi.get('animations', []) if a['name'].startswith('shade_')}
R['shade_clips'] = len(sh)
if len(sh) != 19 or any(len(v) != 1 for v in sh.values()): bad.append('shade clips %s' % list(sh.items())[:3])
try:
    g1 = gl(LODS + r"\DO328JET_Interior_LOD01.gltf"); n1 = [n.get('name') for n in g1['nodes']]
    R['lod01_layout_nodes'] = sorted(n for n in n1 if n and (n.startswith('CAB_Lay') or n.startswith('CAB_RowPlac_L')))
    b1 = {a['name']: sorted({n1[c['target']['node']] for c in a['channels']}) for a in g1.get('animations', []) if a['name'].startswith('bin_r')}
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
    for d, (s, mn, mb) in F.items():
        shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
