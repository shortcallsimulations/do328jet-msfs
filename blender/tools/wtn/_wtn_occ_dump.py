# DO328JET step 2 - READ-ONLY occluder dump: triangles (world, frame 0) of every rendered exterior mesh that is NOT in the WINGS / TAIL /
# NACELLES sets (fuselage, gear, engine, details, glass ...), for the cloud z-buffer visibility tests.  Interior collections, CUT / BAKE_ /
# REF_ / BP_ / LIVE_ objects and env occluders are skipped.  Main file in background, never saved.
#   usage: blender -b <main.blend> --python _wtn_occ_dump.py -- <out.npz>
import bpy, sys, json, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]
SETS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
SKIP = set(SETS['WINGS']['objects'] + SETS['TAIL']['objects'] + SETS['NACELLES']['objects'])
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
intcol = set()
for c in bpy.data.collections:
    if c.name.startswith('INT_'):
        for o in c.all_objects: intcol.add(o.name)
T, OID, names = [], [], []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name in SKIP or o.name in intcol or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_', 'CKPT_', 'CAB_')) or o.get('msfs_env_occluder'): continue
    if any(c.hide_render for c in o.users_collection): continue
    oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    if nt:
        co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        tv = np.zeros(nt * 3, np.int64); me.loop_triangles.foreach_get('vertices', tv)
        T.append(co[tv.reshape(-1, 3)].astype(np.float32)); OID.append(np.full(nt, len(names), np.int32)); names.append(o.name)
    oe.to_mesh_clear()
np.savez_compressed(OUT, T=np.concatenate(T), OID=np.concatenate(OID), NAMES=np.array(names))
print('WTN_OCC_DONE', len(names), sum(len(t) for t in T))
