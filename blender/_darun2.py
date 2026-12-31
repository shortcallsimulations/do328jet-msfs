import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_da_result.json"
def _run():
    R = {}
    try:
        g = {'__name__': '__main__'}; exec(open(SCR+r"\door_anim.py", encoding='utf-8').read(), g); R['door_anim'] = g.get('result')
        g = {'SHOTS': ['main', 'bag', 'svc', 'arm', 't3', 'roof', 'ext']}; exec(open(SCR+r"\door_render.py", encoding='utf-8').read(), g); R['render'] = g.get('result')
    except Exception: R['err'] = traceback.format_exc()[-3000:]
    R['done'] = True; json.dump(R, open(OUT, 'w'), default=str)
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
