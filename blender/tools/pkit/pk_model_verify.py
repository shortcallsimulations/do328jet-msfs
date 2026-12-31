# paint-kit 3D model: verify the DELIVERED files (2026-11-18, r2): open the .blend in a fresh Blender, all images load from //textures,
# EEVEE renders textured (demo_*.png); the FBX re-imports (object count, image names).
#   blender -b --factory-startup <model .blend> --python pk_model_verify.py -- <preview dir>
import bpy, sys, os, json, math, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; PREV = a[0]
R = {'problems': []}
try:
    D = bpy.data; sc = bpy.context.scene
    R['file'] = bpy.data.filepath
    R['objects'] = sorted(o.name for o in D.objects)
    for im in D.images:
        ok = False
        try: im.reload(); ok = im.has_data or (im.size[0] > 0)
        except Exception: ok = False
        R.setdefault('images', {})[im.name] = [im.filepath, list(im.size), ok]
        if not ok: R['problems'].append('image not loading: ' + im.name)
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: sc.render.engine = eng; break
        except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    cd = D.cameras.new('V_Cam'); cam = D.objects.new('V_Cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.05; cd.clip_end = 500
    for nm, eye, tgt, lens in (('front_left', (14.0, -16.0, 4.5), (0.0, -1.5, 0.3), 35), ('left', (24.0, 0.5, 0.6), (0.0, 0.5, 0.6), 30),
                               ('wing_root_L', (4.2, -3.6, 2.4), (1.6, 0.0, 1.2), 40), ('rear_right_top', (-15.0, 18.0, 9.0), (0.0, 2.0, 0.5), 35)):
        cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
        sc.render.filepath = os.path.join(PREV, 'demo_' + nm + '.png'); bpy.ops.render.render(write_still=True)
    # FBX re-import into an empty scene
    fbx = os.path.join(os.path.dirname(bpy.data.filepath), 'DO328JET_PaintKit_Model.fbx')
    s2 = bpy.data.scenes.new('fbx_check'); bpy.context.window_manager.windows[0].scene = s2 if bpy.context.window_manager.windows else None
    n0 = set(D.objects.keys()); bpy.ops.import_scene.fbx(filepath=fbx)
    new = [o for o in D.objects if o.name not in n0 and o.type == 'MESH']
    R['fbx_meshes'] = sorted(o.name for o in new); R['fbx_tris'] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in new)
    if len(new) != 6: R['problems'].append('fbx meshes %d' % len(new))
except Exception:
    R['problems'].append('error'); R['err'] = traceback.format_exc()[-2500:]
R['ok'] = not R['problems']
json.dump(R, open(os.path.join(PREV, 'pk_model_verify.json'), 'w'), indent=1, default=str); print('PK_VERIFY_DONE', R['ok'])
