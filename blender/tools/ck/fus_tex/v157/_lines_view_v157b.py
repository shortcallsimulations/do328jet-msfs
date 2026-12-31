# v1.57b review renders (2026-11-13): nose lap / rivet rows before vs after (straightened in the Painter project FUSELAGE_v157.spp).
# = tools/livery/_liv_view_r3.py (factory Blender, glTF import, textures from the root's texture folder) with line-reading views:
# 'gz_*' views use a GRAZING light (sun almost straight down the side walls) so horizontal grooves show as lines; the other views keep
# the r3 light.  usage: blender -b --factory-startup --python _lines_view_v157b.py -- <gltf> <out_dir> <tag> <views|all> <res%>
import bpy, sys, os, math, json, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; GLTF, OUT, TAG, VSEL, PCT = a[0], a[1], a[2], a[3], int(a[4]); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time(); bpy.ops.import_scene.gltf(filepath=GLTF); print('IMPORT', round(time.time() - t0, 1), flush=True)
D = bpy.data; sc = bpy.context.scene
for o in [o for o in sc.objects if o.parent is None]: o.location = o.location + Vector((0.0, 9.887, 2.5))
missing = sorted({im.filepath for im in D.images if im.source == 'FILE' and not os.path.exists(bpy.path.abspath(im.filepath))})
sc.frame_set(0)
sc.render.engine = 'BLENDER_EEVEE'
try: sc.eevee.taa_render_samples = 64
except Exception: pass
w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.85
sun = D.objects.new('SUN', D.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = math.radians(2)
sun2 = D.objects.new('SUN2', D.lights.new('SUN2', 'SUN')); sc.collection.objects.link(sun2); sun2.data.energy = 1.6; sun2.data.angle = math.radians(8)
sun2.rotation_euler = (math.radians(60), 0, math.radians(145))
sc.view_settings.view_transform = 'AgX'
for lk in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = PCT
cd = D.cameras.new('C'); cam = D.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.05; cd.clip_end = 300
VIEWS = {'pitot_lh': ((2.2, 2.4, 2.0), (1.0, 3.1, 1.95), 22), 'nose_side_lh': ((3.0, 0.2, 2.3), (0.4, 2.8, 2.1), 40),
         'nose_34_lh': ((2.2, -0.8, 2.6), (0.2, 2.2, 2.0), 38), 'nose_34_rh': ((-2.2, -0.8, 2.6), (-0.2, 2.2, 2.0), 38),
         'gz_side_lh': ((4.2, 3.4, 2.25), (1.0, 3.4, 2.15), 42), 'gz_side_rh': ((-4.2, 3.4, 2.25), (-1.0, 3.4, 2.15), 42),
         'gz_along_lh': ((1.75, -0.6, 2.16), (1.05, 4.6, 2.14), 26), 'gz_along_rh': ((-1.75, -0.6, 2.16), (-1.05, 4.6, 2.14), 26),
         'gz_pitot_lh': ((2.2, 2.4, 2.0), (1.0, 3.1, 1.95), 22), 'gz_door_lh': ((4.0, 4.6, 2.6), (1.2, 4.8, 2.5), 40)}
GRAZE = {'lh': (math.radians(12), 0, math.radians(-90)), 'rh': (math.radians(12), 0, math.radians(90))}
log = []
for vn, (C, T, fov) in VIEWS.items():
    if VSEL != 'all' and vn not in VSEL.split(','): continue
    if vn.startswith('gz_'):
        sun.rotation_euler = GRAZE['rh' if vn.endswith('_rh') else 'lh']; sun.data.energy = 5.0; sun2.data.energy = 0.6
    else:
        sun.rotation_euler = (math.radians(50), 0, math.radians(-35)); sun.data.energy = 4.5; sun2.data.energy = 1.6
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); t1 = time.time(); bpy.ops.render.render(write_still=True)
    log.append((vn, round(time.time() - t1, 1))); print('RENDERED', vn, flush=True)
json.dump({'missing_images': missing, 'renders': log, 'objects': len(sc.objects)}, open(os.path.join(OUT, '_%s_log.json' % TAG), 'w'), indent=1)
print('VIEW_DONE')
