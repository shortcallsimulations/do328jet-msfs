# FUSELAGE paint-set check renders with the full PBR maps (2026-10-23): main file in background (NOT saved), frame 0.  The 56 FUSELAGE-set
# objects get the Painter export on UV_TEX: base colour (sRGB) x AO (ORM R, as the sim's occlusion), roughness ORM G, metallic ORM B,
# tangent-space normal (OpenGL, as glTF exports it).  Everything else: plain grey; interior hidden.  EEVEE, sun + sky.
#   usage: blender -b <main.blend> --python _fus_pbr_view.py -- <maps_dir> <out_dir> <tag> [view,view,...] [res%]
import bpy, sys, os, math, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; MAPS, OUT, TAG = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
ONLY = a[3].split(',') if len(a) > 3 and a[3] != 'all' else None; PCT = int(a[4]) if len(a) > 4 else 100
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects'])
def img(name, cs):
    i = D.images.load(os.path.join(MAPS, name), check_existing=False); i.colorspace_settings.name = cs; return i
bci = img('FUSELAGE_baseColor_1001.png', 'sRGB'); ormi = img('FUSELAGE_occlusionRoughnessMetallic_1001.png', 'Non-Color')
nmi = img('FUSELAGE_normal_1001.png', 'Non-Color')
mt = D.materials.new('PBRVIEW'); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
tb, to, tn = (nt.nodes.new('ShaderNodeTexImage') for _ in range(3)); tb.image, to.image, tn.image = bci, ormi, nmi
for t in (tb, to, tn): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sep.inputs['Color'])
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
nt.links.new(tb.outputs['Color'], mul.inputs[6]); nt.links.new(sep.outputs['Red'], mul.inputs[7])
nt.links.new(mul.outputs[2], bs.inputs['Base Color']); nt.links.new(sep.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], bs.inputs['Metallic'])
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UV_TEX'
nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
mg = D.materials.new('GREYVIEW'); mg.use_nodes = True; mg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.45, 0.47, 0.5, 1.0)
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True; continue
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): o.hide_render = True; continue
    if o.data.users > 1: o.data = o.data.copy()
    keep_glass = o.name.startswith('GLASS_')
    if keep_glass: continue
    o.data.materials.clear(); o.data.materials.append(mt if o.name in SET else mg)
    for p in o.data.polygons: p.material_index = 0
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.8
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.resolution_percentage = PCT; sc.render.film_transparent = False
sd = D.lights.new('SUN', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(1.0); sun = D.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = D.cameras.new('PBC'); cam = D.objects.new('PBC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
# camera, target, fov, sun (azimuth deg about +Z from +X, elevation deg)
VIEWS = {'ext_34_front_L': ((9.5, -3.5, 4.2), (0.0, 8.5, 2.5), 38, (60, 35)),
         'ext_side_L': ((17.0, 11.5, 2.9), (0.0, 11.5, 2.6), 44, (30, 40)),
         'ext_34_rear_R': ((-9.0, 26.0, 4.5), (0.0, 13.0, 2.6), 40, (120, 35)),
         'mlg_fairing_L': ((3.2, 9.3, 1.0), (1.0, 10.6, 1.55), 42, (60, 20)),
         'top_fairing_L': ((2.6, 4.6, 5.2), (0.3, 6.3, 3.8), 42, (40, 30)),
         'tail_cone_L': ((2.6, 22.8, 3.4), (0.2, 20.6, 2.9), 40, (60, 25)),
         'belly_aft': ((1.2, 12.2, 0.3), (0.0, 14.4, 1.3), 38, (60, -20)),
         'nose_L': ((2.4, 0.6, 3.1), (0.6, 3.0, 2.7), 44, (60, 30)),
         'door_main_L': ((2.6, 5.6, 2.5), (1.1, 5.4, 2.4), 40, (-60, 22)),
         'window_close_L': ((1.75, 9.05, 2.85), (1.1, 9.25, 2.72), 30, (60, 15)),
         'apu_L': ((1.3, 23.7, 3.7), (0.0, 22.0, 3.15), 34, (60, 30)),
         'skin_close_L': ((1.95, 7.2, 2.95), (1.15, 7.5, 2.85), 22, (70, 12)),
         'fairing_close_L': ((1.9, 9.1, 1.25), (1.12, 9.6, 1.5), 26, (60, 15))}
for vn, (C, T, fov, (az, el)) in VIEWS.items():
    if ONLY and vn not in ONLY: continue
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('PBR_VIEW_DONE', OUT)
