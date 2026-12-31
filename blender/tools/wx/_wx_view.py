# Light weathering review renders (copy of tools\livery _liv_view2.py r2 with weathering views). Factory Blender, glTF import with the
# textures of <view dir>\texture; nothing in the project or the main .blend is touched.
#   blender -b --factory-startup --python _wx_view.py -- <gltf> <out_dir> <tag> <views|all> <res%>
import bpy, sys, os, math, json, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; GLTF, OUT, TAG, VSEL, PCT = a[0], a[1], a[2], a[3], int(a[4]); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time(); bpy.ops.import_scene.gltf(filepath=GLTF); print('IMPORT', round(time.time() - t0, 1), flush=True)
D = bpy.data; sc = bpy.context.scene
for o in [o for o in sc.objects if o.parent is None]: o.location = o.location + Vector((0.0, 9.887, 2.5))   # glTF -> BL / STA / WL
missing = sorted({im.filepath for im in D.images if im.source == 'FILE' and not os.path.exists(bpy.path.abspath(im.filepath))})
sc.frame_set(0)
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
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
         'rear_rh': ((-17.0, 35.0, 10.0), (0.0, 11.5, 3.3), 42), 'belly_rh': ((-10.0, 4.0, -2.8), (0.0, 11.0, 1.8), 48),
         'win_lh': ((5.2, 14.6, 2.75), (1.1, 13.0, 2.5), 34), 'bag_lh': ((5.5, 17.6, 2.4), (1.0, 15.8, 2.3), 34), 'belly_aft_lh': ((5.5, 18.5, 0.5), (0.6, 12.0, 1.3), 40),
         'nac_aft_rh': ((-7.0, 14.0, 2.0), (-3.55, 9.2, 2.7), 34), 'wingroot_top_lh': ((5.5, 4.0, 7.0), (1.8, 10.5, 3.6), 36),
         'svc_rh': ((-6.0, 15.5, 2.3), (-1.1, 14.4, 2.4), 34)}
log = []
for vn, (C, T, fov) in VIEWS.items():
    if VSEL != 'all' and vn not in VSEL.split(','): continue
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); t1 = time.time(); bpy.ops.render.render(write_still=True)
    log.append((vn, round(time.time() - t1, 1))); print('RENDERED', vn, flush=True)
json.dump({'missing_images': missing, 'renders': log, 'objects': len(sc.objects)}, open(os.path.join(OUT, '_%s_log.json' % TAG), 'w'), indent=1)
print('VIEW_DONE')
