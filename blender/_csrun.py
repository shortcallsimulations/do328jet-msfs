# runner for build_crewseat.py (bpy.app.timers; result -> _cs_result.json)
import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_cs_result.json"
def _run():
    t = time.time()
    try:
        g = {'__name__': '__main__'}; exec(open(SCR+r"\build_crewseat.py", encoding='utf-8').read(), g)
        R = {'ok': True, 't': round(time.time()-t, 1), 'r': g.get('result')}
    except Exception:
        R = {'ok': False, 'err': traceback.format_exc()[-4000:]}
    json.dump(R, open(OUT, 'w'), default=str)
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
