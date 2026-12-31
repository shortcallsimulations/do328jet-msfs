# v1.81: same chain on the boot-r2 export (_v181_chain.bat -> _stage\v181x\E0).
# DO328JET v1.79 exterior TEST chain: re-applies the deployed exterior test patches (v1.74 glass ice I1 + boot frost I2, v1.76 unprotected
# leading-edge ice / softer glass ice / clear cabin windows + haze r2 helpers I3 / I3H2, v1.77 inlet-lip ice I4 / I4H2, v1.79 G1 = no SSR on
# the inside glass) to the NEW LOD00 export E0 (_v179_chain.bat: main 14898e38 = rail r2, door-jamb trim, de-ice boot roots).
# The original build scripts are run unchanged except for their input / output folders and the input md5s (substituted below, each
# substitution must match exactly once); every script keeps its own checks.  v1.76's unprotected-ice gaps are re-measured on the new boots.
# Copies of the substituted scripts -> _stage\v179x\scripts.  Run in the GUI Blender (numpy):  g = {}; exec(open(p).read(), g); g['RESULT']
import os, json, hashlib
X = r"C:\dev\do328jet\_stage\v181x"; SD = os.path.join(X, 'scripts'); os.makedirs(SD, exist_ok=True)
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
