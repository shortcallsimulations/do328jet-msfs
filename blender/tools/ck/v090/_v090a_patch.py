# DO328JET v0.90a patch wrapper (the author 2026-10-20 on the batch-A sheets: "Go for it"): md5-checks and runs _v090a_build.py (all sections:
# knob gear gscncl lc60 cdh mic airflow soffit fgp reveal; gear via _gp7_build.py).  Guard CKPT_GearPanel['v090a'] - most sections are
# NOT idempotent (offsets / insets), so a second run is skipped.  Does NOT save.
import bpy, os, hashlib
T = r"C:\dev\do328jet\blender\tools\ck\v090"
P = {'_v090a_build.py': '45ba0513ecc9e26695492f65f596f5f5', '_gp7_build.py': 'b0a1997a3001507eb972c22c0359c82a'}
R_ = {'md5': {k: hashlib.md5(open(os.path.join(T, k), 'rb').read()).hexdigest() == m for k, m in P.items()}}
gpo = bpy.data.objects['CKPT_GearPanel']
if not all(R_['md5'].values()):
    R_['ok'] = False; R_['err'] = 'md5 mismatch'
elif gpo.get('v090a'):
    R_['ok'] = False; R_['err'] = 'already applied: %s' % gpo.get('v090a')
else:
    g = {'__name__': '__v090a__', 'ARGS': {}}
    p = os.path.join(T, '_v090a_build.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    R_['build'] = g.get('RESULT'); R_['ok'] = bool(R_['build'] and R_['build'].get('ok'))
    if R_['ok']:
        gpo['v090a'] = 'v0.90a 2026-10-20 (_v090a_build 45ba0513, _gp7_build b0a1997a)'; gpo['gp7'] = 'v0.90a 2026-10-20 (_gp7_build b0a1997a)'
        bpy.data.objects['CKPT_StbyADI']['v090a_knob'] = 'PULL TO CAGE cap 1.8 mm (v0.90a)'
RESULT = R_
