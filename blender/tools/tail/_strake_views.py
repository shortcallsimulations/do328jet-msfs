# DO328JET v0.70 - ventral strake anhedral views for the author's B-3968 / B-3963 photos (approximate cameras, telephoto) at the current
# anhedral (~30 deg) and +10 deg.  Strakes rotated temporarily about their root axis and restored.  Renders in a timer.
import bpy, math, json, os, numpy as np
from mathutils import Matrix, Vector
OUT = r"C:\dev\do328jet\blender\review\tail_v070\strake"
def look(pos, tgt, roll=0.0):
    pos = Vector(pos); q = (Vector(tgt)-pos).to_track_quat('-Z', 'Y'); M = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    return M @ Matrix.Rotation(math.radians(roll), 4, 'Z')
def anh(o):
    V = np.array([list(o.matrix_world @ v.co) for v in o.data.vertices]); c = V.mean(0); U, S, Vt = np.linalg.svd(V-c); n = Vt[2]
    return round(float(np.degrees(np.arctan2(abs(n[0]), abs(n[2])))), 1)
SR = bpy.data.objects['EMP_VentralStrake_R']; SL = bpy.data.objects['EMP_VentralStrake_L']
M0 = {o.name: o.matrix_world.copy() for o in (SR, SL)}
ax = Vector((0.043, 0.973, 0.226)).normalized(); pR = Vector((-0.323, 19.344, 2.38)); pL = Vector((0.323, 19.344, 2.38)); axL = Vector((-ax.x, ax.y, ax.z))
def setvar(d):
    SR.matrix_world = Matrix.Translation(pR) @ Matrix.Rotation(math.radians(-d), 4, ax) @ Matrix.Translation(-pR) @ M0[SR.name]
    SL.matrix_world = Matrix.Translation(pL) @ Matrix.Rotation(math.radians(d), 4, axL) @ Matrix.Translation(-pL) @ M0[SL.name]
    bpy.context.view_layer.update()
dist = 42.0
d68 = Vector((0.313, -0.95, 0.0)).normalized(); t68 = Vector((-0.6, 18.4, 2.75)); c68 = t68 - d68*dist; c68.z = 2.65
d63 = Vector((-0.40, -0.915, 0.0)).normalized(); t63 = Vector((0.55, 19.0, 2.75)); c63 = t63 - d63*dist; c63.z = 3.4
CAMS = [('b68', look(c68, t68), 2*math.atan(3.4/dist), (1200, 1000)), ('b63', look(c63, t63), 2*math.atan(3.0/dist), (1200, 900)),
        ('rear', look((0.0, 60.0, 2.3), (0.0, 19.0, 2.3)), 2*math.atan(2.2/41), (1200, 700))]
VARS = [0.0, 10.0]
def _run():
    out = {'done': [], 'anh': {}}; sc = bpy.context.scene
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage, fp=sc.render.filepath, ft=sc.render.film_transparent)
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam)
    try:
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.5; cd.clip_end = 500; sc.camera = cam; sc.render.resolution_percentage = 100; sc.render.film_transparent = False
        for d in VARS:
            setvar(d); out['anh'][str(d)] = (anh(SR), anh(SL))
            for nm, M, fov, res in CAMS:
                cam.matrix_world = M; cd.angle = fov; sc.render.resolution_x, sc.render.resolution_y = res
                fn = '%s_anh%02d.png' % (nm, int(round(out['anh'][str(d)][0])))
                sc.render.filepath = os.path.join(OUT, fn); bpy.ops.render.render(write_still=True); out['done'].append(fn)
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        SR.matrix_world = M0[SR.name]; SL.matrix_world = M0[SL.name]; bpy.context.view_layer.update()
        out['restored'] = (anh(SR), anh(SL))
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']; sc.render.film_transparent = keep['ft']
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        json.dump(out, open(os.path.join(OUT, '_strake_views.json'), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': True, 'anh_now': (anh(SR), anh(SL))}
