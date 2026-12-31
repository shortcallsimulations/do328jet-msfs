# EEVEE review renders for the cockpit audit (background Blender on a main copy; nothing saved).
#   blender -b <main copy> --factory-startup --python ck_rend.py -- <views.json> <outdir>
# views.json: {name: {"eye": [x,y,z], "tgt": [x,y,z], "fov": deg, "hide": "regex" (optional), "w": px, "h": px,
#                     "cull": true -> material backface culling as the sim (single-sided objects), "frame": n}}
import bpy, sys, math, os, json, time, re
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; VJ = json.load(open(A[0])); OUT = A[1]; os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene; T0 = time.time(); LOG = {}
for m in bpy.data.materials:
    if m.name.startswith('M_Fleece'): continue
    if not m.use_nodes: m.use_nodes = True
    bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bs is None: continue
    if not bs.inputs['Base Color'].is_linked: bs.inputs['Base Color'].default_value = tuple(m.diffuse_color)
    if not bs.inputs['Metallic'].is_linked: bs.inputs['Metallic'].default_value = m.metallic
    if not bs.inputs['Roughness'].is_linked: bs.inputs['Roughness'].default_value = max(m.roughness, 0.25)
    try: bs.inputs['Emission Strength'].default_value = 0.0
    except Exception: pass
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: scn.render.engine = eng; break
    except Exception: pass
try: scn.eevee.taa_render_samples = 48
except Exception: pass
try: scn.eevee.use_shadows = True; scn.eevee.use_raytracing = True
except Exception: pass
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'
world = bpy.data.worlds.new('_AUDW'); scn.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.55, 0.60, 0.68, 1); bg.inputs[1].default_value = float(globals().get('WORLD_E', 0.30))
cam_d = bpy.data.cameras.new('_AUDCAM'); cam = bpy.data.objects.new('_AUDCAM', cam_d); scn.collection.objects.link(cam); scn.camera = cam
cam_d.clip_start = 0.005; cam_d.clip_end = 100
def light(name, kind, loc, tgt, energy, size=0.6):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy
    if kind == 'AREA': ld.size = size
    o = bpy.data.objects.new(name, ld); scn.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
light('_A1', 'AREA', (0.0, 3.9, 3.35), (0, 3.6, 2.2), 28, 1.0); light('_A2', 'POINT', (0.45, 3.6, 3.0), (0, 0, 0), 5)
light('_A3', 'POINT', (-0.45, 3.6, 3.0), (0, 0, 0), 5); light('_A4', 'POINT', (0.0, 4.6, 3.1), (0, 0, 0), 6)
light('_A5', 'POINT', (0.3, 3.2, 2.3), (0, 0, 0), 1.5); light('_A6', 'POINT', (-0.3, 3.2, 2.3), (0, 0, 0), 1.5)
ALL = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE')]; HID0 = {o.name: o.hide_render for o in ALL}
_sd = bpy.data.lights.new('_SUN', 'SUN'); _sd.energy = 3.5; _sd.angle = 0.02; SUN = bpy.data.objects.new('_SUN', _sd); scn.collection.objects.link(SUN)
SUN.rotation_euler = (math.radians(50), 0, math.radians(120)); INL = [o for o in scn.collection.objects if o.name.startswith('_A')]
ROOF = re.compile(r'^(CKPT_Ceil|OH_|CKPT_Lining|CKPT_Overhead|CKPT_RoofHatch|BAKE_)')
for name, v in VJ.items():
    t1 = time.time(); hide = re.compile(v['hide']) if v.get('hide') else None
    for o in ALL: o.hide_render = HID0[o.name] or bool(hide and hide.search(o.name))
    scn.frame_set(int(v.get('frame', 0)))
    ext = bool(v.get('sun')); SUN.hide_render = not ext; bg.inputs[1].default_value = 1.0 if ext else float(globals().get('WORLD_E', 0.30))
    for l in INL: l.hide_render = ext
    if ext and v.get('sun_rot'): SUN.rotation_euler = [math.radians(x) for x in v['sun_rot']]
    eye = Vector(v['eye']); d = (Vector(v['tgt']) - eye).normalized(); cam.location = eye
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam_d.angle = math.radians(v['fov'])
    scn.render.resolution_x, scn.render.resolution_y = v.get('w', 1600), v.get('h', 1200); scn.render.resolution_percentage = 100
    scn.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    LOG[name] = round(time.time() - t1, 1)
LOG['t'] = round(time.time() - T0, 1)
json.dump(LOG, open(os.path.join(OUT, 'render_log.json'), 'w'), indent=1)
open(os.path.join(OUT, '_done.txt'), 'w').write('ok')
