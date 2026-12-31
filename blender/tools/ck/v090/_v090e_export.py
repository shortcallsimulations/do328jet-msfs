# DO328JET v0.90e export runner (live session, bpy.app.timers): msfs_export.py -> blender\_export_v090e (Exterior + Interior glTF).
# Result (RES: checks / clips / ilt / warn) -> tools\ck\v090\_v090e_export_result.json.  Does NOT save; revert the session afterwards.
import bpy, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUTJ = SCR+r"\tools\ck\v090\_v090e_export_result.json"
def _run():
    R = {}; t = time.time()
    try:
        g = {'__name__': '__main__', 'OUT_DIR': SCR+r"\_export_v090e"}
        exec(compile(open(SCR+r"\msfs_export.py", encoding='utf-8').read(), 'msfs_export.py', 'exec'), g)
        R = {'ok': True, 't': round(time.time()-t, 1), 'r': g.get('result')}
    except Exception:
        R = {'ok': False, 'err': traceback.format_exc()[-4000:]}
    json.dump(R, open(OUTJ, 'w'), default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
