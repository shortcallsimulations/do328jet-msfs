# DO328JET v1.55 deploy - PFD bezel top corners restored + yoke keys baked into the export (the author: "You can deploy what you have", 2026-11-12)
#   main c2220d89 (v1.53) -> f8d8df29 (tools\ck\v155\v155_build.py: CKPT_DU_PFD_L/R_Bezel 27 + 25 verts back to pre-clip = jn_clip undone;
#   CKPT_Column_L/R anim_keys -20/-10/0 = the v1.54 .bin key patch).  Chain tools\ck\v155\_v155_chain.bat -> _stage\v155\exp155;
#   LOD01-04 cloud run155.sh -> lod155_raw -> gltf_sanitize -> lod155.  INTERIOR + LODs ONLY (exterior stays v1.53 + livery r2b).
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v155_backup.
import os, shutil, hashlib, json, subprocess, math, struct
DRY = globals().get('DRY', True); NEW = globals().get('NEW', {})   # NEW: {basename: full md5 of the staged file}, filled after the build
ST = r"C:\dev\do328jet\_stage\v155"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v155_backup"
OUT = REPO + r"\blender\tools\ck\v155\_v155_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp155"; L = ST + r"\lod155"
BASE = {'DO328JET_Interior.gltf': '1677862c03c77ba058daba62183761e4', 'DO328JET_Interior.bin': 'a6f4062427f158dd4ebb694f99582924',
        'DO328JET_Interior_LOD01.gltf': 'bedd2535ec95316781af07aca33d3194', 'DO328JET_Interior_LOD01.bin': '48ed06662ba87144ba212ab816358ba1',
        'DO328JET_Interior_LOD02.gltf': '6f46c453189872c14feaae2a8b354c29', 'DO328JET_Interior_LOD02.bin': '032a563705313b127073ad9543635066',
        'DO328JET_Interior_LOD03.gltf': '1bc6dd728601c11c0aac24fc92501bcf', 'DO328JET_Interior_LOD03.bin': '4499ecd56aade0519310c0d5765226f9',
        'DO328JET_Interior_LOD04.gltf': '56f43ceb174521afb4a5eb4f8b6ffe6b', 'DO328JET_Interior_LOD04.bin': '53ac919d36464d6d66cef49b58e142e6'}
SAME = {MD + r"\DO328JET_Interior.xml": '0241aad1fda5c2cf3a65f6aa0ceede88', MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd',
        MD + r"\DO328JET_Exterior.gltf": '34c856c096212a599c543ee69fa505cc', MD + r"\DO328JET_Exterior.bin": '8f8c50f54eb75387ca300626ef9bd5b1'}
def src_of(n): return os.path.join(E if '_LOD' not in n else L, n)
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl: bad.append('the sim is running')
for n, mb in BASE.items():
    s = src_of(n); d = os.path.join(MD, n)
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][n] = {'new': (hs or 'missing'), 'deployed': (hd or 'missing')[:8]}
    if hs is None: bad.append('missing source ' + n)
    elif NEW and NEW.get(n) != hs: bad.append('source changed since checked: ' + n)
    if hd != mb: bad.append('base ' + n)
