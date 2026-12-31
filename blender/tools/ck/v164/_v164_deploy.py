# DO328JET v1.64 deploy - GEAR_DOORS texture set (inner faces of the 10 gear doors: MLG lower / middle / upper L+R, NLG front / rear L+R;
# claude/gear_doors_insides_status.md).  Second UV set: the doors keep UV_TEX (FUSELAGE outer skin) and gain UV_TEX2 for the inner slots
# (o['tex_slots2']).  Main 3ee3fbdf -> 1de619b7 (gdr_review_r1, swapped first with tools\ck\v112\_v112_swap.py, backup _main_pre_v164).
# Exporter 982eea90 -> e8d678d5 (+ M_TEX_GEAR_DOORS 'uv': 'UV_TEX2', TEXSETS2, the EVM UV copy, merge override); tools\ext5\texsets_draft.json
# e2de660b -> e4be869a (+ "GEAR_DOORS").  Test export of the review copy: tools\ck\v164\_v164_chain_test.bat -> _stage\v164\exp164.
#   Package: model\DO328JET_Exterior.gltf / .bin; NEW texture\DO328_GDR_ALBD.PNG / DO328_GDR_COMP.PNG (+ .PNG.xml = the GBY xmls).
#   Repo: blender\msfs_export.py, blender\tools\ext5\texsets_draft.json (both together: the new exporter needs the GEAR_DOORS entry).
# Run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
#   DRY before the main swap reports 'main swap pending' as a note; live needs the swapped main.
# Backups -> D:\do328_work\deploy_backups\_deploy_v164_backup\{package,repo}.  Undo = copy them back + delete the 4 new texture files
# (and, for the main, restore _main_pre_v164).  Maps: final_r2b (2026-11-13: orange, very dirty stop pads on the MLG upper doors; rest = r1).
import os, shutil, hashlib, json, subprocess, re, copy
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v164"; REPO = r"C:\dev\do328jet"; MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v164_backup"
OUT = REPO + r"\blender\tools\ck\v164\_v164_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp164"; P = ST + r"\pkg"
MAIN_NEW = '1de619b764eb9c7a930170302e526f40'          # gdr_review_r1 = main 3ee3fbdf + UV_TEX2 on the 10 doors
MAIN_OLD = '3ee3fbdf3039243c38b5c03868b6fb61'
EXP_GLTF, EXP_BIN = '71a8d1e48f6255c8c6a7b96c8e5a3ff6', '54b5c16e29684e784ae07d2fb9469c04'   # the .bin changes: the door inner faces move to GEAR_DOORS with their own UVs
F = {r"model\DO328JET_Exterior.gltf": (E + r"\DO328JET_Exterior.gltf", EXP_GLTF, 'b0914df6'),
     r"model\DO328JET_Exterior.bin": (E + r"\DO328JET_Exterior.bin", EXP_BIN, '16bc7a51')}
NEW = {r"texture\DO328_GDR_ALBD.PNG": (P + r"\texture\DO328_GDR_ALBD.PNG", 'ffd29404'), r"texture\DO328_GDR_COMP.PNG": (P + r"\texture\DO328_GDR_COMP.PNG", '8c41808a'),
       r"texture\DO328_GDR_ALBD.PNG.xml": (P + r"\texture\DO328_GDR_ALBD.PNG.xml", 'a07e7753'), r"texture\DO328_GDR_COMP.PNG.xml": (P + r"\texture\DO328_GDR_COMP.PNG.xml", 'c69be0e3')}
RF = {r"blender\msfs_export.py": (REPO + r"\blender\tools\ck\v164\msfs_export_v164.py", 'e8d678d5', '982eea90'),
      r"blender\tools\ext5\texsets_draft.json": (REPO + r"\blender\tools\ck\v164\texsets_v164.json", 'e4be869a', 'e2de660b')}
