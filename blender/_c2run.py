import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_c2_result.json"
STEPS = globals().get('STEPS', ['cabin2', 'door_anim', 'render'])
SH = globals().get('SH', ['plan', 'sec', 'photos', 'galley', 'lav', 'exits', 'seats', 't3', 'aft'])
def _run():
    R = {}
    def dump(): json.dump(R, open(OUT, 'w'), default=str)
    for nm, fn, extra in (('cabin', 'build_cabin.py', {}), ('faseat', 'build_faseat.py', {}), ('cabin2', 'build_cabin2.py', {}),
                          ('door_anim', 'door_anim.py', {}), ('render', 'cabin2_render.py', {'SHOTS': SH})):
        if nm not in STEPS: continue
        t = time.time()
        try:
            g = {'__name__': '__main__'}; g.update(extra); exec(open(SCR+'\\'+fn, encoding='utf-8').read(), g)
            r_ = g.get('result'); r_ = r_ if nm in ('cabin2', 'door_anim', 'render') else {'checks': (r_ or {}).get('checks') if isinstance(r_, dict) else None}
            R[nm] = {'ok': True, 't': round(time.time()-t, 1), 'r': r_}
        except Exception:
            R[nm] = {'ok': False, 'err': traceback.format_exc()[-3000:]}; dump(); break
        if nm == 'door_anim':
            n = 0
            for a in list(bpy.data.actions):
                if a.users == 0: bpy.data.actions.remove(a); n += 1
            R['orphans_removed'] = n
            try: bpy.ops.wm.save_mainfile()
            except Exception as ex: R['save'] = str(ex)
        dump()
    R['done'] = True; dump()
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
