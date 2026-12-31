# DO328JET v1.23b deploy - interior / exterior model + GS fix (the author 2026-10-25: "Parked and engines are off the sim is yours and you can
#   deploy the fixes we talked about"; exit trims: "You can include and deploy"; ILS: "Loc intercept was good and glideslope 'captured' but
#   never tracked. Even with hand flying the flight directors seemed confused").
#   - Interior (main bb4693ed -> 7e8873e1, export _export_v123): lit layers measured against their twins' real surfaces (_v123_lit.py v2:
#     SOV LegV / LegH_Lit / LegV_Lit +0.5 / +1.0 / +1.5 mm, fire faces + console lights -0.1 / -0.15 -> +0.5 mm, 26 legend shells
#     0.3-0.42 mm towards the eyes), pedestal TQ hump trimmed under the hatches (_v123_ped.py, 48 faces), gust-lock T-bar ON -5.5 deg (the
#     MAX CRUISE stop), standby ADI flag stowed 45 deg.  Per-primitive diff vs the deployed d11ad474: only those objects (+ merged-batch
#     regrouping; per-material triangle sets: PedBody -102 tris at STA 3.40-3.44, one LTX_CAP shell 0.5 mm).
#   - Interior LOD01-04 rebuilt (cloud run123.sh: exp123 + the deployed exterior as occluder, tex113, xml_vis_emis_v117) - tris 187,593 /
#     32,766 / 7,868 / 3,234 (v1.18: 187,612 / 32,760 / 7,867 / 3,233); previews identical.
#   - Exterior (export _export_v123 re-run as v123b with tools\ext5\texsets_draft.json: HATCH_TypeIII_L_Trim, HATCH_TypeIII_R_Trim,
#     DOOR_Service_R_Lining left the FUSELAGE texture set - their cabin side drew the exterior FUS albedo + AO, the TEST GRID livery showed
#     its grid / tags there): post-fixed boot -> skin_bind -> glass (device run).  Diff vs the deployed 0031f3a4: only the nodes
#     HATCH_TypeIII_L / _R and DOOR_Service_R (materials M_CabLiner / HandleRed / GripDark / PlacardWhite / BlackPlastic / Chrome /
#     CkPlacard / CkUnit instead of M_TEX_FUSELAGE); every other node's geometry identical.  (The plain v123 export, post-fixed,
#     reproduced 0031f3a4 / 77072319 content exactly - only the node order differed.)
#   - SystemsHost.js 26f3a97f = v1.23a 1c88a8dd (rebuilt byte for byte) + ApLogic v1.23c: under our GS the sim's VS mode watches altitude
#     slot 2 parked at 50,000 ft (KMYR ILS 36: GS captured 50 ft above the 2,000 ft preselect, the sim's VS mode captured the preselect by
#     itself - ALT hold for 31 s under a GS FMA, the FD on that ALT hold).  ils_bench +6 checks (4 fail on v1.23a, reproducing the
#     flight: 211 re-captures, stuck 1,877 ft up) ALL PASS; ap_bench all passed; tsc: no errors in src.
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v123b_backup.
#   g = {'DRY': True, 'ALLOW_SIM': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v123"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v123b_backup"
OUT = REPO + r"\blender\tools\ck\v123\_v123b_deploy_result%s.json" % ('_dry' if DRY else '')
B = ST + r"\v123b"
F = {MD + r"\DO328JET_Interior.gltf": (ST + r"\exp123\DO328JET_Interior.gltf", '7a98fb92a3e3c5df4b817f765f6d0ce0', 'd11ad4748872ee692a7bd9402a8d4f9d'),
     MD + r"\DO328JET_Interior.bin": (ST + r"\exp123\DO328JET_Interior.bin", 'e48e7805d0a8b773928bf42c076c36c2', 'e487f17d40d4b9ce21fff6b250460bab'),
     MD + r"\DO328JET_Interior_LOD01.gltf": (B + r"\DO328JET_Interior_LOD01.gltf", '0c08cc074243a2878c85a3fbd5814d62', 'e3265906bb13649bb30676facc2c4a1d'),
     MD + r"\DO328JET_Interior_LOD01.bin": (B + r"\DO328JET_Interior_LOD01.bin", '7edaee8daf6c8e0cbd663d96d7056955', '2f72693219265f0f93caef8c6c9905d1'),
     MD + r"\DO328JET_Interior_LOD02.gltf": (B + r"\DO328JET_Interior_LOD02.gltf", 'bf9a6cecd566b3dce71a1942df2fbcd9', '467226a0133e32cddd1e707e207ce81f'),
     MD + r"\DO328JET_Interior_LOD02.bin": (B + r"\DO328JET_Interior_LOD02.bin", '84629963a12f6c9f5a714af8beafb935', '4ebd33ae00eff064c249fb11b8299070'),
     MD + r"\DO328JET_Interior_LOD03.gltf": (B + r"\DO328JET_Interior_LOD03.gltf", '3b50e82e982693d141d43c3296534edb', '9efe6cb70b66a55f03bae93d34a52614'),
     MD + r"\DO328JET_Interior_LOD03.bin": (B + r"\DO328JET_Interior_LOD03.bin", '999cd4a86df4eab96a7a14b888b265b7', 'bc69e84f4441406638226a9ac56b2092'),
     MD + r"\DO328JET_Interior_LOD04.gltf": (B + r"\DO328JET_Interior_LOD04.gltf", 'bac0b59654a131c0413e261a5b975cc8', 'a9f0e6523d35bccc8b034401a1294bd2'),
     MD + r"\DO328JET_Interior_LOD04.bin": (B + r"\DO328JET_Interior_LOD04.bin", '6bc1162187772ae480c6a22ff50b3a97', 'd5cb0f587934389a7b83578087cb66d8'),
     MD + r"\DO328JET_Exterior.gltf": (ST + r"\v123b_dev\g\DO328JET_Exterior.gltf", '6bca1b39dc38d03d5ee2ffdbefb0b4bc', '0031f3a4da505eda40809e6109ac8051'),
     MD + r"\DO328JET_Exterior.bin": (ST + r"\v123b_dev\s\DO328JET_Exterior.bin", 'be7e08c1bedd57651b985afbc3d91f17', '77072319f58b066bcf9666e7855cc384'),
     INS + r"\Systems\SystemsHost.js": (B + r"\SystemsHost.js", '26f3a97f5a577b597603017def96a779', '1c88a8dd36d41d8c199862f769352957'),
     REPO + r"\gauges\ts\src\systems\ApLogic.ts": (B + r"\ApLogic.ts", '8caa4b1d746d7612ca49b58b1e94caa3', '3f68e3bf2cee214dbb8bc15cc77dbc83'),
     REPO + r"\gauges\test\ils_bench.ts": (B + r"\ils_bench.ts", 'b452d440e7ba73bbd564095a9c99c5b3', '913dbfa1f0c343c6e3fc5ecc7a66eb93')}
SAME = {MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\flight_model.cfg": '1b019a339ef7261a3de6b0b680fc7431',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058', INS + r"\EFB\Efb.js": '61291920ae19d5dd35e92c909a7f4cbb',
        INS + r"\DU\Pfd.js": '34cf0d8bdb0f8fff0eee1bd42fe662e9'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
# ALLOW_SIM: the author builds in his running DevMode session (Project Editor > Build All) - the sim reads Packages, not PackageSources
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl and not globals().get('ALLOW_SIM'): bad.append('the sim is running (set ALLOW_SIM to build in DevMode)')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.23a: ' + os.path.basename(p))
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
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