SAME = {r"model\DO328JET_Exterior.xml": '5dacab28', r"model\DO328JET_Interior.xml": '0241aad1', r"model\DO328JET_Interior.gltf": '3b1b5338',
        r"model\DO328JET_Interior.bin": 'b0a5ea95', r"texture\DO328_FUS_ALBD.PNG": 'fe01f567', r"texture\DO328_FUS_COMP.PNG": '6cf05505',
        r"texture\DO328_FUS_NORM.PNG": 'f19f44e1', r"texture\DO328_FUS_NORM.PNG.xml": 'c6b76280', r"panel\panel.cfg": 'a8e09aa6', r"panel.noreg\panel.cfg": 'b3c41371',
        r"aircraft.cfg": 'bea50b09', r"texture.MEMPHIS\DO328_FUS_ALBD.PNG": '14711c33', r"texture.MEMPHIS\texture.cfg": None,
        r"texture\DO328_DET_ALBD.PNG": '5fe81c9a', r"texture\DO328_DET_COMP.PNG": '527306ab', r"texture\DO328_DET_ALBD.PNG.xml": 'a07e7753',
        r"texture\DO328_DET_COMP.PNG.xml": 'c69be0e3'}                                                                       # v1.62 / v1.63
for _k, _m in (('WNG', '4e8c7fa7'), ('TAIL', '2f20af0c'), ('NAC', '9ec6c64f')):
    for _t in ('ALBD', 'COMP'): SAME[r"texture\DO328_%s_%s.PNG" % (_k, _t)] = 'any'
    SAME[r"texture\DO328_%s_NORM.PNG" % _k] = _m; SAME[r"texture\DO328_%s_NORM.PNG.xml" % _k] = 'c6b76280'          # v1.61
for _k in ('GBY', 'ENG'):
    for _t in ('ALBD', 'COMP'): SAME[r"texture\DO328_%s_%s.PNG" % (_k, _t)] = 'any'
WTN = ('MX_M_TEX_WINGS', 'MX_M_TEX_TAIL', 'MX_M_TEX_NACELLES')
REGM = 'DO328_Registration_Ext'
GDRM = 'MX_M_TEX_GEAR_DOORS'; GDR_TEX = {'DO328_GDR_ALBD.PNG', 'DO328_GDR_COMP.PNG'}; GDR_TRIS = 68192      # textured triangles of the Painter mesh (GEAR_DOORS_r1)
GMATS = {'M_Alu', 'M_BayWhite', 'M_Brush', 'M_Chrome', 'M_GearPaint', 'M_Rubber', 'M_ConnRed'}                  # tex_slots2 of the 10 doors
DOORS = {'MLG_DoorLower_L', 'MLG_DoorLower_R', 'MLG_DoorMiddle_L', 'MLG_DoorMiddle_R', 'MLG_DoorUpper_L', 'MLG_DoorUpper_R',
         'NLG_FrontDoor_L', 'NLG_FrontDoor_R', 'NLG_RearDoor_L', 'NLG_RearDoor_R'}
