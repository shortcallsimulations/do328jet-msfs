import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_w2_result.json"
def _run():
    R = {}
    try:
        g = {'__name__': '__main__'}; exec(open(SCR+r"\build_wing2.py", encoding='utf-8').read(), g); R['wing2'] = g.get('result')
        g = {'SHOTS': ['ref_closed', 'ref_open', 'ref_wide', 'ref_open2', 'ail_R', 'front_below']}; exec(open(SCR+r"\wing2_render.py", encoding='utf-8').read(), g); R['render'] = g.get('result')
    except Exception: R['err'] = traceback.format_exc()[-2500:]
    R['done'] = True; json.dump(R, open(OUT, 'w'), default=str)
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
