# DO328JET v1.24g deploy - glareshield v9.  the author 2026-10-25 night: "deploy v9" (after the v8 / v9 previews: "it should be a straight
#   line from the pilots pov", "Ok we're doing better", "Based off of everything I can see the glass starts right at the windshield top").
#   - Main .blend 889e58c6 -> 5a545feb (tools/ck/v124g/_v124g_gs.py, background; swap with _v112_swap.py after this deploy):
#     CKPT_GSEnd3_L/R <- v8 (lip = straight 3D continuation of the centre lip, WL 2.896 at the post); closeout L/R outboard top corner
#     (6 verts each) under the lowered top; CKPT_WSFrame_L/R deleted (the 4 cm black strip on the glass).
#   - Interior export D:\do328_work\export\_export_v124g (-> _stage\v124g\exp124g): da3fa7b0 / b40851b9.  Candidate eval checked in the cloud
#     (centre unchanged, ends = design, joint <= 0.54 mm, WSFrame gone).
#   - Interior LOD01-04 rebuilt (cloud run124g.sh: exp124g + the deployed exterior as occluder, tex113, xml_vis_emis_v117) - tris
#     187,576 / 32,588 / 7,773 / 3,125 (v1.24f: 187,929 / 32,563 / 7,746 / 3,109).
#   Interior only.  Needs Build All + aircraft reload.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v124g_backup.
#   g = {'DRY': True, 'ALLOW_SIM': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v124g"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v124g_backup"
OUT = REPO + r"\blender\tools\ck\v124g\_v124g_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp124g"; L = ST + r"\lod124g"
F = {MD + r"\DO328JET_Interior.gltf": (E + r"\DO328JET_Interior.gltf", 'da3fa7b0d4297aadf4cb7cde6f1a5ded', '13d5e3bbf02510361bbd883f31bc8888'),
     MD + r"\DO328JET_Interior.bin": (E + r"\DO328JET_Interior.bin", 'b40851b9a326f71d2b05fba93f45184a', 'b1d69c64ffa7be552cedf3612226b43f'),
     MD + r"\DO328JET_Interior_LOD01.gltf": (L + r"\DO328JET_Interior_LOD01.gltf", 'd4fa9b0bee0d086e7ef8b6c225dfd581', '88a81c8f744dc57ebbf40debbdc2d520'),
     MD + r"\DO328JET_Interior_LOD01.bin": (L + r"\DO328JET_Interior_LOD01.bin", 'b1cb35d128df9841065eeaef02d9d81a', 'e711479ffda9b48e5e3fdd902fc6b8e8'),
     MD + r"\DO328JET_Interior_LOD02.gltf": (L + r"\DO328JET_Interior_LOD02.gltf", 'c5ec1606076f572845f345d08adad183', 'b858f34aa8306b8f21eba18fd2c8dd7d'),
     MD + r"\DO328JET_Interior_LOD02.bin": (L + r"\DO328JET_Interior_LOD02.bin", 'e1aa620cd362bd8d5ee644a84cc896ff', '9f21d3566546e15244a0ffcecbea386b'),
     MD + r"\DO328JET_Interior_LOD03.gltf": (L + r"\DO328JET_Interior_LOD03.gltf", '7e44d305a6b416bb767314c12d9b72f8', '960e15c9f79d81ab9120ad279d1d2414'),
     MD + r"\DO328JET_Interior_LOD03.bin": (L + r"\DO328JET_Interior_LOD03.bin", 'f59a93e6ebc648194088f097dc67d86a', '60986f12c21a3a8fcbc06dc3800b86ba'),
     MD + r"\DO328JET_Interior_LOD04.gltf": (L + r"\DO328JET_Interior_LOD04.gltf", '8709bed814d007d90d730ce96cc48ab7', '9bd8c80e99bbab57cbdfb8a16d00f91e'),
     MD + r"\DO328JET_Interior_LOD04.bin": (L + r"\DO328JET_Interior_LOD04.bin", '8721f34cb0885001642db3122ac04b49', '6ede8acd528e90c734d70b48e190373f')}
SAME = {MD + r"\DO328JET_Exterior.gltf": '6bca1b39dc38d03d5ee2ffdbefb0b4bc', MD + r"\DO328JET_Exterior.bin": 'be7e08c1bedd57651b985afbc3d91f17',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\flight_model.cfg": '537ba2ce3ad852d818643cefb7fb63ad',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058', AC + r"\ai.cfg": '107a85923e449bcc496793f594d308d6',
        INS + r"\Systems\SystemsHost.js": 'cd38483f4ca54027a5067ec2f14da14c', INS + r"\DU\Mfd.js": '3198190acab03fd4da31b35e6023e1f2'}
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.25: ' + os.path.basename(p))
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
