# Wing-underside pass: textured Cycles renders of the paint-kit model r2 (= the deployed LOD00 shell + shipped maps) from views given in
# MAIN-model coordinates (X +left, Y STA aft, Z WL; PK = main + (0, -9.885, -2.5)).  Read-only on the PK file (never saved).
#   blender -b --factory-startup <pk.blend> --python pk_views.py -- <views.json> <out dir> [samples]
import bpy, sys, json, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT = a[0], a[1]; SAMP = int(a[2]) if len(a) > 2 else 64
os.makedirs(OUT, exist_ok=True)
OFF = Vector((0.0, -9.885, -2.5))
sc = bpy.data.scenes.new('wu_views') if not bpy.data.scenes else bpy.data.scenes[0]
bpy.context.window_manager  # noqa
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name not in sc.collection.objects and 'Glass' not in o.name:
        sc.collection.objects.link(o)
# ground plane (light concrete) for bounce light under the wing
me = bpy.data.meshes.new('wu_ground'); s = 200.0; z = 0.56 - 2.5
me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
g = bpy.data.objects.new('wu_ground', me); sc.collection.objects.link(g)
gm = bpy.data.materials.new('wu_ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.10, 0.10, 0.10, 1); gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
me.materials.append(gm)
V = json.load(open(VJ))
w = bpy.data.worlds.new('wu_world'); sc.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); bg = nt.nodes['Background']; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.22
try: sky.sky_type = 'NISHITA'
except Exception: pass
sun = bpy.data.lights.new('wu_sun', 'SUN'); sun.energy = 2.2; sun.angle = math.radians(1.0)
so = bpy.data.objects.new('wu_sun', sun); sc.collection.objects.link(so)
cam = bpy.data.cameras.new('wu_cam'); co = bpy.data.objects.new('wu_cam', cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'HIP'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU setup', e)
sc.view_settings.exposure = -0.3
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
done = []
for v in V:
    eye = Vector(v['eye']) + OFF; tgt = Vector(v['tgt']) + OFF
    co.location = eye; d = (tgt - eye).normalized()
    co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    if v.get('roll'): 
        from mathutils import Quaternion
        co.rotation_quaternion = co.rotation_quaternion @ Quaternion((0, 0, 1), math.radians(v['roll']))
    cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36.0; cam.lens = 18.0 / math.tan(math.radians(v.get('hfov', 70)) / 2)
    cam.clip_start = 0.05; cam.clip_end = 500
    sc.render.resolution_x, sc.render.resolution_y = v.get('res', [1600, 1200]); sc.render.resolution_percentage = 100
    el, az = v.get('sun', [35, 120]); so.rotation_euler = (math.radians(90 - el), 0, math.radians(az))
    sc.render.filepath = os.path.join(OUT, v['name'] + '.png'); sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True); done.append(v['name']); print('VIEW', v['name'], flush=True)
json.dump({'done': done}, open(os.path.join(OUT, '_views_done.json'), 'w'))
