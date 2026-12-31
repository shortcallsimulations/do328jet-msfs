# DO328JET v0.90b apply in the LIVE session from a timer: _v090b_patch.py -> _v090b_apply_result.json.  Does NOT save.
import bpy, json, os, time, traceback
T = r"C:\dev\do328jet\blender\tools\ck\v090"
def _run():
    R = {'t0': time.time()}
    try:
        names0 = sorted(o.name for o in bpy.data.objects); nm0 = len(bpy.data.meshes)
        g = {'__name__': '__v090b_apply__'}
        p = os.path.join(T, '_v090b_patch.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
        R['patch'] = g.get('RESULT')
        names1 = sorted(o.name for o in bpy.data.objects)
        R['new_objects'] = sorted(set(names1) - set(names0)); R['gone_objects'] = sorted(set(names0) - set(names1)); R['n_obj'] = len(names1)
        R['meshes'] = [nm0, len(bpy.data.meshes)]
        R['orphan_mats'] = [m.name for m in bpy.data.materials if m.users == 0]
        R['ok'] = bool(R['patch'] and R['patch'].get('ok'))
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_v090b_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
