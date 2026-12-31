# DO328JET v0.85 apply (the author 2026-10-19 on the r2 Dzus sheet: 'Perfect! Deploy'): runs the approved pedestal Dzus turn (fore-aft,
# _v085p_dzus_lib.py, TGT world Y) in the LIVE session from a timer, without a save (saved separately, after a backup); re-measures;
# guard CKPT_PED_TRIM['v085_dzus_aligned']; result -> _v085_apply_result.json.  No os.remove / no sleeps.
import bpy, json, os, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\v085p"
OUTJ = os.path.join(T, '_v085_apply_result.json')
def _run():
    R = {'t0': time.time()}
    try:
        o = bpy.data.objects.get('CKPT_PED_TRIM')
        if o is None: R['err'] = 'CKPT_PED_TRIM missing'
        elif o.get('v085_dzus_aligned'): R['skipped'] = 'already applied'
        else:
            G = {}; exec(compile(open(os.path.join(T, '_v085p_dzus_lib.py'), encoding='utf-8').read(), '_v085p_dzus_lib.py', 'exec'), G)
            L = G['run'](True)
            V = G['run'](False)
            w = [((a['was_deg'] + 90.0) % 180.0) - 90.0 for p in V['plates'].values() for a in p['aligned']]
            o['v085_dzus_aligned'] = 1
            json.dump(L, open(os.path.join(T, '_v085_apply.json'), 'w'), indent=1)
            R.update({'ok': True, 'n': L['n'], 'errors': L['errors'], 'verify_n': V['n'], 'max_wrapped_deg': max(abs(x) for x in w),
                      'per': {k: len(v['aligned']) for k, v in L['plates'].items()}, 'dirty': bpy.data.is_dirty})
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['t'] = round(time.time() - R['t0'], 1)
    json.dump(R, open(OUTJ, 'w'), default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
