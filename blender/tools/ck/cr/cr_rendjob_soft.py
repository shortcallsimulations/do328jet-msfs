# DO328JET cockpit rebuild - generic timer wrapper for rend_photocam.py (review renders; nothing saved).  JOB = {'CAMS', 'OUT', 'MODES', 'HIDE'}
import bpy, json, time, traceback
RP = r"C:\dev\do328jet\blender\tools\ck\_cr_rend.json"
JOB = globals().get('JOB', {})
def _run():
    R = {'ok': False}; t0 = time.time()
    try:
        g = {'__name__': '__main__', 'CAMS': JOB['CAMS'], 'OUT': JOB['OUT'], 'MODES': JOB.get('MODES', ['mat']), 'HIDE': JOB.get('HIDE', [])}
        exec(open(r"C:\dev\do328jet\blender\tools\ck\cr\rend_photocam_soft.py", encoding='utf-8').read(), g)
        R['done'] = g['result']['done']; R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-2500:]
    R['t'] = round(time.time()-t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': [c['name'] for c in JOB.get('CAMS', [])]}
