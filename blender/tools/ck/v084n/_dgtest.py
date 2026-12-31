# background API test: boolean evaluated in a scratch scene's depsgraph (no file saved)
import bpy, bmesh, json
D = bpy.data
SCR = D.scenes.new('T_SCR')
def mk(name, size, z):
    me = D.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=size); bm.to_mesh(me); bm.free()
    o = D.objects.new(name, me); SCR.collection.objects.link(o); o.location.z = z; return o
h = mk('H', 1.0, 0.0); c = mk('C', 0.5, 0.4)
md = h.modifiers.new('b', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = c
vl = SCR.view_layers[0]
r = {'dg_before': vl.depsgraph is not None}
try:
    dg = SCR.view_layers[0].depsgraph
    if dg is None:
        vl.update(); dg = vl.depsgraph
    r['dg_after_update'] = dg is not None
    if dg is not None:
        dg.update(); me = D.meshes.new_from_object(h.evaluated_get(dg)); r['faces'] = len(me.polygons)
except Exception as e:
    r['err'] = repr(e)
try:
    dg2 = bpy.context.evaluated_depsgraph_get(); r['ctx_scene'] = bpy.context.scene.name
except Exception as e:
    r['err2'] = repr(e)
json.dump(r, open(r"C:\dev\do328jet\blender\tools\ck\v084n\_dgtest.json", 'w'))
print('DGTEST', r)
