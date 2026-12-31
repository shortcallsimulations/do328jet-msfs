# DO328JET v1.67 deploy - walkaround (the author: "walkaround mode and potentially opening panels from walkaround and not being able to pass
# through the body of the plane").  Runs AFTER v1.66 (its base is the v1.66 package).
#  1 Collision envelope: 7 closed invisible meshes (COLLISION_ENV_FUS / WING_L / WING_R / HT / FIN / NAC_L / NAC_R, material
#    MX_Collision_Envelope = ASOBO_material_invisible + ASOBO_tags Collision), envelope r3e (tools\lodx\cloud\add_collision_r3.py):
#    each station from the exact skin cross-section, 1-2.5 cm inside the skin; every exterior click mesh's outer face stays in front of
#    it (outer faces 96-100 % clear) and the camera side of every interior click spot stays behind it (0 / 368 on the wrong side).
#    Added to LOD00 and every LOD01-06 (the SDK: the envelope goes in all LODs).  No gear (it would touch the ground).  Nothing else
#    in the files changes (every accessor copied as is, the envelope appended).
#  2 Exterior.xml: v1.66 + 20 WALK_* ASOBO_GT_MouseRect components on the door / panel meshes themselves (passenger, service, baggage
#    doors + handles, both Type III exits, refuel and external power doors: K:OPEN / CLOSE_AIRCRAFT_DOORS as GSX does; cowls, oil
#    doors, hydraulic bays, oxygen doors: the EFB maintenance L:vars).  Nothing else changes.
#  Repo: cfg\make_cfg.py (v1.66 + the same walkaround components).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v167_backup\{package,repo}.  Undo = copy them back.
import os, shutil, hashlib, json, subprocess, re, difflib
DRY = globals().get('DRY', True)
PRE166 = globals().get('PRE166', False)   # DRY only: check against the STAGED v1.66 files as if v1.66 were deployed
assert DRY or not PRE166
ST = r"C:\dev\do328jet\_stage\v167\pkg_r3e\model"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
BK = r"D:\do328_work\deploy_backups\_deploy_v167_backup"
OUT = REPO + r"\blender\tools\ck\v167\_v167_deploy_result%s.json" % (('_dry_pre166' if PRE166 else '_dry') if DRY else '')
F = {r"model\DO328JET_Exterior.gltf": ('3cad430f', '71a8d1e4'), r"model\DO328JET_Exterior.bin": ('be4ce8cc', '54b5c16e'),
     r"model\DO328JET_Exterior.xml": ('d6cf275d', 'f2daf7df'),
     r"model\DO328JET_Exterior_LOD01.gltf": ('2c2eaeb3', '91f562b7'), r"model\DO328JET_Exterior_LOD01.bin": ('62491566', 'f977e9a0'),
     r"model\DO328JET_Exterior_LOD02.gltf": ('ddc756c0', '5936600f'), r"model\DO328JET_Exterior_LOD02.bin": ('764fb092', 'd4e554a1'),
     r"model\DO328JET_Exterior_LOD03.gltf": ('e73a2fa9', 'f7271213'), r"model\DO328JET_Exterior_LOD03.bin": ('ba76acec', 'c2342fb9'),
     r"model\DO328JET_Exterior_LOD04.gltf": ('0e31cbc3', '434910d5'), r"model\DO328JET_Exterior_LOD04.bin": ('a13f1c3f', 'd7f945ad'),
     r"model\DO328JET_Exterior_LOD05.gltf": ('506a24f5', 'c7e8faea'), r"model\DO328JET_Exterior_LOD05.bin": ('44bf7bd2', 'ab7d34bc'),
     r"model\DO328JET_Exterior_LOD06.gltf": ('1056a511', '33962eb1'), r"model\DO328JET_Exterior_LOD06.bin": ('c72b6742', '7502783d')}
RF = {r"cfg\make_cfg.py": (REPO + r"\blender\tools\ck\v167\make_cfg_v167.py", 'f48edd58', '3b3bc0ce')}
SAME = {r"model\DO328JET_Interior.gltf": '3b1b5338', r"model\DO328JET_Interior.bin": 'b0a5ea95', r"model\DO328JET_Interior.xml": '0241aad1',
        r"model\model.cfg": 'be5d6dfc', r"panel\panel.cfg": 'a8e09aa6', r"aircraft.cfg": 'bea50b09'}
ENV = ['COLLISION_ENV_' + k for k in ('FUS', 'WING_L', 'WING_R', 'HT', 'FIN', 'NAC_L', 'NAC_R')]
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
S166 = r"C:\dev\do328jet\_stage\v166\pkg\model"
def base(rel):   # where the file this deploy replaces is (the package, or the staged v1.66 file in a PRE166 dry run)
    if PRE166 and os.path.exists(os.path.join(S166, os.path.basename(rel))): return os.path.join(S166, os.path.basename(rel))
    return os.path.join(AC, rel)
