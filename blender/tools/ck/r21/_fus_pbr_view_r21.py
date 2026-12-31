# r21 copy (2026-10-24): door views for the moved service / baggage doors.  FUSELAGE paint-set check renders with the full PBR maps (2026-10-23): main file in background (NOT saved), frame 0.  The 56 FUSELAGE-set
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
VIEWS = {'bag_door_L': ((3.4, 14.4, 2.2), (1.0, 15.8, 2.5), 40, (60, 30)),
         'bag_close_L': ((2.05, 15.35, 2.75), (1.05, 15.8, 2.45), 32, (70, 15)),
         'bag_side_L': ((8.0, 15.8, 2.5), (0.0, 15.8, 2.5), 22, (30, 40)),
         'svc_door_R': ((-3.4, 13.0, 2.2), (-1.0, 14.1, 2.45), 40, (120, 30)),
         'svc_close_R': ((-2.05, 13.65, 2.75), (-1.1, 14.1, 2.45), 32, (110, 15)),
         'aft_side_L': ((12.0, 14.5, 2.8), (0.0, 14.5, 2.6), 40, (30, 40))}
for vn, (C, T, fov, (az, el)) in VIEWS.items():
    if ONLY and vn not in ONLY: continue
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('PBR_VIEW_DONE', OUT)
