# DO328JET - tail detail review renders (current model vs photos).  exec with TAG; renders in a timer -> OUT\_rend_<TAG>.json
import bpy, math, json, os
from mathutils import Matrix, Vector
OUT = r"C:\dev\do328jet\blender\review\tail_v071"; os.makedirs(OUT, exist_ok=True)
TAG = globals().get('TAG', 'now')
def look(pos, tgt, roll=0.0):
    pos = Vector(pos); q = (Vector(tgt)-pos).to_track_quat('-Z', 'Y'); M = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    return M @ Matrix.Rotation(math.radians(roll), 4, 'Z')
VIEWS = globals().get('VIEWS') or [
    ('below_L', (3.2, 16.8, 1.6), (0.0, 21.5, 6.9), 52.0, (1600, 1000), 0.0),
    ('fintop_L', (3.0, 19.2, 6.3), (0.08, 20.7, 6.85), 26.0, (1600, 1000), 0.0),
    ('fintop_R', (-3.0, 19.2, 6.3), (-0.08, 20.7, 6.85), 26.0, (1600, 1000), 0.0),
    ('ht_under_R', (-1.6, 23.5, 4.2), (-1.7, 21.8, 7.05), 48.0, (1600, 1000), 0.0),
    ('ht_under_root', (-0.9, 23.2, 5.2), (-0.5, 21.9, 7.05), 34.0, (1600, 1000), 0.0)]
def _run():
    out = {'done': []}; sc = bpy.context.scene
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage, fp=sc.render.filepath, ft=sc.render.film_transparent)
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam)
    try:
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 500; sc.camera = cam; sc.render.resolution_percentage = 100; sc.render.film_transparent = False
        for nm, p, t, fov, res, roll in VIEWS:
            cam.matrix_world = look(p, t, roll); cd.angle = math.radians(fov); sc.render.resolution_x, sc.render.resolution_y = res
            sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (nm, TAG)); bpy.ops.render.render(write_still=True); out['done'].append(nm)
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']; sc.render.film_transparent = keep['ft']
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': [v[0] for v in VIEWS]}
