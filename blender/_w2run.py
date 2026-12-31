import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_w2_result.json"
def _run():
    R = {}
    for nm, fn in (('wingdet', 'build_wingdet.py'), ('wing2', 'build_wing2.py')):
        t = time.time()
        try:
            g = {'__name__': '__main__'}; exec(open(SCR+'\\'+fn, encoding='utf-8').read(), g)
            R[nm] = {'ok': True, 't': round(time.time()-t, 1), 'r': g.get('result')}
        except Exception:
            R[nm] = {'ok': False, 'err': traceback.format_exc()[-2500:]}; break
        json.dump(R, open(OUT, 'w'), default=str)
    R['done'] = True; json.dump(R, open(OUT, 'w'), default=str)
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
