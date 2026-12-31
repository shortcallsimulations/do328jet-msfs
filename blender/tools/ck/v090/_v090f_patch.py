# DO328JET v0.90f patch wrapper - rudder pedal redo (the author on the batch F r2 sheets: "Deploy and I'll run a sim check"): md5-checks and runs
# _v090f_build.py (r2) with do=['pedals', 'toe'], checks off (done in the f2 review render on the same base file 559763ea):
#   pads down onto flat 27 mm skid plates (pivot STA 2.975 WL 2.1015), plates (old channel objects), ONE symmetric smooth housing between the
#   pads (CKPT_PedalBox_L/R), crank + PEDAL ADJ. placard centred on its aft face, v0.90d cover plates CKPT_PedalCover_L/R deleted, toe board
#   CKPT_FootwellFwd -> M_CkLiner.  Guard CKPT_PedalBox_L['v090f'].  Does NOT save.
import bpy, os, hashlib
T = r"C:\dev\do328jet\blender\tools\ck\v090"
P = {'_v090f_build.py': '34fde5d173a0c67775f78f8169f527e2'}
R_ = {'md5': {k: hashlib.md5(open(os.path.join(T, k), 'rb').read()).hexdigest() == m for k, m in P.items()}}
hb = bpy.data.objects['CKPT_PedalBox_L']
if not all(R_['md5'].values()):
    R_['ok'] = False; R_['err'] = 'md5 mismatch'
elif hb.get('v090f'):
    R_['ok'] = False; R_['err'] = 'already applied: %s' % hb.get('v090f')
else:
    g = {'__name__': '__v090f__', 'ARGS': {'do': ['pedals', 'toe'], 'check': False, 'check_gear': False}}
    p = os.path.join(T, '_v090f_build.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    R_['build'] = g.get('RESULT'); R_['ok'] = bool(R_['build'] and R_['build'].get('ok') and R_['build'].get('do') == ['pedals', 'toe'])
    if R_['ok']:
        bpy.data.objects['CKPT_PedalBox_L']['v090f'] = 'v0.90f 2026-10-20 (_v090f_build 34fde5d1 r2: pedals + toe)'
RESULT = R_
