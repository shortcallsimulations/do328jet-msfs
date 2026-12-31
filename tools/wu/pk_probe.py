# read-only probe of the paint-kit model r2 (deployed LOD00 shell + shipped maps): object names, bboxes, materials, transforms
import bpy, sys, json, os
OUT = sys.argv[sys.argv.index('--') + 1:][0]
R = {'objs': []}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    import numpy as np
    co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
    R['objs'].append({'n': o.name, 'nv': len(co), 'min': W.min(0).round(3).tolist(), 'max': W.max(0).round(3).tolist(),
                      'mats': [s.material.name for s in o.material_slots if s.material], 'uv': [u.name for u in o.data.uv_layers]})
R['images'] = [(i.name, i.filepath) for i in bpy.data.images]
json.dump(R, open(OUT, 'w'), indent=1); print('PK_PROBE done')
