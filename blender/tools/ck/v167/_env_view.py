# DO328JET v1.67 walkaround review renders (background Blender, factory scene; the main file is not touched).
# Imports the staged v1.67 LOD01 (it carries the 7 COLLISION_ENV_* meshes), paints the aircraft plain grey and the envelope translucent
# red, renders a few views.   blender -b --factory-startup --python _env_view.py -- <gltf> <out dir>
import bpy, sys, os, json, math, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; G, OUT = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
R = {'renders': [], 'errors': []}
try:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=G)
    for o in bpy.data.objects:
        if o.animation_data: o.animation_data.action = None
    grey = bpy.data.materials.new('GREY'); grey.use_nodes = True
    p = grey.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (0.62, 0.64, 0.67, 1); p.inputs['Roughness'].default_value = 0.6
    red = bpy.data.materials.new('ENV'); red.use_nodes = True
    q = red.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (0.9, 0.08, 0.05, 1); q.inputs['Alpha'].default_value = 0.55
    for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
        try: setattr(red, attr, val)
        except Exception: pass
    env = []
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        isenv = o.name.startswith('COLLISION_ENV_') or (o.parent is None and o.data.name.startswith('COLLISION_ENV_'))
        m = red if isenv else grey
        o.data.materials.clear(); o.data.materials.append(m)
        if isenv: env.append(o.name)
    R['env'] = env
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    ctr = (lo + hi) / 2; D = (hi - lo).length; R['bbox'] = [list(lo), list(hi)]
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(30); cam.data.clip_start = 0.1; cam.data.clip_end = 1000
    sun = bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.5; sun.rotation_euler = (math.radians(45), math.radians(10), math.radians(-35))
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.86, 0.88, 0.9, 1); bg.inputs[1].default_value = 1.0
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: sc.render.engine = eng; break
        except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'
    try: sc.eevee.taa_render_samples = 32
    except Exception: pass
    # nose is -Y, left wing +X (glTF x = BL +left)
    VIEWS = {'q_front_left': ((1.0, -1.15, 0.45), 0.0), 'left': ((1, 0, 0.02), 0.0), 'front': ((0, -1, 0.06), 0.0),
             'q_rear_right_top': ((-1.0, 1.1, 0.9), 0.0), 'door_main': ((1, -0.35, 0.05), 1.0)}
    for vn, (dv, close) in VIEWS.items():
        dv = Vector(dv).normalized()
        if close:   # passenger door area (STA 5.48 -> Blender Y -4.4, WL 2.55 -> Z 0.05)
            tgt = Vector((1.2, -4.4, 0.1)); cam.location = tgt + dv * 10.0
        else:
            tgt = ctr; cam.location = ctr + dv * (D * 1.12)
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        fn = os.path.join(OUT, 'env_%s.png' % vn); sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
        R['renders'].append(os.path.basename(fn)); json.dump(R, open(os.path.join(OUT, '_result.json'), 'w'), indent=1)
except Exception:
    R['errors'].append(traceback.format_exc())
json.dump(R, open(os.path.join(OUT, '_result.json'), 'w'), indent=1)
