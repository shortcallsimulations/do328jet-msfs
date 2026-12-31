# DO328JET v1.17 deploy - cabin seat-layout switch 30 / 31 / 32 seats (the author 2026-10-24: "2 then 1", layouts 30 / 31 / 32, default today's
#   31; review sheets 32a-d -> "Looks great deploy").  EFB Settings > Aircraft / W&B, L:DO328_CABIN_LAYOUT 0 = 31, 1 = 30, 2 = 32.
#   Main candidate D:\do328_work\blend\DO328JET_Exterior_v117_new.blend (tools\ck\v117\_v117_chain.bat: _v117_finish.py on the seatcfg r2
#   build of main a2cbc433), export D:\do328_work\export\_export_v117 (repo exporter, unchanged since v1.12).
#   Copies: Interior .gltf / .bin, interior LOD01-04 (cloud make_lods, cfg/lod/run117.sh: non-default layout groups left out), Interior.xml
#   (cfg/make_cfg.py v1.17: layout behaviours + the v0.91d roof-hatch component that was missing from the script), Efb.js + SystemsHost.js
#   (cloud esbuild; the unchanged sources rebuild byte-identical to the deployed bundles), repo sources: gauges Wb / Gsx / LVars / CabinLogic /
#   state / WbApp / SettingsApp / SimBriefApp / GsxApp, benches wb_bench / cabin_bench, cfg/make_cfg.py, cfg/lod/dump_scene.py (lod_skip),
#   tools/ck/lod/xml_vis_emis.json (+ lod_skip) and its new generator xml_vis_emis.py, tools/ck/seatcfg/cloud (sheet + EFB preview scripts).
#   EXTERIOR only if its export differs from the deployed one beyond the boot-skin joint order (EXT_COPY).
#   Unchanged (md5-guarded): Exterior.xml, aircraft.cfg (with the TEST GRID FLTSIM.1), systems.cfg.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v117_backup.
#   run in the live Blender:  g = {'DRY': True, 'NEWMD5': {...}, 'LODMD5': {...}, 'EXT_COPY': False}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re, subprocess
DRY = globals().get('DRY', True)
EXP = r"D:\do328_work\export\_export_v117"; LODS = r"C:\dev\do328jet\_stage\v117_lods"; ST = r"C:\dev\do328jet\_stage\v117"; REPO = r"C:\dev\do328jet"
GS = REPO + r"\gauges\ts\src"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v117_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v117\_v117_deploy_result%s.json" % ('_dry' if DRY else '')
NEWMD5 = globals().get('NEWMD5') or {}; LODMD5 = globals().get('LODMD5') or {}; EXT_COPY = bool(globals().get('EXT_COPY', False))
BASE = {'DO328JET_Interior.gltf': '4195681382f2c75e9d2593f859f8edb0', 'DO328JET_Interior.bin': '08950915421c43b97ecf37131d85f961',
        'DO328JET_Exterior.gltf': '8d948e06fdde1d542c10972295be4281', 'DO328JET_Exterior.bin': 'fd67e6cd1b518d17bc56f01ea4743270',
        'DO328JET_Interior_LOD01.gltf': 'e1e74ff80867952fb68df154451bb93f', 'DO328JET_Interior_LOD01.bin': 'b816f22a9b05cffee2b3aa474727a844',
        'DO328JET_Interior_LOD02.gltf': '863037be0dbad02dcc74d06e3c7e5ff7', 'DO328JET_Interior_LOD02.bin': '40eba2f60426c3d8db038b6f12c1f11c',
        'DO328JET_Interior_LOD03.gltf': 'b71bf6abffc2e9a3dcde1aba2dbcfe83', 'DO328JET_Interior_LOD03.bin': 'ce997fa84487aee79ecf1d9d44cdcea9',
        'DO328JET_Interior_LOD04.gltf': '768cb910071ba6fae615443d84a64b28', 'DO328JET_Interior_LOD04.bin': 'fad4a0c7c6f021ebf2428eff229bd00f'}
F = {}  # destination: (source, new md5, deployed md5; None = new file)
for n in ('DO328JET_Interior.gltf', 'DO328JET_Interior.bin') + (('DO328JET_Exterior.gltf', 'DO328JET_Exterior.bin') if EXT_COPY else ()):
    F[MD + '\\' + n] = (EXP + '\\' + n, NEWMD5.get(n), BASE[n])
