# runner for cowl_anim.py (+ optional check renders _cowlrend.py) from a bpy.app.timers callback -> _cowl_result.json
import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_cowl_result.json"
EXTRA = globals().get('EXTRA', {})
def _run():
    R = {}
    t = time.time()
    try:
        for step in EXTRA.get('STEPS', ['cowl_anim.py']):
            g = {'__name__': '__main__'}; g.update(EXTRA); exec(open(SCR+"\\"+step, encoding='utf-8').read(), g)
            R[step] = g.get('result')
        R['ok'] = True; R['t'] = round(time.time()-t, 1)
    except Exception:
        R['ok'] = False; R['err'] = traceback.format_exc()[-4000:]
    json.dump(R, open(OUT, 'w'), default=str)
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