def gl(p):
    j = json.load(open(p, encoding='utf-8')); b = j['buffers'][0]; bp = os.path.join(os.path.dirname(p), b['uri'])
    ok = len(j['buffers']) == 1 and b['uri'] == os.path.basename(p)[:-5] + '.bin' and os.path.getsize(bp) == b['byteLength']
    return j, ok
R = {'dry': DRY, 'files': {}, 'repo': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
for rel, (mn, mb) in F.items():
    s = os.path.join(ST, os.path.basename(rel)); hs, hd = m8(s), m8(base(rel)); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel + (' (v1.66 not deployed yet?)' if hd is None or rel.endswith('.xml') else ''))
for rel, (s, mn, mb) in RF.items():
    hs, hd = m8(s), m8(REPO + r"\blender\tools\ck\v166\make_cfg_v166.py" if PRE166 else os.path.join(REPO, rel)); R['repo'][rel] = {'new': hs, 'current': hd}
    if hs != mn: bad.append('repo source ' + rel)
    if hd != mb: bad.append('repo base ' + rel)
for rel, m in SAME.items():
    if m8(os.path.join(AC, rel)) != m: bad.append('changed since v1.66: %s (%s)' % (rel, m8(os.path.join(AC, rel))))
try:
    # every model file = its deployed self + the 7 envelope nodes / meshes / 1 material (same node order before them)
    for k in range(0, 7):
        fn = 'DO328JET_Exterior.gltf' if k == 0 else 'DO328JET_Exterior_LOD%02d.gltf' % k
        jn, ok = gl(os.path.join(ST, fn)); jo, _ = gl(base('model\\' + fn))
        if not ok: bad.append(fn + ' buffer')
        no, nn = [n.get('name') for n in jo['nodes']], [n.get('name') for n in jn['nodes']]
        if nn != no + ENV: bad.append(fn + ' nodes')
        if [a.get('name') for a in jn.get('animations', [])] != [a.get('name') for a in jo.get('animations', [])]: bad.append(fn + ' animations')
        if jn['materials'][:-1] != jo['materials'] or jn['materials'][-1]['name'] != 'MX_Collision_Envelope': bad.append(fn + ' materials')
        if jn['meshes'][:len(jo['meshes'])] != jo['meshes']: bad.append(fn + ' meshes changed')
        if jn['nodes'][:len(jo['nodes'])] != jo['nodes']: bad.append(fn + ' nodes changed')
        ext = jn['materials'][-1].get('extensions', {})
        if 'ASOBO_material_invisible' not in ext or 'Collision' not in ext.get('ASOBO_tags', {}).get('tags', []): bad.append(fn + ' collision material')
    # Exterior.xml = v1.66 + one inserted block of 20 WALK_ MouseRect components on existing nodes
    old = open(base(r"model\DO328JET_Exterior.xml"), encoding='utf-8', newline='').read().splitlines()
    new = open(os.path.join(ST, 'DO328JET_Exterior.xml'), encoding='utf-8', newline='').read().splitlines()
    ops = [o for o in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if o[0] != 'equal']
    if len(ops) != 1 or ops[0][0] != 'insert': bad.append('Exterior.xml: not a single insertion (%s)' % [o[0] for o in ops])
    else:
        blk = '\n'.join(new[ops[0][3]:ops[0][4]]); ids = re.findall(r'<Component ID="([^"]+)" Node="([^"]+)">', blk)
        R['walk'] = ids
        if len(ids) != 20 or not all(i == 'WALK_' + n for i, n in ids) or blk.count('ASOBO_GT_MouseRect') != 20: bad.append('walk block')
        allnodes = set(n.get('name') for n in json.load(open(os.path.join(ST, 'DO328JET_Exterior.gltf'), encoding='utf-8'))['nodes'])
        miss = [n for _, n in ids if n not in allnodes]
        if miss: bad.append('walk nodes missing: %s' % miss)
except Exception as _e: bad.append('content guard failed: %r' % (_e,))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []
    for rel, (mn, mb) in F.items():
        b = os.path.join(BK, 'package', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b); R['backup'].append((rel, m8(b) == mb))
    for rel, (s, mn, mb) in RF.items():
        b = os.path.join(BK, 'repo', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(REPO, rel), b); R['backup'].append((rel, m8(b) == mb))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed')
    for rel, (mn, mb) in F.items(): shutil.copy2(os.path.join(ST, os.path.basename(rel)), os.path.join(AC, rel))
    for rel, (s, mn, mb) in RF.items(): shutil.copy2(s, os.path.join(REPO, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn for rel, (mn, mb) in F.items()}
    R['post'].update({rel: m8(os.path.join(REPO, rel)) == mn for rel, (s, mn, mb) in RF.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
