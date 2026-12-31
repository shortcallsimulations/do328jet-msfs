# door r8c DEPLOY (the author 2026-11-29 "you can deploy now": two-pivot main-door hinge + grey entry floor): same chain on the export of the r8c candidate fe19aa30 (= the main after the swap) (_r8c_export.bat -> _stage\r8c\x\E0).
# v1.99R2 candidate (2026-11-24, the author "You can start 1 2 and 3 now": fin top -0.14 m, gear-bay split, exporter P5 normals): same chain on the export of
# D:\do328_work\fintop\ftb_r1.blend with _stage\ftb\exp\msfs_export_p5.py (_ftb_export.bat -> _stage\ftb\x\E0); r2: ftb_r2.blend (_ftb2_export.bat -> _stage\ftb\x2\E0); r3: ftby_r3.blend (_r3_all.bat -> _stage\ftb\x3\E0); r4: ftby_r4.blend (_r4_all.bat -> _stage\ftb\x4\E0); r5: ftby_r5.blend (_r5_all.bat -> _stage\ftb\x5\E0).
# v1.99Q (the author 2026-11-24 "go for it": gear-door rib): same chain on the export of the candidate gd_r1.blend (_gdq_export.bat -> _stage\gdq\x\E0).
# v1.99MH DEPLOY (the author 2026-11-24 "Deploy great job": mesh-health P1-P4): same chain on the export of the swapped main 70208994 (_mhd_export.bat -> _stage\mhd\x\E0).
# mesh-health P1-P4 TEST chain (2026-11-24): the v1.99GT chain on the test export of mh_p1234.blend (_mh_export.bat -> _stage\mh\x\E0).
# v1.99GT DEPLOY (the author 2026-11-24 "Looks great deploy all": ground equipment texture set GSE + ASU hose winding + stair cap UVs): same chain on the export of the swapped main 01d68932 (_gt_export.bat -> _stage\gt\x\E0).
# door r7 DEPLOY (the author 2026-11-23 "You can deploy": main door / airstairs re-hinge): same chain on the export of the swapped main 94076bdb (_dr7_export.bat -> _stage\dr7\x\E0).
# v1.99GH DEPLOY (the author 2026-11-21 "Deploy": HP air-start cart + HP door): same chain on the export of the swapped main (_gh_export.bat -> _stage\gh\x\E0).
# v1.99G DEPLOY (the author 2026-11-21 "Deploy and you can change it": GPU + A/C cart, LP cover own node): same chain on the export of the swapped
# main 5e53133d (_gse_export.bat -> _stage\gse\x\E0).
# cabin B3 DEPLOY (2026-11-20, the author "You can deploy": LH exit cabin panel + exit-zone panels): same chain on the export of the swapped main
# (_cabb3_export.bat -> _stage\cabb3\x\E0).
# v1.99b candidate (RH drain blade samples its own cowl door): same chain on the TEST export of the v1.99b main candidate (_v199b_export.bat -> _stage\v199b\x\E0).
# v1.99 candidate (drain tube / blade + outboard pylon vent / ground symbol): same chain on the TEST export of the v1.99 main candidate (_v199_export.bat -> _stage\v199\x\E0).
# v1.98 candidate (pylon oval panels rebuilt + maps r7): same chain on the TEST export of the v1.98 main candidate (_v198_export.bat -> _stage\v198\x\E0).
# v1.97 candidate (door rails swap fix + pylon side panels r6c): same chain on the TEST export of the v1.97 main candidate
# (_v197_export.bat -> _stage\v197\x\E0).
# v1.96 DEPLOY (the author 2026-11-19 "Deploy": main door side-jamb lining + bumper pads r2d): same chain on the export of the swapped main
# (_v196_export.bat -> _stage\v196\x\E0).
# v1.95 DEPLOY (the author 2026-11-19 "Fantastic. Deploy": wing underside r5 - lower-skin fittings + pylon drain masts, new WNG / NAC maps): same
# chain on the export of the swapped main 8b1a5dab (_v195_export.bat -> _stage\v195\x\E0); run by the export bat in a background factory Blender.
# v1.92 DEPLOY (the author 2026-11-18 "Deploy all": chrono r2 + wing boot r1d + cargo door gap r1b): same chain on the export of the swapped
# main (_v192_export.bat -> _stage\v192\x\E0); run by the export bat in a background factory Blender.
# v1.91d DEPLOY (dorsal fin C5): same chain on the export of the swapped main (_v191d_export.bat -> _stage\v191d\x\E0).
# v1.91s DEPLOY (main-door sill r4: FUS_DoorSillMain_L + floor / liner pulled in): same chain on the export of the swapped main
# (_v191s_export.bat -> _stage\v191s\x\E0).
# v1.87 DEPLOY (door round: FASTEN SEAT BELT r3 + flip step r4c): same chain on the export of the swapped main (_v187_export.bat -> _stage\v187\x\E0).
# v1.86 DEPLOY (r3 rails): same chain on the export of the swapped main (_dr_export3.bat -> _stage\v186d\x3\E0).
# v1.86 door-area candidate: the v1.81 chain unchanged on the test export of dr_r1.blend (_dr_export.bat -> _stage\v186d\x\E0).
# v1.81: same chain on the boot-r2 export (_v181_chain.bat -> _stage\v181x\E0).
# DO328JET v1.79 exterior TEST chain: re-applies the deployed exterior test patches (v1.74 glass ice I1 + boot frost I2, v1.76 unprotected
# leading-edge ice / softer glass ice / clear cabin windows + haze r2 helpers I3 / I3H2, v1.77 inlet-lip ice I4 / I4H2, v1.79 G1 = no SSR on
# the inside glass) to the NEW LOD00 export E0 (_v179_chain.bat: main 14898e38 = rail r2, door-jamb trim, de-ice boot roots).
# The original build scripts are run unchanged except for their input / output folders and the input md5s (substituted below, each
# substitution must match exactly once); every script keeps its own checks.  v1.76's unprotected-ice gaps are re-measured on the new boots.
# Copies of the substituted scripts -> _stage\v179x\scripts.  Run in the GUI Blender (numpy):  g = {}; exec(open(p).read(), g); g['RESULT']
import os, json, hashlib
X = r"C:\dev\do328jet\_stage\r8c\x"; SD = os.path.join(X, 'scripts'); os.makedirs(SD, exist_ok=True)
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
def pair(d): return md5(os.path.join(d, 'DO328JET_Exterior.gltf')), md5(os.path.join(d, 'DO328JET_Exterior.bin'))
REP = {'steps': {}}
def run(src, subs, tag):
    s = open(src, encoding='utf-8').read()
    for a, b in subs:
        if s.count(a) != 1: raise RuntimeError('%s: substitution target found %d times: %s' % (tag, s.count(a), a[:120]))
        s = s.replace(a, b)
    open(os.path.join(SD, tag + '.py'), 'w', encoding='utf-8').write(s)
    g = {'__name__': 'v179_' + tag}; exec(compile(s, tag + '.py', 'exec'), g); return g.get('RESULT')
