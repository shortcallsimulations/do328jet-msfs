# DO328JET v0.89 combined patch (the author 2026-10-20): standby instruments stby3 r2 ("1. Black"), switch-light bezels option A on the main
# panel + glareshield + panel-blue blank covers (pb3), landing-gear panel r2 (gp6).  Guarded: CKPT_StbyADI['stby3'], <switch-light>['pb3'],
# CKPT_GearPanel['gp6'].  Used by the background check render and by the live apply (_v089_apply.py).  Does NOT save.
import bpy, os, hashlib
T = r"C:\dev\do328jet\blender\tools\ck"
P = {'stby3': (T+r"\stby3\_stby3_build5.py", 'ab61d3000996cd780b753e43390e8f85'),
     'pb3': (T+r"\gearpb\_pb3_build.py", '221575eba1a01ca8d40f707d522496b3'),
     'gp6': (T+r"\gearpb\_gp6_build.py", '222d5e1f381b09b86ba9062c18480003')}
R_ = {'md5': {}}
for k, (p, m) in P.items():
    R_['md5'][k] = hashlib.md5(open(p, 'rb').read()).hexdigest() == m
def run(k, args):
    g = {'__name__': '__v089_%s__' % k, 'ARGS': args}; p = P[k][0]
    exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g); return g.get('RESULT')
if all(R_['md5'].values()):
    adi = bpy.data.objects['CKPT_StbyADI']
    if adi.get('stby3'): R_['stby3'] = 'skipped: %s' % adi.get('stby3')
    else:
        R_['stby3'] = run('stby3', {}); adi['stby3'] = 'v0.89 2026-10-20 (_stby3_build5 ab61d300)'
    R_['pb3'] = run('pb3', {'mode': 'thin21'})
    gpo = bpy.data.objects['CKPT_GearPanel']
    if gpo.get('gp6'): R_['gp6'] = 'skipped: %s' % gpo.get('gp6')
    else:
        R_['gp6'] = run('gp6', {}); gpo['gp6'] = 'v0.89 2026-10-20 (_gp6_build 222d5e1f)'
    R_['ok'] = bool(R_['stby3'] and R_['pb3'] and R_['pb3'].get('ok') and R_['gp6'])
else:
    R_['ok'] = False; R_['err'] = 'md5 mismatch'
RESULT = R_
