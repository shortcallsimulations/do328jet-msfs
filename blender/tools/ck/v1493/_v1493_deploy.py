# DO328JET v1.49.3 deploy - sponson hatch outlines (#10) (zf3 r5), the author 2026-10-29 on sheet zf3_hatch_outlines_review_r5: "Looks much
#   better ... Looks good though deploy".  FUSELAGE maps cleaned around the hatches (cloud clean_hatch_tex.py r4: door islands uniform /
#   flat, skin ring inpainted, vent triangles kept) + hatch seals / latches / inner faces plain paint (fix_hatches_r3.py 3775b506:
#   M_Seal, M_LatchBezel, M_LatchButton, M_DoorInner tex_keep; hatches' M_Dark -> M_HatchDark; side / cut walls -> M_DoorEdge).
#   Main 907445e5 -> D:\do328_work\zf3\zf3_candidate_r3.blend b6aa3e18.  Chain _zf3_r3_all.bat -> _stage\zf3\expzf3r3; maps
#   _stage\zf3\tex_r4.  Interior export must equal v1.49 (78cf9ad3 / 6e2e852e): not deployed.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v1493_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\zf3"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v1493_backup"
OUT = REPO + r"\blender\tools\ck\v1493\_v1493_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\expzf3r3"; TX = ST + r"\tex_r4"; TD = AC + r"\texture"
F = {
     MD + r'\DO328JET_Exterior.gltf': (E + r'\DO328JET_Exterior.gltf', 'cbc625694cc68bdd0ca1a4f487868070', 'ef88e091e71916043980fa4da454ed37'),
     MD + r'\DO328JET_Exterior.bin': (E + r'\DO328JET_Exterior.bin', '41167be615873f521c9cba3f344eba67', '65dd9e5ee7079bb7bc4074765c6dcbce'),
     TD + r'\DO328_FUS_NORM.PNG': (TX + r'\DO328_FUS_NORM.PNG', 'd6848335ed4aea5d9d1c6a194e943caa', '70bd3d63b2a606a10c7079cb0a06d614'),
     TD + r'\DO328_FUS_ALBD.PNG': (TX + r'\DO328_FUS_ALBD.PNG', '9f37655858e13511d2f5c9b73cd08994', '2f2b8848b01d20baea4ed402ad49333e'),
     TD + r'\DO328_FUS_COMP.PNG': (TX + r'\DO328_FUS_COMP.PNG', '3c974cbb4a6839899327ffa641263f2f', 'ee204981197bce981f160864f3ca3a66'),
     }
SAME = {MD + r"\DO328JET_Interior.gltf": '78cf9ad3f7eeb94266d19297e3146079', MD + r"\DO328JET_Interior.bin": '6e2e852e7cb7565c065981d9ab404c25',
        MD + r"\DO328JET_Interior_LOD01.gltf": '0e8a63f48f2775e31ad015fce4c8e0a2', MD + r"\DO328JET_Interior_LOD01.bin": '5d4efc8f0e6409331bf885ff3679ab53',
        MD + r"\DO328JET_Interior_LOD02.gltf": '27580778bca09e1f672fd49fcea14123', MD + r"\DO328JET_Interior_LOD02.bin": '46384a205c142466a11eaf5373d77af5',
        MD + r"\DO328JET_Interior_LOD03.gltf": '97e1f553fcafe3ea6d2cc4e2a64cf336', MD + r"\DO328JET_Interior_LOD03.bin": 'ca1debfdca57a695561844e8dfc029ac',
        MD + r"\DO328JET_Interior_LOD04.gltf": '50a39ee792918ca5f2306b4d341c4c0c', MD + r"\DO328JET_Interior_LOD04.bin": '9dd2c13333f065fea6f6a9445a3d2111',
        MD + r"\DO328JET_Interior.xml": '0241aad1fda5c2cf3a65f6aa0ceede88', MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd',
        AC + r"\systems.cfg": '6cd89174b076cb22add5534ba9a6fe26',
        INS + r"\Fms\Fms.js": 'd44928c31e98889f8478ec2102697237', INS + r"\Systems\SystemsHost.js": 'abb8fd9dbc74ebeb0ba469be48876b4f',
        INS + r"\DU\Pfd.js": 'bda4e0b204993f6ad19b5ff885709dc5', INS + r"\DU\Mfd.js": '63647496165bc67fd30b4ed8aaa03825',
        INS + r"\DU\Eicas.js": '01b7cb4edef2208a6c2c96e7ed679638', INS + r"\DU\DuFont.css": 'ef2ed6c7217ab27001002c8f252740ca'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl: bad.append('the sim is running')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
# guards (v1.48 / v1.48b lessons): boots folded, skins in bind space, dielectric outer glass
def ext_guard(gp):
    import numpy as np
    g = json.load(open(gp, encoding='utf-8')); out = []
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
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.49.2: ' + os.path.basename(p))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    for d, (s, mn, mb) in F.items():
        shutil.copy2(s, d)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
