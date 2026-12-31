# DO328JET v0.70 - dorsal review renders (views + photo cameras).  exec() with TAG in globals; renders in a timer -> OUT\_rend_<TAG>.json
import bpy, math, json, os
from mathutils import Matrix, Vector
OUT = r"C:\dev\do328jet\blender\review\tail_v070\v3f"; os.makedirs(OUT, exist_ok=True)
TAG = globals().get('TAG', 'v3f'); ONLY_CAMS = globals().get('ONLY_CAMS', False)
def look(pos, tgt):
    pos = Vector(pos); q = (Vector(tgt)-pos).to_track_quat('-Z', 'Y'); return Matrix.Translation(pos) @ q.to_matrix().to_4x4()
def cam_from_cv(p):
    rv = Vector(p[:3]); R = Matrix.Rotation(rv.length, 3, rv.normalized()); C = -(R.transposed() @ Vector(p[3:6]))
    M = (R.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))).to_4x4(); M.translation = C; return M
CV = {'n': ([1.2463811301646557, -1.1209838140764292, 1.1155019126982166, 11.833687081404692, 4.2225901989553485, 24.20480587442155, 931.9147494353412], 1000, 553),
      'e': ([1.172250313209012, 1.1859840818242355, -1.2803933571458268, -12.36086534880709, 4.601182625459508, 16.919038196540964, 714.0161705041589], 1024, 683),
      'a1': ([1.4061222245398293, 1.3912591841653, -1.07291435686372, -12.203210884641422, 1.888675286573224, 108.42175090249104, 5887.068568417566], 1300, 956)}
JOBS = []
for nm, (p, W, H) in CV.items():
    for sk, only in (('full', None), ('dorsal', ['EMP_DorsalFin'])):
        JOBS.append(dict(name='%s_%s_%s' % (nm, sk, TAG), M=cam_from_cv(p), fov=2*math.atan(W/(2*p[6])), res=(2*W, 2*H), only=only, transp=True))
if not ONLY_CAMS:
    VIEWS = [('elev_aftL', (8.5, 21.5, 8.5), (0.0, 12.3, 3.9), 20.0), ('elev_L', (13.0, 10.0, 9.0), (0.0, 12.4, 3.9), 18.0),
             ('top_fwdL', (3.5, 8.0, 7.5), (0.0, 12.4, 3.95), 24.0), ('side_lo', (22.0, 12.3, 4.35), (0.0, 12.3, 3.95), 11.0),
             ('q_aftL', (6.2, 25.8, 8.2), (0.0, 18.0, 4.7), 30.0), ('q_fwdL', (7.5, 10.5, 7.2), (0.0, 17.4, 4.6), 30.0),
             ('side_L', (32.0, 15.8, 4.6), (0.0, 15.8, 4.6), 15.0), ('top_down', (2.5, 15.0, 14.0), (0.0, 15.0, 3.9), 26.0)]
    for n, p_, t, f in VIEWS: JOBS.append(dict(name='%s_%s' % (n, TAG), M=look(p_, t), fov=math.radians(f), res=(1600, 1000) if n != 'side_L' else (1800, 700), only=None, transp=False))
def _run():
    out = {'done': []}; sc = bpy.context.scene
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage, fp=sc.render.filepath, ft=sc.render.film_transparent)
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam); hidden = []
    try:
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05; cd.clip_end = 500; sc.camera = cam; sc.render.resolution_percentage = 100
        for j in JOBS:
            if j['only']:
                for o in sc.objects:
                    if o.type in ('MESH', 'CURVE') and o.name not in j['only'] and not o.hide_render: o.hide_render = True; hidden.append(o.name)
            cam.matrix_world = j['M']; cd.angle = j['fov']; sc.render.resolution_x, sc.render.resolution_y = j['res']; sc.render.film_transparent = j['transp']
            sc.render.filepath = os.path.join(OUT, j['name']+'.png'); bpy.ops.render.render(write_still=True)
            for n in hidden: bpy.data.objects[n].hide_render = False
            hidden = []; out['done'].append(j['name'])
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        for n in hidden: bpy.data.objects[n].hide_render = False
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']; sc.render.film_transparent = keep['ft']
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': [j['name'] for j in JOBS]}
