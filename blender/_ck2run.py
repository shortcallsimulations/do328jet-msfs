import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_ck2_result.json"
STEPS = globals().get('STEPS', ['ck2'])
SH = globals().get('SH', [])
def _run():
    R = {}
    def dump(): json.dump(R, open(OUT, 'w'), default=str)
    for nm, fn, extra in (('ck1', 'build_cockpit.py', {}), ('ck2', 'build_cockpit2.py', {}), ('render', 'cockpit2_render.py', {'SHOTS': SH})):
        if nm not in STEPS: continue
        t = time.time()
        try:
            g = {'__name__': '__main__'}; g.update(extra); exec(open(SCR+'\\'+fn, encoding='utf-8').read(), g)
            r_ = g.get('result'); R[nm] = {'ok': True, 't': round(time.time()-t, 1), 'r': r_ if nm != 'ck1' else None}
        except Exception:
            R[nm] = {'ok': False, 'err': traceback.format_exc()[-3000:]}; dump(); break
        dump()
    R['done'] = True; dump()
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