for k in range(1, 5):
    for e in ('gltf', 'bin'):
        n = 'DO328JET_Interior_LOD0%d.%s' % (k, e); F[MD + '\\' + n] = (LODS + '\\' + n, LODMD5.get(n), BASE[n])
F.update({
    MD + r"\DO328JET_Interior.xml": (ST + r"\DO328JET_Interior_v117.xml", '8ff8a17836780746e13ce29439123fad', '7393c3a14239bec3de6f1deb4e7b39c4'),
    INS + r"\EFB\Efb.js": (ST + r"\Efb.js", '23f266ee5e93507fac963c687760f417', 'df460e3111c69d4369b699a79621bec8'),
    INS + r"\Systems\SystemsHost.js": (ST + r"\SystemsHost.js", 'dfa365909d3725c3c7ad54ea16cdb56d', '2205748dcddb4f6b950b6b20846d0c33'),
    GS + r"\shared\Wb.ts": (ST + r"\Wb.ts", '726c60ab8a4be9cf57819c0af06b38ef', '45d65356243365a17a23010e4a520bd7'),
    GS + r"\shared\Gsx.ts": (ST + r"\Gsx.ts", 'caa8abe42cef51d27369ddf5919477c7', '88c624d1b65045ce2c74e30248f0ecec'),
    GS + r"\shared\LVars.ts": (ST + r"\LVars.ts", '86110fd2b3f9af399baa8f18f1ce6e7c', '149b9fe6c19c29dea017d92617caba97'),
    GS + r"\systems\CabinLogic.ts": (ST + r"\CabinLogic.ts", '3235702237498f633fe61637985590d0', '501c17c40119abf49c530115ff479504'),
    GS + r"\efb\state.ts": (ST + r"\state.ts", 'd2a4d6142fa5b941d1219aa6150405bf', '05cae4e62557626c3487faabacee4b83'),
    GS + r"\efb\apps\WbApp.ts": (ST + r"\WbApp.ts", 'db22c3a6b851135407b982fcdf5bebd2', '243afec948aa86b09d6be74792336a90'),
    GS + r"\efb\apps\SettingsApp.ts": (ST + r"\SettingsApp.ts", 'c40c83faf9314357d7ac5ba0f45e07fc', '43f410804891edcdeaf0646a13986306'),
    GS + r"\efb\apps\SimBriefApp.ts": (ST + r"\SimBriefApp.ts", '397527a466a5c70b01023f65f35a66fe', '9d3ab8057eafd8ce9cf284f7ba6ab300'),
    GS + r"\efb\apps\GsxApp.ts": (ST + r"\GsxApp.ts", 'c76bb29651ae8357cf16f1b414803ba8', '641ec5072f6fcc6ee0eb4bb9ea1f420f'),
    REPO + r"\gauges\test\wb_bench.ts": (ST + r"\wb_bench.ts", '7c0b435ef577669254dd3e932b00be26', '9e077f6da165d125464a022383a15076'),
    REPO + r"\gauges\test\cabin_bench.ts": (ST + r"\cabin_bench.ts", '9489e09148d603ff46975b1e446c5a00', '566e2cd04c4a22aeef4ca1817b2fbb51'),
    REPO + r"\cfg\make_cfg.py": (ST + r"\make_cfg.py", '19e077e23257f569fef827696aabf613', '0d21511bd09268222ccd37680363d2ac'),
    REPO + r"\cfg\lod\dump_scene.py": (ST + r"\dump_scene.py", '73f5e2f9883effa88ef1cb672fd15e0a', '8c6384c5f080604a642fb6e3025c2df3'),
    REPO + r"\blender\tools\ck\lod\xml_vis_emis.json": (ST + r"\xml_vis_emis_v117.json", 'cdab5d42d8e7e767f1eea129d9b417a4', 'a608dcb403eac18033262886c87964ac'),
    REPO + r"\blender\tools\ck\lod\xml_vis_emis.py": (ST + r"\xml_vis_emis.py", 'aba2dbdfc80b43603c817b86d7fc5c87', None),
    REPO + r"\blender\tools\ck\seatcfg\cloud\sheets_seatcfg.py": (ST + r"\sheets_seatcfg.py", '0380e731a181233c4b0e52564097925c', None),
    REPO + r"\blender\tools\ck\seatcfg\cloud\efb_shoot.py": (ST + r"\efb_shoot.py", '3f7abb268ed86602b297ec2516880aac', None),
})
SAME = {MD + r"\DO328JET_Exterior.xml": 'e14c3fd967b5ee35176b639aa3f267fd', AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058'}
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
    if md5f(p) != m: bad.append('changed since v1.16: ' + os.path.basename(p))
# XML <-> model cross-checks: the NEW Interior XML against the new interior export, the unchanged Exterior XML against the exterior export
def gl(p): return json.load(open(p, encoding='utf-8'))
def xml_ids(xs): return set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xs)) | set(re.findall(r'Node="([^"]+)"', xs))
for kind, xp in (('Interior', ST + r"\DO328JET_Interior_v117.xml"), ('Exterior', MD + r"\DO328JET_Exterior.xml")):
    g = gl(EXP + r"\DO328JET_%s.gltf" % kind); xs = open(xp, 'rb').read().decode('utf-8', 'replace')
    nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
    an_x = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs))
    miss_n = sorted(i for i in xml_ids(xs) if i not in nodes and not i.startswith('#')); miss_a = sorted(an_x - anims)
    R[kind] = {'nodes': len(nodes), 'clips': len(anims), 'xml_nodes_missing': miss_n[:20], 'xml_anims_missing': miss_a[:20],
               'clips_unwired': sorted(anims - an_x)[:30]}
    if miss_n: bad.append('%s xml nodes missing: %s' % (kind, ', '.join(miss_n[:8])))
    if miss_a: bad.append('%s xml clips missing: %s' % (kind, ', '.join(miss_a[:8])))
    uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; mi = sorted(u for u in uris if u not in set(os.listdir(TD)))
    if mi: bad.append('%s images missing in the package: %s' % (kind, ', '.join(mi)))
