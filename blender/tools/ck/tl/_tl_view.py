# DO328JET test livery ("TEST GRID") preview renders: main file in background (NOT saved), frame 0.  Objects of the four painted
# texture sets (tools/ext5/texsets_draft.json, as the exporter) get the test maps on UV_TEX: base colour (sRGB) x AO (COMP R), roughness
# COMP G, metallic COMP B; FUSELAGE also the deployed 8K normal map.  Glass keeps its material; everything else plain grey; interior
# hidden.  EEVEE, sun + sky.
#   usage: blender -b <main.blend> --python _tl_view.py -- <maps_dir> <normal png> <out_dir> <tag> [view,view,...|all] [res%]
import bpy, sys, os, math, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; MAPS, NRM, OUT, TAG = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
ONLY = a[4].split(',') if len(a) > 4 and a[4] != 'all' else None; PCT = int(a[5]) if len(a) > 5 else 100
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
TS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
SETS = {'FUSELAGE': 'FUS', 'TAIL': 'TAIL', 'NACELLES': 'NAC', 'WINGS': 'WNG'}
def img(path, cs):
    i = D.images.load(path, check_existing=False); i.colorspace_settings.name = cs; return i
def setmat(k, normal=None):
    mt = D.materials.new('TLVIEW_' + k); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
    tb, to = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeTexImage')
    tb.image = img(os.path.join(MAPS, 'DO328_%s_ALBD.PNG' % k), 'sRGB'); to.image = img(os.path.join(MAPS, 'DO328_%s_COMP.PNG' % k), 'Non-Color')
    for t in (tb, to): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sep.inputs['Color'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tb.outputs['Color'], mul.inputs[6]); nt.links.new(sep.outputs['Red'], mul.inputs[7])
    nt.links.new(mul.outputs[2], bs.inputs['Base Color']); nt.links.new(sep.outputs['Green'], bs.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bs.inputs['Metallic'])
    if normal:
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img(normal, 'Non-Color'); nt.links.new(uvn.outputs['UV'], tn.inputs['Vector'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UV_TEX'
        nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    return mt
MAT = {}
for sname, k in SETS.items():
    m = setmat(k, NRM if k == 'FUS' else None)
    for on in TS[sname]['objects']: MAT[on] = m
mg = D.materials.new('GREYVIEW'); mg.use_nodes = True; mg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.45, 0.47, 0.5, 1.0)
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True; continue
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): o.hide_render = True; continue
    if o.name.startswith('GLASS_'): continue
    if o.data.users > 1: o.data = o.data.copy()
    m = MAT.get(o.name, mg)
    for i, s in enumerate(o.material_slots):
        sm = s.material
        if sm is not None and (sm.name.startswith(('M_Glass', 'M_Lens', 'GLASS')) or 'Glass' in sm.name): continue
        o.material_slots[i].material = m
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.9
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.resolution_percentage = PCT; sc.render.film_transparent = False
sd = D.lights.new('SUN', 'SUN'); sd.energy = 3.0; sd.angle = math.radians(1.0); sun = D.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = D.cameras.new('TLC'); cam = D.objects.new('TLC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 200
# name: (camera, target, fov deg or -ortho scale, sun (azimuth deg, elevation deg))
VIEWS = {'side_L': ((40.0, 11.6, 3.6), (0.0, 11.6, 3.6), -24.5, (20, 40)),
         'side_R': ((-40.0, 11.6, 3.6), (0.0, 11.6, 3.6), -24.5, (160, 40)),
         'fin_L': ((3.6, 19.9, 5.0), (0.2, 19.9, 4.95), 34, (40, 30)),
         'fin_R': ((-3.6, 19.9, 5.0), (-0.2, 19.9, 4.95), 34, (140, 30)),
         'fwd_q_L': ((9.0, -4.0, 5.0), (0.0, 7.5, 2.7), 38, (60, 35)),
         'aft_L': ((4.8, 17.2, 3.1), (0.8, 18.0, 2.9), 36, (40, 30)),
         'aft_R': ((-4.8, 17.2, 3.1), (-0.8, 18.0, 2.9), 36, (140, 30)),
         'top': ((0.0, 11.0, 40.0), (0.0, 11.0, 0.0), -23.0, (90, 70)),
         'bottom': ((0.0, 11.0, -40.0), (0.0, 11.0, 2.0), -23.0, (90, -70)),
         'nac_L': ((7.6, 5.6, 4.2), (4.1, 9.0, 3.0), 34, (60, 35)),
         'wing_L': ((6.0, 6.0, 7.5), (5.5, 10.0, 3.3), 45, (60, 60))}
for vn, (C, T, fov, (az, el)) in VIEWS.items():
    if ONLY and vn not in ONLY: continue
    cam.location = C
    cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    if vn == 'top': cam.rotation_euler = Euler((0.0, 0.0, math.radians(180)), 'XYZ')
    if vn == 'bottom': cam.rotation_euler = Euler((math.radians(180), 0.0, 0.0), 'XYZ')
    if fov < 0: cd.type = 'ORTHO'; cd.ortho_scale = -fov
    else: cd.type = 'PERSP'; cd.angle = math.radians(fov)
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('TL_VIEW_DONE', OUT)
