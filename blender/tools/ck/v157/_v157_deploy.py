# DO328JET v1.57 deploy - livery r3 (Memphis squawks) + shared model / texture fixes + exterior audit r1 (the author: "Deploy" 2026-11-12/13,
# sheets livery_r3_memphis.jpg + v157_model_fixes_r1.jpg; claude/v157_review_status.md).
#   main 0ac61c3e -> 7e01e9af (tools\ck\audit\audit_fix_r1.py -> tools\ck\v157\v157_build.py): gear-door UVs r5, radome joint 4 -> 1 mm,
#   light reflectors, dorsal-fin normals, fan-case ring / screws / skin z-fights, duplicate / zero-area clean-up.  Repo exporter: M_LensClear
#   light frost.  Chain tools\ck\v157\_v157_chain_deploy.bat -> _stage\v157\exp157.  Maps (cloud gd_fill_r7 / ring_redraw / gd_bake_r7)
#   -> _stage\v157\tex_deploy.
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v157_backup\package (same relative paths).  Undo = copy the backup files back.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v157"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v157_backup\package"   # (\exporter holds the pre-v1.57 msfs_export.py)
OUT = REPO + r"\blender\tools\ck\v157\_v157_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp157"; T = ST + r"\tex_deploy"
F = {r"model\DO328JET_Exterior.gltf": (E + r"\DO328JET_Exterior.gltf", '4546b4c32b94e6f6691838e83107b047', '8b6c34122f16b22c00c7fcc80b6c48d9'),
     r"model\DO328JET_Exterior.bin": (E + r"\DO328JET_Exterior.bin", '804cdb737052ceb535a74ca20019fafd', '1f304ed27ae61dfa7b933afbacd149b9'),
     r"texture\DO328_FUS_ALBD.PNG": (T + r"\def_FUS_ALBD.PNG", '9f46ae80fb5ececbe316cd2d2e96c91f', '01001255a488cf40c1c158108dced2c9'),
     r"texture\DO328_FUS_COMP.PNG": (T + r"\FUS_COMP.PNG", 'd2e5cdc0996b6037f3abd7106e46a965', 'ee3666e96f64a85903b4e4b5f6dd0925'),
     r"texture\DO328_FUS_NORM.PNG": (T + r"\FUS_NORM.PNG", '7f71a015ec9da4b91b67589619f8abcc', 'e90610ba0bb97a6518a16e718b89255c'),
     r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": (T + r"\mem_FUS_ALBD.PNG", 'cdb303cf6da156f8b631b234b6b48a56', '0cccfabb690c2ddcaa23ec56e14f654b'),
     r"texture.MEMPHIS\DO328_TAIL_ALBD.PNG": (T + r"\mem_TAIL_ALBD.PNG", 'e412131b64fa53db2408d4254522df96', '50b191ef733527d5ab2061459711a8d2'),
     r"texture.MEMPHIS\DO328_NAC_ALBD.PNG": (T + r"\mem_NAC_ALBD.PNG", 'e81726cbe7519819e9985fb691430dc5', '665bc99fdf50de5293e60bcfa8dfe84c')}
SAME = {r"model\DO328JET_Exterior.xml": '5dacab28', r"model\DO328JET_Interior.xml": '0241aad1', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"model\DO328JET_Interior.bin": 'b0a5ea95', r"texture\DO328_FUS_ALBD.PNG.xml": 'a07e7753', r"texture\DO328_FUS_COMP.PNG.xml": 'c69be0e3',
        r"texture\DO328_FUS_NORM.PNG.xml": 'c6b76280', r"texture.MEMPHIS\DO328_FUS_ALBD.PNG.xml": 'a07e7753',
        r"texture.MEMPHIS\DO328_TAIL_ALBD.PNG.xml": 'a07e7753', r"texture.MEMPHIS\DO328_NAC_ALBD.PNG.xml": 'a07e7753'}
