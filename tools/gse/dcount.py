# datablock counts + names hash per bpy.data collection (background, read only):  blender -b <blend> --python dcount.py -- <out json>
import bpy, sys, json, hashlib
out = sys.argv[sys.argv.index('--') + 1]; R = {}
for k in dir(bpy.data):
    try: c = getattr(bpy.data, k)
    except Exception: continue
    if isinstance(c, bpy.types.bpy_prop_collection):
        try: names = sorted(x.name for x in c)
        except Exception: continue
        R[k] = [len(names), hashlib.md5('\n'.join(names).encode()).hexdigest()[:10]]
json.dump(R, open(out, 'w'), indent=0); print('DCOUNT_DONE')