# lining guard (v1.49)
try:
    _g = json.load(open(E + r"\DO328JET_Interior.gltf", encoding='utf-8')); _rows = []
    for _m in _g['meshes']:
        if _m.get('name') not in ('misc_00', 'misc_02'): continue
        for _p in _m['primitives']:
            if _g['materials'][_p['material']]['name'] != 'MX_M_CkLiner': continue
            _ni = _g['accessors'][_p['indices']]['count']; _nv = _g['accessors'][_p['attributes']['POSITION']]['count']
            if _ni >= 15000: _rows.append((_m['name'], _ni // 3, _nv, _nv == _ni))
    R['lining'] = _rows
    if len(_rows) != 2 or not all(r[3] for r in _rows): bad.append('lining primitives not unwelded: %s' % (_rows,))
except Exception as _e: bad.append('lining guard failed: %r' % (_e,))
def names(gp):
    g = json.load(open(gp, encoding='utf-8'))
    return g, sorted(n.get('name', '') for n in g['nodes']), sorted(a.get('name', '') for a in g.get('animations', []))
try:
    _gn, _nn, _an = names(E + r"\DO328JET_Interior.gltf"); _go, _no, _ao = names(MD + r"\DO328JET_Interior.gltf")
    R['int_nodes'] = (len(_no), len(_nn)); R['int_anims'] = (len(_ao), len(_an))
    if _nn != _no: bad.append('interior node names differ: +%s -%s' % (sorted(set(_nn) - set(_no))[:8], sorted(set(_no) - set(_nn))[:8]))
    if _an != _ao: bad.append('interior animation names differ')
    _uo = sorted(i.get('uri', '') for i in _go.get('images', [])); _un = sorted(i.get('uri', '') for i in _gn.get('images', []))
    if _uo != _un: bad.append('interior texture uris differ')
    _anim00 = set(_an)
except Exception as _e: bad.append('interior names guard failed: %r' % (_e,)); _anim00 = set()
# yoke guard (v1.55): yoke_pitch_l/r rotation keys of the new export = the deployed v1.54 patched keys
def yoke_keys(gp):
    g = json.load(open(gp, encoding='utf-8')); buf = open(os.path.join(os.path.dirname(gp), g['buffers'][0]['uri']), 'rb').read(); out = {}
    for a in g['animations']:
        if a.get('name') not in ('yoke_pitch_l', 'yoke_pitch_r'): continue
        for c in a['channels']:
            if c['target']['path'] != 'rotation': continue
            ac = g['accessors'][a['samplers'][c['sampler']]['output']]; bv = g['bufferViews'][ac['bufferView']]
            off = bv.get('byteOffset', 0) + ac.get('byteOffset', 0)
            ks = [2 * math.degrees(math.atan2(*struct.unpack_from('<4f', buf, off + 16 * k)[0::3])) for k in range(ac['count'])]
            out.setdefault(a['name'], []).append(ks)
    return out
try:
    _yn = yoke_keys(E + r"\DO328JET_Interior.gltf"); _yo = yoke_keys(MD + r"\DO328JET_Interior.gltf")
    R['yoke'] = {k: [[round(v[0][0], 2), round(v[0][len(v[0]) // 2], 2), round(v[0][-1], 2)] for v in [_yn[k]]] for k in _yn}
    for k in ('yoke_pitch_l', 'yoke_pitch_r'):
        if k not in _yn or k not in _yo: bad.append('yoke clip missing ' + k); continue
        a = _yn[k][0]; b = _yo[k][0]
        if len(a) != len(b) or max(abs(x - y) for x, y in zip(a, b)) > 0.05: bad.append('yoke keys differ from v1.54 in ' + k)
except Exception as _e: bad.append('yoke guard failed: %r' % (_e,))
# PFD guard (v1.55): a restored corner vertex is in the new export (glTF x = BL, y = WL - 2.5, z = 9.887 - STA), and not in the old one
def has_pt(gp, pts, tol=6e-5):
    import numpy as np
    g = json.load(open(gp, encoding='utf-8')); buf = open(os.path.join(os.path.dirname(gp), g['buffers'][0]['uri']), 'rb').read()
    par = {c: i for i, n in enumerate(g['nodes']) for c in n.get('children', [])}
    def q2m(q):
        x, y, z, w = q
        return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    def loc(n):
        m = np.eye(4)
        if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
        m[:3, :3] = q2m(n.get('rotation', [0, 0, 0, 1])) @ np.diag(n.get('scale', [1, 1, 1])); m[:3, 3] = n.get('translation', [0, 0, 0]); return m
    def world(i):
        m = loc(g['nodes'][i]); j = par.get(i)
        while j is not None: m = loc(g['nodes'][j]) @ m; j = par.get(j)
        return m
    P = np.array(pts); found = [False] * len(pts)
    for i, n in enumerate(g['nodes']):
        if 'mesh' not in n: continue
        W = world(i)
        for p in g['meshes'][n['mesh']]['primitives']:
            a = g['accessors'][p['attributes']['POSITION']]
            lo = np.array(a['min']); hi = np.array(a['max'])
            Pl = (np.linalg.inv(W) @ np.c_[P, np.ones(len(P))].T).T[:, :3]
            if not any(np.all(q >= lo - 1e-3) and np.all(q <= hi + 1e-3) for q in Pl): continue
            bv = g['bufferViews'][a['bufferView']]; st = bv.get('byteStride', 12)
            arr = np.frombuffer(buf, np.uint8, count=st * (a['count'] - 1) + 12, offset=bv.get('byteOffset', 0) + a.get('byteOffset', 0))
            V = np.lib.stride_tricks.as_strided(arr, shape=(a['count'], 12), strides=(st, 1)).copy().view(np.float32).reshape(-1, 3)
            for k, q in enumerate(Pl):
                if not found[k] and np.min(np.linalg.norm(V - q, axis=1)) < tol: found[k] = True
    return found
try:
    _pts = [(0.544693, 0.260231, 6.600534), (-0.544693, 0.260231, 6.600534)]   # PFD L v182 / PFD R v181 restored corner (exact, from main f8d8df29)
    R['pfd_new'] = has_pt(E + r"\DO328JET_Interior.gltf", _pts); R['pfd_old'] = has_pt(MD + r"\DO328JET_Interior.gltf", _pts)
    if not all(R['pfd_new']): bad.append('restored PFD corner vertices not found in the new interior')
except Exception as _e: bad.append('PFD guard failed: %r' % (_e,))
try:
    R['lods'] = {}
    for _k in ('01', '02', '03', '04'):
        _p = L + r"\DO328JET_Interior_LOD%s.gltf" % _k; _g = json.load(open(_p, encoding='utf-8'))
        _uris = [b.get('uri') for b in _g['buffers']]
        if _uris != ['DO328JET_Interior_LOD%s.bin' % _k]: bad.append('LOD%s buffer uris %s' % (_k, _uris))
        _em = [m.get('name') for m in _g['materials'] if any(m.get('emissiveFactor', [0, 0, 0])) or 'ASOBO_material_emissive' in m.get('extensions', {})]
        if _em: bad.append('LOD%s emissive materials %s' % (_k, _em[:5]))
        _cl = set(a.get('name', '') for a in _g.get('animations', []))
        if not _cl <= _anim00: bad.append('LOD%s clips not in LOD00' % _k)
        _nv = sum(_g['accessors'][p['attributes']['POSITION']]['count'] for m in _g['meshes'] for p in m['primitives'])
        R['lods'][_k] = {'verts': _nv, 'clips': len(_cl), 'mats': len(_g['materials'])}
    if R['lods']['01']['clips'] < 30: bad.append('LOD01 lost clips')
    _y1 = yoke_keys(L + r"\DO328JET_Interior_LOD01.gltf"); _y0 = yoke_keys(MD + r"\DO328JET_Interior_LOD01.gltf")
    for k in ('yoke_pitch_l', 'yoke_pitch_r'):
        if k in _y0 and (k not in _y1 or max(abs(x - y) for x, y in zip(_y1[k][0], _y0[k][0])) > 0.05): bad.append('LOD01 yoke keys differ in ' + k)
except Exception as _e: bad.append('LOD guard failed: %r' % (_e,))
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed: ' + os.path.basename(p))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n, mb in BASE.items():
        d = os.path.join(MD, n); b = os.path.join(BK, n); shutil.copy2(d, b); R['backup'].append((n, md5f(b) == mb))
    for n in BASE: shutil.copy2(src_of(n), os.path.join(MD, n))
    R['post'] = {n: md5f(os.path.join(MD, n)) == R['files'][n]['new'] for n in BASE}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
