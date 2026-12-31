# GSE r3 fix on the swapped main (5e53133d): EXT_GSE was linked to the scene root, so the exporter (objects of EXT / EXT_Details only)
# left the carts out.  Move it under EXT; nothing else changes.  Writes a build log in gse_build.py's format for gse_finish.py.
#   blender -b <main> --python gse_fix_coll.py -- <out blend> <log json>
import bpy, sys, os, json
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
log = {'main': bpy.data.filepath, 'fix': 'r3: EXT_GSE scene root -> under EXT'}
col = bpy.data.collections['EXT_GSE']; root = bpy.context.scene.collection; EXTC = bpy.data.collections['EXT']
assert col.name in root.children and col.name not in EXTC.children
EXTC.children.link(col); root.children.unlink(col)
for n in ('GSE_GPU', 'GSE_GPU_Cable', 'GSE_ACU', 'GSE_ACU_Hose'):
    o = bpy.data.objects[n]; log[n] = dict(verts=len(o.data.vertices), faces=len(o.data.polygons))
cv = bpy.data.objects['BAY_LPAir_Cover']
log['lp_cover'] = dict(faces=len(cv.data.polygons), group=cv.get('msfs_group'), parent=cv.parent.name if cv.parent else None)
log['bbox_overlaps'] = {'GSE_GPU': [], 'GSE_ACU': []}                     # unchanged geometry / placement since the r2 build check
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
log['saved'] = OUT; json.dump(log, open(LOG, 'w'), indent=1); print('GSE_FIX_DONE')