DOORS = ['MLG_DoorLower_L', 'MLG_DoorMiddle_L', 'MLG_DoorUpper_L', 'MLG_DoorLower_R', 'MLG_DoorMiddle_R', 'MLG_DoorUpper_R',
         'NLG_FrontDoor_L', 'NLG_FrontDoor_R', 'NLG_RearDoor_L', 'NLG_RearDoor_R']
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][rel] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if not os.path.exists(p) or md5f(p)[:8] != m: bad.append('changed since v1.56: ' + rel)
def load(gp):
    return json.load(open(gp, encoding='utf-8'))
def names(g):
    return sorted(n.get('name', '') for n in g['nodes']), sorted(a.get('name', '') for a in g.get('animations', [])), sorted(i.get('uri', '') for i in g.get('images', []))
# exterior names guard: same node / clip names and texture uris as the deployed exterior (v1.57 changes geometry / UVs / lens values only)
try:
    gn = load(E + r"\DO328JET_Exterior.gltf"); go = load(MD + r"\DO328JET_Exterior.gltf")
    (nn, an, un), (no, ao, uo) = names(gn), names(go)
    R['ext_nodes'] = (len(no), len(nn)); R['ext_anims'] = (len(ao), len(an))
    if nn != no: bad.append('exterior node names differ: +%s -%s' % (sorted(set(nn) - set(no))[:8], sorted(set(no) - set(nn))[:8]))
    if an != ao: bad.append('exterior animation names differ')
    if un != uo: bad.append('exterior texture uris differ: +%s -%s' % (sorted(set(un) - set(uo)), sorted(set(uo) - set(un))))
except Exception as _e: bad.append('exterior names guard failed: %r' % (_e,)); gn = go = None
# v1.57 guard: per-node material sets unchanged; material definitions unchanged except the lens / reflector values; every gear door keeps a
# MX_M_TEX_FUSELAGE primitive with TEXCOORD_0; FUSELAGE triangles -40..0 (audit: zero-area / duplicate faces removed)
LENS = {'MX_M_LensClear', 'MX_M_LightReflector', 'MX_M_LightReflector_SS'}
def node_mats(g):
    return {n['name']: sorted(g['materials'][p['material']]['name'] for p in g['meshes'][n['mesh']]['primitives']) for n in g['nodes'] if 'mesh' in n}
def fus_tris(g):
    out = {}; uvok = True
    for n in g['nodes']:
        if 'mesh' not in n: continue
        for p in g['meshes'][n['mesh']]['primitives']:
            if g['materials'][p['material']].get('name', '').startswith('MX_M_TEX_FUSELAGE'):
                out[n['name']] = out.get(n['name'], 0) + g['accessors'][p['indices']]['count'] // 3; uvok &= 'TEXCOORD_0' in p['attributes']
    return out, uvok
try:
    if node_mats(gn) != node_mats(go):
        dn = [k for k in set(node_mats(gn)) | set(node_mats(go)) if node_mats(gn).get(k) != node_mats(go).get(k)]
        bad.append('per-node material sets changed: %s' % dn[:8])
    ma = {m['name']: m for m in go['materials']}; mb = {m['name']: m for m in gn['materials']}
    chg = sorted(k for k in set(ma) | set(mb) if ma.get(k) != mb.get(k)); R['mat_changed'] = chg
    if set(chg) - LENS: bad.append('unexpected material changes: %s' % sorted(set(chg) - LENS))
    fn, uvok = fus_tris(gn); fo, _ = fus_tris(go); R['fus_tris'] = (sum(fo.values()), sum(fn.values()))
    if not uvok: bad.append('FUSELAGE primitive without TEXCOORD_0')
    if not -40 <= sum(fn.values()) - sum(fo.values()) <= 0: bad.append('FUSELAGE triangles %+d' % (sum(fn.values()) - sum(fo.values())))
    for d in DOORS:
        if fn.get(d, 0) <= 0: bad.append('door %s lost its FUSELAGE primitive' % d)
