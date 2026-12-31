# DO328JET - standby compass preview renders (Workbench).  exec() with TAG (file prefix); result -> _cmprend_result.json
import bpy, json, os, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_cmprend_result.json"
TAG = globals().get('TAG', 'cmp')
VIEWS = globals().get('VIEWS', None)
def _r():
    try:
        g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding='utf-8').read(), g)
        look = g['look']; done = []
        o = bpy.data.objects['CKPT_StbyCompass']; c = o.matrix_world.translation
        cx, cy, cz = c.x, c.y, c.z
        V = {
            'front': ((0.0, cy+0.30, cz-0.005), (0.0, cy, cz-0.012), 34, (1200, 1200)),
            'q34':   ((0.16, cy+0.24, cz-0.07), (0.0, cy, cz-0.010), 36, (1200, 1200)),
            'side':  ((0.30, cy+0.02, cz-0.01), (0.0, cy+0.005, cz-0.010), 40, (1200, 1200)),
            'photo': ((0.008, 4.434, 2.706), (0.0, cy-0.02, cz-0.05), 180, (1200, 1200)),
            'eye':   ((0.50, 3.94, 3.08), (0.0, cy, cz-0.03), 110, (1200, 1000)),
            'below': ((0.0, cy+0.12, cz-0.16), (0.0, cy, cz-0.01), 30, (1200, 1200)),
            'close': ((0.07, cy+0.15, cz-0.06), (0.0, cy, cz+0.002), 75, (1400, 1400)),
            'cfront': ((0.0, cy+0.17, cz-0.035), (0.0, cy, cz+0.0), 80, (1400, 1400)),
            'cside': ((0.085, cy+0.04, cz-0.035), (0.0, cy+0.002, cz+0.002), 55, (1400, 1400)),
            'cunder': ((-0.03, cy+0.07, cz-0.12), (0.0, cy+0.004, cz-0.005), 60, (1400, 1400)),
        }
        for k, (loc, tgt, lens, res) in V.items():
            if VIEWS and k not in VIEWS: continue
            done.append(look(TAG+'_'+k, loc, tgt, lens, res=res, clip=0.005))
        json.dump({'ok': True, 'done': done, 'c': [cx, cy, cz]}, open(OUT, 'w'))
    except Exception:
        json.dump({'ok': False, 'err': traceback.format_exc()[-2000:]}, open(OUT, 'w'))
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_r, first_interval=0.3)
