# DO328JET v1.07 end-to-end look: import the TEST-exported exterior glTF (blender\_v107view\model, textures in ..\texture - the
# normal map there is the OpenGL twin, as Blender's importer reads it) into an empty scene and render it with the same cameras as
# tools/ck/fus_tex/_fus_pbr_view.py (shifted by the MSFS datum REF).  Factory startup, nothing saved.
#   usage: blender -b --factory-startup --python _v107_view.py -- <gltf> <out_dir> <tag>
import bpy, sys, os, math
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT, TAG = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
REF = Vector((0.0, 9.887, 2.50))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene; sc.frame_set(0)
imgs = sorted(i.name + ':' + str(i.size[:]) for i in bpy.data.images); print('IMAGES', imgs)
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.8
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(1.0); sun = bpy.data.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
VIEWS = {'ext_34_front_L': ((9.5, -3.5, 4.2), (0.0, 8.5, 2.5), 38, (60, 35)),
         'mlg_fairing_L': ((3.2, 9.3, 1.0), (1.0, 10.6, 1.55), 42, (60, 20)),
         'nose_L': ((2.4, 0.6, 3.1), (0.6, 3.0, 2.7), 44, (60, 30)),
         'skin_close_L': ((1.95, 7.2, 2.95), (1.15, 7.5, 2.85), 22, (70, 12)),
         'ext_34_rear_R': ((-9.0, 26.0, 4.5), (0.0, 13.0, 2.6), 40, (120, 35))}
for vn, (C, T, fov, (az, el)) in VIEWS.items():
    cam.location = Vector(C) - REF; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('V107_VIEW_DONE')
