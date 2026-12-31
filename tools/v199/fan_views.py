# fan / spinner check renders (our model only): head-on into the LH inlet and a front-outboard-low 3/4 view.
#   blender -b <blend> --python fan_views.py -- <out dir>
import bpy, sys, os, math
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; sc.frame_set(0)
for o in bpy.data.objects:
    if o.name.startswith('INT_') or o.name.startswith('CUT') or (o.users_collection and any(c.name.startswith('CUT') for c in o.users_collection)): o.hide_render = True
w = bpy.data.worlds.new('fv_world'); sc.world = w; w.use_nodes = True; wt = w.node_tree
sky = wt.nodes.new('ShaderNodeTexSky'); bg = wt.nodes['Background']; wt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
sun = bpy.data.lights.new('fv_sun', 'SUN'); sun.energy = 2.5; so = bpy.data.objects.new('fv_sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(60), 0, math.radians(185))
cam = bpy.data.cameras.new('fv_cam'); co = bpy.data.objects.new('fv_cam', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = 0.02
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'HIP'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU', e)
def look(eye, tgt, lens, res):
    co.matrix_world = Matrix.Translation(Vector(eye)) @ (Vector(tgt) - Vector(eye)).normalized().to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    cam.lens = lens; sc.render.resolution_x, sc.render.resolution_y = res
for name, eye, tgt, lens, res in (('fan_headon', (3.556, 5.9, 2.86), (3.556, 7.9, 2.86), 50, (1200, 1200)),
                                  ('fan_34', (4.6, 5.6, 1.9), (3.556, 7.7, 2.75), 40, (1200, 1200))):
    look(eye, tgt, lens, res); sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True); print('VIEW', name, flush=True)
