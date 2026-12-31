
import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"
def make(script, out):
    def _run():
        t = time.time()
        try:
            g = {'__name__': '__main__'}; exec(open(SCR+"\\"+script, encoding='utf-8').read(), g)
            R = {'ok': True, 't': round(time.time()-t, 1), 'r': g.get('result')}
        except Exception:
            R = {'ok': False, 'err': traceback.format_exc()[-4000:]}
        json.dump(R, open(SCR+"\\"+out, 'w'), default=str)
    if os.path.exists(SCR+"\\"+out): os.remove(SCR+"\\"+out)
    bpy.app.timers.register(_run, first_interval=0.3)
