# DO328JET v0.90c patch wrapper (the author 2026-10-20 on the batch C sheets: "All of it is good"): md5-checks and runs _v090c_build.py with
# its defaults - floor (one level, forward floor -115 mm, pedals with it), ldgemg (stowed -39.8 deg), dzus (SELECT / BLANK_C studs like
# the audio panels), hump (body + rim on a smooth line, quadrant hump shell), rivets (5 per side above the audio panels), slip (32 mm
# inboard), mic (painted U outline, no hood, taller lamp lens), sel (knob columns +-40.4 mm, side labels 2 mm in), txt (audio legends
# +15 % wider).  Guard CKPT_Pedestal['v090c'] - not idempotent, a second run is skipped.  Does NOT save.
import bpy, os, hashlib
T = r"C:\dev\do328jet\blender\tools\ck\v090"
P = {'_v090c_build.py': '244296b5011413671b93c1a588fc996e'}
R_ = {'md5': {k: hashlib.md5(open(os.path.join(T, k), 'rb').read()).hexdigest() == m for k, m in P.items()}}
po = bpy.data.objects['CKPT_Pedestal']
if not all(R_['md5'].values()):
    R_['ok'] = False; R_['err'] = 'md5 mismatch'
elif po.get('v090c') or bpy.data.objects.get('CKPT_PED_TQHump') or bpy.data.objects.get('CKPT_PED_TopRivets'):
    R_['ok'] = False; R_['err'] = 'already applied: %s' % po.get('v090c')
else:
    g = {'__name__': '__v090c__', 'ARGS': {}}
    p = os.path.join(T, '_v090c_build.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    R_['build'] = g.get('RESULT'); R_['ok'] = bool(R_['build'] and R_['build'].get('ok'))
    if R_['ok']:
        po['v090c'] = 'v0.90c 2026-10-20 (_v090c_build 244296b5: floor ldgemg dzus hump rivets slip mic sel txt)'
RESULT = R_
