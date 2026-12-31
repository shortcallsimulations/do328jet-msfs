# DO328JET v1.19 deploy - AOA vane animation, TCAS on-ground band 360 ft, flight recorder for the sign-off flight (the author 2026-10-25: "Deploy
#   the animations and TCAS fix. For the exit hatch keep the placeholder for now"; "you can deploy the new flight recorder as well").
#   Main candidate D:\do328_work\blend\DO328JET_Exterior_v119_new.blend (tools\ck\v119\_v119_chain.bat: tools\ck\aoahl\_aoahl_build.py
#   section aoa on main e3bf5fc8, _v119_finish.py), export D:\do328_work\export\_export_v119 (repo exporter, unchanged).
#   Copies: Exterior .gltf / .bin (PROBE_AOA_L / _R now animated nodes with clips aoa_l / aoa_r; tools\ck\v119\ext_equiv_aoa.py: everything
#   else equivalent to v1.18), Exterior.xml (cfg/make_cfg.py with cfg/positions.py v1.19: two AOA components), Fms.js (TCAS 360 ft),
#   SystemsHost.js (FtRecorder: rudder / sideslip / yaw rate / YD / yoke / pedal columns, 4 Hz, 2.5 h), repo sources, benches, positions,
#   flighttest/fm_signoff.py + its first report + the pre-alpha line-flight card.
#   INT_COPY: the interior export only if it differs from v1.18's (the vanes are exterior parts).
#   Unchanged (md5-guarded): Interior.xml, aircraft.cfg, systems.cfg, Efb.js (+ Interior .gltf / .bin and LOD01-04 unless INT_COPY).
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v119_backup.
#   g = {'DRY': True, 'NEWMD5': {...}, 'INT_COPY': False}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re, subprocess
DRY = globals().get('DRY', True)
EXP = r"D:\do328_work\export\_export_v119"; EXP_PREV = r"D:\do328_work\export\_export_v118"; ST = r"C:\dev\do328jet\_stage\v119"; REPO = r"C:\dev\do328jet"
GS = REPO + r"\gauges\ts\src"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TD = AC + r"\texture"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v119_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v119\_v119_deploy_result%s.json" % ('_dry' if DRY else '')
NEWMD5 = globals().get('NEWMD5') or {}; INT_COPY = bool(globals().get('INT_COPY', False))
BASE = {'DO328JET_Exterior.gltf': '10b55ec35ed7a3cbb27f2b1abf1784f1', 'DO328JET_Exterior.bin': 'ffa983450c0bac0d6d396ffd6787d655',
        'DO328JET_Interior.gltf': 'd11ad4748872ee692a7bd9402a8d4f9d', 'DO328JET_Interior.bin': 'e487f17d40d4b9ce21fff6b250460bab'}
F = {}  # destination: (source, new md5, deployed md5; None = new file)
for n in ('DO328JET_Exterior.gltf', 'DO328JET_Exterior.bin') + (('DO328JET_Interior.gltf', 'DO328JET_Interior.bin') if INT_COPY else ()):
    F[MD + '\\' + n] = (EXP + '\\' + n, NEWMD5.get(n), BASE[n])
F.update({
    MD + r"\DO328JET_Exterior.xml": (ST + r"\DO328JET_Exterior_v119.xml", '5dacab2843273c2a37cfe24a98d8a5dd', 'e14c3fd967b5ee35176b639aa3f267fd'),
    INS + r"\Fms\Fms.js": (ST + r"\Fms.js", '2047a6f98dd656b1e55ef4244b9d594a', 'ea58e67118c8792d5f183045caa9df39'),
    INS + r"\Systems\SystemsHost.js": (ST + r"\SystemsHost.js", '95c1c161c3ef53ef9991f38d26c58b46', 'dfa365909d3725c3c7ad54ea16cdb56d'),
    GS + r"\fms\tcas\TcasComputer.ts": (ST + r"\TcasComputer.ts", 'c15494ff515fc92a2cac21c48624c2a8', 'f854fac0386b43bbf998c6b4fce98c67'),
    GS + r"\systems\FtRecorder.ts": (ST + r"\FtRecorder.ts", '3f96ec0ce9f4b56e6ce5d3b2cba7da8f', '305db206d28422eb3ed5aa01e457ba03'),
    REPO + r"\gauges\test\tcas_bench.ts": (ST + r"\tcas_bench.ts", '52a3a588efcdb7e8b2c32f0db37fe42e', '7b1796b82a697e53fb0684e94ab73e70'),
    REPO + r"\gauges\test\ftrec_bench.ts": (ST + r"\ftrec_bench.ts", '1ba8168ef9595d840da5079239dc7b1e', None),
    REPO + r"\cfg\positions.py": (ST + r"\positions.py", 'bf4f530a49867feedee46769e36ad0e5', 'b96ea84ef95584fe015d11a89417635f'),
    REPO + r"\cfg\positions.json": (ST + r"\positions.json", 'e5c8934bf5aad7d2008e85e376310cf4', '024e5458e6dbdc454f247212801d60b2'),
    REPO + r"\flighttest\fm_signoff.py": (ST + r"\fm_signoff.py", '5792ca08ad3b139d0b6505edb51d26ad', None),
    REPO + r"\flighttest\fm_signoff_report_20261025.md": (ST + r"\fm_signoff_report.md", 'cd86b5d5316bb66435a2b0951d03bc5f', None),
    REPO + r"\flighttest\prealpha_line_flight.md": (ST + r"\prealpha_line_flight.md", 'f8e9b68245775f2fc78de7fe69085adc', None),
    REPO + r"\flighttest\v1.19_aoa_tcas_recorder.md": (ST + r"\v1.19_aoa_tcas_recorder.md", 'f6b2bc0743f72e6b52e6be031aef905f', None),
})
SAME = {MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad', AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058', INS + r"\EFB\Efb.js": '23f266ee5e93507fac963c687760f417',
        MD + r"\DO328JET_Interior_LOD01.gltf": 'e3265906bb13649bb30676facc2c4a1d', MD + r"\DO328JET_Interior_LOD01.bin": '2f72693219265f0f93caef8c6c9905d1',
        MD + r"\DO328JET_Interior_LOD04.gltf": 'a9f0e6523d35bccc8b034401a1294bd2', MD + r"\DO328JET_Interior_LOD04.bin": 'd5cb0f587934389a7b83578087cb66d8'}
