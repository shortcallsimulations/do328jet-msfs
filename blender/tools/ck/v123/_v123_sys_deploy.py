# DO328JET v1.23a deploy - cockpit-prep / test-card squawks (the author 2026-10-25):
#   'QRH says alternators "fail" before engine start however pressing them in just goes from off to on' (QRH Cockpit Preparation:
#   'Alternators ... FAIL'); 'the engine generator pushbuttons should start in the on position ... just verifying that they're on in the
#   cockpit prep' (QRH: 'Generators ... ON'); 'I believe i should be able to add some power with the gust lock engaged. Checklist doesn't
#   have removing it until before takeoff'; 'alt selector bug is covered by altitude'; 'Clean stall test put me in a deep stall and cant
#   recover' (31,041 lb: the pusher was held off by the FWC monitor until 104 KIAS / 31 deg AoA); 'when NWS HIGH is not turned on the
#   nose wheel steering is extremely sensitive it makes takeoffs and landings a bit difficult' (EFB 'Pedals 60°' gave +-60 at any speed).
#   - ElecLogic.ts: ALT_LH/RH_FAIL = selected ON && ALR open && no AC GPU (was: also needed the engine in the speed band, so a stopped
#     engine went OFF -> blank).  L/R ALT FAIL CAS cautions (CasTable i:0) now show before start too.
#   - ElecLogic.ts: GEN LH / RH pushbuttons pushed in at the host's first tick (every flight); white OFF stays lit until the GLR closes
#     at 56 % N2 (TMJ 3.3).  GEN APU / ALT / BAT untouched.
#   - FadecLogic.ts: gust lock ON holds the levers at MAX CRUISE (TLA 44 deg) instead of IDLE - TMJ 27 Flight Controls 9.3.1.1 'The
#     interlock also prevents the thrust levers from being advanced above MAX CRUISE when the locks are engaged.'
#   - SpsLogic.ts: FWC stall-warning monitor Wmax 29,542 -> 34,524 lb (328-300 MTOW, TCDS) and Table 14 CLmax x 0.88 (the sim's realised
#     CL at the pusher AoA) -> no push above ~129 KIAS clean / ~104 flaps 32 at 1 g; the monitor gates only the START of a push (a running
#     push was cut when the IAS rose in the dive).  sps_bench: 3 new checks fail on the old logic, ALL PASS on the new.
#   - NwsLogic.ts: EFB 'Pedals 60°' = the pedals act as the tiller only with NWS HIGH in, +-60 deg faded to +-10 between 12 and 30 kt
#     GS; NWS HIGH off -> +-10 deg (real pedal authority); the tiller axis needs NWS HIGH in both settings.  gear_bench +4 checks ALL PASS.
#     EFB SettingsApp text updated -> EFB\Efb.js (the v1.22 source rebuilds the deployed 23f266ee byte for byte).
#   - PfdPage.ts: the selected-altitude bug is drawn over the altitude readout box (was under it: invisible on altitude).
#   - test/bench.ts (ALT FAIL, GEN default) ALL PASSED; test/fadec_bench.ts (+3 gust checks) ALL PASS; cas / fail / spawn / apu benches
#     pass; tsc: no errors in src.  PFD preview (du_preview) before / after shots.
#   - SystemsHost.js 1c88a8dd = v1.22 aa9b78b4 + ALT expressions + GEN default + gust limit + SPS monitor + NWS (token diffs; the
#     rest minifier renames).
#   - DU\Pfd.js 34cf0d8b (the v1.22 source rebuilds the deployed ca1212f7 byte for byte).
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v123a_backup.
#   g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v123"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v123a_backup"
OUT = REPO + r"\blender\tools\ck\v123\_v123a_deploy_result%s.json" % ('_dry' if DRY else '')
F = {INS + r"\Systems\SystemsHost.js": (ST + r"\SystemsHost.js", '1c88a8dd36d41d8c199862f769352957', 'aa9b78b43645e72a64032ff2f7a87849'),
     INS + r"\EFB\Efb.js": (ST + r"\Efb.js", '61291920ae19d5dd35e92c909a7f4cbb', '23f266ee5e93507fac963c687760f417'),
     REPO + r"\gauges\ts\src\systems\NwsLogic.ts": (ST + r"\NwsLogic.ts", '08caee6ade605b80e688a283e32892a8', '13f5b506d25f99ed5a3f058f652b5774'),
     REPO + r"\gauges\ts\src\efb\apps\SettingsApp.ts": (ST + r"\SettingsApp.ts", 'c7243a0fc89c375af579892238a8e9ed', 'c40c83faf9314357d7ac5ba0f45e07fc'),
     REPO + r"\gauges\test\gear_bench.ts": (ST + r"\gear_bench.ts", 'bc57cd3577e11a5a44adae15bda0cf74', 'c918f27fbced5647a69795a2cf849d74'),
     INS + r"\DU\Pfd.js": (ST + r"\Pfd.js", '34cf0d8bdb0f8fff0eee1bd42fe662e9', 'ca1212f716a5c7935bad1b5c0b6b3a56'),
     REPO + r"\gauges\ts\src\systems\ElecLogic.ts": (ST + r"\ElecLogic.ts", '7569bd8b10ab3771f476b527869edf7b', 'bc3dc4636141b24f197bff6876f9af29'),
     REPO + r"\gauges\ts\src\systems\FadecLogic.ts": (ST + r"\FadecLogic.ts", '3f155cecdf21b0cd27da3e6628117a56', 'f17e90f5f41c64347ec8e141a6d83405'),
     REPO + r"\gauges\ts\src\systems\SpsLogic.ts": (ST + r"\SpsLogic.ts", '5d5665a04a4ef62d881451615aacdac9', '9b592f2ffd628b279a21ce9c367e514a'),
     REPO + r"\gauges\test\sps_bench.ts": (ST + r"\sps_bench.ts", 'e94ee54a941049345538f6a90ecfb3a6', '6846d721c68aa7ff809ebbe5a7e7d811'),
     REPO + r"\gauges\ts\src\du\PfdPage.ts": (ST + r"\PfdPage.ts", 'dfa22eef9a6b47e80712b557cfdcc761', 'a9d650badc1eeb62e3e142761087a737'),
     REPO + r"\gauges\test\bench.ts": (ST + r"\bench.ts", 'b0bca048b0cabf596a543cbdb0533636', 'f71ab6a44cfafa65d7ad98eeb7d656a9'),
     REPO + r"\gauges\test\fadec_bench.ts": (ST + r"\fadec_bench.ts", '6cc22fcb7c7e3eacd22a73fe986f7e0b', 'caa9a35962d748b369f90f2608391276')}
SAME = {MD + r"\DO328JET_Exterior.gltf": '0031f3a4da505eda40809e6109ac8051', MD + r"\DO328JET_Exterior.bin": '77072319f58b066bcf9666e7855cc384',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        AC + r"\aircraft.cfg": '50f5bc6d99e1d78170605d05a898f84d', AC + r"\flight_model.cfg": '1b019a339ef7261a3de6b0b680fc7431',
        AC + r"\systems.cfg": '315e647aff666d89cc9d9c20c10c2058'}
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
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.22: ' + os.path.basename(p))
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
