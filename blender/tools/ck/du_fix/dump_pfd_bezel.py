# Dump PFD bezel object-local + world vertex coords from a .blend (background, nothing saved)
import bpy, json, sys
out = sys.argv[sys.argv.index('--') + 1]; R = {}
for s in 'LR':
    o = bpy.data.objects.get('CKPT_DU_PFD_%s_Bezel' % s)
    if o is None: continue
    M = o.matrix_world
    R[s] = {'mw': [list(r) for r in M], 'co': [list(v.co) for v in o.data.vertices], 'w': [list(M @ v.co) for v in o.data.vertices],
            'nf': len(o.data.polygons), 'uv': [l.name for l in o.data.uv_layers], 'props': {k: str(o[k]) for k in o.keys()}}
json.dump(R, open(out, 'w')); print('DUMP_DONE')