OLD = r"C:\dev\do328jet\_stage"
e0g, e0b = pair(os.path.join(X, 'E0')); REP['E0'] = (e0g, e0b)
# 1. glass ice I1
r = run(OLD + r"\v174_ice\ice_glass_build.py",
        [('MD = r"C:\\dev\\msfs\\DO328-Jet\\PackageSources\\SimObjects\\Airplanes\\Dornier328Jet\\model"', 'MD = r"%s\\E0"' % X),
         ('ST = r"C:\\dev\\do328jet\\_stage\\v174_ice\\I1"', 'ST = r"%s\\I1"' % X),
         ("SRC = {'gltf': 'c28b3fc07c728e4dde9bf7014c5efc41', 'bin': 'efeee2223833931b5b8a704948920777'}", "SRC = {'gltf': '%s', 'bin': '%s'}" % (e0g, e0b))], 'I1_ice_glass_build')
i1g, i1b = pair(os.path.join(X, 'I1')); REP['steps']['I1'] = (i1g[:8], i1b[:8])
# 2. boot frost I2
r = run(OLD + r"\v174_ice\ice_frost_build.py",
        [('S1 = r"C:\\dev\\do328jet\\_stage\\v174_ice\\I1"; ST = r"C:\\dev\\do328jet\\_stage\\v174_ice\\I2"', 'S1 = r"%s\\I1"; ST = r"%s\\I2"' % (X, X)),
         ("SRC = {'gltf': '5fcea37cdd2c01d662897ac38187a3be', 'bin': '8b2f845ca543966992ae026304a8bac0'}", "SRC = {'gltf': '%s', 'bin': '%s'}" % (i1g, i1b))], 'I2_ice_frost_build')
