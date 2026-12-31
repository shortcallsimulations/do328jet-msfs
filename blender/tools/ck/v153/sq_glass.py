"""sq_glass.py (BACKGROUND): v1.53 step d - window moulding off the cockpit glass.
CKPT_WinMould faces lie on GLASS_Cockpit (back-to-back, many < 0.5 mm) around the window edges; the blended glass and the opaque moulding
share the depth there, so the sim draws them in random order = speckles along the frame edges.  Moulding vertices within 1.0 mm of the
glass (antiparallel normals) move 1.2 mm along their own normal (toward the cabin).
usage: blender -b <in.blend> --factory-startup --python sq_glass.py -- <out.blend> <report.json>"""
import bpy, bmesh, sys, json, hashlib
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'src': D.filepath, 'src_md5': md5(D.filepath)}
g = D.objects['GLASS_Cockpit']; oe = g.evaluated_get(dg); me = oe.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(g.matrix_world); oe.to_mesh_clear()
TG = BVHTree.FromBMesh(bm); bm.free()
o = D.objects['CKPT_WinMould']
if o.data.users > 1: o.data = o.data.copy()
M = o.matrix_world; Mi = M.inverted(); N3 = M.inverted().transposed().to_3x3()
bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); n = 0; dd = []
for v in bm.verts:
    p = M @ v.co; nv = (N3 @ v.normal).normalized()
    loc, nb, i, d = TG.find_nearest(p, 0.0010)
    if loc is None or nv.dot(nb) > -0.8: continue
    v.co = Mi @ (p + nv * 0.0012); n += 1; dd.append(d)
bm.to_mesh(o.data); bm.free(); o.data.update()
o['detail_v153d'] = 'v1.53 (2026-11-11) step d: moulding vertices on the cockpit glass moved 1.2 mm toward the cabin (no glass / moulding speckle)'
R['moved'] = n; R['d_mm_max'] = round(max(dd) * 1000, 2) if dd else None
vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = md5(OUT)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_GLASS', json.dumps(R))
