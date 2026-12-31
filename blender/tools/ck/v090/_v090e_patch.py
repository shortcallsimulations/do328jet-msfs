# DO328JET v0.90e patch wrapper - column BOOT ONLY (the author 2026-10-20 on the batch E sheets: "You can deploy the yoke boot but the rudder
# pedals will need a redo"): md5-checks and runs _v090e_build.py with do=['boot'] - CKPT_ColumnBoot_L/R -> 28 mm rubber collar round the
# column foot (photos show no tall boot).  Footwell / pedals sections NOT run.  Guard CKPT_ColumnBoot_L['v090e'].  Does NOT save.
import bpy, os, hashlib
T = r"C:\dev\do328jet\blender\tools\ck\v090"
P = {'_v090e_build.py': 'c43fd4744f44fd0895ed110f8a7a2f38'}
R_ = {'md5': {k: hashlib.md5(open(os.path.join(T, k), 'rb').read()).hexdigest() == m for k, m in P.items()}}
bo = bpy.data.objects['CKPT_ColumnBoot_L']
if not all(R_['md5'].values()):
    R_['ok'] = False; R_['err'] = 'md5 mismatch'
elif bo.get('v090e'):
    R_['ok'] = False; R_['err'] = 'already applied: %s' % bo.get('v090e')
else:
    g = {'__name__': '__v090e__', 'ARGS': {'do': ['boot'], 'check': False, 'check_gear': False}}
    p = os.path.join(T, '_v090e_build.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    R_['build'] = g.get('RESULT'); R_['ok'] = bool(R_['build'] and R_['build'].get('ok') and R_['build'].get('do') == ['boot'])
    if R_['ok']:
        bo['v090e'] = 'v0.90e 2026-10-20 (_v090e_build c43fd474: boot only)'
RESULT = R_
