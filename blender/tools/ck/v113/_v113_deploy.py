# DO328JET v1.13 deploy - r20 service door + r21 baggage door (lowered to the approved outline, cargo floor dropped to the sill,
#   BAG_DoorSill) + re-baked FUSELAGE maps + GPWS callout fixes (the author 2026-10-24: "Deploy the door the callout voice might need more
#   work ... you can deploy the callout fixes with it").  Voice WAVs unchanged (new voice waits for the author's sources).
#   Main candidate D:\do328_work\blend\DO328JET_Exterior_v113_new.blend (b0a63573; tools\ck\v113\_v113_chain.bat: r20 + r21 builds +
#   _v113_finish.py on main 28ba2810), export D:\do328_work\export\_export_v113 (repo exporter, unchanged since v1.12).
#   Copies: Exterior + Interior .gltf / .bin, interior LOD01-04 (cloud make_lods.py on the new interior + exterior occluder),
#   FUSELAGE ALBD / COMP (4K) + NORM (8K) from Painter FUSELAGE_r21, JS SystemsHost / Pfd / Mfd / Fms / Efb (cloud esbuild, real ext
#   copy, SDK tsconfig hidden = the v1.12 build semantics), repo gauges sources (Egpws, AuralLogic, PfdPage, TcasComputer,
#   EfbInstrument, LVars, new shared\Radalt.ts, test\aural_bench.ts).
#   Unchanged (md5-guarded): Exterior.xml, Interior.xml, systems.cfg, Eicas / Rmu / Stby / Cdh / Chrono js.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v113_backup.
#   run in the live Blender:  g = {'DRY': True, 'LODMD5': {...}}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re, subprocess
DRY = globals().get('DRY', True)
EXP = r"D:\do328_work\export\_export_v113"; LODS = r"C:\dev\do328jet\_stage\v113_lods"; ST = r"C:\dev\do328jet\_stage\v113"
T4 = r"C:\dev\do328jet_tex\export\_r21_fus_4k"; T8 = r"C:\dev\do328jet_tex\export\_r21_fus_8k"; REPO = r"C:\dev\do328jet"
GS = REPO + r"\gauges\ts\src"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v113_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v113\_v113_deploy_result%s.json" % ('_dry' if DRY else '')
LODMD5 = globals().get('LODMD5') or {}
F = {  # destination: (source, new md5, deployed md5 = v1.12; None = new file)
    MD + r"\DO328JET_Exterior.gltf": (EXP + r"\DO328JET_Exterior.gltf", '8d948e06fdde1d542c10972295be4281', 'a8ecfa1118e4540408047ce40f600440'),
    MD + r"\DO328JET_Exterior.bin": (EXP + r"\DO328JET_Exterior.bin", 'fd67e6cd1b518d17bc56f01ea4743270', '5d199b5b916587cbfa01976c3f2e6199'),
    MD + r"\DO328JET_Interior.gltf": (EXP + r"\DO328JET_Interior.gltf", 'e61313d1ab1d2e174befb66265506164', 'df97e124d4e84aea7f75749fe8ee9e9b'),
    MD + r"\DO328JET_Interior.bin": (EXP + r"\DO328JET_Interior.bin", '07cf9a061e4281e92393633f81ef22a0', 'efbbf778f38c5053b2915f1d8277e96f'),
    TD + r"\DO328_FUS_ALBD.PNG": (T4 + r"\FUSELAGE_r21_FUSELAGE_BaseColor.1001.png", '2f2b8848b01d20baea4ed402ad49333e', 'e584453d2e4f1de7fc6930720265b4d6'),
    TD + r"\DO328_FUS_COMP.PNG": (T4 + r"\FUSELAGE_r21_FUSELAGE_OcclusionRoughnessMetallic.1001.png", 'ee204981197bce981f160864f3ca3a66', '5fc108f9768c5bf7bd575c987642d3a7'),
    TD + r"\DO328_FUS_NORM.PNG": (T8 + r"\FUSELAGE_r21_FUSELAGE_Normal.1001.png", '70bd3d63b2a606a10c7079cb0a06d614', '70460d262b16cdae49968e0616ddf7b0'),
    INS + r"\Systems\SystemsHost.js": (ST + r"\js\SystemsHost.js", '2205748dcddb4f6b950b6b20846d0c33', '27839092ce5762930a7e74da1eeb3385'),
    INS + r"\DU\Pfd.js": (ST + r"\js\Pfd.js", 'ca1212f716a5c7935bad1b5c0b6b3a56', 'c4313bad4afeb8b5c15bee4eb6f2d939'),
    INS + r"\DU\Mfd.js": (ST + r"\js\Mfd.js", '65a4f09685d519b54a946711a5277b4c', '7ac6585c2c76407bfb100536d6795691'),
    INS + r"\Fms\Fms.js": (ST + r"\js\Fms.js", 'ea58e67118c8792d5f183045caa9df39', 'c418150f581bfb3be9962659947917bf'),
    INS + r"\EFB\Efb.js": (ST + r"\js\Efb.js", 'df460e3111c69d4369b699a79621bec8', '03b845336edc63db7b4d47fca0fc5735'),
    GS + r"\systems\Egpws.ts": (ST + r"\repo\Egpws.ts", 'ec75ad415bf38fcd533922ead5e0469c', '613139d35bb50c996dfc3f600b96e082'),
    GS + r"\systems\AuralLogic.ts": (ST + r"\repo\AuralLogic.ts", 'cd59fb12314fea6a3535e645a3112c50', 'ed08c9b59c6757e87e5006776360c26c'),
    GS + r"\du\PfdPage.ts": (ST + r"\repo\PfdPage.ts", 'a9d650badc1eeb62e3e142761087a737', 'd6a7afabd535908deef01c254747c2cb'),
    GS + r"\fms\tcas\TcasComputer.ts": (ST + r"\repo\TcasComputer.ts", 'f854fac0386b43bbf998c6b4fce98c67', 'cbacfcacc0fba51e47c124ed566ffb12'),
    GS + r"\efb\EfbInstrument.tsx": (ST + r"\repo\EfbInstrument.tsx", '98337bd23cb12a3ac9760d46b5b4841a', 'fdd58905c7bad2f92fca075456e88061'),
    GS + r"\shared\LVars.ts": (ST + r"\repo\LVars.ts", '149b9fe6c19c29dea017d92617caba97', '62567bf86a5449cd09b6135e2d496a13'),
    GS + r"\shared\Radalt.ts": (ST + r"\repo\Radalt.ts", 'f616a4eece229ed53a510116f1fcf787', None),
    REPO + r"\gauges\test\aural_bench.ts": (ST + r"\repo\aural_bench.ts", '76ea6a94ecf93512c49a7f4f01cb99b5', '75c2d1540aa24bd8fd068d37878fe8ce'),
}
LOD_BASE = {'LOD01.gltf': 'f42ccd667218c66ecf8ea14bd0bf086b', 'LOD01.bin': '8c41ab4b3b9ae8698d12774b654578b4', 'LOD02.gltf': '7895ba88c6bb3b526a395a1342ae0146',
            'LOD02.bin': 'ba20ebca85599556a6cee7d590f8ef50', 'LOD03.gltf': 'c6ef70b8ac7b0e70f71d91ac9df88b92', 'LOD03.bin': 'a04bd425fda6e48e66f68020e690528e',
            'LOD04.gltf': 'e89a0b202c4fc78f1dbfd2ac64436f1a', 'LOD04.bin': '8a58b65191d0630f6f5645d52665cbf5'}
