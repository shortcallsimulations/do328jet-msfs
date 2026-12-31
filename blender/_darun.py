import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_da_result.json"
def _run():
    R = {}
    for nm, fn, extra in (('door_anim', 'door_anim.py', {}),):
        t = time.time()
        try:
            g = {'__name__': '__main__'}; g.update(extra); exec(open(SCR+'\\'+fn, encoding='utf-8').read(), g)
            R[nm] = {'ok': True, 't': round(time.time()-t, 1), 'r': g.get('result')}
        except Exception:
            R[nm] = {'ok': False, 'err': traceback.format_exc()[-3000:]}; break
        json.dump(R, open(OUT, 'w'), default=str)
    # drop orphan actions left from earlier bakes (".00x" names with no users)
    n = 0
    for a in list(bpy.data.actions):
        if a.users == 0: bpy.data.actions.remove(a); n += 1
    R['orphans_removed'] = n
    try: bpy.ops.wm.save_mainfile()
    except Exception as ex: R['save'] = str(ex)
    R['done'] = True; json.dump(R, open(OUT, 'w'), default=str)
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
