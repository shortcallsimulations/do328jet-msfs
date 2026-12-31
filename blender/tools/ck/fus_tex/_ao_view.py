# Look at baked FUSELAGE mesh maps on the low-poly mesh (2026-10-21): imports the Painter FBX, maps each given texture (UV_TEX) flat,
# Workbench renders (flat lighting, texture colour) from fixed cameras.  Background only, nothing saved.
#   usage: blender -b --factory-startup --python _ao_view.py -- <FUSELAGE.fbx> <out_dir> <tag1>=<png1> [<tag2>=<png2> ...]
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; FBX, OUT = a[0], a[1]; TEX = [s.split('=', 1) for s in a[2:]]
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.fbx(filepath=FBX)
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'TEXTURE'; sh.background_type = 'WORLD'
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.color = (0.25, 0.3, 0.35)
sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
mat = bpy.data.materials.new('VIEW'); mat.use_nodes = True; nt = mat.node_tree
img_node = nt.nodes.new('ShaderNodeTexImage'); uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs['UV'], img_node.inputs['Vector']); nt.links.new(img_node.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
nt.nodes.active = img_node
for o in obs:
    o.data.materials.clear(); o.data.materials.append(mat)
cam_d = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_d); sc.collection.objects.link(cam); sc.camera = cam
# Blender import axes: FBX from Blender with default axes round-trips, so model coords are kept (X=BL, Y=STA, Z=WL)
VIEWS = {'lh_side': ((14.0, 9.0, 2.6), (0.0, 9.0, 2.4), 32), 'lh_34fwd_top': ((9.0, -2.0, 7.5), (0.0, 6.0, 2.6), 40),
         'top': ((0.0, 10.5, 30.0), (0.0, 10.5, 2.5), 34), 'lh_34aft_top': ((8.0, 25.0, 8.0), (0.0, 14.0, 3.0), 40),
         'nose_lh': ((4.5, 0.2, 4.2), (0.0, 3.4, 2.8), 40), 'rh_34fwd_low': ((-9.0, -1.0, 0.6), (0.0, 7.0, 2.0), 40)}
res = {}
for tag, png in TEX:
    img_node.image = bpy.data.images.load(png, check_existing=False)
    for vn, (C, T, fov) in VIEWS.items():
        cam.location = C; d = Vector(T) - Vector(C); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam_d.angle = math.radians(fov)
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (tag, vn)); bpy.ops.render.render(write_still=True); res.setdefault(tag, []).append(vn)
json.dump(res, open(os.path.join(OUT, '_ao_view.json'), 'w'))
print('AO_VIEW_DONE', res)
