# DO328JET v1.58 deploy - GEAR_BAYS + ENGINE texture sets (Painter) + APU exhaust soot (the author: "Looks incredible deploy" 2026-11-13 on
# gbe_tex_r1.jpg + apu_soot_r2.jpg; claude/gbe_textures_status.md, claude/apu_soot_status.md).
#   main 7e01e9af -> 9066298c (gbe_review_r6 = + UV_TEX on 94 GEAR_BAYS / 18 ENGINE objects; fingerprint identical otherwise).  Repo exporter
#   3e856776 -> 187d6803 (TEXSET_MATS M_TEX_GEAR_BAYS / M_TEX_ENGINE), texsets_draft GEAR_BAYS objects = the 94 UV'd ones.
#   Chain tools\ck\v158\_v158_chain_deploy.bat -> _stage\v158\exp158.  Maps _stage\v158\tex_deploy (gbe final_r2 + apu tex_r2).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Backups -> D:\do328_work\deploy_backups\_deploy_v158_backup\package (same relative paths; the NEW texture files have no backup - undo =
# delete them).  Undo = copy the backup files back (+ main from _main_pre_v158, exporter / texsets from ..\_deploy_v158_backup\exporter).
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v158"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v158_backup\package"
OUT = REPO + r"\blender\tools\ck\v158\_v158_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp158"; T = ST + r"\tex_deploy"
EXP_GLTF, EXP_BIN = 'ec7beccd504f30349c8cf0fc9cb5cdeb', '67623225a7ae9799d5c6706b6e022e3a'
# replaced files: (source, new md5, deployed md5)
F = {r"model\DO328JET_Exterior.gltf": (E + r"\DO328JET_Exterior.gltf", EXP_GLTF, '4546b4c32b94e6f6691838e83107b047'),
     r"model\DO328JET_Exterior.bin": (E + r"\DO328JET_Exterior.bin", EXP_BIN, '804cdb737052ceb535a74ca20019fafd'),
     r"texture\DO328_FUS_ALBD.PNG": (T + r"\def_FUS_ALBD.PNG", 'fe01f567a574366b8c6f4aac05b38e1d', '9f46ae80fb5ececbe316cd2d2e96c91f'),
     r"texture\DO328_FUS_COMP.PNG": (T + r"\FUS_COMP.PNG", '6cf05505f886a4e645116fd57b7e7cfe', 'd2e5cdc0996b6037f3abd7106e46a965'),
     r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": (T + r"\mem_FUS_ALBD.PNG", 'c0d41a32812ec87a7012de7e0fad6baf', 'cdb303cf6da156f8b631b234b6b48a56')}
# new files (must not exist in the package yet): (source, md5)
NEW = {r"texture\DO328_GBY_ALBD.PNG": (T + r"\DO328_GBY_ALBD.PNG", '7a208084bdc85a49b35cb86d5d4ab342'),
       r"texture\DO328_GBY_COMP.PNG": (T + r"\DO328_GBY_COMP.PNG", '1de2c42330e2c48990b7457feeeb385c'),
       r"texture\DO328_ENG_ALBD.PNG": (T + r"\DO328_ENG_ALBD.PNG", 'a7e2c8be28f4c26ad4f291a6d9415e3d'),
       r"texture\DO328_ENG_COMP.PNG": (T + r"\DO328_ENG_COMP.PNG", 'f5c94d27351634160ea70f7c0e7da44f'),
       r"texture\DO328_GBY_ALBD.PNG.xml": (T + r"\DO328_GBY_ALBD.PNG.xml", None), r"texture\DO328_GBY_COMP.PNG.xml": (T + r"\DO328_GBY_COMP.PNG.xml", None),
       r"texture\DO328_ENG_ALBD.PNG.xml": (T + r"\DO328_ENG_ALBD.PNG.xml", None), r"texture\DO328_ENG_COMP.PNG.xml": (T + r"\DO328_ENG_COMP.PNG.xml", None)}
XML_OK = {'ALBD': 'a07e7753', 'COMP': 'c69be0e3'}     # = DO328_FUS_ALBD.PNG.xml (DECAL0, no alpha) / DO328_FUS_COMP.PNG.xml (METAL_ROUGH_AO)
SAME = {r"model\DO328JET_Exterior.xml": '5dacab28', r"model\DO328JET_Interior.xml": '0241aad1', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"model\DO328JET_Interior.bin": 'b0a5ea95', r"texture\DO328_FUS_ALBD.PNG.xml": 'a07e7753', r"texture\DO328_FUS_COMP.PNG.xml": 'c69be0e3',
        r"texture\DO328_FUS_NORM.PNG": 'f19f44e1', r"texture\DO328_FUS_NORM.PNG.xml": 'c6b76280', r"texture.MEMPHIS\DO328_FUS_ALBD.PNG.xml": 'a07e7753',
        r"texture.MEMPHIS\texture.cfg": None}
NEW_URIS = {'DO328_GBY_ALBD.PNG', 'DO328_GBY_COMP.PNG', 'DO328_ENG_ALBD.PNG', 'DO328_ENG_COMP.PNG'}
NEW_MAT_PREFIX = ('MX_M_TEX_GEAR_BAYS', 'MX_M_TEX_ENGINE')
DOORS = ['MLG_DoorLower_L', 'MLG_DoorMiddle_L', 'MLG_DoorUpper_L', 'MLG_DoorLower_R', 'MLG_DoorMiddle_R', 'MLG_DoorUpper_R',
         'NLG_FrontDoor_L', 'NLG_FrontDoor_R', 'NLG_RearDoor_L', 'NLG_RearDoor_R']
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}, 'new_files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
if '@@' in EXP_GLTF + EXP_BIN: bad.append('export md5s not filled in')
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][rel] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + rel)
    if hd != mb: bad.append('base ' + rel)
