# DO328JET v0.71b - tail hinge / VOR review renders (views, posed elevator + tab, solved photo cameras).  exec() with TAG in globals;
# renders in a timer -> OUT\_rend_<TAG>.json.  Poses are applied to matrix_basis (rotation about the local hinge axis X) and restored.
import bpy, math, json, os
from mathutils import Matrix, Vector
OUT = r"C:\dev\do328jet\blender\review\tail_v071\b"; os.makedirs(OUT, exist_ok=True)
TAG = globals().get('TAG', 'v71b'); SET = globals().get('SET', 'all')
def look(pos, tgt, roll=0.0):
    pos = Vector(pos); q = (Vector(tgt)-pos).to_track_quat('-Z', 'Y'); M = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    return M @ Matrix.Rotation(math.radians(roll), 4, 'Z')
def cam_from_cv(p):
    rv = Vector(p[:3]); R = Matrix.Rotation(rv.length, 3, rv.normalized()); C = -(R.transposed() @ Vector(p[3:6]))
    M = (R.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))).to_4x4(); M.translation = C; return M
CV = {'n': ([1.2463811301646557, -1.1209838140764292, 1.1155019126982166, 11.833687081404692, 4.2225901989553485, 24.20480587442155, 931.9147494353412], 1000, 553, (205, 252), 'R'),
      'e': ([1.172250313209012, 1.1859840818242355, -1.2803933571458268, -12.36086534880709, 4.601182625459508, 16.919038196540964, 714.0161705041589], 1024, 683, (852, 291), 'L'),
      'badc': ([1.2371374663165398, 1.1206299487924236, -1.137108683820827, -12.147704526489296, 2.66566922177548, 140.38737270679033, 10243.632097971353], 1600, 1079, (1377, 366), 'L'),
      'ljr': ([1.2002713565390382, 1.1708806487892722, -1.21891947590257, -12.063778283459213, 2.791028474032828, 144.44807066463187, 7985.940211801341], 1200, 687, (1047, 198), 'L')}
JOBS = []
if SET in ('all', 'views'):
    V = [('hinge_under_L', (1.25, 22.95, 6.30), (0.75, 21.93, 7.06), 34.0, None),
         ('hinge_cu_L', (1.12, 22.22, 6.83), (0.895, 21.935, 7.055), 30.0, None),
         ('hinge_cu_out_L', (2.82, 22.17, 6.86), (2.59, 21.94, 7.07), 30.0, None),
         ('tab_under_L', (1.05, 23.0, 6.55), (0.92, 22.2, 7.08), 42.0, None),
         ('tab_cu_L', (1.55, 22.52, 6.88), (1.37, 22.18, 7.08), 28.0, None),
         ('rod_cu_L', (0.66, 22.58, 6.86), (0.37, 22.24, 7.07), 28.0, None),
         ('hinge_cu_L_dn20_tab10', (1.12, 22.22, 6.83), (0.895, 21.935, 7.055), 30.0, {'EMP_Elevator_L': -20.0, 'EMP_ElevTab_L': 10.0}),
         ('rod_cu_L_dn20_tab10', (0.66, 22.58, 6.86), (0.37, 22.24, 7.07), 28.0, {'EMP_Elevator_L': -20.0, 'EMP_ElevTab_L': 10.0}),
         ('ht_under_wide_L', (0.35, 23.6, 3.7), (1.7, 21.6, 7.05), 42.0, None),
         ('hinge_under_R', (-1.25, 22.95, 6.30), (-0.75, 21.93, 7.06), 34.0, None),
         ('vor_below_L', (2.2, 24.6, 1.9), (0.15, 20.4, 5.6), 26.0, None),
         ('vor_fm_L', (1.5, 23.3, 2.3), (0.17, 20.3, 5.5), 24.0, None),
         ('vor_cu_L', (0.95, 20.95, 4.75), (0.2, 20.22, 5.22), 30.0, None),
         ('vor_side_L', (3.2, 20.22, 5.25), (0.2, 20.22, 5.22), 14.0, None),
         ('vor_side_R', (-3.2, 20.22, 5.25), (-0.2, 20.22, 5.22), 14.0, None),
         ('vor_top_L', (1.3, 19.6, 6.4), (0.2, 20.22, 5.22), 30.0, None),
         ('vor_rudlike_L', (1.25, 22.4, 3.3), (0.18, 20.22, 5.22), 16.0, None),
         ('vor_fmlike_R', (-1.7, 23.2, 2.4), (-0.18, 20.22, 5.22), 14.0, None)]
    for n, p, t, f, pose in V:
        JOBS.append(dict(name='%s_%s' % (n, TAG), M=look(p, t), fov=math.radians(f), res=(1600, 1000), only=None, transp=False, pose=pose, border=None))
if SET in ('all', 'cams'):
    for nm, (p, W, H, c, s) in CV.items():
        hb = 70
        bd = ((c[0]-hb)/W, (c[0]+hb)/W, 1-(c[1]+hb)/H, 1-(c[1]-hb)/H)
        for sk, only in (('vor', ['ANT_VORLOC_'+s]), ('fin', ['EMP_Fin', 'EMP_DorsalFin', 'ANT_VORLOC_'+s, 'EMP_Rudder', 'FUS_Body', 'FUS_Dorsal'])):
            JOBS.append(dict(name='%s_%s_%s' % (nm, sk, TAG), M=cam_from_cv(p), fov=2*math.atan(W/(2*p[6])), res=(2*W, 2*H), only=only, transp=True, pose=None, border=bd))
ONLY = globals().get('ONLY')
if ONLY: JOBS = [j for j in JOBS if any(j['name'].startswith(o) for o in ONLY)]
def _run():
    out = {'done': []}; sc = bpy.context.scene
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage, fp=sc.render.filepath,
                ft=sc.render.film_transparent, ub=sc.render.use_border, uc=sc.render.use_crop_to_border,
                b=(sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y))
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam); hidden = []; posed = {}
    try:
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 500; sc.camera = cam; sc.render.resolution_percentage = 100
        for j in JOBS:
            if j['only']:
                for o in sc.objects:
                    if o.type in ('MESH', 'CURVE') and o.name not in j['only'] and not o.hide_render: o.hide_render = True; hidden.append(o.name)
            if j['pose']:
                for n, a in j['pose'].items():
                    o = bpy.data.objects[n]; posed[n] = o.matrix_basis.copy(); o.matrix_basis = posed[n] @ Matrix.Rotation(math.radians(a), 4, 'X')
                bpy.context.view_layer.update()
            if j['border']:
                sc.render.use_border = True; sc.render.use_crop_to_border = False
                sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = j['border']
            else:
                sc.render.use_border = False
            cam.matrix_world = j['M']; cd.angle = j['fov']; sc.render.resolution_x, sc.render.resolution_y = j['res']; sc.render.film_transparent = j['transp']
            sc.render.filepath = os.path.join(OUT, j['name']+'.png'); bpy.ops.render.render(write_still=True)
            for n in hidden: bpy.data.objects[n].hide_render = False
            for n, m in posed.items(): bpy.data.objects[n].matrix_basis = m
            hidden = []; posed = {}; out['done'].append(j['name'])
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        for n in hidden: bpy.data.objects[n].hide_render = False
        for n, m in posed.items(): bpy.data.objects[n].matrix_basis = m
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']; sc.render.film_transparent = keep['ft']
        sc.render.use_border = keep['ub']; sc.render.use_crop_to_border = keep['uc']
        sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = keep['b']
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': [j['name'] for j in JOBS]}
