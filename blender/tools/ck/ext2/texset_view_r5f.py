# r5f: OWN mode keeps materials with a 'tex_base' image texture (textured placards / pictograms preview as textured).
# r5e: optional 7th view element [shift_x, shift_y] (Blender camera shift, fraction of the width) for solved photo cameras.
# r5d: 'cablong' cabin-length ceiling lights.
# r5c: 'animS-E-STEP' renders a frame sequence (<tag>_<view>_fNNN.png).
# r5b: 'cablight' cabin fill lights, '_fNNN' frame token.
# r5 (2026-10-29): flat() honours alpha < 1 (BLENDED), for the see-through sight windows; material slots are swapped keeping each
#   face's slot index (r4 and earlier: Blender 5.2's materials.clear() put every face of a texture-set object on slot 0, so tex_keep
#   parts - seals, slot, sight windows - previewed with the set's PBR map instead of their own paint).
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
D = bpy.data; sc = bpy.context.scene
_mf = _re.search(r'(?:^|_)f(\d{3})', a[5]) if len(a) > 5 else None
sc.frame_set(int(_mf.group(1)) if _mf else 0)   # r5b: '_fNNN' token = render at frame NNN (doors open)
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
GLASS0 = len(a) > 5 and 'glass0' in a[5]     # r5 test: see-through materials fully clear
SIMAMB = len(a) > 5 and 'simamb' in a[5]     # r5: ambient as the sim draws it - no ray-traced / screen-space occlusion of the world light
def flat(m):
    if m.name in FLAT: return FLAT[m.name]
    x = D.materials.new('FLAT_' + m.name); x.use_nodes = True; p = x.node_tree.nodes['Principled BSDF']
    c = m.diffuse_color; p.inputs['Base Color'].default_value = (c[0], c[1], c[2], 1.0); p.inputs['Roughness'].default_value = m.roughness; p.inputs['Metallic'].default_value = m.metallic
    if c[3] < 0.999:                      # r5: see-through materials as the exporter writes them (alpha, BLENDED)
        p.inputs['Alpha'].default_value = 0.0 if GLASS0 else c[3]
        try: x.surface_render_method = 'BLENDED'
        except Exception: x.blend_method = 'BLEND'
        x.use_backface_culling = False
    FLAT[m.name] = x; return x
def setmats(o, new):
    # r5 fix: Blender 5.2 resets every face to slot 0 on mesh.materials.clear() - keep the face -> slot indices
    me = o.data; mi = [0] * len(me.polygons); me.polygons.foreach_get('material_index', mi)
    me.materials.clear()
    for x in new: me.materials.append(x)
    me.polygons.foreach_set('material_index', mi); me.update()
def keep(m): return m is not None and ('tex_keep' in m.keys() or m.diffuse_color[3] < 0.999)
for c in D.collections:
    if c.name.startswith('INT_') and not INT: c.hide_render = True
cnt = {}
for o in D.objects:
    if o.type == 'LIGHT' and o.name != 'BAYFILL': o.hide_render = True; continue
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): o.hide_render = True; continue
    if o.name.startswith('GLASS_'): continue
    if o.data.users > 1: o.data = o.data.copy()
    sn = OBJSET.get(o.name)
    if sn:
        mats = [s.material for s in o.material_slots] or [None]
        new = [flat(m) if keep(m) else MT[sn] for m in mats]; cnt[sn] = cnt.get(sn, 0) + 1
        setmats(o, new)
    elif OWN:
        mats = [s.material for s in o.material_slots] or [None]
        new = [(m if ('tex_base' in m.keys() and m.use_nodes) else flat(m)) if m else mg for m in mats]   # r5f: textured materials keep their image
        if o.get('single_sided'):
            for x in new:
                if x.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value >= 0.999: x.use_backface_culling = True
        setmats(o, new)
    else:
        o.data.materials.clear(); o.data.materials.append(mg)
        for p in o.data.polygons: p.material_index = 0
