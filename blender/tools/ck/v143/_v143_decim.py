# DO328JET v1.43 - decimate the window moulding mesh (cloud marching-cubes output) in Blender, symmetric about BL 0.
#   blender -b --factory-startup --python _v143_decim.py -- <in.npz> <out.npz> <ratio>
import bpy, sys, numpy as np, json, time
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT, RATIO = a[0], a[1], float(a[2])
t0 = time.time(); Z = np.load(SRC); V = Z['V'].astype(np.float64); F = Z['F'].astype(np.int64)
me = bpy.data.meshes.new('mould'); me.from_pydata(V.tolist(), [], F.tolist()); me.validate(); me.update()
ob = bpy.data.objects.new('mould', me); bpy.context.scene.collection.objects.link(ob)
md = ob.modifiers.new('dec', 'DECIMATE'); md.decimate_type = 'COLLAPSE'; md.ratio = RATIO; md.use_symmetry = True; md.symmetry_axis = 'X'
md.use_collapse_triangulate = True
dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); m2 = ev.to_mesh()
m2.calc_loop_triangles()
V2 = np.array([v.co[:] for v in m2.vertices], np.float32)
F2 = np.array([t.vertices[:] for t in m2.loop_triangles], np.int32)
np.savez(OUT, V=V2, F=F2)
json.dump({'in_tris': int(len(F)), 'out_tris': int(len(F2)), 'out_verts': int(len(V2)), 's': round(time.time() - t0, 1)}, open(OUT + '.json', 'w'))
print('DECIM_DONE', len(F), len(F2))
