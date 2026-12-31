# House livery concept renders, round 4 (2026-11-12). Background on the main file, NOTHING SAVED. Frame 0, interior hidden.
# Art = side-elevation canvases per part / side (lv4_designs.py): <ART>/<NAME>_{fus,fin,nac}_{LH,RH}.png + <NAME>_cfg.json
# (wing / HT colour, roughness). Lateral projection u = (STA - 1.3) / 22.2, v = (WL - 0.3) / 8.0, LH image where BL > 0.
#   FUSELAGE texture-set objects + exit trims -> fus, fin / dorsal / rudder -> fin, nacelles -> nac, wings / pylons -> wing colour,
#   horizontal tail -> HT colour; everything else (glass, gear, lights, antennas, handles) keeps its own material.
# usage: blender -b <main.blend> --factory-startup --python _livery_concept4.py -- <art_dir> <out_dir> <NAME,NAME|...> <views|all> <res%>
import bpy, sys, os, math, json, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; ART, OUT, NAMES, VSEL, PCT = a[0], a[1], a[2].split(','), a[3], int(a[4]); os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects'])
SET |= {'HATCH_TypeIII_L_Trim', 'HATCH_TypeIII_R_Trim'}
NODES = {}
def proj_mat(name, key):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    bsdf = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Position'], sep.inputs[0])
    mu = N.new('ShaderNodeMapRange'); mu.inputs['From Min'].default_value = 1.3; mu.inputs['From Max'].default_value = 23.5; Lk.new(sep.outputs['Y'], mu.inputs['Value'])
    mv = N.new('ShaderNodeMapRange'); mv.inputs['From Min'].default_value = 0.3; mv.inputs['From Max'].default_value = 8.3; Lk.new(sep.outputs['Z'], mv.inputs['Value'])
    for nd in (mu, mv): nd.clamp = False
    cmb = N.new('ShaderNodeCombineXYZ'); Lk.new(mu.outputs['Result'], cmb.inputs['X']); Lk.new(mv.outputs['Result'], cmb.inputs['Y'])
    tl = N.new('ShaderNodeTexImage'); tr = N.new('ShaderNodeTexImage')
    for t in (tl, tr): t.extension = 'EXTEND'; t.interpolation = 'Cubic'; Lk.new(cmb.outputs['Vector'], t.inputs['Vector'])
    gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.0; Lk.new(sep.outputs['X'], gt.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(gt.outputs[0], mx.inputs['Factor'])
    Lk.new(tr.outputs['Color'], mx.inputs['A']); Lk.new(tl.outputs['Color'], mx.inputs['B']); Lk.new(mx.outputs['Result'], bsdf.inputs['Base Color'])
    NODES[key] = (tl, tr, bsdf); return m
def flat_mat(name):
    m = D.materials.new(name); m.use_nodes = True; return m
MF = proj_mat('LIV_FUS', 'fus'); MFIN = proj_mat('LIV_FIN', 'fin'); MN = proj_mat('LIV_NAC', 'nac')
MW = flat_mat('LIV_WING'); MHT = flat_mat('LIV_HT')
def assign(o, m):
    if o.data.users > 1: o.data = o.data.copy()
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
n = {}
for o in D.objects:
    if o.type != 'MESH' or o.hide_render: continue
    cols = [c.name for c in o.users_collection]
    if not any(c.startswith('EXT_') for c in cols) or o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')): o.hide_render = True; continue
    nm = o.name
    if nm in SET: assign(o, MF); n['fus'] = n.get('fus', 0) + 1
    elif nm.startswith('EMP_'):
        if 'DeiceBoot' in nm or 'StaticWicks' in nm: continue
        if any(k in nm for k in ('HT', 'Elev', 'HStab', 'Stab', 'HorTail', 'TabHinges', 'TabRod', 'ElevTab')): assign(o, MHT); n['ht'] = n.get('ht', 0) + 1
        else: assign(o, MFIN); n['fin'] = n.get('fin', 0) + 1
    elif nm.startswith('NAC_'): assign(o, MN); n['nac'] = n.get('nac', 0) + 1
    elif nm.startswith(('WING_', 'PYL_')) and not any(k in nm for k in ('Light', 'Wick', 'Boot', 'Lens')): assign(o, MW); n['wing'] = n.get('wing', 0) + 1
print('assigned', n)
sc.render.engine = 'BLENDER_EEVEE'
try: sc.eevee.taa_render_samples = 64
except Exception: pass
w = sc.world or D.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.85
sun = D.objects.new('LIV_SUN', D.lights.new('LIV_SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = math.radians(2)
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
sun2 = D.objects.new('LIV_SUN2', D.lights.new('LIV_SUN2', 'SUN')); sc.collection.objects.link(sun2); sun2.data.energy = 1.6; sun2.data.angle = math.radians(8)
sun2.rotation_euler = (math.radians(60), 0, math.radians(145))
sc.view_settings.view_transform = 'AgX'
for lk in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = PCT; sc.render.film_transparent = False
cd = D.cameras.new('LIVC'); cam = D.objects.new('LIVC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.1; cd.clip_end = 300
VIEWS = {'hero_lh': ((22.0, -9.5, 4.2), (0.0, 10.8, 3.0), 40), 'side_lh': ((26.0, 11.6, 3.3), (0.0, 11.6, 3.4), 52),
         'side_rh': ((-26.0, 11.6, 3.3), (0.0, 11.6, 3.4), 52), 'rear_rh': ((-17.0, 35.0, 10.0), (0.0, 11.5, 3.3), 42),
         'rear_lh': ((17.0, 35.0, 10.0), (0.0, 11.5, 3.3), 42), 'tail_lh': ((9.0, 27.0, 6.0), (0.0, 19.5, 4.8), 32),
         'hero2_lh': ((21.0, -8.0, 3.6), (0.0, 11.2, 3.1), 29), 'rear2_rh': ((-16.0, 33.0, 6.0), (0.0, 12.0, 3.2), 31)}
log = []
for NAME in NAMES:
    cfg = json.load(open(os.path.join(ART, NAME + '_cfg.json')))
    old = [im for im in D.images if im.name.startswith('LV4_')]
    for key, (tl, tr, bsdf) in NODES.items():
        for t, sd in ((tl, 'LH'), (tr, 'RH')):
            im = D.images.load(os.path.join(ART, '%s_%s_%s.png' % (NAME, key, sd)), check_existing=False); im.name = 'LV4_%s_%s_%s' % (NAME, key, sd); t.image = im
        bsdf.inputs['Roughness'].default_value = cfg.get('rough', 0.32)
    for im in old: D.images.remove(im)
    for m, k in ((MW, 'wing'), (MHT, 'ht')):
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = tuple(cfg[k]) + (1,); b.inputs['Roughness'].default_value = cfg.get('rough', 0.32)
    for vn, (C, T, fov) in VIEWS.items():
        if VSEL != 'all' and vn not in VSEL.split(','): continue
        cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        t0 = time.time(); sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (NAME, vn)); bpy.ops.render.render(write_still=True)
        log.append((NAME, vn, round(time.time() - t0, 1))); print('RENDERED', NAME, vn, log[-1][2], flush=True)
json.dump({'assigned': n, 'renders': log}, open(os.path.join(OUT, '_concept4_log.json'), 'w'))
print('LIVERY4_DONE', OUT)
