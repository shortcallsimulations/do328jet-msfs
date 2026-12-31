# DO328JET v1.66 deploy - LODs.
#  1 Exterior LODs (new): DO328JET_Exterior_LOD01-06 (lodx.py r9: same nodes / skins / 49 animations / materials as LOD00, so the XML,
#    the liveries and every animation drive every LOD; 398k / 236k / 132k / 67k / 35k / 18k verts, 2 / 4 / 8 / 15 / 30 / 60 mm).
#    Exterior.xml: <LODS> gets LOD01-06 (minSize 135/64/48/37/26/19/0 = the SDK vertex-count curve, Ultra).  Only AI / multiplayer
#    copies use them (the sim always draws the user aircraft's exterior at LOD00).
#  2 Interior LODs v2 (replaced): the visibility pass now also looks through the OPEN passenger / service / baggage doors and both
#    Type III exits (the author: "the cabin and baggage area still disappear too soon with the doors open").  What is seen with the doors
#    closed keeps the v1.55 detail (same cell sizes); what is seen only through a door gets its own budget (LOD01 +50k verts at
#    6 cm, LOD02 +20k at 20 cm; LOD03 / LOD04 unchanged in kind).  tools\ck\v166\lod (make_lods_v2c.py, vis_doors.py, pose_dump.py),
#    sanitized (0 degenerate triangles).  LOD01 200,366 / LOD02 49,850 / LOD03 4,913 / LOD04 932 verts.  Interior.xml unchanged.
#  Repo: cfg\make_cfg.py (EXTERIOR_LODS + INTERIOR_LODS = the deployed 40/12/3/1/0).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v166_backup\{package,repo}.  Undo = copy them back + delete R['created'].
import os, shutil, hashlib, json, subprocess, re
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v166\pkg\model"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
BK = r"D:\do328_work\deploy_backups\_deploy_v166_backup"
OUT = REPO + r"\blender\tools\ck\v166\_v166_deploy_result%s.json" % ('_dry' if DRY else '')
# rel: (new md5, deployed md5 or None = new file)
F = {r"model\DO328JET_Exterior.xml": ('f2daf7df', '5dacab28'),
     r"model\DO328JET_Exterior_LOD01.gltf": ('91f562b7', None), r"model\DO328JET_Exterior_LOD01.bin": ('f977e9a0', None),
     r"model\DO328JET_Exterior_LOD02.gltf": ('5936600f', None), r"model\DO328JET_Exterior_LOD02.bin": ('d4e554a1', None),
     r"model\DO328JET_Exterior_LOD03.gltf": ('f7271213', None), r"model\DO328JET_Exterior_LOD03.bin": ('c2342fb9', None),
     r"model\DO328JET_Exterior_LOD04.gltf": ('434910d5', None), r"model\DO328JET_Exterior_LOD04.bin": ('d7f945ad', None),
     r"model\DO328JET_Exterior_LOD05.gltf": ('c7e8faea', None), r"model\DO328JET_Exterior_LOD05.bin": ('ab7d34bc', None),
     r"model\DO328JET_Exterior_LOD06.gltf": ('33962eb1', None), r"model\DO328JET_Exterior_LOD06.bin": ('7502783d', None),
     r"model\DO328JET_Interior_LOD01.gltf": ('d32ef763', '9fdd263a'), r"model\DO328JET_Interior_LOD01.bin": ('c505beb6', '65f6bec0'),
     r"model\DO328JET_Interior_LOD02.gltf": ('82ca92f2', '71c89a92'), r"model\DO328JET_Interior_LOD02.bin": ('ac38148a', '722f33d6'),
     r"model\DO328JET_Interior_LOD03.gltf": ('b9ce59b0', '945801e9'), r"model\DO328JET_Interior_LOD03.bin": ('9ac3f41a', '3730f35b'),
     r"model\DO328JET_Interior_LOD04.gltf": ('9c832aa3', 'b21a7f2b'), r"model\DO328JET_Interior_LOD04.bin": ('807c6e04', '24b75532')}
