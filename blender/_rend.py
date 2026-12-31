import bpy, json, os, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_render_result.json"
def _r():
    try:
        g = {'SHOTS': ['mlg_roof', 'mlg_stowed', 'panels_L', 'belly_L']}
        exec(open(SCR+r"\fus2_render.py", encoding='utf-8').read(), g); json.dump({'ok': True, 'r': g.get('result')}, open(OUT, 'w'))
    except Exception: json.dump({'ok': False, 'err': traceback.format_exc()[-2000:]}, open(OUT, 'w'))
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_r, first_interval=0.3)
