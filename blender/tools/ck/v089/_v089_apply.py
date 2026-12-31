# DO328JET v0.89 apply (the author 2026-10-20: standby "1. Black", switch-lights "Let's go with A and you can carry that size to the glareshield
# warn/caut and glideslope ones as well", blanks "color matched panel blanks", gear "downlock release should be open"): runs
# tools\ck\v089\_v089_patch.py in the LIVE session from a timer (guards inside).  Result -> _v089_apply_result.json.  Does NOT save.
import bpy, json, os, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\v089"
def _run():
    R = {'t0': time.time()}
    try:
        names0 = sorted(o.name for o in bpy.data.objects)
        g = {'__name__': '__v089_apply__', 'ARGS': {}}
        p = os.path.join(T, '_v089_patch.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
        R['patch'] = g.get('RESULT')
        names1 = sorted(o.name for o in bpy.data.objects)
        R['new_objects'] = sorted(set(names1)-set(names0)); R['gone_objects'] = sorted(set(names0)-set(names1)); R['n_obj'] = len(names1)
        R['tmp_left'] = [n for n in names1 if n.startswith(('_GP1TMP', '_BOOLTMP'))]
        R['ok'] = bool(R['patch'] and R['patch'].get('ok'))
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time()-R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_v089_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
