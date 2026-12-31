# background check of a candidate: corners whose normal differs a lot from the C1 set, with their face normal / position
#   blender -b <candidate.blend> --python dorsal_check.py -- <npz> <out.json>
import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; z = np.load(a[0]); NC = z['NC'].astype(np.float64); NC /= np.linalg.norm(NC, axis=1, keepdims=True)
me = bpy.data.objects['EMP_DorsalFin'].data
cn = np.array([tuple(n.vector) for n in me.corner_normals])
ang = np.degrees(np.arccos(np.clip(np.sum(cn * NC, 1), -1, 1)))
lp = np.zeros(len(me.loops), np.int32)
for p in me.polygons:
    for li in p.loop_indices: lp[li] = p.index
out = {'n_gt_30': int((ang > 30).sum()), 'n_gt_10': int((ang > 10).sum()), 'big': []}
for li in np.argsort(-ang)[:40]:
    p = me.polygons[lp[li]]; v = me.vertices[me.loops[li].vertex_index].co
    out['big'].append({'deg': round(float(ang[li]), 1), 'pos': [round(c, 3) for c in v], 'face_n': [round(c, 2) for c in p.normal], 'new_n': [round(c, 2) for c in cn[li]], 'smooth': p.use_smooth})
json.dump(out, open(a[1], 'w'), indent=1); print('CHECK_DONE')
