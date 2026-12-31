# Dump object-local + world vertex coords of named objects from a .blend (background, nothing saved)
import bpy, json, sys
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; names = a[1].split(','); R = {}
for n in names:
    o = bpy.data.objects.get(n)
    if o is None or o.type != 'MESH': continue
    M = o.matrix_world
    R[n] = {'mw': [list(r) for r in M], 'co': [list(v.co) for v in o.data.vertices], 'nf': len(o.data.polygons),
            'props': {k: str(o[k])[:200] for k in o.keys()}}
json.dump(R, open(out, 'w')); print('DUMP_DONE')
