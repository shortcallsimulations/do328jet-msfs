# DO328JET nose fix - READ-ONLY clearance survey of the upper nose (live Blender exec, ~seconds).
# Grid over BL 0..1.0 (step 0.01) x STA 2.0..3.8 (step 0.0125):
#   out  = outer skin height (first hit straight down on FUS_Fuselage), inn = inner wall height (next hit below),
#   imax = highest vertex of any rendered INTERIOR object (collections INT_*) in the cell that lies below the outer skin (= what a
#          lowered skin could hit), with its object name.   Mirrored LH/RH: cells use |x|.
import bpy, bmesh, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = r"C:\dev\do328jet\blender\tools\ck\nd\_nd_clear.json"
dg = bpy.context.evaluated_depsgraph_get()
o = bpy.data.objects['FUS_Fuselage']; oe = o.evaluated_get(dg); me = oe.to_mesh()
bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); oe.to_mesh_clear()
bvh = BVHTree.FromBMesh(bm)
XS = np.round(np.arange(0.0, 1.0001, 0.01), 4); YS = np.round(np.arange(2.0, 3.8001, 0.0125), 5)
out = np.full((len(YS), len(XS)), np.nan); inn = np.full_like(out, np.nan)
for i, y in enumerate(YS):
    for j, x in enumerate(XS):
        h = bvh.ray_cast(Vector((x, y, 6.0)), Vector((0, 0, -1)))
        if h[0] is None: continue
        out[i, j] = h[0].z
        h2 = bvh.ray_cast(h[0] + Vector((0, 0, -0.0005)), Vector((0, 0, -1)), 0.2)
        if h2[0] is not None: inn[i, j] = h2[0].z
bm.free()
imax = np.full_like(out, np.nan); iname = {}
cols = [c for c in bpy.data.collections if c.name.startswith('INT_')]
seen = set()
for c in cols:
    for ob in c.all_objects:
        if ob.name in seen or ob.type != 'MESH' or ob.hide_render or ob.get('msfs_env_occluder'): continue
        seen.add(ob.name)
        bb = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        if max(v.y for v in bb) < 2.0 or min(v.y for v in bb) > 3.8 or max(v.z for v in bb) < 2.2 or min(abs(v.x) for v in bb) > 1.0 and min(v.x for v in bb) > 0: continue
        oe = ob.evaluated_get(dg)
        try: m2 = oe.to_mesh()
        except Exception: continue
        n = len(m2.vertices)
        if n == 0: oe.to_mesh_clear(); continue
        co = np.empty(n*3); m2.vertices.foreach_get('co', co); co = co.reshape(-1, 3); oe.to_mesh_clear()
        M = np.array(ob.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
        sel = (W[:, 1] >= 2.0) & (W[:, 1] <= 3.8) & (np.abs(W[:, 0]) <= 1.0) & (W[:, 2] >= 2.2)
        if not sel.any(): continue
        W = W[sel]; jj = np.clip(np.round(np.abs(W[:, 0])/0.01).astype(int), 0, len(XS)-1); ii = np.clip(np.round((W[:, 1]-2.0)/0.0125).astype(int), 0, len(YS)-1)
        o_ = out[ii, jj]; ok = ~np.isnan(o_) & (W[:, 2] <= o_ + 0.002)
        if not ok.any(): continue
        tmp = np.full(out.size, -np.inf); np.maximum.at(tmp, ii[ok]*len(XS)+jj[ok], W[ok, 2]); tmp = tmp.reshape(out.shape)
        upd = np.isfinite(tmp) & (np.isnan(imax) | (tmp > np.nan_to_num(imax, nan=-np.inf)))
        imax[upd] = tmp[upd]
        for a_, b_ in zip(*np.where(upd)): iname['%d,%d' % (a_, b_)] = ob.name
json.dump({'XS': XS.tolist(), 'YS': YS.tolist(), 'out': np.where(np.isnan(out), None, np.round(out, 5)).tolist(),
           'inn': np.where(np.isnan(inn), None, np.round(inn, 5)).tolist(), 'imax': np.where(np.isnan(imax), None, np.round(imax, 5)).tolist(),
           'iname': iname, 'n_objects': len(seen)}, open(OUT, 'w'))
RESULT = {'ok': True, 'objects': len(seen)}
