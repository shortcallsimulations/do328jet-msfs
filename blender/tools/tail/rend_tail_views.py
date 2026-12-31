# DO328JET - tail review renders (v0.68): the two solved photo cameras (tex/_rend_cams_tail.json, transparent film -> silhouette
# masks for the photo overlays) + four fixed review views, rendered from the scene as it is.  Foreground: exec() with OUT_DIR and
# PREFIX in globals -> renders in a timer, result json OUT_DIR/_rend_<PREFIX>.json.
import bpy, json, math, os
from mathutils import Vector, Matrix
OUT = globals()['OUT_DIR']; PREFIX = globals().get('PREFIX', 'now'); os.makedirs(OUT, exist_ok=True)
def look(pos, tgt):
    pos = Vector(pos); q = (Vector(tgt)-pos).to_track_quat('-Z', 'Y')
    return [list(r) for r in (Matrix.Translation(pos) @ q.to_matrix().to_4x4())]
CAMS = json.load(open(r"C:\dev\do328jet\blender\tex\_rend_cams_tail.json"))
CAMS += [dict(name='q_aftL', M=look((6.2, 25.8, 8.2), (0.0, 18.0, 4.7)), fov=30.0, res=[1600, 1000]),
         dict(name='q_fwdL', M=look((7.5, 10.5, 7.2), (0.0, 17.4, 4.6)), fov=30.0, res=[1600, 1000]),
         dict(name='side_L', M=look((32.0, 17.3, 4.9), (0.0, 17.3, 4.9)), fov=15.0, res=[1800, 900]),
         dict(name='q_top', M=look((5.0, 14.5, 9.5), (0.0, 18.0, 4.4)), fov=34.0, res=[1600, 1000])]
def _run():
    out = {'done': [], 'file': bpy.data.filepath}; sc = bpy.context.scene
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage,
                fp=sc.render.filepath, ft=sc.render.film_transparent)
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam)
    try:
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 400; sc.camera = cam; sc.render.resolution_percentage = 100
        for c in CAMS:
            cam.matrix_world = Matrix(c['M']); cd.angle = math.radians(c['fov']); sc.render.resolution_x, sc.render.resolution_y = c['res']
            cd.shift_x, cd.shift_y = c.get('shift', (0.0, 0.0))
            sc.render.film_transparent = c['name'] in ('bada_side', 'ljr_side')
            sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (c['name'], PREFIX)); bpy.ops.render.render(write_still=True)
            out['done'].append(c['name'])
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']; sc.render.film_transparent = keep['ft']
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % PREFIX), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': len(CAMS)}
