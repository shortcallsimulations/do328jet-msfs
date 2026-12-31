# DO328JET v12.2 patch: re-mesh FUS_Dorsal (bottom kept above the cabin lining) and EMP_DorsalFin (bottom WL 3.615 over the
# cabin) IN PLACE - objects, modifiers and booleans untouched - then rebuild the cabin (build_cabin.py).
import bpy, bmesh, math
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'PATCH_DORSAL': True}
exec(open(SCR+r"\build_fus.py", encoding="utf-8").read(), g)
NS = {}
exec(open(SCR+r"\tail_geom.py", encoding="utf-8").read(), NS); NS['TG'] = NS
exec(open(SCR+r"\emp_mesh.py", encoding="utf-8").read(), NS)
V, F = NS['dorsal_fin']()
o = bpy.data.objects["EMP_DorsalFin"]; old = o.data
me = bpy.data.meshes.new("EMP_DorsalFin_new"); me.from_pydata(V, [], F); me.update()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
for m in old.materials: me.materials.append(m)
o.data = me; bpy.data.meshes.remove(old); me.name = "EMP_DorsalFin"
bpy.ops.wm.save_mainfile()
result = {"dorsal_verts": len(bpy.data.objects["FUS_Dorsal"].data.vertices), "dfin_verts": len(me.vertices)}