i2g, i2b = pair(os.path.join(X, 'I2')); REP['steps']['I2'] = (i2g[:8], i2b[:8])
# 3. v1.76: unprotected LE ice, glass, cabin windows, haze r2 helpers -> I3 / I3H2 + Exterior.xml r2
r = run(OLD + r"\v176_test\v176_ice_build.py",
        [('S1 = r"C:\\dev\\do328jet\\_stage\\v174_ice\\I2"; ST = r"C:\\dev\\do328jet\\_stage\\v176_test"', 'S1 = r"%s\\I2"; ST = r"%s"' % (X, X)),
         ("SRC = {'gltf': 'f6e98c1b747a35d2d9115c9de06f52a7', 'bin': '6ad59cc2f3a8c3370f09c2893fad2b1e'}", "SRC = {'gltf': '%s', 'bin': '%s'}" % (i2g, i2b))], 'I3_v176_ice_build')
REP['steps']['I3'] = {k: v[:8] for k, v in r['md5'].items()}; REP['gaps'] = r.get('gaps')
i3g = md5(os.path.join(X, 'I3', 'DO328JET_Exterior.gltf')); i3h = md5(os.path.join(X, 'I3H2', 'DO328JET_Exterior.gltf')); i3b = md5(os.path.join(X, 'I3', 'DO328JET_Exterior.bin'))
# 4. v1.77 inlet-lip ice -> I4 / I4H2
r = run(OLD + r"\v177_inlet\v177_inlet_build.py",
        [('S3 = r"C:\\dev\\do328jet\\_stage\\v176_test"; ST = r"C:\\dev\\do328jet\\_stage\\v177_inlet"', 'S3 = r"%s"; ST = r"%s"' % (X, X)),
         ("SRC = {'I3': '9056d40ae661fcdc22c1f653ed59aa2f', 'I3H2': '3bcb3e9bf474c129c22a39a8a1799553', 'bin': '61f3da44ad2f8ae5c75468f3302328da'}",
          "SRC = {'I3': '%s', 'I3H2': '%s', 'bin': '%s'}" % (i3g, i3h, i3b))], 'I4_v177_inlet_build')
REP['steps']['I4'] = {k: v[:8] for k, v in r['md5'].items()}
# 5. G1: ssrAttenuation 0 on the three inside-glass materials (as the deployed v1.79 G1; transform verified on CUR -> c691f75a)
def g1(raw):
    j = json.loads(raw); n = 0
    for m in j['materials']:
        if m.get('name') in ('MX_M_WSIn_L_SS', 'MX_M_WSIn_R_SS', 'MX_M_GlassIn_SS'):
            m['extensions']['ASOBO_material_windshield_v3']['ssrAttenuation'] = 0; n += 1
    assert n == 3, n
    return json.dumps(j, separators=(',', ':')).encode('utf-8')
REP['g1_transform_ok'] = hashlib.md5(g1(open(OLD + r"\v179_glass\CUR\DO328JET_Exterior.gltf", 'rb').read())).hexdigest() == 'c691f75a35a6f8899e078c3d0e5d88b7'
os.makedirs(os.path.join(X, 'G1'), exist_ok=True)
out = g1(open(os.path.join(X, 'I4H2', 'DO328JET_Exterior.gltf'), 'rb').read()); open(os.path.join(X, 'G1', 'DO328JET_Exterior.gltf'), 'wb').write(out)
REP['steps']['G1'] = hashlib.md5(out).hexdigest()
REP['bin'] = md5(os.path.join(X, 'I4', 'DO328JET_Exterior.bin')); REP['xml'] = md5(os.path.join(X, 'DO328JET_Exterior.xml'))
json.dump(REP, open(os.path.join(X, '_v181_ext_chain_result.json'), 'w'), indent=1)
RESULT = REP
