# DO328JET v0.91p deploy - cockpit pillar r7e (the author 10-21: "Deploy" on the r7e review sheet).
#   Main file 2d4dc341 (= v0.91l e93a2f31 + pst r7e: window sill + A-post foot remodel both sides, LH + RH side walls r7, tiller r7d,
#   console light fins, column floor boots; applied by tools/ck/pst/pst_apply.py, backup backups\DO328JET_Exterior_pre_pst.blend).
#   Export blender\_export_pst_r7e (background, 270 s, no warnings); _r7e_check: Exterior byte-identical to the deployed (not copied);
#   Interior no node / animation added, removed or changed - 28 nodes with new geometry (cockpit_00-07, misc_00-07, columns, boots,
#   tiller, knob sets moved, lit fins).  Interior LOD01-04 rebuilt in the cloud from this export (msfs/lod) -> C:\dev\do328jet\_stage\r7e_lods.
#   systems.cfg: lightdef.20 / 21 (console lights 7LR / 8LR) moved to the new fins: STA 3.931 -> 3.832, BL 0.980 -> 0.978, WL 2.689 -> 2.668.
#   Repo cfg/positions.json: the same two lights (cfg/positions.py was changed by pst_apply.py).
# BASE: md5 every replaced file must have now - any drift and NOTHING is written.  DRY = True (default): verify only.
# Backups -> blender\_deploy_v091p_backup.  Needs Build All + full sim restart.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_pst_r7e"
LODS = r"C:\dev\do328jet\_stage\r7e_lods"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
MD = PKG + r"\model"
BK = r"C:\dev\do328jet\blender\_deploy_v091p_backup"
POSJ = r"C:\dev\do328jet\cfg\positions.json"
OUT = r"C:\dev\do328jet\blender\tools\ck\pst\_r7e_deploy_result%s.json" % ('_dry' if DRY else '')
NEWMD5 = json.load(open(os.path.join(os.path.dirname(OUT), '_r7e_deploy_md5.json')))      # {file: md5} of the checked new files
F = {  # model file: (source dir, md5 base = deployed now)
    'DO328JET_Interior.gltf': (EXP, 'e4b333cbed386ab9cac954faf71d5eaf'),
    'DO328JET_Interior.bin': (EXP, '79b2db74d5fafd7a01629e9f7143acf2'),
    'DO328JET_Interior_LOD01.gltf': (LODS, '831f61d33860ca561f793602b6551aa5'),
    'DO328JET_Interior_LOD01.bin': (LODS, 'e433dff83a665eb5bbebf37e83ecf332'),
    'DO328JET_Interior_LOD02.gltf': (LODS, 'f248823427d1200d5e5c14819e8ef841'),
    'DO328JET_Interior_LOD02.bin': (LODS, 'b32f45df9fb0747bf61e7fb0033df82e'),
    'DO328JET_Interior_LOD03.gltf': (LODS, 'de25bac1e774fa190cb8bd20d89c9bcd'),
    'DO328JET_Interior_LOD03.bin': (LODS, '20916cd1c413fc06e8a7bf9040743377'),
    'DO328JET_Interior_LOD04.gltf': (LODS, 'c300160f3bb81198f761ad01ab3d8396'),
    'DO328JET_Interior_LOD04.bin': (LODS, '7088f069a1d2a17b206eb62e8f03dd91'),
}
SYS_BASE = '42eedd8468c23822befde5f9a5e64597'
SYS_EDITS = [(b'lightdef.20 = Type:4#Index:4#LocalPosition:19.541, -3.215, 0.620#', b'lightdef.20 = Type:4#Index:4#LocalPosition:19.865, -3.209, 0.551#'),
             (b'lightdef.21 = Type:4#Index:4#LocalPosition:19.541, 3.215, 0.620#', b'lightdef.21 = Type:4#Index:4#LocalPosition:19.865, 3.209, 0.551#')]
POS_BASE = '3535e9619ad3bda582893af5cd6aa19e'
def md5b(b): return hashlib.md5(b).hexdigest()
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
for n, (sd, mb) in F.items():
    s, d = os.path.join(sd, n), os.path.join(MD, n)
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R[n] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs is None or hs != NEWMD5.get(n): bad.append('new ' + n)
    if hd != mb: bad.append('base ' + n)
# Interior XML (unchanged): every NODE_ID / Node= / ANIM_NAME must exist in the new Interior glTF; LOD01 keeps the animated whitelist
xml = open(os.path.join(MD, 'DO328JET_Interior.xml'), encoding='utf-8').read()
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xml)) | set(re.findall(r'Node="([^"]+)"', xml))
ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xml))
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
R['xml_ids'] = len(ids); R['xml_anims'] = len(ans)
miss_n = sorted(i for i in ids if i not in nodes); miss_a = sorted(a for a in ans if a not in anims)
if miss_n: bad.append('xml nodes missing: ' + ', '.join(miss_n[:10]))
if miss_a: bad.append('xml anims missing: ' + ', '.join(miss_a[:10]))
# systems.cfg
sp = os.path.join(PKG, 'systems.cfg'); sb = open(sp, 'rb').read()
if md5b(sb) != SYS_BASE: bad.append('base systems.cfg')
ns = sb
for a, b in SYS_EDITS:
    if ns.count(a) != 1: bad.append('systems.cfg match count %d: %r' % (ns.count(a), a[:40]))
    ns = ns.replace(a, b)
R['systems_new_md5'] = md5b(ns)
# positions.json (repo)
pb = open(POSJ, 'rb').read()
if md5b(pb) != POS_BASE: bad.append('base positions.json')
P = json.loads(pb.decode('utf-8')); hit = 0
for l in P['lights']:
    if isinstance(l, dict) and l.get('p') and abs(l['p'][0] - 3.931) < 1e-9 and abs(abs(l['p'][1]) - 0.98) < 1e-9 and abs(l['p'][2] - 2.689) < 1e-9:
        l['p'] = [3.832, 0.978 if l['p'][1] > 0 else -0.978, 2.668]; hit += 1
if hit != 2: bad.append('positions.json console lights found %d' % hit)
npj = json.dumps(P, indent=1).encode('utf-8'); R['positions_new_md5'] = md5b(npj)
_a, _b = pb.decode('utf-8').splitlines(), npj.decode('utf-8').splitlines()
R['positions_lines_changed'] = sum(1 for x, y in zip(_a, _b) if x != y) + abs(len(_a) - len(_b))
if R['positions_lines_changed'] > 6: bad.append('positions.json re-dump changes %d lines (expected <= 6)' % R['positions_lines_changed'])
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F:
        shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    shutil.copy2(sp, os.path.join(BK, 'systems.cfg')); shutil.copy2(POSJ, os.path.join(BK, 'positions.json'))
    for n, (sd, mb) in F.items(): shutil.copy2(os.path.join(sd, n), os.path.join(MD, n))
    with open(sp, 'wb') as f: f.write(ns)
    with open(POSJ, 'wb') as f: f.write(npj)
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEWMD5[n] for n in F}
    R['post']['systems.cfg'] = md5f(sp) == R['systems_new_md5']; R['post']['positions.json'] = md5f(POSJ) == R['positions_new_md5']
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
