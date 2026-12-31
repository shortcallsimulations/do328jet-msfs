# DO328JET v0.72b - spoiler gooseneck proposal review renders.  exec() with TAG (and optional ONLY = [name prefixes]) in globals;
# renders in a timer -> OUT\_rend_<TAG>.json.  Poses: spoiler panels rotated about their local X (the hinge line = object origin)
# via matrix_basis and restored; ground spoiler actuators follow the scene frame (0 = stowed, 100 = 69.6 deg).
# Section views: orthographic camera looking inboard with clip_start on the section plane.  'up' = explicit camera up vector.
import bpy, math, json, os
from mathutils import Matrix, Vector
OUT = r"C:\dev\do328jet\blender\review\wing_v072\c"; os.makedirs(OUT, exist_ok=True)
TAG = globals().get('TAG', 'v72b')
def look(pos, tgt, roll=0.0):
    pos = Vector(pos); q = (Vector(tgt)-pos).to_track_quat('-Z', 'Y'); M = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    return M @ Matrix.Rotation(math.radians(roll), 4, 'Z')
def look_up(pos, tgt, up):
    pos = Vector(pos); f = (Vector(tgt)-pos).normalized(); r = f.cross(Vector(up)).normalized(); u = r.cross(f)
    M = Matrix((r, u, -f)).transposed().to_4x4(); M.translation = pos; return M
GND = {'WING_SpoilerGndIn_L': 69.6, 'WING_SpoilerGndOut_L': 69.6, 'WING_SpoilerGndIn_R': 69.6, 'WING_SpoilerGndOut_R': 69.6}
ROLL = {'WING_SpoilerRoll_L': 68.0}
ROLLR = {'WING_SpoilerRoll_R': 68.0}
HALF = {k: v*0.5 for k, v in GND.items()}
DEP = dict(GND, **ROLL)
#        name             cam pos                target                fov   pose   frame  ortho(scale, clip)
V = [('f49_R',           (-7.15, 11.75, 3.88), (-6.00, 10.85, 4.02), 56.0, ROLLR, 0,   None),
     ('f49_R_wide',      (-7.6, 12.6, 3.75),   (-5.4, 10.8, 4.05),   50.0, ROLLR, 0,   None),
     ('dep_q1',          (7.6, 14.6, 6.6),     (3.4, 10.9, 4.0),     38.0, DEP,   100, None),
     ('dep_side',        (14.0, 10.9, 4.35),   (3.5, 10.9, 4.10),    26.0, DEP,   100, None),
     ('dep_aft_low',     (3.2, 13.2, 4.25),    (3.2, 10.85, 4.05),   46.0, DEP,   100, None),
     ('dep_fwd',         (3.0, 8.6, 5.3),      (3.0, 10.95, 4.1),    40.0, DEP,   100, None),
     ('dep_cu_act',      (2.30, 11.40, 4.22),  (1.90, 10.80, 4.00),  42.0, DEP,   100, None),
     ('dep_cu_arm',      (2.62, 11.30, 4.20),  (2.303, 10.77, 4.03), 36.0, DEP,   100, None),
     ('half_cu_act',     (2.30, 11.40, 4.22),  (1.90, 10.80, 4.00),  42.0, HALF,  50,  None),
     ('roll_cu',         (7.05, 11.55, 4.45),  (6.25, 10.90, 4.0),   38.0, DEP,   100, None),
     ('stow_top',        (2.6, 10.86, 5.2),    (2.6, 10.86, 4.0),    40.0, None,  0,   None),
     ('stow_cu',         (2.45, 11.25, 4.22),  (2.30, 10.79, 4.0),   34.0, None,  0,   None),
     ('stow_q1',         (7.6, 14.6, 6.6),     (3.4, 10.9, 4.0),     38.0, None,  0,   None),
     ('sec_act_0',       (2.60, 10.80, 3.95),  (1.0, 10.80, 3.95),   0.0,  None,  0,   (0.56, 0.675)),
     ('sec_act_dep',     (2.60, 10.82, 4.03),  (1.0, 10.82, 4.03),   0.0,  DEP,   100, (0.60, 0.675)),
     ('sec_hinge_0',     (2.90, 10.78, 3.98),  (1.0, 10.78, 3.98),   0.0,  None,  0,   (0.36, 0.584)),
     ('sec_hinge_dep',   (2.90, 10.80, 4.04),  (1.0, 10.80, 4.04),   0.0,  DEP,   100, (0.46, 0.584)),
     ('sec_roll_dep',    (6.90, 10.84, 4.00),  (1.0, 10.84, 4.00),   0.0,  DEP,   100, (0.40, 0.64))]
ACTL = ['WING_SplActBarrel_GndIn_L', 'WING_SplActRod_GndIn_L', 'WING_SplHorn_GndIn_L']
X = {'f49_R': dict(up=(0, 0, 1)), 'sec_hinge_0': dict(hide=ACTL), 'sec_hinge_dep': dict(hide=ACTL)}
JOBS = [dict(name='%s_%s' % (n, TAG), M=(look_up(p, t, X[n]['up']) if 'up' in X.get(n, {}) else look(p, t)), fov=math.radians(f) if f else 0.0,
             pose=pose, frame=fr, ortho=orth, hide=[h for h in X.get(n, {}).get('hide', []) if h in bpy.data.objects])
        for n, p, t, f, pose, fr, orth in V]
ONLY = globals().get('ONLY')
if ONLY: JOBS = [j for j in JOBS if any(j['name'].startswith(o) for o in ONLY)]
def _run():
    out = {'done': []}; sc = bpy.context.scene
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage, fp=sc.render.filepath,
                frame=sc.frame_current, ub=sc.render.use_border)
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam); posed = {}; hidden = []
    try:
        cd.sensor_fit = 'HORIZONTAL'; sc.camera = cam; sc.render.resolution_percentage = 100; sc.render.use_border = False
        for j in JOBS:
            sc.frame_set(j['frame'])
            if j['pose']:
                for n, a in j['pose'].items():
                    o = bpy.data.objects[n]; posed[n] = o.matrix_basis.copy(); o.matrix_basis = posed[n] @ Matrix.Rotation(math.radians(a), 4, 'X')
            for n in j['hide']:
                bpy.data.objects[n].hide_render = True; hidden.append(n)
            bpy.context.view_layer.update()
            cam.matrix_world = j['M']
            if j['ortho']:
                cd.type = 'ORTHO'; cd.ortho_scale = j['ortho'][0]; cd.clip_start = j['ortho'][1]; cd.clip_end = 50.0
                sc.render.resolution_x, sc.render.resolution_y = 1400, 1100
            else:
                cd.type = 'PERSP'; cd.angle = j['fov']; cd.clip_start = 0.01; cd.clip_end = 500.0
                sc.render.resolution_x, sc.render.resolution_y = 1400, 900
            sc.render.filepath = os.path.join(OUT, j['name']+'.png'); bpy.ops.render.render(write_still=True)
            for n, m in posed.items(): bpy.data.objects[n].matrix_basis = m
            for n in hidden: bpy.data.objects[n].hide_render = False
            posed = {}; hidden = []; out['done'].append(j['name'])
            json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1)
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        for n, m in posed.items(): bpy.data.objects[n].matrix_basis = m
        for n in hidden: bpy.data.objects[n].hide_render = False
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']; sc.render.use_border = keep['ub']
        sc.frame_set(keep['frame'])
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        out['finished'] = True
        json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': [j['name'] for j in JOBS]}
