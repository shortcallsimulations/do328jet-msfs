# House livery concept render (2026-10-21): main file in background (NOT saved), frame 0, interior hidden.  Livery art is in
# side-elevation space and projected laterally (u = (STA - 1.3) / 22.2, v = (WL - 0.3) / 8.0), LH image for x > 0, RH image for x < 0:
#   FUSELAGE texture-set parts -> <art>_fus_*, fin / dorsal / rudder (not the horizontal tail) -> <art>_fin_*, nacelles -> <art>_nac_*;
#   wings, pylons, horizontal tail -> gloss white; everything else keeps its own material.  Eevee renders from fixed cameras.
#   usage: blender -b <main.blend> --python _livery_concept.py -- <art_prefix> <out_dir> <tag>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; ART, OUT, TAG = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects'])
def proj_mat(name, key, rough=0.32):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    bsdf = N['Principled BSDF']; bsdf.inputs['Roughness'].default_value = rough
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Position'], sep.inputs[0])
    mu = N.new('ShaderNodeMapRange'); mu.inputs['From Min'].default_value = 1.3; mu.inputs['From Max'].default_value = 23.5; Lk.new(sep.outputs['Y'], mu.inputs['Value'])
    mv = N.new('ShaderNodeMapRange'); mv.inputs['From Min'].default_value = 0.3; mv.inputs['From Max'].default_value = 8.3; Lk.new(sep.outputs['Z'], mv.inputs['Value'])
    for nd in (mu, mv): nd.clamp = False
    cmb = N.new('ShaderNodeCombineXYZ'); Lk.new(mu.outputs['Result'], cmb.inputs['X']); Lk.new(mv.outputs['Result'], cmb.inputs['Y'])
    tl = N.new('ShaderNodeTexImage'); tl.image = D.images.load(ART + '_%s_LH.png' % key); tl.extension = 'EXTEND'
    tr = N.new('ShaderNodeTexImage'); tr.image = D.images.load(ART + '_%s_RH.png' % key); tr.extension = 'EXTEND'
    for t in (tl, tr): Lk.new(cmb.outputs['Vector'], t.inputs['Vector'])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.0; Lk.new(sep.outputs['X'], gt.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(gt.outputs[0], mx.inputs['Factor'])
    Lk.new(tr.outputs['Color'], mx.inputs['A']); Lk.new(tl.outputs['Color'], mx.inputs['B']); Lk.new(mx.outputs['Result'], bsdf.inputs['Base Color'])
    return m
MF = proj_mat('LIV_FUS', 'fus'); MFIN = proj_mat('LIV_FIN', 'fin'); MN = proj_mat('LIV_NAC', 'nac')
MW = D.materials.new('LIV_WHITE'); MW.use_nodes = True; b = MW.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.90, 0.91, 0.92, 1); b.inputs['Roughness'].default_value = 0.32
def assign(o, m):
    if o.data.users > 1: o.data = o.data.copy()
    o.data.materials.clear(); o.data.materials.append(m)
    if o.type == 'MESH':
        for p in o.data.polygons: p.material_index = 0
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
n = {}
for o in D.objects:
    if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
    cols = [c.name for c in o.users_collection]
    if not any(c.startswith('EXT_') for c in cols) or o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')): o.hide_render = True; continue
    nm = o.name
    if nm in SET: assign(o, MF); n['fus'] = n.get('fus', 0) + 1
    elif nm.startswith('EMP_'):
        if 'DeiceBoot' in nm: continue
        if any(k in nm for k in ('HT', 'Elev', 'HStab', 'Stab', 'HorTail')): assign(o, MW); n['ht'] = n.get('ht', 0) + 1
        else: assign(o, MFIN); n['fin'] = n.get('fin', 0) + 1
    elif nm.startswith('NAC_'): assign(o, MN); n['nac'] = n.get('nac', 0) + 1
    elif nm.startswith(('WING_', 'PYL_')) and not any(k in nm for k in ('Light', 'Wick', 'Boot', 'Lens')): assign(o, MW); n['wing'] = n.get('wing', 0) + 1
print('assigned', n)
# look
sc.render.engine = 'BLENDER_EEVEE'
try: sc.eevee.taa_render_samples = 64
except Exception: pass
w = sc.world or D.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.85
sun = D.objects.new('LIV_SUN', D.lights.new('LIV_SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = math.radians(2)
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    try: sc.view_settings.look = 'Medium High Contrast'
    except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.film_transparent = False
cd = D.cameras.new('LIVC'); cam = D.objects.new('LIVC', cd); sc.collection.objects.link(cam); sc.camera = cam
VIEWS = {'hero_lh': ((15.0, -6.5, 1.6), (0.0, 9.5, 3.0), 36), 'side_lh': ((26.0, 11.5, 3.2), (0.0, 11.5, 3.4), 48),
         'rear_rh': ((-14.0, 29.0, 8.5), (0.0, 12.0, 3.4), 38), 'tail_lh': ((9.0, 27.0, 6.0), (0.0, 19.5, 4.8), 32),
         'nose_lh': ((6.0, 0.3, 3.0), (0.4, 4.2, 2.5), 36), 'aft_belly_lh': ((6.5, 21.5, 1.4), (0.8, 16.6, 2.2), 30),
         'front': ((2.5, -11.0, 2.6), (0.0, 6.0, 3.0), 34)}
for vn, (C, T, fov) in VIEWS.items():
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('LIVERY_DONE', OUT)
