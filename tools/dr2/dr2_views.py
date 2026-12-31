# dr2 door-surround review renders (our model only): Cycles, door open (frame 100), env occluder hidden.
#   blender -b <blend> --python dr2_views.py -- <out dir> <prefix> [samples]
import bpy, sys, os, json, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, PRE = a[0], a[1]; SAMP = int(a[2]) if len(a) > 2 else 64
os.makedirs(OUT, exist_ok=True)
TINT = len(a) > 3 and a[3] == 'tint'          # review aid: new lining light blue, frame stops dark grey
ONLY = a[4].split(',') if len(a) > 4 else None
sc = bpy.context.scene; sc.frame_set(100)
if TINT:
    def flat(name, rgb, metal=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = 0.5; return m
    jl = bpy.data.objects.get('FUS_DoorJambMain_L')
    if jl: jl.data.materials[0] = flat('dr2_tint', (0.35, 0.62, 0.95))
    fr = bpy.data.objects['FUS_DoorFrameMain_L']; fr.data.materials[1] = flat('dr2_stop', (0.12, 0.12, 0.13), 0.0)
for o in bpy.data.objects:
    if o.name.startswith('INT_EnvOccluder') or o.name.startswith('CUT') or (o.users_collection and any(c.name.startswith('CUT') for c in o.users_collection)):
        o.hide_render = True
me = bpy.data.meshes.new('dr2_ground'); s = 60.0; z = 0.56
me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
g = bpy.data.objects.new('dr2_ground', me); sc.collection.objects.link(g)
gm = bpy.data.materials.new('dr2_ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.18, 0.18, 0.18, 1); me.materials.append(gm)
w = bpy.data.worlds.new('dr2_world'); sc.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); bg = nt.nodes['Background']; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.25
sun = bpy.data.lights.new('dr2_sun', 'SUN'); sun.energy = 2.5; so = bpy.data.objects.new('dr2_sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(40), 0, math.radians(200))
cam = bpy.data.cameras.new('dr2_cam'); co = bpy.data.objects.new('dr2_cam', cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.seed = 3
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'HIP'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU', e)
sc.view_settings.exposure = -0.2
V = [('fwd_out', (5.2, 1.2, 2.3), (1.1, 5.86, 2.6), 30), ('aft_jamb', (2.6, 4.2, 2.5), (1.1, 5.86, 2.6), 45),
     ('fwd_jamb', (2.6, 7.0, 2.5), (1.1, 5.09, 2.6), 45), ('face', (3.6, 5.48, 2.4), (1.0, 5.48, 2.55), 45),
     ('aft_close', (1.9, 5.2, 2.45), (1.12, 5.866, 2.5), 50)]
for n, e, t, hf in V:
    if ONLY and n not in ONLY: continue
    e = Vector(e); t = Vector(t); co.location = e; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (t - e).normalized().to_track_quat('-Z', 'Y')
    cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 18 / math.tan(math.radians(hf) / 2); cam.clip_start = 0.02
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1050
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (PRE, n)); bpy.ops.render.render(write_still=True); print('VIEW', n, flush=True)
json.dump({'done': [v[0] for v in V]}, open(os.path.join(OUT, '_%s_done.json' % PRE), 'w'))