for k, mb in LOD_BASE.items():
    n = 'DO328JET_Interior_' + k; F[MD + '\\' + n] = (LODS + '\\' + n, LODMD5.get(n), mb)
SAME = {MD + r"\DO328JET_Exterior.xml": 'e14c3fd967b5ee35176b639aa3f267fd', MD + r"\DO328JET_Interior.xml": '7393c3a14239bec3de6f1deb4e7b39c4',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058'}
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
    if md5f(p) != m: bad.append('changed since v1.12: ' + os.path.basename(p))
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
# door clips: both doors animate exactly 2 nodes (panel + arm / fitting) in the new exterior
ge = gl(EXP + r"\DO328JET_Exterior.gltf"); ne = [n.get('name') for n in ge['nodes']]
R['door_clips'] = {a['name']: sorted({ne[c['target']['node']] for c in a['channels']}) for a in ge.get('animations', [])
                   if a['name'] in ('door_baggage', 'door_service')}
if len(R['door_clips']) != 2 or any(len(v) != 2 for v in R['door_clips'].values()): bad.append('door clips %s' % R['door_clips'])
gi = gl(EXP + r"\DO328JET_Interior.gltf")  # objects are merged per node by the exporter: BAG_DoorSill shows as its material
if 'MX_M_BagSill' not in {m.get('name') for m in gi.get('materials', [])}: bad.append('interior material MX_M_BagSill missing')
# LOD01 keeps the bi-fold bin clips on both panels (v1.12 check)
try:
    g1 = gl(LODS + r"\DO328JET_Interior_LOD01.gltf"); n1 = [n.get('name') for n in g1['nodes']]
    b1 = {a['name']: sorted({n1[c['target']['node']] for c in a['channels']}) for a in g1.get('animations', []) if a['name'].startswith('bin_r')}
    R['lod01_bins'] = {k: v for k, v in list(b1.items())[:2]}
    if len(b1) != 8 or any(len(v) != 2 for v in b1.values()): bad.append('LOD01 bin clips %s' % b1)
except Exception as e:
    bad.append('LOD01 check: %s' % e)
# the shipped SystemsHost carries the new callout table, the RA offset and the 4-way EFB chip
try:
    sh = open(ST + r"\js\SystemsHost.js", encoding='utf-8').read(); ef = open(ST + r"\js\Efb.js", encoding='utf-8').read()
    R['js_marks'] = {'callout_std': '[[1e3,500,100,50,40,30,20,10],[500],[1e3,500,400,300,200,100,50,40,30,20,10],[500]]' in sh,
                     'ra_zero': 'ra:i("RADIO HEIGHT","feet")-7' in sh, 'efb_std': 'CALLOUTS: STANDARD' in ef}
    if not all(R['js_marks'].values()): bad.append('js marks %s' % R['js_marks'])
except Exception as e:
    bad.append('js check: %s' % e)
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        if mb is None: continue
        b = os.path.join(BK, d.replace(':', '').replace('\\', '_')[-120:]); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    for d, (s, mn, mb) in F.items(): shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