for rel, (s, mn) in NEW.items():
    d = os.path.join(AC, rel); hs = md5f(s) if os.path.exists(s) else None
    R['new_files'][rel] = (hs or 'missing')[:8]
    if os.path.exists(d): bad.append('new file exists already: ' + rel)
    if mn is not None and hs != mn: bad.append('source ' + rel)
    if mn is None and (hs or '')[:8] != XML_OK['ALBD' if 'ALBD' in rel else 'COMP']: bad.append('xml content ' + rel)
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if not os.path.exists(p): bad.append('missing: ' + rel); continue
    if m is None:
        if 'fallback.1=..\\texture' not in open(p).read(): bad.append('MEMPHIS texture.cfg has no fallback to texture')
    elif md5f(p)[:8] != m: bad.append('changed since v1.57b: ' + rel)
def load(gp):
    return json.load(open(gp, encoding='utf-8'))
def names(g):
    return sorted(n.get('name', '') for n in g['nodes']), sorted(a.get('name', '') for a in g.get('animations', [])), sorted(os.path.basename(i.get('uri', '')) for i in g.get('images', []))
gn = go = None
try:
    gn = load(E + r"\DO328JET_Exterior.gltf"); go = load(MD + r"\DO328JET_Exterior.gltf")
    (nn, an, un), (no, ao, uo) = names(gn), names(go)
    R['ext_nodes'] = (len(no), len(nn)); R['ext_anims'] = (len(ao), len(an))
    if nn != no: bad.append('exterior node names differ: +%s -%s' % (sorted(set(nn) - set(no))[:8], sorted(set(no) - set(nn))[:8]))
    if an != ao: bad.append('exterior animation names differ')
    if set(un) != set(uo) | NEW_URIS: bad.append('exterior texture uris: +%s -%s' % (sorted(set(un) - set(uo)), sorted(set(uo) - set(un))))
