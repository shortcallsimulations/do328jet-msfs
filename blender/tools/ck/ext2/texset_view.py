# ext2 check renders with the package PBR maps per texture set (as hatch_tex_view.py, more sets): objects of a set get that set's
# map material on UV_TEX (ALBD x COMP.R AO, COMP.G rough, COMP.B metal, NORM if the set has one) except tex_keep slots (custom prop
# 'tex_keep' or alpha < 1) -> own flat paint (what the exporter does).  Objects in no listed set: plain grey.  Interior hidden.  EEVEE, frame 0.
#   usage: blender -b <file.blend> --factory-startup --python texset_view.py -- <maps_dir> <out_dir> <tag> <views.json> [view,...|all] [own]
#   views.json: {name: [[eye], [target], hfov_deg, [sun_az, sun_el], optional [euler XYZ], optional [res_x, res_y]]}
import bpy, sys, os, math, json
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]; MAPS, OUT, TAG, VJ = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
ONLY = a[4].split(',') if len(a) > 4 and a[4] != 'all' else None
OWN = len(a) > 5 and 'own' in a[5]      # objects in no texture set: their own flat paint (default plain grey)
INT = len(a) > 5 and 'int' in a[5]      # keep the interior (INT_ collections) in the render, own flat paint
import re as _re
_m = _re.search(r'flap(\d+)', a[5]) if len(a) > 5 else None
FLAPDEG = float(_m.group(1)) if _m else 0.0   # 'flapNN': flaps down NN deg (exporter hinge_clip: local X, TE down = -)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
TS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
SETS = {'FUSELAGE': 'FUS', 'WINGS': 'WNG', 'NACELLES': 'NAC', 'TAIL': 'TAIL'}
def img(name, cs):
    p = os.path.join(MAPS, name)
    if not os.path.exists(p): return None
    i = D.images.load(p, check_existing=False); i.colorspace_settings.name = cs; return i
def mapmat(pre):
    bci = img('DO328_%s_ALBD.PNG' % pre, 'sRGB'); ormi = img('DO328_%s_COMP.PNG' % pre, 'Non-Color'); nmi = img('DO328_%s_NORM.PNG' % pre, 'Non-Color')
    mt = D.materials.new('PBRVIEW_' + pre); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = bci; to = nt.nodes.new('ShaderNodeTexImage'); to.image = ormi
    for t in (tb, to): nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); t.interpolation = 'Smart'
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sep.inputs['Color'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tb.outputs['Color'], mul.inputs[6]); nt.links.new(sep.outputs['Red'], mul.inputs[7])
    nt.links.new(mul.outputs[2], bs.inputs['Base Color']); nt.links.new(sep.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], bs.inputs['Metallic'])
    if nmi:
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = nmi; tn.interpolation = 'Smart'; nt.links.new(uvn.outputs['UV'], tn.inputs['Vector'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UV_TEX'
        nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    return mt
OBJSET = {}
MT = {}
for sn, pre in SETS.items():
    if sn not in TS: continue
    MT[sn] = mapmat(pre)
    for n in TS[sn]['objects']: OBJSET[n] = sn
mg = D.materials.new('GREYVIEW'); mg.use_nodes = True; mg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.45, 0.47, 0.5, 1.0)
FLAT = {}
def flat(m):
    if m.name in FLAT: return FLAT[m.name]
    x = D.materials.new('FLAT_' + m.name); x.use_nodes = True; p = x.node_tree.nodes['Principled BSDF']
    c = m.diffuse_color; p.inputs['Base Color'].default_value = (c[0], c[1], c[2], 1.0); p.inputs['Roughness'].default_value = m.roughness; p.inputs['Metallic'].default_value = m.metallic
    FLAT[m.name] = x; return x
def keep(m): return m is not None and ('tex_keep' in m.keys() or m.diffuse_color[3] < 0.999)
for c in D.collections:
    if c.name.startswith('INT_') and not INT: c.hide_render = True
cnt = {}
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True; continue
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): o.hide_render = True; continue
    if o.name.startswith('GLASS_'): continue
    if o.data.users > 1: o.data = o.data.copy()
    sn = OBJSET.get(o.name)
    if sn:
        mats = [s.material for s in o.material_slots] or [None]
        new = [flat(m) if keep(m) else MT[sn] for m in mats]; cnt[sn] = cnt.get(sn, 0) + 1
        o.data.materials.clear()
        for x in new: o.data.materials.append(x)
    elif OWN:
        mats = [s.material for s in o.material_slots] or [None]
        new = [flat(m) if m else mg for m in mats]
        if o.get('single_sided'):
            for x in new: x.use_backface_culling = True
        o.data.materials.clear()
        for x in new: o.data.materials.append(x)
    else:
        o.data.materials.clear(); o.data.materials.append(mg)
        for p in o.data.polygons: p.material_index = 0
print('SET_OBJECTS', cnt)
from mathutils import Matrix as _Mx
if FLAPDEG:
    for _n in ('WING_Flap_L', 'WING_Flap_R'):
        _o = D.objects.get(_n)
        if _o: _o.matrix_world = _o.matrix_world @ _Mx.Rotation(math.radians(-FLAPDEG), 4, 'X')
    bpy.context.view_layer.update()
    print('FLAPS', FLAPDEG)
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.8
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
sc.render.resolution_percentage = 100; sc.render.film_transparent = False
sd = D.lights.new('SUN', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(1.0); sun = D.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = D.cameras.new('PBC'); cam = D.objects.new('PBC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
for vn, v in json.load(open(VJ)).items():
    if ONLY and vn not in ONLY: continue
    C, T, fov, (az, el) = v[:4]
    eul = v[4] if len(v) > 4 and v[4] else None; res = v[5] if len(v) > 5 else (1600, 1000)
    sc.render.resolution_x, sc.render.resolution_y = res
    cam.location = C; cam.rotation_euler = Euler(eul, 'XYZ') if eul else (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov)
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('TEXSET_VIEW_DONE', OUT)