print('SET_OBJECTS', cnt)
print('FLAT_ALPHA', {k: (round(v.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value, 3), getattr(v, 'surface_render_method', None)) for k, v in FLAT.items() if v.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value < 0.999})
# r5: 'baylight' = a soft fill light inside each hydraulic bay (the sim lights a closed bay with its unoccluded ambient probe; EEVEE's
# horizon scan leaves it nearly black) - preview aid only, labelled on the sheets
if len(a) > 5 and 'baylight' in a[5]:
    for _x in (1.06, -1.06):
        _ld = D.lights.new('BAYFILL', 'POINT'); _ld.energy = 6.0; _ld.shadow_soft_size = 0.08
        _lo = D.objects.new('BAYFILL', _ld); _lo.location = (_x, 11.40, 1.50); sc.collection.objects.link(_lo)
    print('BAYLIGHT')
# r5b: 'cablight' = cabin ceiling lights round the aft vestibule / service door (interior views; the sim has its own cabin lights)
if len(a) > 5 and 'cablight' in a[5]:
    for _p in ((0.0, 13.2, 3.45), (0.0, 14.1, 3.45), (0.0, 15.0, 3.45), (-0.55, 14.1, 3.30)):
        _ld = D.lights.new('BAYFILL', 'POINT'); _ld.energy = 60.0; _ld.shadow_soft_size = 0.25
        _lo = D.objects.new('BAYFILL', _ld); _lo.location = _p; sc.collection.objects.link(_lo)
    print('CABLIGHT')
# r5d: 'cablong' = ceiling fill lights along the whole cabin (STA 5.4-15.0) for cabin audit views
if len(a) > 5 and 'cablong' in a[5]:
    _y = 5.4
    while _y <= 15.01:
        for _x in (0.32, -0.38):
            _ld = D.lights.new('BAYFILL', 'POINT'); _ld.energy = 45.0; _ld.shadow_soft_size = 0.3
            _lo = D.objects.new('BAYFILL', _ld); _lo.location = (_x, _y, 3.42); sc.collection.objects.link(_lo)
        _y += 1.2
    print('CABLONG')
from mathutils import Matrix as _Mx
if FLAPDEG:
    for _n in ('WING_Flap_L', 'WING_Flap_R'):
        _o = D.objects.get(_n)
        if _o: _o.matrix_world = _o.matrix_world @ _Mx.Rotation(math.radians(-FLAPDEG), 4, 'X')
    bpy.context.view_layer.update()
    print('FLAPS', FLAPDEG)
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
if SIMAMB:
    for _k, _v in (('use_raytracing', False), ('use_fast_gi', False)):
        try: setattr(sc.eevee, _k, _v)
        except Exception as _e: print('SIMAMB', _k, _e)
    print('SIMAMB on')
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.60, 0.64, 0.70, 1.0); bg.inputs['Strength'].default_value = 0.8
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
sc.render.resolution_percentage = 100; sc.render.film_transparent = False
sd = D.lights.new('SUN', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(1.0); sun = D.objects.new('SUN', sd); sc.collection.objects.link(sun)
cd = D.cameras.new('PBC'); cam = D.objects.new('PBC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
_ma = _re.search(r'anim(\d+)-(\d+)-(\d+)', a[5]) if len(a) > 5 else None
_FR = list(range(int(_ma.group(1)), int(_ma.group(2)) + 1, int(_ma.group(3)))) if _ma else [None]   # r5c: 'animS-E-STEP' frame sequence
for _fr in _FR:
  if _fr is not None: sc.frame_set(_fr)
  for vn, v in json.load(open(VJ)).items():
    if ONLY and vn not in ONLY: continue
    C, T, fov, (az, el) = v[:4]
    eul = v[4] if len(v) > 4 and v[4] else None; res = v[5] if len(v) > 5 else (1600, 1000)
    sc.render.resolution_x, sc.render.resolution_y = res
    cam.location = C; cam.rotation_euler = Euler(eul, 'XYZ') if eul else (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov)
    cd.shift_x, cd.shift_y = (tuple(v[6]) if len(v) > 6 and v[6] else (0.0, 0.0))   # r5e: principal-point shift (photo cameras)
    cd.clip_start = float(v[7]) if len(v) > 7 and v[7] else 0.02                       # r5e: near clip (photo taken through a doorway)
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    sc.render.filepath = os.path.join(OUT, ('%s_%s.png' % (TAG, vn)) if _fr is None else ('%s_%s_f%03d.png' % (TAG, vn, _fr))); bpy.ops.render.render(write_still=True)
print('TEXSET_VIEW_DONE', OUT)
