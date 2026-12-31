import bpy, json, os, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_render_result.json"
def _r():
    R = {}
    try:
        g = {'__name__': '__main__'}; exec(open(SCR+r"\build_fus2.py", encoding='utf-8').read(), g); R['fus2'] = g.get('result')
        g = {'SHOTS': ['panels_L', 'belly_L', 'belly_R']}; exec(open(SCR+r"\fus2_render.py", encoding='utf-8').read(), g); R['render'] = g.get('result'); R['ok'] = True
    except Exception: R['ok'] = False; R['err'] = traceback.format_exc()[-2000:]
    json.dump(R, open(OUT, 'w'), default=str)
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_r, first_interval=0.3)
