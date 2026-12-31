# DO328JET cockpit rebuild - exterior check renders of the nose, lifted vs pre-lift (review only, nothing saved).
# Timer job: renders CAMS_X with rend_photocam.py ('mat'), then moves every root in _cr_lift.json 'moved' down by DZ2,
# renders again with suffix _base, moves them back (exact inverse translation).  Result -> _cr_extrend.json
import bpy, json, time, traceback
from mathutils import Vector, Matrix
RP = r"C:\dev\do328jet\blender\tools\ck\_cr_extrend.json"
OUT = r"C:\dev\do328jet\blender\review\cr"
CAMS_X = globals().get('CAMS_X', {})
DZ2 = 0.048
def look(C, T, f, W=1400, H=1000):
    C = Vector(C); T = Vector(T); z = (C - T).normalized(); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x)
    return {'R': [list(x), list(-y), list(-z)], 'C': list(C), 'f': f, 'cx': 0, 'cy': 0, 'W': W, 'H': H}
def rend(tag):
    cams = []
    for k, (e, t, f) in CAMS_X.items():
        c = look(e, t, f); c['name'] = '%s_%s' % (k, tag); cams.append(c)
    g = {'__name__': '__main__', 'CAMS': cams, 'OUT': OUT, 'MODES': ['mat'],
         'HIDE': ['CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB', 'CKPT_CrewSeat', 'FUS_Wiper']}
    exec(open(r"C:\dev\do328jet\blender\tools\ck\rend_photocam.py", encoding='utf-8').read(), g)
    return g['result']['done']
def _run():
    R = {'ok': False}; t0 = time.time(); moved = []
    try:
        L = json.load(open(r"C:\dev\do328jet\blender\tools\ck\_cr_lift.json"))
        R['now'] = rend('xnow')
        T = Matrix.Translation((0, 0, -DZ2))
        for n in L['moved']:
            o = bpy.data.objects.get(n)
            if o is None or o.get('cr_dz') is None: continue
            o.matrix_world = T @ o.matrix_world; moved.append(n)
        bpy.context.view_layer.update()
        R['base'] = rend('xbase')
        R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-2500:]
    finally:
        Ti = Matrix.Translation((0, 0, DZ2))
        for n in moved:
            o = bpy.data.objects[n]; o.matrix_world = Ti @ o.matrix_world
        bpy.context.view_layer.update()
        R['moved_back'] = len(moved)
    R['t'] = round(time.time() - t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': list(CAMS_X)}
