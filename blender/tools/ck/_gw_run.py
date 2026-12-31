# runner: exec SCRIPT (default gw_v2.py, review build) then render photo cameras + junction close-ups with TAG; result -> _gw_result.json (timer job)
import bpy, json, time, traceback, hashlib
P = globals().get('SCRIPT', r"C:\dev\do328jet\blender\tools\ck\gw_v2.py")
RS = r"C:\dev\do328jet\blender\tools\ck\rend_sw.py"
RP = r"C:\dev\do328jet\blender\tools\ck\_gw_result.json"
TAG = globals().get('TAG', 'gwx'); PH = globals().get('PH', ['blue', 'uhq', 'phone']); JC = globals().get('JC', ['jL', 'jLc', 'jP', 'jR', 'jPR', 'jC'])
EXTRA = globals().get('EXTRA', {})
FACES = json.load(open(r"C:\dev\do328jet\blender\tools\ck\_gw_cams.json"))
from mathutils import Vector
def look(C, T, f=1000.0, W=1400, H=1000):
    C = Vector(C); T = Vector(T); z = (C - T).normalized(); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x)
    return {'R': [list(x), list(-y), list(-z)], 'C': list(C), 'f': f, 'cx': 0, 'cy': 0, 'W': W, 'H': H}
FACES['jT'] = look((0.436, 4.38, 3.02), (0.655, 3.33, 2.85), 4200)          # pilot eye, tight on the navy tip / glass base
FACES['jT2'] = look((0.436, 4.38, 3.02), (0.745, 3.40, 2.85), 4200)         # pilot eye, tight on the A-post foot
FACES['jTR'] = look((-0.436, 4.38, 3.02), (-0.655, 3.33, 2.85), 4200)
FACES['jTA'] = look((0.30, 3.80, 2.98), (0.68, 3.36, 2.85), 2600)           # leaning forward, over the glareshield end
def job(tag, which, base=None):
    src = open(RS, encoding='utf-8').read().replace("ORIG = sorted(", "ALL.update(FACES)\nORIG = sorted(", 1)
    g = {'__name__': '__main__', 'TAG': tag, 'AFTER': True, 'WHICH': which, 'MODES': ['mat'], 'TOPHIDE': False, 'FACES': FACES}
    if base: g['BASE'] = base
    exec(src, g); return g['result']['done']
def _run():
    R = {'md5': hashlib.md5(open(P, 'rb').read()).hexdigest(), 'tag': TAG}; t0 = time.time()
    try:
        g = {'__name__': '__main__'}; g.update(EXTRA); exec(open(P, encoding='utf-8').read(), g); R['notes'] = g['result']['notes']
        R['done'] = job(TAG, PH) if PH else []
        if JC: R['done'] += job(TAG, JC, ['CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB', 'CKPT_CrewSeat', 'FUS_Wiper'])
        R['ok'] = True
    except Exception:
        R['ok'] = False; R['err'] = traceback.format_exc()
    R['t'] = round(time.time() - t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
