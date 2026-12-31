# DO328JET v1.24f deploy - glareshield v7 (step 1).  the author 2026-10-25: "Build and deploy" (after the v7 previews on the blue 328 photo:
#   "I think the shadow is getting modeled again", "I'd rather keep the underside area light just like the photo", and his labelled photo
#   "Green is the panel, yellow is the glareshield, and blue is the window lining").
#   - Main .blend b14739f4 -> 889e58c6 (tools/ck/v124f7/_v124f7_gs.py, background; swap with _v112_swap.py after this deploy):
#     CKPT_Glareshield face / underside lowered under its top ramp (the section self-intersected up to 25 mm - with v1.24b's open, double-
#     sided mesh the navy underside showed through the top = the 'messy' top) and single_sided again; CKPT_GSEnd3_L/R <- v7 (lip raised to
#     the photo's band, flat top, navy panel end hung under the lip with a rounded tip at |BL| 0.53, light liner fascia beyond it).
#   - Interior export D:\do328_work\export\_export_v124f7 (-> _stage\v124f7\exp124f7).  Diff vs the deployed 858ee818 (cloud scene124f7 vs
#     scene124): only glareshield triangles (centre materials now single-sided _SS, end pieces new); render of the export = the approved v7.
#   - Interior LOD01-04 rebuilt (cloud run124f7.sh: exp124f7 + the deployed exterior geometry as occluder, tex113, xml_vis_emis_v117) - tris
#     187,929 / 32,563 / 7,746 / 3,109 (v1.24b: 188,192 / 32,666 / 7,743 / 3,108).
#   Interior only - Interior.xml, exterior, systems, flight model unchanged.  Needs Build All + aircraft reload.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v124f_backup.
#   g = {'DRY': True, 'ALLOW_SIM': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v124f7"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v124f_backup"
OUT = REPO + r"\blender\tools\ck\v124f7\_v124f_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp124f7"; L = ST + r"\lod124f7"
F = {MD + r"\DO328JET_Interior.gltf": (E + r"\DO328JET_Interior.gltf", '13d5e3bbf02510361bbd883f31bc8888', '858ee8181f152e9afd8af62b346dfc28'),
     MD + r"\DO328JET_Interior.bin": (E + r"\DO328JET_Interior.bin", 'b1d69c64ffa7be552cedf3612226b43f', '14cf797b5f3f59c0173de104faa653c2'),
     MD + r"\DO328JET_Interior_LOD01.gltf": (L + r"\DO328JET_Interior_LOD01.gltf", '88a81c8f744dc57ebbf40debbdc2d520', '5f3f5c21ecfacae337f31f168319c24c'),
     MD + r"\DO328JET_Interior_LOD01.bin": (L + r"\DO328JET_Interior_LOD01.bin", 'e711479ffda9b48e5e3fdd902fc6b8e8', '162f35d5ad958c90ce72be5d35b48e78'),
     MD + r"\DO328JET_Interior_LOD02.gltf": (L + r"\DO328JET_Interior_LOD02.gltf", 'b858f34aa8306b8f21eba18fd2c8dd7d', '32feee258ebaaeea76b437405d0d6258'),
     MD + r"\DO328JET_Interior_LOD02.bin": (L + r"\DO328JET_Interior_LOD02.bin", '9f21d3566546e15244a0ffcecbea386b', 'e8785983524496154a09be2a442ec724'),
     MD + r"\DO328JET_Interior_LOD03.gltf": (L + r"\DO328JET_Interior_LOD03.gltf", '960e15c9f79d81ab9120ad279d1d2414', '8bac8a24aaca22ef79e9f68d61a644e4'),
     MD + r"\DO328JET_Interior_LOD03.bin": (L + r"\DO328JET_Interior_LOD03.bin", '60986f12c21a3a8fcbc06dc3800b86ba', '94990be62bd921780976ed39e00d5ec6'),
     MD + r"\DO328JET_Interior_LOD04.gltf": (L + r"\DO328JET_Interior_LOD04.gltf", '9bd8c80e99bbab57cbdfb8a16d00f91e', '4c84c06afc5b3d2e702f4bff4ebe889d'),
     MD + r"\DO328JET_Interior_LOD04.bin": (L + r"\DO328JET_Interior_LOD04.bin", '6ede8acd528e90c734d70b48e190373f', 'b5d1d098a48aef25f1d6d8bbb2867c4d')}
SAME = {MD + r"\DO328JET_Exterior.gltf": '6bca1b39dc38d03d5ee2ffdbefb0b4bc', MD + r"\DO328JET_Exterior.bin": 'be7e08c1bedd57651b985afbc3d91f17',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\flight_model.cfg": '537ba2ce3ad852d818643cefb7fb63ad',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058', AC + r"\ai.cfg": '107a85923e449bcc496793f594d308d6',
        INS + r"\Systems\SystemsHost.js": '5ceddac6513bb3778830a8501c933086', INS + r"\DU\Eicas.js": '480988ce6631597e89d926c0eb9c3b0a'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl and not globals().get('ALLOW_SIM'): bad.append('the sim is running (set ALLOW_SIM to build in DevMode)')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.24e: ' + os.path.basename(p))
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
