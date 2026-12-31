# DO328JET v1.56 deploy - gear doors take the fuselage livery + hydraulic service door artefacts fixed (the author: "deploy" 2026-11-12,
# sheet gear_doors_livery_r2.jpg).  main f8d8df29 -> 0ac61c3e (tools\ck\v156\v156_build.py = tools\ck\gd\gd_build_r4.py, compressed):
#   10 gear doors: UV_TEX in the FUS livery template + tex_slots ['M_Blockout'] (repo exporter: tex_slots rule; texsets_draft.json +doors)
#   FUS_BellyQuad: 138 M_BaySeal faces -> M_Blockout (black jagged ring round the hyd service doors)
#   DOOR_HydA_L / DOOR_HydB_R: 68 / 70 outer-skin faces M_DoorEdge -> M_Blockout (light sawtooth at the aft-lower corner)
#   Chain tools\ck\v156\_v156_chain.bat -> _stage\v156\exp156.  Maps from the gd r6 bake (cloud gd_fill_r6 / gd_bake_r6) -> _stage\v156\tex.
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v156_backup\package (same relative paths).  Undo = copy the backup files back.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v156"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v156_backup\package"   # (\exporter holds the msfs_export.py / texsets_draft.json pre-v1.56 copies)
OUT = REPO + r"\blender\tools\ck\v156\_v156_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp156"; T = ST + r"\tex"
F = {r"model\DO328JET_Exterior.gltf": (E + r"\DO328JET_Exterior.gltf", '8b6c34122f16b22c00c7fcc80b6c48d9', '34c856c096212a599c543ee69fa505cc'),
     r"model\DO328JET_Exterior.bin": (E + r"\DO328JET_Exterior.bin", '1f304ed27ae61dfa7b933afbacd149b9', '8f8c50f54eb75387ca300626ef9bd5b1'),
     r"texture\DO328_FUS_ALBD.PNG": (T + r"\def_FUS_ALBD.PNG", '01001255a488cf40c1c158108dced2c9', '36902530a1bc851eea652fa082d8b153'),
     r"texture\DO328_FUS_COMP.PNG": (T + r"\FUS_COMP.PNG", 'ee3666e96f64a85903b4e4b5f6dd0925', 'e9bf7491f2c31e4a768099350ae13be1'),
     r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": (T + r"\mem_FUS_ALBD.PNG", '0cccfabb690c2ddcaa23ec56e14f654b', '32912bb12e085b13740dcedc6f179fbe')}
SAME = {r"model\DO328JET_Exterior.xml": '5dacab28', r"model\DO328JET_Interior.xml": '0241aad1', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"model\DO328JET_Interior.bin": 'b0a5ea95', r"texture\DO328_FUS_NORM.PNG": 'e90610ba', r"texture\DO328_FUS_ALBD.PNG.xml": 'a07e7753',
        r"texture\DO328_FUS_COMP.PNG.xml": 'c69be0e3', r"texture.MEMPHIS\DO328_FUS_ALBD.PNG.xml": 'a07e7753'}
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
    if not os.path.exists(p) or md5f(p)[:8] != m: bad.append('changed since v1.55: ' + rel)
def load(gp):
    return json.load(open(gp, encoding='utf-8'))
def names(g):
    return sorted(n.get('name', '') for n in g['nodes']), sorted(a.get('name', '') for a in g.get('animations', [])), sorted(i.get('uri', '') for i in g.get('images', []))
# exterior names guard: same node / clip names and texture uris as the deployed exterior (v1.56 changes materials / UVs only)
try:
    gn = load(E + r"\DO328JET_Exterior.gltf"); go = load(MD + r"\DO328JET_Exterior.gltf")
    (nn, an, un), (no, ao, uo) = names(gn), names(go)
    R['ext_nodes'] = (len(no), len(nn)); R['ext_anims'] = (len(ao), len(an))
    if nn != no: bad.append('exterior node names differ: +%s -%s' % (sorted(set(nn) - set(no))[:8], sorted(set(no) - set(nn))[:8]))
    if an != ao: bad.append('exterior animation names differ')
    if un != uo: bad.append('exterior texture uris differ: +%s -%s' % (sorted(set(un) - set(uo)), sorted(set(uo) - set(un))))
except Exception as _e: bad.append('exterior names guard failed: %r' % (_e,)); gn = go = None
# gear-door guard: FUSELAGE-set triangles per node (MX_M_TEX_FUSELAGE*), TEXCOORD_0 on them; doors gain a FUSELAGE primitive and keep
# their other materials; hyd doors +68 / +70; total +13,414 (13,000 door + 276 seal + 138 corner, as the reviewed r4 export)
def fus_tris(g):
    out = {}; other = {}; missing_uv = []
    for n in g['nodes']:
        if 'mesh' not in n: continue
        for p in g['meshes'][n['mesh']]['primitives']:
            mname = g['materials'][p['material']].get('name', '')
            cnt = g['accessors'][p['indices']]['count'] // 3 if 'indices' in p else g['accessors'][p['attributes']['POSITION']]['count'] // 3
            if mname.startswith('MX_M_TEX_FUSELAGE'):
                out[n.get('name', '')] = out.get(n.get('name', ''), 0) + cnt
                if 'TEXCOORD_0' not in p['attributes']: missing_uv.append(n.get('name', ''))
            else: other.setdefault(n.get('name', ''), set()).add(mname)
    return out, other, missing_uv
try:
    fn, on, mu = fus_tris(gn); fo, oo, _ = fus_tris(go)
    R['fus_tris'] = (sum(fo.values()), sum(fn.values()))
    if mu: bad.append('FUSELAGE primitives without TEXCOORD_0: %s' % mu[:8])
    if sum(fn.values()) - sum(fo.values()) != 13414: bad.append('FUSELAGE triangles %+d (expected +13,414)' % (sum(fn.values()) - sum(fo.values())))
    R['doors'] = {}
    for d in DOORS:
        R['doors'][d] = {'fus': fn.get(d, 0), 'other': sorted(on.get(d, set()))}
        if fo.get(d, 0) != 0 or fn.get(d, 0) <= 0: bad.append('door %s FUSELAGE tris %s -> %s' % (d, fo.get(d, 0), fn.get(d, 0)))
        if sorted(on.get(d, set())) != sorted(oo.get(d, set()) - {'MX_M_Blockout', 'MX_M_Blockout_SS'}): bad.append('door %s other materials changed: %s vs %s' % (d, sorted(on.get(d, set())), sorted(oo.get(d, set()))))
    for d, k in (('DOOR_HydA_L', 68), ('DOOR_HydB_R', 70)):
        R['doors'][d] = (fo.get(d, 0), fn.get(d, 0))
        if fn.get(d, 0) - fo.get(d, 0) != k: bad.append('%s FUSELAGE tris %d -> %d (expected +%d)' % (d, fo.get(d, 0), fn.get(d, 0), k))
except Exception as _e: bad.append('gear-door guard failed: %r' % (_e,))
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