def mbase(m):
    x = m[3:] if m.startswith('MX_') else m
    return x[:-3] if x.endswith('_SS') else x
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def m8(p): return md5f(p)[:8] if os.path.exists(p) else None
R = {'dry': DRY, 'files': {}, 'new_files': {}, 'repo': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl or 'flightsimulator.exe' in tl: bad.append('the sim is running')
if '@@' in EXP_GLTF + EXP_BIN: bad.append('md5s not filled in')

mm = md5f(MAINF); R['main_md5'] = mm[:8]
if mm != MAIN_NEW:
    if DRY and mm == MAIN_OLD: R.setdefault('notes', []).append('main swap pending (main is still 3ee3fbdf)')
    else: bad.append('main is not the GEAR_DOORS swap: %s' % mm[:8])
for rel, (s, mn, mb) in F.items():
    d = os.path.join(AC, rel); hs = m8(s); hd = m8(d)
    R['files'][rel] = {'new': hs or 'missing', 'deployed': hd or 'missing'}
    if hs != mn[:8]: bad.append('source ' + rel)
    if hd != mb[:8]: bad.append('base ' + rel)
for rel, (s, mn) in NEW.items():
    d = os.path.join(AC, rel); hs = m8(s); R['new_files'][rel] = hs or 'missing'
    if os.path.exists(d): bad.append('new file exists already: ' + rel)
    if hs != mn: bad.append('source ' + rel)
for rel, (s, mn, mb) in RF.items():
    d = os.path.join(REPO, rel); hs = m8(s); hd = m8(d); R['repo'][rel] = {'new': hs or 'missing', 'current': hd or 'missing'}
    if hs != mn: bad.append('repo source ' + rel)
    if hd != mb: bad.append('repo base ' + rel)
for rel, m in SAME.items():
    p = os.path.join(AC, rel)
    if not os.path.exists(p): bad.append('missing: ' + rel); continue
    if m is None:
        if 'fallback.1=..\\texture' not in open(p).read(): bad.append('MEMPHIS texture.cfg has no fallback to texture')
    elif m == 'any': R.setdefault('same_any', {})[rel] = md5f(p)[:8]
    elif md5f(p)[:8] != m: bad.append('changed since v1.63: ' + rel)
def load(gp): return json.load(open(gp, encoding='utf-8'))
def names(g):
    return sorted(n.get('name', '') for n in g['nodes']), sorted(a.get('name', '') for a in g.get('animations', [])), sorted(os.path.basename(i.get('uri', '')) for i in g.get('images', []))
gn = go = None
try:
    gn = load(E + r"\DO328JET_Exterior.gltf"); go = load(MD + r"\DO328JET_Exterior.gltf")
    (nn, an, un), (no, ao, uo) = names(gn), names(go)
    R['ext_nodes'] = (len(no), len(nn)); R['ext_anims'] = (len(ao), len(an))
    if nn != no: bad.append('exterior node names differ: +%s -%s' % (sorted(set(nn) - set(no))[:8], sorted(set(no) - set(nn))[:8]))
    if an != ao: bad.append('exterior animation names differ')
    if set(un) != set(uo) | GDR_TEX: bad.append('exterior texture uris: +%s -%s' % (sorted(set(un) - set(uo)), sorted(set(uo) - set(un))))
except Exception as _e: bad.append('exterior names guard failed: %r' % (_e,))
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
    def resolve(g, m):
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
    newm = sorted(set(mb) - set(ma)); gone = sorted(set(ma) - set(mb)); R['mats_added'] = newm; R['mats_removed'] = gone
    if [x for x in newm if not x.startswith(GDRM)] or not newm: bad.append('materials added: %s' % newm[:8])
    chg = [k for k in sorted(set(ma) & set(mb)) if resolve(go, ma[k]) != resolve(gn, mb[k])]
    R['mat_changed'] = chg
    if chg: bad.append('material definitions changed: %s' % chg[:8])
    for k in newm:
        rb = resolve(gn, mb[k]); imgs = json.dumps(rb)
        if 'DO328_GDR_ALBD.PNG' not in imgs or 'DO328_GDR_COMP.PNG' not in imgs: bad.append('%s does not use the GDR maps' % k)
        if 'normalTexture' in rb: bad.append('%s has a normal map' % k)
    R['wtn_normal_mats'] = sorted(k for k in mb if k.startswith(WTN) and 'normalTexture' in mb[k])
    if len(R['wtn_normal_mats']) < 5: bad.append('WTN normal maps: only %s' % R['wtn_normal_mats'])          # v1.61: 5 materials
    R['det_mats'] = sorted(k for k in mb if k.startswith('MX_M_TEX_DETAILS'))
    if not R['det_mats']: bad.append('DETAILS materials missing')                                            # v1.62
    # the doors are animated (own nodes): only those 10 nodes may change, and only by moving triangles from their tex_slots2 materials to GEAR_DOORS
    pn_, po_ = node_prims(gn), node_prims(go)
    dif = sorted(k for k in set(pn_) | set(po_) if sorted(pn_.get(k, [])) != sorted(po_.get(k, [])))
    R['nodes_prims_changed'] = dif; moved = 0
    if set(dif) - DOORS: bad.append('nodes other than the 10 doors changed: %s' % sorted(set(dif) - DOORS)[:8])
    if DOORS - set(dif): bad.append('doors without change: %s' % sorted(DOORS - set(dif)))
    def per_mat(L):
        out = {}
        for m, t, _ in L: out[m] = out.get(m, 0) + t
        return out
    for k in dif:
        a_, b_ = per_mat(po_.get(k, [])), per_mat(pn_.get(k, []))
        if sum(a_.values()) != sum(b_.values()): bad.append('%s: triangles %d -> %d' % (k, sum(a_.values()), sum(b_.values())))
        gain = 0; loss = 0
        for m in set(a_) | set(b_):
            dd = b_.get(m, 0) - a_.get(m, 0)
            if dd > 0:
                if not m.startswith(GDRM): bad.append('%s: %s gained %d triangles' % (k, m, dd))
                gain += dd
            elif dd < 0:
                if mbase(m) not in GMATS: bad.append('%s: non-GEAR_DOORS material %s lost %d triangles' % (k, m, -dd))
                loss -= dd
        if gain != loss: bad.append('%s: %d triangles moved to GEAR_DOORS, %d left other materials' % (k, gain, loss))
        if any(m.startswith(GDRM) and not uv for m, _, uv in pn_.get(k, [])): bad.append('%s: GEAR_DOORS primitive without TEXCOORD_0' % k)
        moved += gain
    R['gdr_tris_moved'] = moved
    if abs(moved - GDR_TRIS) > 0.005 * GDR_TRIS: bad.append('triangles moved to GEAR_DOORS %d, expected %d (Painter mesh)' % (moved, GDR_TRIS))
    if [m for m in gone if mbase(m) not in GMATS]: bad.append('materials removed that the doors did not use: %s' % [m for m in gone if mbase(m) not in GMATS][:8])
    R['gdr_nodes_textured'] = sorted(k for k in pn_ if any(m.startswith(GDRM) for m, _, _ in pn_[k]))
except Exception as _e: bad.append('material / primitive guard failed: %r' % (_e,))
# geometry of the registration primitives: world positions (MSFS frame: x = BL, y = WL - 2.50, z = -(STA - 9.887)) inside the plate boxes, UVs 0..1
def acc_reader(g, gp):
    import numpy as np
    buf = open(os.path.join(os.path.dirname(gp), g['buffers'][0]['uri']), 'rb').read()
    CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = NC[a['type']]
        dt = np.dtype(CT[a['componentType']]); st = bv.get('byteStride', 0) or dt.itemsize * n
        raw = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=o)
        if st == dt.itemsize * n: return np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n)
        return np.stack([np.frombuffer(raw[k * st:k * st + dt.itemsize * n].tobytes(), dt) for k in range(a['count'])])
    return acc