# seat-layout content in the interior export
gi = gl(EXP + r"\DO328JET_Interior.gltf"); ni = [n.get('name') for n in gi['nodes']]; nis = set(ni)
want = ['CAB_LayA', 'CAB_LayB', 'CAB_LayC', 'CAB_LayD', 'CAB_RowPlac_L31', 'CAB_RowPlac_L30', 'CAB_RowPlac_L32'] + \
       ['CAB_PSU_Lit%s_L%s' % (k, g) for k in ('NS', 'FSB') for g in 'ABCD'] + \
       ['CAB_PSU_%s_L%02dB' % (k, j) for k in ('RdgLit', 'RdgClick', 'CallLit', 'CallClick') for j in range(2, 6)] + \
       ['CAB_PSU_RdgLit_L11A', 'CAB_PSU_RdgLit_L11W', 'CAB_PSU_RdgClick_L11A', 'CAB_PSU_RdgClick_L11W', 'CAB_PSU_CallLit_L11D', 'CAB_PSU_CallClick_L11D']
R['layout_nodes_missing'] = [w for w in want if w not in nis]
if R['layout_nodes_missing']: bad.append('layout nodes missing in the export: %s' % R['layout_nodes_missing'][:8])
R['psu_lit_nodes'] = {k: sum(1 for n in ni if n and n.startswith(k)) for k in ('CAB_PSU_RdgLit_', 'CAB_PSU_CallLit_', 'CAB_PSU_RdgClick_', 'CAB_PSU_CallClick_')}
if R['psu_lit_nodes'] != {'CAB_PSU_RdgLit_': 37, 'CAB_PSU_CallLit_': 26, 'CAB_PSU_RdgClick_': 37, 'CAB_PSU_CallClick_': 26}: bad.append('psu nodes %s' % R['psu_lit_nodes'])
sh = {a['name']: sorted({ni[c['target']['node']] for c in a['channels']}) for a in gi.get('animations', []) if a['name'].startswith('shade_')}
R['shade_clips'] = len(sh)
if len(sh) != 19 or any(len(v) != 1 for v in sh.values()): bad.append('shade clips %s' % list(sh.items())[:3])
xs_new = open(ST + r"\DO328JET_Interior_v117.xml", 'rb').read().decode('utf-8')
R['xml_layout_refs'] = xs_new.count('L:DO328_CABIN_LAYOUT')
if R['xml_layout_refs'] < 60: bad.append('new XML has only %d layout references' % R['xml_layout_refs'])
# LODs: default (31) layout only - the non-default groups' geometry must not be in LOD01 (their materials are shared, so check the node list
# of the LOD scene and the dump's skip list via lod_report)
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
        if mb is None: continue
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    for d, (s, mn, mb) in F.items():
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
