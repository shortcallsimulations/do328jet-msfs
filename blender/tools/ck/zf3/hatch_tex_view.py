# zf3 hatch check renders with the FUSELAGE PBR maps (package names DO328_FUS_ALBD / COMP (R AO, G rough, B metal) / NORM) on UV_TEX.
# FUSELAGE-set objects: per material slot - tex_keep materials (custom prop 'tex_keep', alpha < 1) render as their own flat paint,
# everything else as the map material (what the exporter does).  Other objects plain grey, interior hidden.  EEVEE, sun + sky.
#   usage: blender -b <file.blend> --factory-startup --python hatch_tex_view.py -- <maps_dir> <out_dir> <tag> [view,...|all] [views.json]
#   views.json: {name: [[eye], [target], fov, [sun_az, sun_el]]} replaces the built-in views
import bpy, sys, os, math, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; MAPS, OUT, TAG = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
ONLY = a[3].split(',') if len(a) > 3 and a[3] != 'all' else None
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects'])
def img(name, cs):
    i = D.images.load(os.path.join(MAPS, name), check_existing=False); i.colorspace_settings.name = cs; return i
bci = img('DO328_FUS_ALBD.PNG', 'sRGB'); ormi = img('DO328_FUS_COMP.PNG', 'Non-Color'); nmi = img('DO328_FUS_NORM.PNG', 'Non-Color')
mt = D.materials.new('PBRVIEW'); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
tb, to, tn = (nt.nodes.new('ShaderNodeTexImage') for _ in range(3)); tb.image, to.image, tn.image = bci, ormi, nmi
for t in (tb, to, tn): nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); t.interpolation = 'Smart'
sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sep.inputs['Color'])
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
nt.links.new(tb.outputs['Color'], mul.inputs[6]); nt.links.new(sep.outputs['Red'], mul.inputs[7])
nt.links.new(mul.outputs[2], bs.inputs['Base Color']); nt.links.new(sep.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], bs.inputs['Metallic'])
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UV_TEX'
nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
mg = D.materials.new('GREYVIEW'); mg.use_nodes = True; mg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.45, 0.47, 0.5, 1.0)
FLAT = {}
def flat(m):
    if m.name in FLAT: return FLAT[m.name]
    x = D.materials.new('FLAT_' + m.name); x.use_nodes = True; p = x.node_tree.nodes['Principled BSDF']
    c = m.diffuse_color; p.inputs['Base Color'].default_value = (c[0], c[1], c[2], 1.0); p.inputs['Roughness'].default_value = m.roughness; p.inputs['Metallic'].default_value = m.metallic
    FLAT[m.name] = x; return x
def keep(m): return m is not None and ('tex_keep' in m.keys() or m.diffuse_color[3] < 0.999)
nk = 0
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True; continue
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): o.hide_render = True; continue
    if o.name.startswith('GLASS_'): continue
    if o.data.users > 1: o.data = o.data.copy()
    if o.name in SET:
        mats = [s.material for s in o.material_slots] or [None]
        new = [flat(m) if keep(m) else mt for m in mats]; nk += sum(1 for m in mats if keep(m))
        o.data.materials.clear()
        for x in new: o.data.materials.append(x)
    else:
        o.data.materials.clear(); o.data.materials.append(mg)
        for p in o.data.polygons: p.material_index = 0
print('KEPT_SLOTS', nk)
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.8
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.resolution_percentage = 100; sc.render.film_transparent = False
sd = D.lights.new('SUN', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(1.0); sun = D.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = D.cameras.new('PBC'); cam = D.objects.new('PBC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
VIEWS = {'rh_sponson_aft': ((-4.6, 14.2, 1.05), (-1.15, 12.0, 1.55), 34, (200, 30)),
         'rh_o2_close': ((-2.7, 13.0, 1.35), (-1.15, 12.35, 1.62), 28, (200, 30)),
         'rh_hydb_close': ((-2.9, 11.9, 1.35), (-1.25, 11.5, 1.5), 30, (200, 30)),
         'lh_sponson': ((4.8, 9.2, 1.25), (1.15, 10.6, 1.5), 40, (-20, 30)),
         'rh_lpair_below': ((-1.6, 8.4, 0.25), (-0.7, 9.35, 1.1), 36, (200, -25)),
         'belly_brake': ((1.2, 8.2, 0.1), (0.0, 9.8, 1.0), 44, (60, -25))}
EUL = {}
if len(a) > 4:
    _J = json.load(open(a[4])); VIEWS = {k: (tuple(v[0]), tuple(v[1]), v[2], tuple(v[3])) for k, v in _J.items()}
    EUL = {k: v[4] for k, v in _J.items() if len(v) > 4}
for vn, (C, T, fov, (az, el)) in VIEWS.items():
    if ONLY and vn not in ONLY: continue
    cam.location = C; cam.rotation_euler = Euler(EUL[vn], 'XYZ') if vn in EUL else (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    cd.sensor_fit = 'HORIZONTAL'
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('HATCH_VIEW_DONE', OUT)
