# DO328JET v1.09 end-to-end look (t2: controls at neutral, whole-aircraft views added): import the TEST-exported exterior glTF (blender\_v109view\model, textures in ..\texture: the package
# textures + the new WNG / TAIL / NAC maps; FUS normal map = the OpenGL twin as Blender reads it) into an empty scene and render views of
# the painted wings, tail and nacelles (cameras as review/wtn renders, shifted by the MSFS datum REF).  Factory startup, nothing saved.
#   usage: blender -b --factory-startup --python _v109_view.py -- <gltf> <out_dir> <tag>
import bpy, sys, os, math, json, re
import numpy as np
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT, TAG = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
REF = Vector((0.0, 9.887, 2.50))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene; sc.frame_set(0)
# v1.09 t2: the exported static pose is key 0 of every clip (rudder / elevators / ailerons at full travel).  Put the primary controls
# and their tabs at the clip's middle key (= neutral, 50 of 0..100) straight from the glTF data; everything else stays at key 0.
G = json.load(open(GL)); BIN = open(os.path.join(os.path.dirname(GL), G['buffers'][0]['uri']), 'rb').read()
def _acc(i):
    a = G['accessors'][i]; bv = G['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
    return np.frombuffer(BIN, dtype=np.float32, count=a['count'] * n, offset=bv.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], n)
CTRL = re.compile(r'rudder|elevator|aileron|trim_tab', re.I); POSED = {}
for an in G['animations']:
    if not CTRL.search(an['name']): continue
    for ch in an['channels']:
        ni = ch['target'].get('node'); pth = ch['target']['path']; nm = G['nodes'][ni].get('name'); ob = bpy.data.objects.get(nm)
        if ob is None or pth not in ('translation', 'rotation', 'scale'): continue
        v = _acc(an['samplers'][ch['sampler']]['output']); v = v[len(v) // 2]
        if ob.animation_data: ob.animation_data_clear()
        if pth == 'translation': ob.location = (v[0], -v[2], v[1])
        elif pth == 'rotation': ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = (v[3], v[0], -v[2], v[1])
        else: ob.scale = (v[0], v[2], v[1])
        POSED.setdefault(nm, []).append(an['name'] + ':' + pth)
print('POSED', json.dumps(POSED))
bpy.context.view_layer.update()
print('IMAGES', sorted(i.name + ':' + str(i.size[:]) for i in bpy.data.images))
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.8
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(1.0); sun = bpy.data.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 300
VIEWS = {'q_front_L': ('persp', (12.0, 1.0, 8.0), (4.5, 9.8, 3.6), 42, (60, 45)),
         'q_rear_R': ('persp', (-13.0, 20.0, 8.5), (-4.5, 10.5, 3.8), 42, (120, 45)),
         'tail_L': ('persp', (9.0, 24.0, 6.0), (0.0, 19.5, 5.2), 40, (80, 30)),
         'tail_q': ('persp', (5.5, 26.5, 9.5), (0.0, 21.0, 6.5), 45, (60, 40)),
         'nac_L_out': ('persp', (7.5, 6.0, 2.6), (3.56, 9.0, 2.9), 45, (60, 25)),
         'nac_L_in': ('persp', (0.8, 5.8, 1.6), (3.56, 9.0, 2.9), 45, (-60, 20)),
         'wing_under_L': ('persp', (6.0, 5.5, 0.5), (5.5, 10.2, 3.7), 50, (60, -40)),
         'flaps_L': ('persp', (5.0, 15.0, 6.5), (4.0, 10.9, 3.8), 40, (60, 50)),
         'nac_exhaust_L': ('persp', (5.5, 12.5, 2.2), (3.56, 10.0, 2.9), 40, (60, 20)),
         'whole_q': ('persp', (24.0, -9.0, 10.0), (0.0, 10.5, 3.2), 40, (60, 45)),
         'whole_rear': ('persp', (-22.0, 33.0, 10.0), (0.0, 11.0, 3.2), 40, (120, 45))}
for vn, (kind, C, T, f, (az, el)) in VIEWS.items():
    cam.location = Vector(C) - REF; cd.type = 'PERSP'; cd.angle = math.radians(f)
    cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('V109_VIEW_DONE')
