import bpy, sys, json, math
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]; MODE = argv[1] if len(argv) > 1 else 'a'
D = bpy.data; sc = bpy.context.scene
for o in list(D.objects): D.objects.remove(o)
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0)); back = bpy.context.object
mb = D.materials.new('W'); mb.use_nodes = True; mb.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1); back.data.materials.append(mb)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.05)); g = bpy.context.object
x = D.materials.new('G'); x.use_nodes = True; p = x.node_tree.nodes['Principled BSDF']
p.inputs['Base Color'].default_value = (0.1, 0.11, 0.12, 1); p.inputs['Alpha'].default_value = 0.3; p.inputs['Roughness'].default_value = 0.05
info = {'mode': MODE}
if 'blend' in MODE:
    x.surface_render_method = 'BLENDED'
info['srm'] = x.surface_render_method
info['props'] = [pp.identifier for pp in bpy.types.Material.bl_rna.properties if 'blend' in pp.identifier or 'render_method' in pp.identifier or 'transparen' in pp.identifier]
g.data.materials.append(x)
sd = D.lights.new('S', 'SUN'); sd.energy = 3; so = D.objects.new('S', sd); sc.collection.objects.link(so); so.rotation_euler = (0.3, 0.2, 0)
cd = D.cameras.new('C'); cam = D.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (0, 0, 3); cam.rotation_euler = (0, 0, 0)
sc.render.resolution_x = sc.render.resolution_y = 100; sc.render.filepath = OUT + '.png'
bpy.ops.render.render(write_still=True)
im = D.images.load(OUT + '.png'); px = list(im.pixels)
def at(u, v):
    i = (v * 100 + u) * 4; return [round(c, 3) for c in px[i:i + 3]]
info['centre_glass'] = at(50, 50); info['corner_back'] = at(5, 5)
json.dump(info, open(OUT + '.json', 'w'))
