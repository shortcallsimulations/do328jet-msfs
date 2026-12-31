# DO328JET v0.90b patch wrapper (the author 2026-10-20: chose "B1", then on the B1 r2 sheet "Go ahead and apply and export"): md5-checks and runs
# _v090b_build.py r2 with the v90b4 args - pfdcorner (PFD bezel corners square, nose skin bump faded at the retainer / screws / wiper),
# slip (x0.92, on the PFD bezel), trim (CKPT_Panel top-outboard corners inside the nose skin), coaming (13 mm brow), deck (fold rounded,
# weighted-normal group).  Guard CKPT_Panel['v090b'] - not idempotent (bump / offsets), a second run is skipped.  Does NOT save.
import bpy, os, hashlib
T = r"C:\dev\do328jet\blender\tools\ck\v090"
P = {'_v090b_build.py': 'd0621590486fddf002f3345964150ac9'}
ARGS_B = {"do": ["pfdcorner", "slip", "trim", "coaming", "deck"], "bump": {"A": 0.007, "R": 0.07, "z": 2.805}, "fade": {"objects": ["FUS_WinRetainer_L", "FUS_WinRetainer_R", "FUS_WinScrews_L", "FUS_WinScrews_R", "FUS_Wiper_L", "FUS_Wiper_R"], "d0": 0.003, "w": 0.012}, "trim": {"objects": ["CKPT_Panel"], "zmax": 2.87, "margin": 0.001, "near": 0.03}}
R_ = {'md5': {k: hashlib.md5(open(os.path.join(T, k), 'rb').read()).hexdigest() == m for k, m in P.items()}}
po = bpy.data.objects['CKPT_Panel']
if not all(R_['md5'].values()):
    R_['ok'] = False; R_['err'] = 'md5 mismatch'
elif po.get('v090b'):
    R_['ok'] = False; R_['err'] = 'already applied: %s' % po.get('v090b')
else:
    g = {'__name__': '__v090b__', 'ARGS': ARGS_B}
    p = os.path.join(T, '_v090b_build.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
    R_['build'] = g.get('RESULT'); R_['ok'] = bool(R_['build'] and R_['build'].get('ok'))
    if R_['ok']:
        po['v090b'] = 'v0.90b 2026-10-20 (_v090b_build r2 d0621590, args v90b4: pfdcorner slip trim coaming deck)'
RESULT = R_
