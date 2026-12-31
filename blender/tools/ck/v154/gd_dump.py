# v1.54 gear doors step 1 (2026-11-12): dump the 10 gear-door meshes (closed pose) from the main file, read-only, background.
# usage: blender -b <main.blend> --python gd_dump.py -- <out.json>
import bpy, sys, json, hashlib
from mathutils import Matrix
OUT = sys.argv[sys.argv.index('--') + 1]
DOORS = ['MLG_DoorLower_L', 'MLG_DoorMiddle_L', 'MLG_DoorUpper_L', 'MLG_DoorLower_R', 'MLG_DoorMiddle_R', 'MLG_DoorUpper_R',
         'NLG_FrontDoor_L', 'NLG_FrontDoor_R', 'NLG_RearDoor_L', 'NLG_RearDoor_R']
bpy.context.scene.frame_set(0)
R = {'file': bpy.data.filepath, 'objects': {}}
for n in DOORS:
    o = bpy.data.objects[n]; me = o.data
    cm = o.get('closed_matrix'); CM = Matrix([list(cm[i * 4:(i + 1) * 4]) for i in range(4)]) if cm is not None and len(cm) == 16 else None
    mw = o.matrix_world.copy()
    diff = max(abs(mw[i][j] - CM[i][j]) for i in range(4) for j in range(4)) if CM is not None else None
    R['objects'][n] = {'mw': [list(r) for r in mw], 'closed_raw': list(cm) if cm is not None else None, 'closed_vs_world': diff,
                       'v': [list(v.co) for v in me.vertices],
                       'polys': [[me.loops[li].vertex_index for li in p.loop_indices] for p in me.polygons],
                       'mat': [o.material_slots[p.material_index].material.name if o.material_slots and o.material_slots[p.material_index].material else '' for p in me.polygons],
                       'nloops': len(me.loops), 'uv_layers': [u.name for u in me.uv_layers]}
json.dump(R, open(OUT, 'w'))
print('GD_DUMP_DONE', {k: (v['closed_vs_world'], len(v['v']), len(v['polys'])) for k, v in R['objects'].items()})
