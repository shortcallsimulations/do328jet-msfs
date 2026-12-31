# runner for msfs_export.py (bpy.app.timers; result -> _msfs_result.json)
import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_msfs_result.json"
EXTRA = globals().get('EXTRA', {})
def _run():
    R = {}
    t = time.time()
    try:
        g = {'__name__': '__main__'}; g.update(EXTRA); exec(open(SCR+r"\msfs_export.py", encoding='utf-8').read(), g)
        R = {'ok': True, 't': round(time.time()-t, 1), 'r': g.get('result')}
    except Exception:
        R = {'ok': False, 'err': traceback.format_exc()[-4000:]}
    json.dump(R, open(OUT, 'w'), default=str)
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
