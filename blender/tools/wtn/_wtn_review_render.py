# DO328JET step 2 review renders: open the REVIEW COPY (UV_TEX written on the WINGS / TAIL / NACELLES objects), give each set its test
# texture on UV_TEX (base colour), everything else plain grey, interior hidden; EEVEE, sun + sky.  Nothing saved.
#   usage: blender -b <review_copy.blend> --python _wtn_review_render.py -- <tex_dir> <out_dir> <tag> [view,view,...]
import bpy, sys, os, math, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; TEX, OUT, TAG = a[0], a[1], a[2]; ONLY = a[3].split(',') if len(a) > 3 else None
os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
SETS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
setof = {}
for s in ('WINGS', 'TAIL', 'NACELLES'):
    for n in SETS[s]['objects']: setof[n] = s
mats = {}
for s in ('WINGS', 'TAIL', 'NACELLES'):
    m = D.materials.new('WTNVIEW_' + s); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = D.images.load(os.path.join(TEX, 'tex_%s_test.png' % s)); t.interpolation = 'Closest'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    nt.links.new(t.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.6; mats[s] = m
grey = D.materials.new('WTNVIEW_GREY'); grey.use_nodes = True; grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.42, 0.44, 0.47, 1)
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True; continue
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): o.hide_render = True; continue
    if o.name.startswith('GLASS_'): continue
    if o.data.users > 1: o.data = o.data.copy()
    m = mats.get(setof.get(o.name), grey)
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 1.0
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sd = D.lights.new('SUN', 'SUN'); sd.energy = 2.5; sd.angle = math.radians(5.0); sun = D.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = D.cameras.new('C'); cam = D.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 200
# name: (kind, camera location, target or euler, fov or ortho scale, sun (az, el))
VIEWS = {'top': ('ortho', (0, 13.4, 30), (0, 0, math.pi), 31.0, (60, 70)),
         'bottom': ('ortho', (0, 13.4, -20), (math.pi, 0, 0), 31.0, (60, -70)),
         'tail_top': ('ortho', (0, 21.4, 30), (0, 0, math.pi), 8.0, (60, 70)),
         'q_front_L': ('persp', (12.0, 1.0, 8.0), (4.5, 9.8, 3.6), 42, (60, 45)),
         'q_rear_R': ('persp', (-13.0, 20.0, 8.5), (-4.5, 10.5, 3.8), 42, (120, 45)),
         'tail_L': ('ortho', (20, 18.0, 5.6), (math.pi / 2, 0, math.pi / 2), 11.8, (80, 30)),
         'tail_R': ('ortho', (-20, 18.0, 5.6), (math.pi / 2, 0, -math.pi / 2), 11.8, (-100, 30)),
         'tail_q': ('persp', (5.5, 26.5, 9.5), (0.0, 21.0, 6.5), 45, (60, 40)),
         'nac_L_out': ('persp', (7.5, 6.0, 2.6), (3.56, 9.0, 2.9), 45, (60, 25)),
         'nac_L_in': ('persp', (0.8, 5.8, 1.6), (3.56, 9.0, 2.9), 45, (-60, 20)),
         'nac_R_out_low': ('persp', (-7.5, 12.5, 1.2), (-3.56, 9.0, 2.9), 45, (-120, -10)),
         'wing_tip_L': ('persp', (12.5, 7.5, 6.0), (9.0, 10.3, 3.85), 35, (60, 50)),
         'flaps_L': ('persp', (5.0, 15.0, 6.5), (4.0, 10.9, 3.8), 40, (60, 50)),
         'wing_under_L': ('persp', (6.0, 5.5, 0.5), (5.5, 10.2, 3.7), 50, (60, -40))}
for vn, (kind, C, T, f, (az, el)) in VIEWS.items():
    if ONLY and vn not in ONLY: continue
    cam.location = C
    if kind == 'ortho':
        cd.type = 'ORTHO'; cd.ortho_scale = f; cam.rotation_euler = Euler(T, 'XYZ')
    else:
        cd.type = 'PERSP'; cd.angle = math.radians(f); cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('WTN_RENDER_DONE')
