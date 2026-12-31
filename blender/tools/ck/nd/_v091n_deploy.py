# DO328JET v0.91n deploy - night cockpit brightness (the author, 10-20 LGA-CAE at FL340: "very bright at night"; 10-21: "Night fix although I
# won't be able to test right away"):
#   (1) the simulator's minimal cockpit fill (systems.cfg lightdef.23, Type 13 Ambient) on potentiometer 30, driven by LightLogic from the
#       new EFB option Settings > Aircraft > Night cockpit fill (Off / Low 25 / Medium 50 / Sim 100; default Low; kept in DataStorage);
#   (2) the forward pair of cabin omni lights (lightdef.24 STA 6.0 -> 6.5, lightdef.25 STA 8.0) on potentiometer 29 = cabin level x 0.40
#       with the flight compartment door closed .. x 0.75 open (sim lights shine through the partition); the aft three stay on 28.
#   -> SystemsHost.js, Efb.js, systems.cfg ([LIGHTS] lines 23-25 + header comment only) + the repo sources (LightLogic, LVars, SettingsApp,
#      ltg_bench, cfg/positions.py).  ltg_bench 22 checks ALL PASS; wiper / cabin / fcd / bench / v3 / spawn / ap / ils benches pass;
#      tsc 0 errors in src; unchanged sources rebuild the deployed SystemsHost.js 533d97d8 / Efb.js 52256507 exactly.
# Inputs: C:\dev\do328jet\_stage\v091n (copied from the cloud rel_v091n, md5-checked here).  BASE: md5 every replaced file must have now -
# any drift and NOTHING is written.  DRY = True (default): verify only.  Backups -> blender\_deploy_v091n_backup.
# Deploy ONLY on the author's literal 'deploy'.  Needs Build All + a full sim restart (systems.cfg + gauges).
import os, shutil, hashlib, json
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v091n"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"
REPO = r"C:\dev\do328jet"
BK = r"C:\dev\do328jet\blender\_deploy_v091n_backup"
OUT = r"C:\dev\do328jet\_stage\v091n_deploy_result.json"
F = {  # stage path: (md5 new, destination, md5 base)
    r"js\SystemsHost.js": ("16c692a63e2809e52c8fe88ce0f92fab", INS + r"\Systems\SystemsHost.js", "533d97d868c955702e0779c3fa98674d"),
    r"js\Efb.js": ("03b845336edc63db7b4d47fca0fc5735", INS + r"\EFB\Efb.js", "522565071b263d2f9cd06c7a9c77007c"),
    r"cfg\systems.cfg": ("42eedd8468c23822befde5f9a5e64597", AC + r"\systems.cfg", "10722ee547b6873ab63d40398a5e172d"),
    r"repo\LightLogic.ts": ("e7c35534cc786a03d72df9969f39dd5f", REPO + r"\gauges\ts\src\systems\LightLogic.ts", "59275199bd57567d6d8429bc8347ede4"),
    r"repo\LVars.ts": ("47b5f0bd7a2bee141041994aa2246c86", REPO + r"\gauges\ts\src\shared\LVars.ts", "234bdc03c5081711325c8ccec27f7cfd"),
    r"repo\SettingsApp.ts": ("43f410804891edcdeaf0646a13986306", REPO + r"\gauges\ts\src\efb\apps\SettingsApp.ts", "cf89c454b766d0e11ac69e79be605fbe"),
    r"repo\ltg_bench.ts": ("9ce510007d2963067cae8b6104da924e", REPO + r"\gauges\test\ltg_bench.ts", "8f837084eaed13635a96d9f8f418b609"),
    r"repo\positions.py": ("b13681326409fe020006ba8b933786c1", REPO + r"\cfg\positions.py", "979a2fa200c9a5f31a9f8ed5da0a8996"),
}
def md5f(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
R = {'dry': DRY, 'stage': {}, 'base': {}}
bad = []
for s, (mn, d, mb) in F.items():
    sp = os.path.join(ST, s); h = md5f(sp) if os.path.exists(sp) else None; R['stage'][s] = h == mn
    if h != mn: bad.append('stage ' + s)
    hb = md5f(d) if os.path.exists(d) else None; R['base'][s] = hb == mb
    if hb != mb: bad.append('base %s (%s)' % (s, (hb or 'missing')[:8]))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for s, (mn, d, mb) in F.items():
        b = os.path.join(BK, s.replace('\\', '_')); shutil.copy2(d, b); R['backup'].append((s, md5f(b)[:8]))
    R['post'] = []
    for s, (mn, d, mb) in F.items():
        shutil.copy2(os.path.join(ST, s), d); R['post'].append((s, md5f(d) == mn))
    R['ok'] = all(x[1] for x in R['post'])
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
