# post-foot review renders: exec with TAG, CAMS_PF (dict name -> (eye, target, f)), MODES; timer job -> _pf_result.json
import bpy, json, time, traceback
from mathutils import Vector
RP = r"C:\dev\do328jet\blender\tools\ck\_pf_result.json"
TAG = globals().get('TAG', 'pf0'); MODES = globals().get('MODES', ['mat', 'id']); SCRIPT = globals().get('SCRIPT')
CAMS_PF = globals().get('CAMS_PF', {})
def look(C, T, f, W=1400, H=1000):
    C = Vector(C); T = Vector(T); z = (C - T).normalized(); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x)
    return {'R': [list(x), list(-y), list(-z)], 'C': list(C), 'f': f, 'cx': 0, 'cy': 0, 'W': W, 'H': H}
def _run():
    R = {'tag': TAG}; t0 = time.time()
    try:
        if SCRIPT:
            g = {'__name__': '__main__'}; exec(open(SCRIPT, encoding='utf-8').read(), g); R['notes'] = g['result'].get('notes')
            for o in bpy.data.objects:                              # review copies visible, originals hidden (prefix rule as rend_sw)
                if o.name.startswith('SW1_'): o.hide_render = False
        orig = sorted({o['review_of'] for o in bpy.data.objects if o.name.startswith('SW1_') and o.get('review_of')})
        cams = []
        for k, (e, t, f) in CAMS_PF.items():
            c = look(e, t, f); c['name'] = '%s_%s' % (k, TAG); cams.append(c)
        g = {'__name__': '__main__', 'CAMS': cams, 'OUT': r"C:\dev\do328jet\blender\review\pf_v079", 'MODES': MODES,
             'HIDE': ['CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB', 'CKPT_CrewSeat', 'FUS_Wiper'] + orig}
        try:
            exec(open(r"C:\dev\do328jet\blender\tools\ck\rend_photocam.py", encoding='utf-8').read(), g)
        finally:
            for o in bpy.data.objects:
                if o.name.startswith('SW1_'): o.hide_render = True
        R['done'] = g['result']['done']; R['ok'] = True
    except Exception:
        R['ok'] = False; R['err'] = traceback.format_exc()
    R['t'] = round(time.time() - t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