except Exception as _e: bad.append('exterior names guard failed: %r' % (_e,))
# v1.58 guards: material definitions unchanged for every existing name; new materials only MX_M_TEX_GEAR_BAYS* / MX_M_TEX_ENGINE*; a node's
# material set changes only by gaining one of those (and losing flat colours it no longer uses); per-node triangle totals unchanged;
# every GEAR_BAYS / ENGINE primitive has TEXCOORD_0; FUSELAGE primitives unchanged (triangles per node), doors keep theirs
def node_prims(g):
    out = {}
    for n in g['nodes']:
        if 'mesh' not in n: continue
        for p in g['meshes'][n['mesh']]['primitives']:
            m = g['materials'][p['material']]
            out.setdefault(n['name'], []).append((m['name'], g['accessors'][p['indices']]['count'] // 3, 'TEXCOORD_0' in p['attributes']))
    return out
try:
    ma = {m['name']: m for m in go['materials']}; mb = {m['name']: m for m in gn['materials']}
    import copy
    def resolve(g, m):   # texture index -> image file + sampler (the 4 new images shift the texture indices of every textured material)
        m = copy.deepcopy(m)
        def fix(o):
            if isinstance(o, dict):
                for k, v in list(o.items()):
                    if k == 'index' and isinstance(v, int):
                        t = g['textures'][v]
                        o[k] = {'img': os.path.basename(g['images'][t['source']]['uri']) if 'source' in t else None,
                                'ext': {kk: os.path.basename(g['images'][vv['source']]['uri']) for kk, vv in t.get('extensions', {}).items() if isinstance(vv, dict) and 'source' in vv},
                                'sampler': g['samplers'][t['sampler']] if 'sampler' in t else None}
                    else: fix(v)
            elif isinstance(o, list):
                for x in o: fix(x)
        fix(m); return m
    newm = sorted(set(mb) - set(ma)); gone = sorted(set(ma) - set(mb))
    raw = sorted(k for k in set(ma) & set(mb) if ma[k] != mb[k]); chg = [k for k in raw if resolve(go, ma[k]) != resolve(gn, mb[k])]
    R['mat_new'] = newm; R['mat_gone'] = gone; R['mat_index_only'] = [k for k in raw if k not in chg]; R['mat_changed'] = chg
    if chg: bad.append('existing material definitions changed: %s' % chg[:8])
    if [m for m in newm if not m.startswith(NEW_MAT_PREFIX)]: bad.append('unexpected new materials: %s' % [m for m in newm if not m.startswith(NEW_MAT_PREFIX)])
    for m in newm:
        pbr = mb[m].get('pbrMetallicRoughness', {})
        if 'baseColorTexture' not in pbr or 'metallicRoughnessTexture' not in pbr: bad.append('%s without base / ORM texture' % m)
    pn, po = node_prims(gn), node_prims(go)
    nchg = []; tex_tris = {'GEAR_BAYS': 0, 'ENGINE': 0}
    for k in sorted(set(pn) | set(po)):
        a, b = po.get(k, []), pn.get(k, [])
        if sum(x[1] for x in a) != sum(x[1] for x in b): bad.append('node %s triangles %d -> %d' % (k, sum(x[1] for x in a), sum(x[1] for x in b)))
        sa, sb = {x[0] for x in a}, {x[0] for x in b}
        if sa != sb:
            nchg.append(k)
            if not any(m.startswith(NEW_MAT_PREFIX) for m in sb - sa) or (sb - sa) - {m for m in sb if m.startswith(NEW_MAT_PREFIX)}:
                bad.append('node %s material set changed unexpectedly: +%s -%s' % (k, sorted(sb - sa), sorted(sa - sb)))
        fa = sorted(x[1] for x in a if x[0].startswith('MX_M_TEX_FUSELAGE')); fb = sorted(x[1] for x in b if x[0].startswith('MX_M_TEX_FUSELAGE'))
        if fa != fb: bad.append('node %s FUSELAGE primitives changed' % k)
        for x in b:
            if x[0].startswith('MX_M_TEX_GEAR_BAYS'): tex_tris['GEAR_BAYS'] += x[1]
            if x[0].startswith('MX_M_TEX_ENGINE'): tex_tris['ENGINE'] += x[1]
            if x[0].startswith(NEW_MAT_PREFIX + ('MX_M_TEX_FUSELAGE',)) and not x[2]: bad.append('node %s: %s primitive without TEXCOORD_0' % (k, x[0]))
    R['nodes_mat_changed'] = len(nchg); R['nodes_mat_changed_list'] = nchg[:60]; R['tex_tris'] = tex_tris
    if tex_tris['GEAR_BAYS'] < 1000 or tex_tris['ENGINE'] < 1000: bad.append('texture-set triangles look too few: %s' % tex_tris)
    for d in DOORS:
        if not any(x[0].startswith('MX_M_TEX_FUSELAGE') for x in pn.get(d, [])): bad.append('door %s lost its FUSELAGE primitive' % d)
except Exception as _e: bad.append('v1.58 guard failed: %r' % (_e,))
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
    for rel, (s, mn) in NEW.items(): shutil.copy2(s, os.path.join(AC, rel))
    R['post'] = {rel: md5f(os.path.join(AC, rel)) == mn for rel, (s, mn, mb) in F.items()}
    R['post'].update({rel: md5f(os.path.join(AC, rel)) == (mn or md5f(s)) for rel, (s, mn) in NEW.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
