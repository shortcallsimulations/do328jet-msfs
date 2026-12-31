# DO328JET exterior LODs - review renders (background Blender, factory scene; nothing of the main file is touched).
# Imports LOD00 (the deployed exterior) and LOD01-06 from <view dir>\model (textures in <view dir>\texture, as in the package), then renders
# each LOD next to LOD00 at the screen size where the sim would switch AWAY from it (its worst case: the top of its range, High settings
# vertex curve), 45 deg vertical FOV, 1440 px high.
#   blender -b --factory-startup --python _lodx_view.py -- <view dir> <out dir> <plan json>
import bpy, sys, os, json, math, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; VD, OUT, PLAN = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
R = {'renders': [], 'errors': []}
try:
    plan = json.load(open(PLAN))
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    cols = {}
    for name, fn in plan['models']:
        before = set(bpy.data.objects)
        t0 = time.time(); bpy.ops.import_scene.gltf(filepath=os.path.join(VD, 'model', fn))
        new = [o for o in bpy.data.objects if o not in before]
        c = bpy.data.collections.new(name); sc.collection.children.link(c)
        for o in new:
            for uc in list(o.users_collection): uc.objects.unlink(o)
            c.objects.link(o)
        cols[name] = c; R.setdefault('import_s', {})[name] = round(time.time() - t0, 1)
    # frame 0 pose for every action (glTF rest pose = node defaults; animations stay unapplied)
    for o in bpy.data.objects:
        if o.animation_data: o.animation_data.action = None
    # LOD00 bounds
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in cols['LOD00'].objects:
        if o.type != 'MESH': continue
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    ctr = (lo + hi) / 2; D = (hi - lo).length; R['bbox'] = [list(lo), list(hi)]; R['sphere_d'] = D
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(45); cam.data.clip_start = 0.5; cam.data.clip_end = 5000
    sun = bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 4.0; sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-35))
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.55, 0.62, 0.72, 1); bg.inputs[1].default_value = 0.9
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: sc.render.engine = eng; break
        except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = plan.get('res', [2560, 1440]); sc.render.resolution_percentage = 100
    sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'
    try: sc.eevee.taa_render_samples = 16
    except Exception: pass
    def show(only):
        for n, c in cols.items():
            c.hide_render = (n != only)
    for item in plan['renders']:
        s = item['size_pct'] / 100.0; d = D / (s * 2 * math.tan(math.radians(22.5)))
        for vn, dv in plan['views'].items():
            dv = Vector(dv).normalized(); cam.location = ctr + dv * d
            cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
            for model in item['models']:
                show(model); fn = os.path.join(OUT, '%s_%s_%s.png' % (item['tag'], vn, model))
                sc.render.filepath = fn; t0 = time.time(); bpy.ops.render.render(write_still=True)
                R['renders'].append(dict(file=os.path.basename(fn), tag=item['tag'], view=vn, model=model, size_pct=item['size_pct'],
                                         dist=round(d, 2), s=round(time.time() - t0, 1)))
                json.dump(R, open(os.path.join(OUT, '_result.json'), 'w'), indent=1)
except Exception:
    R['errors'].append(traceback.format_exc())
json.dump(R, open(os.path.join(OUT, '_result.json'), 'w'), indent=1)
