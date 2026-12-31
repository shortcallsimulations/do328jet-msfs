# (livery r3 diag 2026-11-12: + nose / pitot / nacelle-low / tail-low / fin-top views) (gd r1 2026-11-12: + door close-ups) (r2 2026-11-12: extra close-up views for the livery r2 / default-texture review)
# Review renders of a livery from the DEPLOYED exterior glTF (real UVs): factory Blender, glTF import, textures from <tex dir>
# (copy of the package texture folder with the new ALBD maps dropped in). Nothing in the project or the main .blend is touched.
# usage: blender -b --factory-startup --python _memphis_view.py -- <gltf> <out_dir> <tag> <views|all> <res%>
import bpy, sys, os, math, json, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; GLTF, OUT, TAG, VSEL, PCT = a[0], a[1], a[2], a[3], int(a[4]); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time(); bpy.ops.import_scene.gltf(filepath=GLTF); print('IMPORT', round(time.time() - t0, 1), flush=True)
D = bpy.data; sc = bpy.context.scene
for o in [o for o in sc.objects if o.parent is None]: o.location = o.location + Vector((0.0, 9.887, 2.5))   # glTF -> BL / STA / WL
missing = sorted({im.filepath for im in D.images if im.source == 'FILE' and not os.path.exists(bpy.path.abspath(im.filepath))})
sc.frame_set(0)
sc.render.engine = 'BLENDER_EEVEE'
try: sc.eevee.taa_render_samples = 64
except Exception: pass
w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.85
sun = D.objects.new('SUN', D.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = math.radians(2)
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
sun2 = D.objects.new('SUN2', D.lights.new('SUN2', 'SUN')); sc.collection.objects.link(sun2); sun2.data.energy = 1.6; sun2.data.angle = math.radians(8)
sun2.rotation_euler = (math.radians(60), 0, math.radians(145))
sc.view_settings.view_transform = 'AgX'
for lk in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = PCT
cd = D.cameras.new('C'); cam = D.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.1; cd.clip_end = 300
VIEWS = {'hero_lh': ((22.0, -9.5, 4.2), (0.0, 10.8, 3.0), 40), 'side_lh': ((26.0, 11.6, 3.3), (0.0, 11.6, 3.4), 52),
         'side_rh': ((-26.0, 11.6, 3.3), (0.0, 11.6, 3.4), 52), 'rear_rh': ((-17.0, 35.0, 10.0), (0.0, 11.5, 3.3), 42),
         'rear_lh': ((17.0, 35.0, 10.0), (0.0, 11.5, 3.3), 42), 'tail_lh': ((9.0, 27.0, 6.0), (0.0, 19.5, 4.8), 32),
         'belly_rh': ((-10.0, 4.0, -2.8), (0.0, 11.0, 1.8), 48), 'nose_lh': ((6.5, -1.5, 2.4), (0.6, 4.5, 2.4), 40),
         'nac_lh': ((7.5, 3.0, 2.0), (3.5, 8.6, 2.9), 34), 'top_rh': ((-9.0, 14.0, 14.0), (0.0, 12.0, 3.4), 50),
         'pylon_rh': ((-7.6, 5.4, 1.6), (-3.4, 9.6, 3.6), 44), 'pylon_aft_rh': ((-6.8, 14.2, 1.9), (-3.4, 10.0, 3.6), 44),
         'lip_lh': ((4.4, 5.2, 2.7), (3.55, 7.35, 3.0), 30), 'title_lh': ((4.2, 12.6, 3.0), (1.2, 14.0, 3.15), 34),
         'band_lh': ((3.6, 6.2, 1.6), (1.1, 8.2, 2.35), 36), 'nose_low_lh': ((3.2, -0.6, 1.2), (0.3, 2.6, 1.9), 40),
         'gear_lh': ((5.2, 8.6, 0.9), (1.3, 12.4, 1.2), 46),
         'mlg_lh_close': ((3.4, 9.6, 0.75), (1.25, 11.6, 1.35), 34), 'mlg_rh_close': ((-3.4, 9.6, 0.75), (-1.25, 11.6, 1.35), 34),
         'nlg_lh': ((2.4, 0.9, 0.85), (0.2, 3.3, 1.45), 36), 'nlg_rh': ((-2.4, 0.9, 0.85), (-0.2, 3.3, 1.45), 36),
         'belly_low': ((0.0, 6.5, -4.5), (0.0, 8.5, 1.4), 60),
         'hyd_lh': ((2.3, 10.5, 0.5), (1.1, 11.55, 1.2), 24), 'hyd_rh': ((-2.3, 10.5, 0.5), (-1.1, 11.55, 1.2), 24),
         'nose_front': ((0.0, -2.2, 1.95), (0.0, 2.5, 2.05), 45), 'nose_side_lh': ((3.0, 0.2, 2.3), (0.4, 2.8, 2.1), 40),
         'pitot_lh': ((2.2, 2.4, 2.0), (1.0, 3.1, 1.95), 22), 'nac_low_lh': ((6.0, 13.0, 0.5), (3.5, 9.5, 3.2), 45),
         'tail_low': ((0.6, 12.0, -0.5), (0.0, 19.5, 4.0), 50), 'fin_top_lh': ((3.5, 18.5, 9.5), (0.0, 21.0, 6.8), 40),
         'tail_low_rh': ((-2.5, 9.0, -0.8), (0.0, 17.5, 3.2), 50), 'tail_low_c': ((0.0, 6.0, -1.5), (0.0, 18.0, 3.5), 55),
         'fair_tip_low_lh': ((4.6, 12.8, 2.3), (3.55, 11.2, 3.45), 28), 'fair_tip_top_lh': ((5.0, 13.0, 5.0), (3.55, 11.2, 3.6), 28),
         'radome_gap': ((0.9, 1.4, 2.9), (0.0, 2.05, 2.3), 22),
         'winginsp_lh': ((2.2, 4.0, 2.65), (1.2, 4.71, 2.51), 16), 'dorsal_lh': ((2.6, 12.6, 4.9), (0.0, 15.6, 4.1), 34),
         'stairs_closed_lh': ((2.6, 5.0, 2.2), (1.2, 6.0, 2.2), 40),
         'nose_34_lh': ((2.2, -0.8, 2.6), (0.2, 2.2, 2.0), 38), 'nose_34_rh': ((-2.2, -0.8, 2.6), (-0.2, 2.2, 2.0), 38)}
log = []
for vn, (C, T, fov) in VIEWS.items():
    if VSEL != 'all' and vn not in VSEL.split(','): continue
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); t1 = time.time(); bpy.ops.render.render(write_still=True)
    log.append((vn, round(time.time() - t1, 1))); print('RENDERED', vn, flush=True)
json.dump({'missing_images': missing, 'renders': log, 'objects': len(sc.objects)}, open(os.path.join(OUT, '_%s_log.json' % TAG), 'w'), indent=1)
print('VIEW_DONE')