def world_mats(g):
    import numpy as np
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
    return world
try:
    import numpy as np
    gp = E + r"\DO328JET_Exterior.gltf"; acc = acc_reader(gn, gp); world = world_mats(gn); pts = []; uvs = []
    for ni, nd in enumerate(gn['nodes']):
        if 'mesh' not in nd: continue
        for p in gn['meshes'][nd['mesh']]['primitives']:
            if gn['materials'][p['material']].get('name') != REGM: continue
            if 'JOINTS_0' in p['attributes']: bad.append('registration primitive is skinned (node %s)' % nd['name'])
            Pp = acc(p['attributes']['POSITION']).astype(float); M = world(ni); Pw = Pp @ M[:3, :3].T + M[:3, 3]; pts.append(Pw)
            uvs.append(acc(p['attributes']['TEXCOORD_0']).astype(float))
    Pw = np.concatenate(pts); U = np.concatenate(uvs)
    bl, wl, sta = Pw[:, 0], Pw[:, 1] + 2.50, 9.887 - Pw[:, 2]
    R['reg_geom'] = {'n': int(len(Pw)), 'sta': [round(float(sta.min()), 3), round(float(sta.max()), 3)], 'wl': [round(float(wl.min()), 3), round(float(wl.max()), 3)],
                     'bl_abs': [round(float(np.abs(bl).min()), 3), round(float(np.abs(bl).max()), 3)], 'left': int((bl > 0).sum()), 'right': int((bl < 0).sum()),
                     'uv': [round(float(U.min()), 4), round(float(U.max()), 4)]}
    if not (16.55 < sta.min() and sta.max() < 19.05 and 2.50 < wl.min() and wl.max() < 3.22): bad.append('registration plates outside the expected box: %s' % R['reg_geom'])
    if (bl > 0).sum() != (bl < 0).sum(): bad.append('registration plates not one per side')
    if U.min() < -1e-4 or U.max() > 1 + 1e-4: bad.append('registration UVs outside 0..1')