if not INT_COPY:
    SAME[MD + r"\DO328JET_Interior.gltf"] = BASE['DO328JET_Interior.gltf']; SAME[MD + r"\DO328JET_Interior.bin"] = BASE['DO328JET_Interior.bin']
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'int_copy': INT_COPY, 'files': {}}; bad = []
if 'FlightSimulator2024.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq FlightSimulator2024.exe'], capture_output=True, text=True).stdout:
    bad.append('the sim is running')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if not mn or hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if md5f(p) != m: bad.append('changed since v1.18: ' + os.path.basename(p))
# interior export unchanged unless INT_COPY
mi_new = md5f(EXP + r"\DO328JET_Interior.gltf"), md5f(EXP + r"\DO328JET_Interior.bin")
R['interior_export'] = [m[:8] for m in mi_new]
if not INT_COPY and mi_new != (BASE['DO328JET_Interior.gltf'], BASE['DO328JET_Interior.bin']): bad.append('interior export differs from v1.18 (set INT_COPY after checking it)')
def gl(p): return json.load(open(p, encoding='utf-8'))
def xml_ids(xs): return set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xs)) | set(re.findall(r'Node="([^"]+)"', xs))
for kind, xp in (('Exterior', ST + r"\DO328JET_Exterior_v119.xml"), ('Interior', MD + r"\DO328JET_Interior.xml")):
    g = gl(EXP + r"\DO328JET_%s.gltf" % kind); gp = gl(EXP_PREV + r"\DO328JET_%s.gltf" % kind)
    xs = open(xp, 'rb').read().decode('utf-8', 'replace')
    nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
    nodes_p = {n['name'] for n in gp['nodes']}; anims_p = {a['name'] for a in gp.get('animations', [])}
    an_x = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs))
    miss_n = sorted(i for i in xml_ids(xs) if i not in nodes and not i.startswith('#')); miss_a = sorted(an_x - anims)
    R[kind] = {'nodes': len(nodes), 'clips': len(anims), 'xml_nodes_missing': miss_n[:20], 'xml_anims_missing': miss_a[:20], 'clips_unwired': sorted(anims - an_x)[:20],
               'nodes_vs_v118': {'new': sorted(nodes - nodes_p)[:20], 'gone': sorted(nodes_p - nodes)[:20]},
               'clips_vs_v118': {'new': sorted(anims - anims_p)[:20], 'gone': sorted(anims_p - anims)[:20]}}
    if miss_n: bad.append('%s xml nodes missing: %s' % (kind, ', '.join(miss_n[:8])))
    if miss_a: bad.append('%s xml clips missing: %s' % (kind, ', '.join(miss_a[:8])))
    want_n, want_a = (({'PROBE_AOA_L', 'PROBE_AOA_R'}, {'aoa_l', 'aoa_r'}) if kind == 'Exterior' else (set(), set()))
    if nodes - nodes_p != want_n or nodes_p - nodes or anims - anims_p != want_a or anims_p - anims:
        bad.append('%s node / clip change is not just the AOA vanes: %s' % (kind, R[kind]['nodes_vs_v118'], ))
    uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; mi = sorted(u for u in uris if u not in set(os.listdir(TD)))
    if mi: bad.append('%s images missing in the package: %s' % (kind, ', '.join(mi)))
# the AOA clips drive only their vane
ge = gl(EXP + r"\DO328JET_Exterior.gltf"); ne = [n.get('name') for n in ge['nodes']]
R['aoa_clips'] = {a['name']: sorted({ne[c['target']['node']] for c in a['channels']}) for a in ge.get('animations', []) if a['name'].startswith('aoa_')}
if R['aoa_clips'] != {'aoa_l': ['PROBE_AOA_L'], 'aoa_r': ['PROBE_AOA_R']}: bad.append('aoa clips %s' % R['aoa_clips'])
xs_e = open(ST + r"\DO328JET_Exterior_v119.xml", 'rb').read().decode('utf-8'); R['xml_aoa_components'] = xs_e.count('<ANIM_NAME>aoa_')
if R['xml_aoa_components'] != 2: bad.append('Exterior XML aoa components %d' % R['xml_aoa_components'])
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