RF = {r"cfg\make_cfg.py": (REPO + r"\blender\tools\ck\v166\make_cfg_v166.py", '3b3bc0ce', '14c0e586')}
SAME = {r"model\DO328JET_Exterior.gltf": '71a8d1e4', r"model\DO328JET_Exterior.bin": '54b5c16e', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"model\DO328JET_Interior.bin": 'b0a5ea95', r"model\DO328JET_Interior.xml": '0241aad1', r"model\model.cfg": 'be5d6dfc',
        r"panel\panel.cfg": 'a8e09aa6', r"aircraft.cfg": 'bea50b09'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
def gl(p):   # glTF + its bin: parses, one buffer named after the bin, bin size = byteLength
    j = json.load(open(p, encoding='utf-8')); b = j['buffers'][0]; bp = os.path.join(os.path.dirname(p), b['uri'])
    ok = len(j['buffers']) == 1 and b['uri'] == os.path.basename(p)[:-5] + '.bin' and os.path.getsize(bp) == b['byteLength']
    return j, ok
R = {'dry': DRY, 'files': {}, 'repo': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
for rel, (mn, mb) in F.items():
    s = os.path.join(ST, os.path.basename(rel)); hs, hd = m8(s), m8(os.path.join(AC, rel)); R['files'][rel] = {'new': hs, 'deployed': hd}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel + (' (exists already)' if mb is None else ''))
for rel, (s, mn, mb) in RF.items():
    hs, hd = m8(s), m8(os.path.join(REPO, rel)); R['repo'][rel] = {'new': hs, 'current': hd}
    if hs != mn: bad.append('repo source ' + rel)
    if hd != mb: bad.append('repo base ' + rel)
for rel, m in SAME.items():
    if m8(os.path.join(AC, rel)) != m: bad.append('changed since v1.65: %s (%s)' % (rel, m8(os.path.join(AC, rel))))
# content guards
try:
    j0, _ = gl(os.path.join(AC, r"model\DO328JET_Exterior.gltf"))
    n0 = [n.get('name') for n in j0['nodes']]; a0 = [a.get('name') for a in j0.get('animations', [])]; R['lod00'] = dict(nodes=len(n0), anims=len(a0))
    for k in range(1, 7):
        j, ok = gl(os.path.join(ST, 'DO328JET_Exterior_LOD%02d.gltf' % k))
        if not ok: bad.append('exterior LOD%02d buffer' % k)
        if [n.get('name') for n in j['nodes']] != n0: bad.append('exterior LOD%02d nodes differ from LOD00' % k)
        if [a.get('name') for a in j.get('animations', [])] != a0: bad.append('exterior LOD%02d animations differ from LOD00' % k)
    for k in range(1, 5):
        j, ok = gl(os.path.join(ST, 'DO328JET_Interior_LOD%02d.gltf' % k))
        if not ok: bad.append('interior LOD%02d buffer' % k)
        if any(m.get('emissiveTexture') or any(m.get('emissiveFactor', [0, 0, 0])) or 'ASOBO_material_emissive' in m.get('extensions', {}) for m in j.get('materials', [])): bad.append('interior LOD%02d emissive' % k)
        jo, _ = gl(os.path.join(AC, 'model', 'DO328JET_Interior_LOD%02d.gltf' % k))
        if sorted(a.get('name') for a in j.get('animations', [])) != sorted(a.get('name') for a in jo.get('animations', [])): bad.append('interior LOD%02d clips differ from the deployed LOD' % k)
        nn = [n.get('name') for n in j['nodes']]
        if len(nn) != len(set(nn)): bad.append('interior LOD%02d duplicate node names' % k)
    # Exterior.xml: identical to the deployed one apart from the <LODS> block; the block lists LOD00 + the six new files
    old = open(os.path.join(AC, r"model\DO328JET_Exterior.xml"), encoding='utf-8', newline='').read()
    new = open(os.path.join(ST, 'DO328JET_Exterior.xml'), encoding='utf-8', newline='').read()
    cut = lambda t: re.sub(r'<LODS>.*?</LODS>', '<LODS/>', t, flags=re.S)
    if cut(old) != cut(new): bad.append('Exterior.xml changed outside <LODS>')
    R['lods_xml'] = re.findall(r'<LOD minSize="(\d+)" ModelFile="([^"]+)"', new)
    if [f for _, f in R['lods_xml']] != ['DO328JET_Exterior.gltf'] + ['DO328JET_Exterior_LOD%02d.gltf' % k for k in range(1, 7)]: bad.append('LODS list')
except Exception as _e: bad.append('content guard failed: %r' % (_e,))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []; R['created'] = []
    for rel, (mn, mb) in F.items():
        if mb is None: continue
        b = os.path.join(BK, 'package', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b); R['backup'].append((rel, m8(b) == mb))
    for rel, (s, mn, mb) in RF.items():
        b = os.path.join(BK, 'repo', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(REPO, rel), b); R['backup'].append((rel, m8(b) == mb))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed')
    json.dump(R, open(os.path.join(BK, '_backup_manifest.json'), 'w'), indent=1)
    for rel, (mn, mb) in F.items():
        shutil.copy2(os.path.join(ST, os.path.basename(rel)), os.path.join(AC, rel))
        if mb is None: R['created'].append(rel)
    for rel, (s, mn, mb) in RF.items(): shutil.copy2(s, os.path.join(REPO, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn for rel, (mn, mb) in F.items()}
    R['post'].update({rel: m8(os.path.join(REPO, rel)) == mn for rel, (s, mn, mb) in RF.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
