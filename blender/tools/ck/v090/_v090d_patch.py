# DO328JET v0.90d patch wrapper (the author 2026-10-20 on the batch D sheets: "Will need some more work but for now deploy both"): md5-checks
# and runs _v090d_build.py - floor2 (flat floor, NLG hump box aft part gone, bay roof under the floor, pedestal to the floor, toe board,
# floor slab cut at the toe board), endpiece (window-frame end piece ends at the turn coordinator's outboard edge), dzus2 (notched Dzus on
# the CDU rail, SELECT + BLANK_C), pedals (N821MW: pads +0.12 m, 3.3 cm closer, housing raised).  Live checks off (no NLG posing).
# Guard CKPT_Floor['v090d'] / CKPT_FootwellFwd - not idempotent, a second run is skipped.  Does NOT save.
import bpy, os, hashlib
T = r"C:\dev\do328jet\blender\tools\ck\v090"
P = {'_v090d_build.py': '56fba57224eab66637787c6b780ba199'}
R_ = {'md5': {k: hashlib.md5(open(os.path.join(T, k), 'rb').read()).hexdigest() == m for k, m in P.items()}}
fo = bpy.data.objects['CKPT_Floor']
if not all(R_['md5'].values()):
    R_['ok'] = False; R_['err'] = 'md5 mismatch'
elif fo.get('v090d') or bpy.data.objects.get('CKPT_FootwellFwd') or bpy.data.objects.get('CKPT_PedalCover_L'):
    R_['ok'] = False; R_['err'] = 'already applied: %s' % fo.get('v090d')
else:
    g = {'__name__': '__v090d__', 'ARGS': {'check': False, 'check_gear': False}}
    p = os.path.join(T, '_v090d_build.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    R_['build'] = g.get('RESULT'); R_['ok'] = bool(R_['build'] and R_['build'].get('ok'))
    if R_['ok']:
        fo['v090d'] = 'v0.90d 2026-10-20 (_v090d_build 56fba572: floor2 endpiece dzus2 pedals)'
RESULT = R_
