# DO328JET window-frame review renders (timer job).  exec() with TAG, CAMS {name: spec | [eye, target, f, (W, H)]}, MODES ['mat','id'],
# AFTER (show WF1_ review copies, hide their review_of originals), HIDE (extra name prefixes), OUT.
# Writes <cam>_<TAG>_<mode>.png to OUT and C:\dev\do328jet\blender\tools\ck\_wf_rend_result.json.  Nothing in the model is changed.
import bpy, json, time, traceback
from mathutils import Vector
RP = r"C:\dev\do328jet\blender\tools\ck\_wf_rend_result.json"
TAG = globals().get('TAG', 'x'); CAMS = globals().get('CAMS', {}); MODES = globals().get('MODES', ['mat'])
AFTER = globals().get('AFTER', False); PFXR = globals().get('PFXR', 'WF1_')
HIDE = list(globals().get('HIDE', ['CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB', 'CKPT_CrewSeat', 'CKPT_SeatFleece',
                                   'CKPT_HandMic', 'CKPT_MicHolder', 'CKPT_MicCord', 'FUS_Wiper']))
OUT = globals().get('OUT', r"C:\dev\do328jet\blender\review\wf_v080")
def look(C, T, f=1000.0, W=1400, H=1000):
    C = Vector(C); T = Vector(T); z = (C - T).normalized(); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x)
    return {'R': [list(x), list(-y), list(-z)], 'C': list(C), 'f': f, 'cx': 0, 'cy': 0, 'W': W, 'H': H}
def _run():
    R = {'tag': TAG}; t0 = time.time()
    rev = [o for o in bpy.data.objects if o.name.startswith(PFXR)]
    state = [(o, o.hide_render) for o in rev]
    try:
        orig = sorted({o['review_of'] for o in rev if o.get('review_of')})
        for o in rev: o.hide_render = not AFTER
        cams = []
        for k, c in CAMS.items():
            if isinstance(c, (list, tuple)):
                W, H = (c[3] if len(c) > 3 else (1400, 1000)); c = look(c[0], c[1], c[2], W, H)
            c = dict(c); c['name'] = '%s_%s' % (k, TAG); cams.append(c)
        g = {'__name__': '__main__', 'CAMS': cams, 'OUT': OUT, 'MODES': MODES, 'HIDE': HIDE + (orig if AFTER else [])}
        exec(open(r"C:\dev\do328jet\blender\tools\ck\rend_photocam.py", encoding='utf-8').read(), g)
        R['done'] = g['result']['done']; R['ok'] = True
    except Exception:
        R['ok'] = False; R['err'] = traceback.format_exc()
    finally:
        for o, h in state: o.hide_render = h
    R['t'] = round(time.time() - t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': TAG}
