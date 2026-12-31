# Full-exterior look at a baked FUSELAGE map (2026-10-21): main file in background (NOT saved), frame 0, the 56 FUSELAGE-set objects
# get the map on UV_TEX (flat), every other exterior object plain light grey, interior hidden; Workbench renders from fixed cameras.
#   usage: blender -b <main.blend> --python _ao_full_view.py -- <png> <out_dir> <tag>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; PNG, OUT, TAG = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects'])
img = D.images.load(PNG, check_existing=False)
mt = D.materials.new('AOVIEW'); mt.use_nodes = True; nt = mt.node_tree
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs['UV'], tn.inputs['Vector']); nt.links.new(tn.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes.active = tn
mg = D.materials.new('GREYVIEW'); mg.diffuse_color = (0.55, 0.57, 0.6, 1.0)
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
for o in D.objects:
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')): o.hide_render = True; continue
    if o.name in SET:
        o.data.materials.clear(); o.data.materials.append(mt)
        for p in o.data.polygons: p.material_index = 0
    else:
        if o.data.users > 1: o.data = o.data.copy()
        o.data.materials.clear(); o.data.materials.append(mg)
        for p in o.data.polygons: p.material_index = 0
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'TEXTURE'
sc.world = sc.world or D.worlds.new('W'); sc.world.color = (0.25, 0.3, 0.35); sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.film_transparent = False
cd = D.cameras.new('AOC'); cam = D.objects.new('AOC', cd); sc.collection.objects.link(cam); sc.camera = cam
VIEWS = {'lh_34fwd_top': ((9.0, -2.0, 7.5), (0.0, 6.0, 2.6), 40), 'lh_34aft_top': ((8.0, 25.0, 8.0), (0.0, 14.0, 3.0), 40),
         'lh_side': ((14.0, 9.0, 2.6), (0.0, 9.0, 2.4), 32), 'rh_34fwd_low': ((-9.0, -1.0, 0.6), (0.0, 7.0, 2.0), 40),
         'dorsal_close': ((3.5, 3.0, 5.6), (0.3, 6.5, 3.6), 30), 'belly_lh_low': ((5.0, 6.0, 0.2), (0.9, 9.5, 1.5), 32),
         'tail_lh': ((7.0, 24.0, 5.5), (0.0, 18.5, 3.6), 30)}
for vn, (C, T, fov) in VIEWS.items():
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('AO_FULL_DONE', OUT)
