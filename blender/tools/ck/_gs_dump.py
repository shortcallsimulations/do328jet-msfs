
import bpy, json, sys
out = {}
for n in ('CKPT_GSBead_L', 'CKPT_GSBead_R', 'CKPT_GSEnd_L', 'CKPT_GSEnd_R', 'CKPT_GSEar_L', 'CKPT_GSEar_R'):
    o = bpy.data.objects[n]
    out[n] = {'loc': list(o.location), 'rot': list(o.rotation_euler), 'scl': list(o.scale), 'mw': [list(r) for r in o.matrix_world], 'dl': list(o.delta_location),
              'parent': o.parent.name if o.parent else None, 'mpi': [list(r) for r in o.matrix_parent_inverse]}
json.dump(out, open(sys.argv[sys.argv.index('--')+1], 'w'))
