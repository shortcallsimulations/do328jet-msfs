# v1.99 review renders (our model only - no photo is copied or traced): Cycles, NACELLES-set objects shown with the deployed default
# NAC albedo x AO (so dark texels read dark and painted parts carry the livery paint), everything else in its .blend material.
# Views: the two solved cabin-window cameras (pinhole P0 of IMG_9509 / IMG_9513 - LH engine, inboard side), and outside views of the
# LH engine: side from outboard-low, front-outboard-low, outboard pylon face, tube close-up, blade close-up.
#   blender -b <blend> --python v199_views.py -- <out dir> <prefix> [samples]
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUT, PRE = a[0], a[1]; SAMP = int(a[2]) if len(a) > 2 else 48; ONLY = set(a[3].split(',')) if len(a) > 3 else None
os.makedirs(OUT, exist_ok=True)
TEX = r'C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture'
TS = json.load(open(r'C:\dev\do328jet\_stage\v196\texsets_v196.json', encoding='utf-8'))
def objs_of(v):
    if isinstance(v, dict):
        for k in ('objects', 'objs', 'members'):
            if k in v: return v[k]
    return v if isinstance(v, list) else []
NACSET = set(objs_of(TS['NACELLES'])) | {'PYL_OutbdMarks_L', 'PYL_OutbdMarks_R'}
sc = bpy.context.scene; sc.frame_set(0)
for o in bpy.data.objects:
    if o.name.startswith('INT_') or o.name.startswith('CUT') or (o.users_collection and any(c.name.startswith('CUT') for c in o.users_collection)):
        o.hide_render = True
m = bpy.data.materials.new('rv_nac'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
ia = nt.nodes.new('ShaderNodeTexImage'); ia.image = bpy.data.images.load(os.path.join(TEX, 'DO328_NAC_ALBD.PNG'))
ic = nt.nodes.new('ShaderNodeTexImage'); ic.image = bpy.data.images.load(os.path.join(TEX, 'DO328_NAC_COMP.PNG')); ic.image.colorspace_settings.name = 'Non-Color'
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs[0], ia.inputs[0]); nt.links.new(uvn.outputs[0], ic.inputs[0])
sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ic.outputs[0], sep.inputs[0])
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
nt.links.new(ia.outputs[0], mul.inputs['A']); nt.links.new(sep.outputs[0], mul.inputs['B'])
nt.links.new(mul.outputs['Result'], b.inputs['Base Color']); nt.links.new(sep.outputs[1], b.inputs['Roughness']); nt.links.new(sep.outputs[2], b.inputs['Metallic'])
shown = []
for o in bpy.data.objects:
    if o.name in NACSET and o.type == 'MESH':
        for i in range(len(o.material_slots)): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = m
        shown.append(o.name)
me = bpy.data.meshes.new('rv_ground'); s = 60.0; z = 0.56
me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
g = bpy.data.objects.new('rv_ground', me); sc.collection.objects.link(g)
gm = bpy.data.materials.new('rv_ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.30, 0.30, 0.30, 1); me.materials.append(gm)
w = bpy.data.worlds.new('rv_world'); sc.world = w; w.use_nodes = True; wt = w.node_tree
sky = wt.nodes.new('ShaderNodeTexSky'); bg = wt.nodes['Background']; wt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.30
sun = bpy.data.lights.new('rv_sun', 'SUN'); sun.energy = 2.5; so = bpy.data.objects.new('rv_sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(40), 0, math.radians(150))
cam = bpy.data.cameras.new('rv_cam'); co = bpy.data.objects.new('rv_cam', cam); sc.collection.objects.link(co); sc.camera = co
cam.clip_start = 0.02; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.seed = 3
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'HIP'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU', e)
sc.view_settings.exposure = -0.1
P0 = {'cabin09': [1.1788690215750035, 11.370626450536832, 3.005921206008898, 1.0775444608330864, -1.6084401126138221, 1.587149819571684, 1738.1091878305122, 1312.6350934549073, 604.9999942392399],
      'cabin13': [1.1752989341313378, 11.258023703793688, 3.0664379305491827, 1.1799693211913667, -1.532611646146673, 1.5341237855533203, 1740.2853149663774, 1312.9656215984678, 604.9675082887487]}
def pinhole(p, W=2622, H=1206):
    rv = Vector(p[3:6]); R = Matrix.Rotation(rv.length, 3, rv.normalized())          # world -> camera (x right, y down, z forward)
    right, down, fwd = R[0], R[1], R[2]
    Mr = Matrix((right, -down, -fwd)).transposed()
    co.matrix_world = Matrix.Translation(Vector(p[0:3])) @ Mr.to_4x4()
    cam.lens = p[6] / W * 36; cam.shift_x = (W / 2 - p[7]) / W; cam.shift_y = (p[8] - H / 2) / W
    sc.render.resolution_x, sc.render.resolution_y = W, H
def look(eye, tgt, lens, res=(1600, 1000)):
    co.matrix_world = Matrix.Translation(Vector(eye)) @ (Vector(tgt) - Vector(eye)).normalized().to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    cam.lens = lens; cam.shift_x = cam.shift_y = 0; sc.render.resolution_x, sc.render.resolution_y = res
VIEWS = [('cabin09', lambda: pinhole(P0['cabin09'])), ('cabin13', lambda: pinhole(P0['cabin13'])),
         ('side_outbd', lambda: look((12.0, 9.2, 1.70), (3.55, 9.2, 2.65), 60)),
         ('front_low', lambda: look((5.3, 6.4, 1.45), (3.5, 8.4, 2.35), 32)),
         ('pyl_outbd', lambda: look((5.0, 7.7, 2.75), (3.72, 9.2, 3.52), 45)),
         ('pyl_marks', lambda: look((4.45, 9.0, 3.30), (3.715, 9.58, 3.57), 60, (1400, 1000))),
         ('tube_close', lambda: look((2.85, 11.25, 2.70), (3.555, 10.68, 3.22), 60, (1400, 1000))),
         ('blade_close', lambda: look((2.2, 8.45, 1.75), (3.37, 8.45, 2.22), 55, (1400, 1000)))]
done = []
for name, setup in [v for v in VIEWS if ONLY is None or v[0] in ONLY]:
    setup(); sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (PRE, name)); bpy.ops.render.render(write_still=True); done.append(name); print('VIEW', name, flush=True)
json.dump({'done': done, 'nac_objects_shown': sorted(shown)}, open(os.path.join(OUT, '_%s_done.json' % PRE), 'w'), indent=1)
