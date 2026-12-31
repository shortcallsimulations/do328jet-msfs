# chain runner (generic): STEPS = [(name, file, extra_globals), ...] -> _fx_result.json (bpy.app.timers)
import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_fx_result.json"
STEPS = globals().get('STEPS', [])
SAVE_AFTER = globals().get('SAVE_AFTER', ('door_anim',))
def _short(nm, r_):
    if isinstance(r_, dict):
        keep = {}
        for k, v in r_.items():
            if k in ('made', 'faces') and isinstance(v, (list, dict)): keep['n_'+k] = len(v); continue
            keep[k] = v
        return keep
    return r_
def _run():
    R = {}
    def dump(): json.dump(R, open(OUT, 'w'), default=str)
    bpy.context.scene.frame_set(0)
    for nm, fn, extra in STEPS:
        t = time.time()
        try:
            g = {'__name__': '__main__'}; g.update(extra); exec(open(SCR+'\\'+fn, encoding='utf-8').read(), g)
            R[nm] = {'ok': True, 't': round(time.time()-t, 1), 'r': _short(nm, g.get('result'))}
        except Exception:
            R[nm] = {'ok': False, 'err': traceback.format_exc()[-3000:]}; dump(); break
        if nm in SAVE_AFTER:
            n = 0
            for a in list(bpy.data.actions):
                if a.users == 0: bpy.data.actions.remove(a); n += 1
            R[nm+'_orphans_removed'] = n
            try: bpy.ops.wm.save_mainfile()
            except Exception as ex: R[nm+'_save'] = str(ex)
        dump()
    R['done'] = True; dump()
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
