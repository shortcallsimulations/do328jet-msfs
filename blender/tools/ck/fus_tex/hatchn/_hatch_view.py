# Exit-hatch window close-ups (2026-10-23): main file in background (NOT saved), frame 0.
# Modes (suffix -ng = GLASS_* hidden, -ns = sun shadow off): mesh = plain light grey, mesh shading only; nrm = world shading normal as colour (shows normal kinks); maps = the Painter
# preview maps on UV_TEX (as _skin_full_view.py).  Optional fix: a python file + function name run on the scene before rendering.
# usage: blender -b <main.blend> --python _hatch_view.py -- <modes,comma> <out_dir> <tag> [maps=<dir>] [<fix.py> <func>]
import bpy, sys, os, math, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; MODES, OUT, TAG = a[0].split(','), a[1], a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
R4 = r"C:\dev\do328jet_tex\export\_preview_fus_skin_r4"
if len(a) >= 4 and a[3].startswith('maps='): R4 = a[3][5:]; a = a[:3] + a[4:]
if len(a) >= 5:
    ns = {'__name__': 'hatchfix'}; exec(open(a[3], encoding='utf-8').read(), ns); rep = ns[a[4]]()
    json.dump(rep, open(os.path.join(OUT, '%s_fix_report.json' % TAG), 'w'), indent=1)
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects'])
def mat_maps():
    ni = D.images.load(R4 + r"\FUSELAGE_normal_1001.png", check_existing=True); ni.colorspace_settings.name = 'Non-Color'
    oi = D.images.load(R4 + r"\FUSELAGE_occlusionRoughnessMetallic_1001.png", check_existing=True); oi.colorspace_settings.name = 'Non-Color'
    mt = D.materials.new('SKINVIEW'); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = ni; to = nt.nodes.new('ShaderNodeTexImage'); to.image = oi
    for t in (tn, to): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UV_TEX'
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sep.inputs['Color'])
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY'; mix.inputs[1].default_value = 0.78
    nt.links.new(sep.outputs['Red'], mix.inputs[0]); cmb = nt.nodes.new('ShaderNodeCombineColor')
    for k in ('Red', 'Green', 'Blue'): nt.links.new(mix.outputs[0], cmb.inputs[k])
    nt.links.new(cmb.outputs['Color'], bs.inputs['Base Color']); nt.links.new(sep.outputs['Green'], bs.inputs['Roughness'])
    bs.inputs['Metallic'].default_value = 0.0
    return mt
def mat_mesh():
    mt = D.materials.new('MESHVIEW'); mt.use_nodes = True; bs = mt.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.78, 0.78, 0.78, 1.0); bs.inputs['Roughness'].default_value = 0.45
    return mt
def mat_nrm():
    mt = D.materials.new('NRMVIEW'); mt.use_nodes = True; nt = mt.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    g = nt.nodes.new('ShaderNodeNewGeometry'); vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'
    vm.inputs[1].default_value = (0.5, 0.5, 0.5); vm.inputs[2].default_value = (0.5, 0.5, 0.5)
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(g.outputs['Normal'], vm.inputs[0]); nt.links.new(vm.outputs[0], em.inputs['Color'])
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return mt
mg = D.materials.new('GREYVIEW'); mg.use_nodes = True; mg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.45, 0.47, 0.5, 1.0)
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
objs = []
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True; continue
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')): o.hide_render = True; continue
    if o.data.users > 1: o.data = o.data.copy()
    objs.append(o)
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.20, 0.23, 0.27, 1.0); bg.inputs['Strength'].default_value = 0.6
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1200, 900; sc.render.film_transparent = False
sd = D.lights.new('SUN', 'SUN'); sd.energy = 4.5; sun = D.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = D.cameras.new('HVC'); cam = D.objects.new('HVC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
# camera, target, fov, sun (azimuth deg about +Z from +X, elevation deg)
VIEWS = {'L_oblique': ((2.20, 11.40, 3.00), (1.17, 11.962, 2.757), 32, (60, 15)),
         'L_front': ((2.45, 11.962, 2.80), (1.17, 11.962, 2.757), 24, (30, 35)),
         'R_oblique': ((-2.20, 5.01, 3.00), (-1.17, 5.45, 2.757), 32, (120, 15)),
         'R_front': ((-2.45, 5.45, 2.80), (-1.17, 5.45, 2.757), 24, (150, 35))}
GLASS = [o for o in objs if o.name.startswith('GLASS_')]
for mode in MODES:
    fl = mode.split('-')[1:]
    for g in GLASS: g.hide_render = 'ng' in fl
    sd.use_shadow = 'ns' not in fl
    m = {'maps': mat_maps, 'mesh': mat_mesh, 'nrm': mat_nrm}[mode.split('-')[0]]()
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(m if o.name in SET else mg)
        for p in o.data.polygons: p.material_index = 0
    for vn, (C, T, fov, (az, el)) in VIEWS.items():
        cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
        sc.render.filepath = os.path.join(OUT, '%s_%s_%s.png' % (TAG, mode, vn)); bpy.ops.render.render(write_still=True)
print('HATCH_VIEW_DONE', OUT)
