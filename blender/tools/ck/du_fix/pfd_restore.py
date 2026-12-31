# PFD bezel top-corner restore (review build, background; the main file is never saved).
# Puts back the vertices tools/ck/cr/jn_clip.py pulled in on CKPT_DU_PFD_L/R_Bezel (v0.81 cockpit lift) from the pre-lift file
# (DO328JET_Exterior_pre_cr.blend, dumped to pfd_pre_cr.json as object-local coords; same topology + UVs). Since then the panel moved
# aft 134 mm, so the original corners sit ~84 mm inside the nose skin (checked 2026-11-12).
#   blender -b <main.blend> --python pfd_restore.py -- <pfd_pre_cr.json> <out.blend> [apply_main]
import bpy, json, sys
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; P = json.load(open(a[0])); OUT = a[1]
EXPECT = {'L': 27, 'R': 25}; rep = {}
for s in 'LR':
    o = bpy.data.objects['CKPT_DU_PFD_%s_Bezel' % s]; me = o.data
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    pre = np.array(P[s]['co']); assert pre.shape == co.shape, (s, pre.shape, co.shape)
    idx = np.where(np.linalg.norm(co - pre, axis=1) > 1e-5)[0]
    assert len(idx) == EXPECT[s], (s, len(idx))
    co[idx] = pre[idx]; me.vertices.foreach_set('co', co.ravel()); me.update()
    o['pfd_top_restore'] = '2026-11-12: %d verts back to pre-clip (jn_clip undone)' % len(idx)
    if 'jn_clip' in o.keys(): del o['jn_clip']
    rep[s] = int(len(idx))
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=False)
print('RESTORE_DONE', rep)
