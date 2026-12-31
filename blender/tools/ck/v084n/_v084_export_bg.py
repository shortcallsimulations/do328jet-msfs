# DO328JET v0.84 export (background Blender on the saved main file): msfs_export.py with OUT_DIR = blender\_export_v084 (staging, not the
# package).  Result -> <OUT>\_export_result.json.  No os.remove / no sleeps.
import bpy, json, os, time, traceback
S = r"C:\dev\do328jet_model\scripts"
OUT = r"C:\dev\do328jet\blender\_export_v084"
os.makedirs(OUT, exist_ok=True)
t = time.time()
try:
    g = {'__name__': '__main__', 'OUT_DIR': OUT}
    exec(compile(open(os.path.join(S, 'msfs_export.py'), encoding='utf-8').read(), 'msfs_export.py', 'exec'), g)
    R = {'ok': True, 't': round(time.time() - t, 1), 'file': bpy.data.filepath, 'r': g.get('result')}
except Exception:
    R = {'ok': False, 't': round(time.time() - t, 1), 'err': traceback.format_exc()[-4000:]}
json.dump(R, open(os.path.join(OUT, '_export_result.json'), 'w'), default=str)
print('V084_EXPORT_DONE', R.get('ok'))
