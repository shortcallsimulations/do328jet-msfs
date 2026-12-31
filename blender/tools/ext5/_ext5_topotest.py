# background test of _ext5_topo on a review copy (saves nothing): blender -b <review.blend> --python _ext5_topotest.py -- <out.json>
import bpy, sys, json, time, importlib
T = r"C:\dev\do328jet\blender\tools\ext5"
if T not in sys.path: sys.path.insert(0, T)
import _ext5_topo as P
OUT = sys.argv[sys.argv.index('--')+1]
t = time.time(); c0 = P.check(); t1 = time.time()
r = P.run({}); t2 = time.time(); c1 = P.check(); t3 = time.time()
json.dump({'check_before': c0, 'run': r, 'check_after': c1, 'sec': [round(t1-t, 1), round(t2-t1, 1), round(t3-t2, 1)]}, open(OUT, 'w'), indent=1, default=str)
print('TOPOTEST done')
