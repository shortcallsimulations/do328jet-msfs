# generic sequential build runner (bpy.app.timers; result -> _steps_result.json).  Globals in: STEPS = [(name, file, extra), ...],
# SAVE = save the .blend after all steps succeeded.  A failed step stops the chain.
import bpy, json, time, traceback, os
SCR = r"C:\dev\do328jet\blender"
OUT = SCR+r"\_steps_result.json"
_STEPS = list(globals().get('STEPS', []))
_SAVE = bool(globals().get('SAVE', False))
def _run():
    R = {'steps': [s[0] for s in _STEPS]}; T0 = time.time(); ok = True
    for name, fn, extra in _STEPS:
        t = time.time()
        try:
            g = {'__name__': '__main__'}
            if extra: g.update(extra)
            exec(open(SCR+'\\'+fn, encoding='utf-8').read(), g)
            R[name] = {'ok': True, 't': round(time.time()-t, 1), 'r': g.get('result')}
        except Exception:
            R[name] = {'ok': False, 't': round(time.time()-t, 1), 'err': traceback.format_exc()[-3000:]}; ok = False
        json.dump(R, open(OUT, 'w'), default=str)
        if not ok: break
    if ok and _SAVE:
        try: bpy.ops.wm.save_mainfile(); R['saved'] = True
        except Exception: R['saved'] = traceback.format_exc()[-800:]
    R['done'] = True; R['ok'] = ok; R['t_total'] = round(time.time()-T0, 1)
    json.dump(R, open(OUT, 'w'), default=str)
    return None
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.5)