except Exception as _e: bad.append('v1.57 guard failed: %r' % (_e,))
# review guard: exp157 (main + repo exporter) = the reviewed export _stage\v157\exp_r1 by name (node order may differ; bin byte-identical)
def canon(g):
    import copy
    g = copy.deepcopy(g); nm = [n.get('name') for n in g['nodes']]; nodes = {}
    for n in g['nodes']:
        n = dict(n)
        if 'children' in n: n['children'] = sorted(nm[c] for c in n['children'])
        nodes[n['name']] = n
    g['nodes'] = nodes
    for an in g.get('animations', []):
        for c in an['channels']: c['target']['node'] = nm[c['target']['node']]
    for s in g.get('skins', []):
        s['joints'] = [nm[j] for j in s['joints']]
        if 'skeleton' in s: s['skeleton'] = nm[s['skeleton']]
    for sc in g.get('scenes', []): sc['nodes'] = sorted(nm[i] for i in sc['nodes'])
    return g
try:
    gr = load(ST + r"\exp_r1\DO328JET_Exterior.gltf")
    if canon(gr) != canon(gn): bad.append('exp157 differs from the reviewed export exp_r1')
    if md5f(ST + r"\exp_r1\DO328JET_Exterior.bin") != md5f(E + r"\DO328JET_Exterior.bin"): bad.append('exp157 bin differs from exp_r1')
    R['vs_review'] = 'same by name, bin identical' if not bad or not any('exp_r1' in b for b in bad) else 'DIFFERENT'
except Exception as _e: bad.append('review guard failed: %r' % (_e,))
# exterior guards (v1.49 / v1.50b / v1.51, unchanged)
def ext_guard(gp):
    import numpy as np
    g = load(gp); out = []
    sk = [s.get('name') for s in g.get('skins', [])]
    if 'WFX_Skin_Boots' in sk: out.append('exterior still has WFX_Skin_Boots (run boot_skin_fix.py)')
    if len(sk) != 7: out.append('exterior has %d skins (expected 7)' % len(sk))
    buf = open(os.path.join(os.path.dirname(gp), g['buffers'][0]['uri']), 'rb').read()
    par = {c: i for i, n in enumerate(g['nodes']) for c in n.get('children', [])}; W = {}
    def q2m(q):
        x, y, z, w = q
        return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    def world(i):
        if i not in W:
            n = g['nodes'][i]
            if 'matrix' in n: m = np.array(n['matrix'], float).reshape(4, 4).T
            else:
                m = np.eye(4); m[:3, :3] = q2m(n.get('rotation', [0, 0, 0, 1])) @ np.diag(n.get('scale', [1, 1, 1])); m[:3, 3] = n.get('translation', [0, 0, 0])
            W[i] = world(par[i]) @ m if i in par else m
        return W[i]
    dev = {}
    for s in g.get('skins', []):
        a = g['accessors'][s['inverseBindMatrices']]; bv = g['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        ibm = np.frombuffer(buf, np.float32, count=16 * a['count'], offset=o).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)
        dev[s.get('name')] = max(float(np.abs(world(j) @ ibm[k] - np.eye(4)).max()) for k, j in enumerate(s['joints']))
    for k, v in dev.items():
        if v > 1e-4: out.append('skin %s not in bind space (|J x IBM - I| = %.3f: run skin_bind_fix.py)' % (k, v))
    for m in g['materials']:
        if m.get('name') in ('MX_M_Glass_SS', 'MX_M_WSOut_L_SS', 'MX_M_WSOut_R_SS') and m.get('pbrMetallicRoughness', {}).get('metallicFactor', 1) != 0:
            out.append('outer glass %s is metallic (run glass_fix.py)' % m['name'])
    return out, dev
try:
    _p, _d = ext_guard(E + r"\DO328JET_Exterior.gltf"); bad += _p; R['skin_dev'] = {k: round(v, 6) for k, v in _d.items()}
except Exception as _e: bad.append('exterior guard failed: %r' % (_e,))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []
    for rel, (s, mn, mb) in F.items():
        b = os.path.join(BK, rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b)
        R['backup'].append((rel, md5f(b) == mb))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed')
    for rel, (s, mn, mb) in F.items(): shutil.copy2(s, os.path.join(AC, rel))
    R['post'] = {rel: md5f(os.path.join(AC, rel)) == mn for rel, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
