# rails swap review frames (our model only): Cycles, the door at frames 90 / 91 / 91.5 / 92 / 92.5 / 93 (where the open rails grow in
# and the stowed rails shrink away), one wide view from outboard that also covers the nose (the old pivot at STA 0).
#   blender -b <blend> --python rails_views.py -- <out dir> <prefix> [samples]
import bpy, sys, os, json, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, PRE = a[0], a[1]; SAMP = int(a[2]) if len(a) > 2 else 32
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
for o in bpy.data.objects:
    if o.name.startswith('INT_EnvOccluder') or o.name.startswith('CUT') or (o.users_collection and any(c.name.startswith('CUT') for c in o.users_collection)):
        o.hide_render = True
# rails in a strong colour so the swap reads in an untextured render (review aid only)
m = bpy.data.materials.new('rails_tint'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.95, 0.35, 0.05, 1); b.inputs['Roughness'].default_value = 0.5
for n in ('DOOR_MainRails_L', 'DOOR_MainRailsStowed_L'):
    o = bpy.data.objects[n]
    for i in range(len(o.material_slots)): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = m
me = bpy.data.meshes.new('rv_ground'); s = 60.0; z = 0.56
me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
g = bpy.data.objects.new('rv_ground', me); sc.collection.objects.link(g)
gm = bpy.data.materials.new('rv_ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.18, 0.18, 0.18, 1); me.materials.append(gm)
w = bpy.data.worlds.new('rv_world'); sc.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); bg = nt.nodes['Background']; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.25
sun = bpy.data.lights.new('rv_sun', 'SUN'); sun.energy = 2.5; so = bpy.data.objects.new('rv_sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(40), 0, math.radians(200))
cam = bpy.data.cameras.new('rv_cam'); co = bpy.data.objects.new('rv_cam', cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.seed = 3
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'HIP'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU', e)
sc.view_settings.exposure = -0.2
e = Vector((7.0, 3.6, 2.6)); t = Vector((1.0, 3.9, 2.3))
co.location = e; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (t - e).normalized().to_track_quat('-Z', 'Y')
cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 18 / math.tan(math.radians(72) / 2); cam.clip_start = 0.05
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
done = []
for fr in (90.0, 91.0, 91.5, 92.0, 92.5, 93.0):
    sc.frame_set(int(fr), subframe=fr - int(fr))
    sc.render.filepath = os.path.join(OUT, '%s_f%05.1f.png' % (PRE, fr)); bpy.ops.render.render(write_still=True); done.append(fr); print('FRAME', fr, flush=True)
json.dump({'done': done}, open(os.path.join(OUT, '_%s_done.json' % PRE), 'w'))
