# FUSELAGE skin detail check (2026-10-21): main file in background (NOT saved), frame 0. The 56 FUSELAGE-set objects get the Painter
# preview maps on UV_TEX (normal map, tangent space OpenGL as glTF exports it; AO from the occlusionRoughnessMetallic R channel into a
# light grey base colour, roughness from G); every other exterior object plain grey; interior hidden.  EEVEE, one low sun so rivets and
# joints show.  usage: blender -b <main.blend> --python _skin_full_view.py -- <normal.png> <orm.png> <out_dir> <tag>
import bpy, sys, os, math, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; NPNG, OPNG, OUT, TAG = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects'])
ni = D.images.load(NPNG, check_existing=False); ni.colorspace_settings.name = 'Non-Color'
oi = D.images.load(OPNG, check_existing=False); oi.colorspace_settings.name = 'Non-Color'
mt = D.materials.new('SKINVIEW'); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = ni; to = nt.nodes.new('ShaderNodeTexImage'); to.image = oi
for t in (tn, to): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UV_TEX'; nm.inputs['Strength'].default_value = 1.0
nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sep.inputs['Color'])
mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY'; mix.inputs[1].default_value = 0.78
nt.links.new(sep.outputs['Red'], mix.inputs[0])
cmb = nt.nodes.new('ShaderNodeCombineColor')
for k in ('Red', 'Green', 'Blue'): nt.links.new(mix.outputs[0], cmb.inputs[k])
nt.links.new(cmb.outputs['Color'], bs.inputs['Base Color']); nt.links.new(sep.outputs['Green'], bs.inputs['Roughness'])
bs.inputs['Metallic'].default_value = 0.0
mg = D.materials.new('GREYVIEW'); mg.use_nodes = True; mg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.45, 0.47, 0.5, 1.0)
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True; continue
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')): o.hide_render = True; continue
    if o.data.users > 1: o.data = o.data.copy()
    o.data.materials.clear(); o.data.materials.append(mt if o.name in SET else mg)
    for p in o.data.polygons: p.material_index = 0
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.20, 0.23, 0.27, 1.0); bg.inputs['Strength'].default_value = 0.6
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.film_transparent = False
sd = D.lights.new('SUN', 'SUN'); sd.energy = 4.5; sun = D.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = D.cameras.new('SKC'); cam = D.objects.new('SKC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
# view: camera, target, fov, sun (azimuth deg about +Z from +X, elevation deg) - grazing light along the skin
VIEWS = {'lh_windows': ((2.6, 9.2, 2.9), (1.1, 9.2, 2.75), 34, (60, 18)),
         'lh_door': ((2.6, 5.6, 2.5), (1.1, 5.4, 2.4), 40, (-60, 22)),
         'lh_nose': ((2.2, 2.0, 3.1), (0.7, 3.4, 2.75), 40, (-40, 25)),
         'lh_aft': ((2.6, 15.0, 2.9), (1.0, 15.0, 2.6), 36, (60, 18)),
         'lh_side': ((14.0, 9.0, 2.6), (0.0, 9.0, 2.4), 32, (60, 25)),
         'rh_windows': ((-2.6, 9.2, 2.9), (-1.1, 9.2, 2.75), 34, (120, 18)),
         'lh_window_close': ((1.75, 9.05, 2.85), (1.1, 9.25, 2.72), 30, (60, 15))}
for vn, (C, T, fov, (az, el)) in VIEWS.items():
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('SKIN_VIEW_DONE', OUT)
