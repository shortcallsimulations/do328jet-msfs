# DO328JET v1.07 test-export runner, BACKGROUND (blender -b <main.blend> --python _b_export_alt.py -- <out_dir> <result.json> <exporter.py>):
# as tools/ck/bc/_b_export_bg.py but runs the given exporter file (the v1.07 candidate) instead of the repo one.  Never saves the .blend.
import bpy, json, sys, time, traceback
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, RJ, EXP = argv[0], argv[1], argv[2]
R = {'file': bpy.data.filepath, 'exporter': EXP}; t = time.time()
try:
    g = {'__name__': '__main__', 'OUT_DIR': OUT}
    exec(compile(open(EXP, encoding='utf-8').read(), 'msfs_export.py', 'exec'), g)
    R.update({'ok': True, 'r': g.get('result'), 'res': g.get('RES')})
except Exception:
    R.update({'ok': False, 'err': traceback.format_exc()[-4000:]})
R['t'] = round(time.time() - t, 1)
json.dump(R, open(RJ, 'w'), default=str)
