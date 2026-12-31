# DO328JET v0.91 export runner, BACKGROUND (blender -b <main.blend> --python _b_export_bg.py -- <out_dir> <result.json>):
# runs the repo exporter blender\msfs_export.py on the saved main file into <out_dir>.  Never saves the .blend.
import bpy, json, sys, time, traceback
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, RJ = argv[0], argv[1]
SCR = r"C:\dev\do328jet\blender"
R = {'file': bpy.data.filepath}; t = time.time()
try:
    g = {'__name__': '__main__', 'OUT_DIR': OUT}
    exec(compile(open(SCR + r"\msfs_export.py", encoding='utf-8').read(), 'msfs_export.py', 'exec'), g)
    R.update({'ok': True, 'r': g.get('result')})
except Exception:
    R.update({'ok': False, 'err': traceback.format_exc()[-4000:]})
R['t'] = round(time.time() - t, 1)
json.dump(R, open(RJ, 'w'), default=str)
