# DO328JET v0.84 export in the LIVE session from a timer (as _msfsrun.py): the repo exporter C:\dev\do328jet\blender\msfs_export.py
# (v0.68+, RXP clips / ILT nodes) with OUT_DIR = blender\_export_v084b (staging).  Result -> <OUT>\_export_result.json.  No os.remove.
import bpy, json, os, time, traceback
EXP = r"C:\dev\do328jet\blender\msfs_export.py"
OUT = r"C:\dev\do328jet\blender\_export_v084b"
def _run():
    os.makedirs(OUT, exist_ok=True)
    t = time.time()
    try:
        g = {'__name__': '__main__', 'OUT_DIR': OUT}
        exec(compile(open(EXP, encoding='utf-8').read(), EXP, 'exec'), g)
        R = {'ok': True, 't': round(time.time() - t, 1), 'file': bpy.data.filepath, 'r': g.get('result')}
    except Exception:
        R = {'ok': False, 't': round(time.time() - t, 1), 'err': traceback.format_exc()[-4000:]}
    json.dump(R, open(os.path.join(OUT, '_export_result.json'), 'w'), default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