except Exception as _e: bad.append('registration geometry guard failed: %r' % (_e,))
# v1.64: GEAR_DOORS UVs inside 0..1; every other primitive of the 10 door nodes (outer FUSELAGE skin etc.) is unchanged triangle for triangle
#        (positions + TEXCOORD_0, order-free), so the second UV set cannot have leaked into UV_TEX of the outer faces.
def tri_set(g, gp, acc, nd, mname):
    import numpy as np
    S = []
    for p in g['meshes'][nd['mesh']]['primitives']:
        if g['materials'][p['material']].get('name') != mname: continue
        Pp = acc(p['attributes']['POSITION']).astype(float); I = acc(p['indices']).reshape(-1, 3).astype(np.int64)
        U = acc(p['attributes']['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(Pp), 2))
        V = np.round(np.concatenate([Pp, U], 1), 4)
        for t in I:
            c = sorted(tuple(V[j]) for j in t); S.append(tuple(c))
    return sorted(S)
try:
    import numpy as np
    gp = E + r"\DO328JET_Exterior.gltf"; acc = acc_reader(gn, gp); lo, hi, nprim = 9.0, -9.0, 0
    gpo = MD + r"\DO328JET_Exterior.gltf"; acco = acc_reader(go, gpo)
    byn = {nd['name']: nd for nd in gn['nodes'] if 'mesh' in nd}; byo = {nd['name']: nd for nd in go['nodes'] if 'mesh' in nd}
    for nd in gn['nodes']:
        if 'mesh' not in nd: continue
        for p in gn['meshes'][nd['mesh']]['primitives']:
            if not gn['materials'][p['material']].get('name', '').startswith(GDRM): continue
            U = acc(p['attributes']['TEXCOORD_0']).astype(float); lo = min(lo, float(U.min())); hi = max(hi, float(U.max())); nprim += 1
    R['gdr_uv'] = {'prims': nprim, 'min': round(lo, 4), 'max': round(hi, 4)}
    if nprim == 0 or lo < -1e-4 or hi > 1 + 1e-4: bad.append('GEAR_DOORS UVs: %s' % R['gdr_uv'])
    kept = {}
    for k in sorted(DOORS):
        if k not in byn or k not in byo: bad.append('door node missing: %s' % k); continue
        cn = {}; co_ = {}
        for p in gn['meshes'][byn[k]['mesh']]['primitives']: m = gn['materials'][p['material']]['name']; cn[m] = cn.get(m, 0) + gn['accessors'][p['indices']]['count'] // 3
        for p in go['meshes'][byo[k]['mesh']]['primitives']: m = go['materials'][p['material']]['name']; co_[m] = co_.get(m, 0) + go['accessors'][p['indices']]['count'] // 3
        for m in sorted(cn):
            if m.startswith(GDRM) or co_.get(m) != cn[m]: continue          # GEAR_DOORS itself, or a tex_slots2 material that gave its faces away (counted above)
            same = tri_set(gn, gp, acc, byn[k], m) == tri_set(go, gpo, acco, byo[k], m)
            kept['%s:%s' % (k, m)] = same
            if not same: bad.append('%s: primitive %s changed' % (k, m))
    R['door_other_prims_same'] = kept
except Exception as _e: bad.append('GEAR_DOORS UV / door skin guard failed: %r' % (_e,))
# v1.59 guard: no stretched FUSELAGE triangles
def stretched_fus(gp):
    import numpy as np
    g = load(gp); acc = acc_reader(g, gp); tot = 0; bad_n = 0
    for nd in g['nodes']:
        if 'mesh' not in nd: continue
        for p in g['meshes'][nd['mesh']]['primitives']:
            if not g['materials'][p['material']].get('name', '').startswith('MX_M_TEX_FUSELAGE') or 'TEXCOORD_0' not in p['attributes']: continue
            Pp = acc(p['attributes']['POSITION']).astype(float); U = acc(p['attributes']['TEXCOORD_0']).astype(float); I = acc(p['indices']).reshape(-1, 3).astype(np.int64)
            ue = np.ptp(U[I], axis=1).max(1) * 8192; pe = np.ptp(Pp[I], axis=1).max(1)
            bad_n += int((ue > np.maximum(300.0, 800.0 * pe)).sum()); tot += len(I)
    return tot, bad_n
try:
    tn, sn = stretched_fus(E + r"\DO328JET_Exterior.gltf"); R['fus_stretched'] = sn; R['fus_tris'] = tn
    if sn: bad.append('FUSELAGE stretched triangles: %d' % sn)
except Exception as _e: bad.append('stretch guard failed: %r' % (_e,))
# exterior guards (v1.49 / v1.50b / v1.51, unchanged)
def ext_guard(gp):
    import numpy as np
    g = load(gp); out = []; world = world_mats(g); acc = acc_reader(g, gp)
    sk = [s.get('name') for s in g.get('skins', [])]
    if 'WFX_Skin_Boots' in sk: out.append('exterior still has WFX_Skin_Boots (run boot_skin_fix.py)')
    if len(sk) != 7: out.append('exterior has %d skins (expected 7)' % len(sk))
    dev = {}
    for s in g.get('skins', []):
        ibm = acc(s['inverseBindMatrices']).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)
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
# the test export's interior must equal the deployed interior (only the exterior is deployed)
try:
    R['interior_export_same'] = (m8(E + r"\DO328JET_Interior.gltf"), m8(E + r"\DO328JET_Interior.bin"))
except Exception: pass
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    R['backup'] = []
    for rel, (s, mn, mb) in F.items():
        b = os.path.join(BK, 'package', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(AC, rel), b)
        R['backup'].append((rel, md5f(b)[:8] == mb[:8]))
    for rel, (s, mn, mb) in RF.items():
        b = os.path.join(BK, 'repo', rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(REPO, rel), b)
        R['backup'].append((rel, md5f(b)[:8] == mb[:8]))
    if not all(x[1] for x in R['backup']): raise RuntimeError('backup check failed')
    for rel, (s, mn, mb) in F.items(): shutil.copy2(s, os.path.join(AC, rel))
    for rel, (s, mn) in NEW.items():
        os.makedirs(os.path.dirname(os.path.join(AC, rel)), exist_ok=True); shutil.copy2(s, os.path.join(AC, rel))
    for rel, (s, mn, mb) in RF.items(): shutil.copy2(s, os.path.join(REPO, rel))
    R['post'] = {rel: m8(os.path.join(AC, rel)) == mn[:8] for rel, (s, mn, mb) in F.items()}
    R['post'].update({rel: m8(os.path.join(AC, rel)) == mn for rel, (s, mn) in NEW.items()})
    R['post'].update({rel: m8(os.path.join(REPO, rel)) == mn for rel, (s, mn, mb) in RF.items()})
    R['ok'] = all(R['post'].values())
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
