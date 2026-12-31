# EEVEE review renders of the crew seats (background Blender on a main copy; nothing saved).
#   blender -b base.blend --factory-startup --python seat_render.py -- <outdir> <build|nobuild> [views,...]
import bpy, sys, math, os, json, time
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0]; BUILD = A[1] == 'build'; ONLY = A[2].replace('+', ',').split(',') if len(A) > 2 and A[2].strip('"') not in ('', 'all') else None
os.makedirs(OUT, exist_ok=True); T0 = time.time(); LOG = {'views': {}}
if BUILD:
    g = {'SEAT4_ARGS': ['none'], '__name__': '__seat4__'}
    exec(open(r"C:\dev\do328jet\blender\tools\ck\seat4\build_crewseat4.py", encoding='utf-8').read(), g)
    LOG['build'] = g.get('checks', {}).get('tris')
scn = bpy.context.scene
# ---- materials: viewport colours -> BSDF (most cockpit materials keep their colour in diffuse_color for the exporter)
for m in bpy.data.materials:
    if m.name.startswith('M_Fleece'): continue
    if not m.use_nodes: m.use_nodes = True
    nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bs is None: continue
    if not bs.inputs['Base Color'].is_linked: bs.inputs['Base Color'].default_value = tuple(m.diffuse_color)
    if not bs.inputs['Metallic'].is_linked: bs.inputs['Metallic'].default_value = m.metallic
    if not bs.inputs['Roughness'].is_linked: bs.inputs['Roughness'].default_value = max(m.roughness, 0.25)
    try: bs.inputs['Emission Strength'].default_value = 0.0
    except Exception: pass
# ---- render settings
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: scn.render.engine = eng; break
    except Exception: pass
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 1200, 100
try: scn.eevee.taa_render_samples = 64
except Exception: pass
try: scn.eevee.use_shadows = True; scn.eevee.use_raytracing = True
except Exception: pass
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'; scn.view_settings.exposure = 0.0
world = bpy.data.worlds.new('_SEATW'); scn.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.50, 0.53, 0.57, 1); bg.inputs[1].default_value = 0.55
cam_d = bpy.data.cameras.new('_SEATCAM'); cam = bpy.data.objects.new('_SEATCAM', cam_d); scn.collection.objects.link(cam); scn.camera = cam
cam_d.clip_start = 0.01; cam_d.clip_end = 100
def look(eye, tgt, fov):
    eye = Vector(eye); d = (Vector(tgt) - eye).normalized(); cam.location = eye
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam_d.angle = math.radians(fov)
def light(name, kind, loc, tgt, energy, size=0.6, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA': ld.size = size
    o = bpy.data.objects.new(name, ld); scn.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
SEATL = [n for n in ('CKPT_Seat_L', 'CKPT_SeatArm_L_In', 'CKPT_SeatArm_L_Out', 'CKPT_SeatFleece_L', 'CKPT_SeatTracks_L')]
ALL = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE')]
HID0 = {o.name: o.hide_render for o in ALL}
def studio(on):
    for o in ALL: o.hide_render = HID0[o.name] if not on else (o.name not in SEATL)
SC = Vector((0.466, 3.965, 2.50))
PV_IN = Vector((0.204, 4.298, 2.417))       # captain inboard armrest pivot (deployed), r8
D, U = (0, 0), (100, 100)
VIEWS = {   # name: (studio?, eye offset from SC, target offset, vfov, (inboard arm frame, outboard arm frame))
    'q_front':  (True, (-1.25, -1.30, 0.55), (0, 0.05, 0.0), 30, D),
    'side_in':  (True, (-1.85, 0.06, 0.12), (0, 0.06, 0.0), 30, D),
    'q_back':   (True, (-0.85, 1.55, 0.80), (0, 0.05, 0.02), 32, D),
    'q_out':    (True, (1.20, -1.25, 0.40), (0, 0.05, 0.0), 30, D),
    'folded':   (True, (-1.25, -1.10, 0.60), (0, 0.08, 0.05), 30, U),
    'det_base': (True, (-0.75, -0.70, -0.10), (-0.05, -0.05, -0.30), 30, D),
    'det_arm':  (True, (-0.60, -0.55, 0.30), (-0.262, 0.10, -0.08), 30, D),
    'det_top':  (True, (-0.40, 1.00, 0.85), (0, 0.33, 0.45), 26, D),
    'det_buck': (True, (-0.10, -0.45, 0.65), (0.03, -0.05, -0.22), 30, D),
    # r8 armrest sheet
    'seq_f0':   (True, (-1.00, 0.95, 0.40), (-0.20, 0.22, -0.02), 30, (0, 0)),
    'seq_f30':  (True, (-1.00, 0.95, 0.40), (-0.20, 0.22, -0.02), 30, (30, 30)),
    'seq_f60':  (True, (-1.00, 0.95, 0.40), (-0.20, 0.22, -0.02), 30, (60, 60)),
    'seq_f100': (True, (-1.00, 0.95, 0.40), (-0.20, 0.22, -0.02), 30, (100, 100)),
    'cu_dep':   (True, None, None, 30, (0, 0)),
    'cu_mid':   (True, None, None, 30, (60, 60)),
    'cu_stow':  (True, None, None, 30, (100, 100)),
    'q_back_st': (True, (-0.85, 1.55, 0.60), (0, 0.10, 0.05), 32, U),
    'q_front_st': (True, (-1.25, -1.30, 0.55), (0, 0.08, 0.05), 30, U),
    'side_st':  (True, (-1.85, 0.06, 0.12), (0, 0.06, 0.05), 30, U),
    'ctx_door': (False, None, None, 55, (100, 0)),
    'ctx_obs':  (False, None, None, 60, U),
    'ctx_pilot': (False, None, None, 75, (100, 0)),
    'ctx_fo':   (False, None, None, 55, (100, 0)),
    'obs_stow': (False, None, None, 55, D),
    'obs_dep':  (False, None, None, 60, D),
}
CU = {'cu_dep': (PV_IN + Vector((-0.30, 0.34, 0.16)), PV_IN + Vector((0.035, -0.01, 0.0))),
      'cu_mid': (PV_IN + Vector((-0.30, 0.34, 0.16)), PV_IN + Vector((0.035, 0.03, 0.08))),
      'cu_stow': (PV_IN + Vector((-0.30, 0.34, 0.16)), PV_IN + Vector((0.065, 0.03, 0.08)))}
CTX = {'ctx_door': ((0.02, 5.05, 2.95), (0.0, 3.95, 2.35)), 'ctx_obs': ((-0.25, 4.75, 2.85), (0.35, 3.95, 2.30)),
       'ctx_pilot': ((0.466, 4.15, 3.107), (0.12, 3.85, 2.45)), 'ctx_fo': ((-0.32, 3.70, 2.95), (0.47, 4.10, 2.45)),
       'obs_stow': ((-0.30, 4.18, 2.62), (0.31, 4.73, 2.48)), 'obs_dep': ((-0.28, 4.05, 2.75), (0.16, 4.74, 2.25))}
floor = None
def studio_set():
    global floor
    if floor is None:
        me = bpy.data.meshes.new('_SEATFLOOR'); me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
        floor = bpy.data.objects.new('_SEATFLOOR', me); scn.collection.objects.link(floor); floor.location = (0.466, 3.965, 1.992)
        mt = bpy.data.materials.new('_SEATFLOORM'); mt.use_nodes = True
        mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.33, 0.35, 1)
        mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8; me.materials.append(mt)
    floor.hide_render = False
L1 = light('_K', 'AREA', SC + Vector((-1.2, -1.4, 1.6)), SC, 150, 1.2)
L2 = light('_F', 'AREA', SC + Vector((1.4, -0.8, 0.8)), SC, 55, 1.5)
L3 = light('_R', 'AREA', SC + Vector((0.2, 1.6, 1.4)), SC, 110, 1.0)
LC = [light('_C1', 'AREA', Vector((0.0, 4.10, 3.30)), Vector((0, 4.1, 2)), 55, 0.8), light('_C2', 'POINT', Vector((0.0, 4.75, 3.20)), Vector((0, 4.7, 2)), 18),
      light('_C3', 'POINT', Vector((0.45, 3.80, 3.10)), Vector((0.45, 3.8, 2)), 12), light('_C4', 'POINT', Vector((-0.45, 3.80, 3.10)), Vector((-0.45, 3.8, 2)), 12)]
ARMS = [bpy.data.objects[n] for n in ('CKPT_SeatArm_L_In', 'CKPT_SeatArm_L_Out', 'CKPT_SeatArm_R_In', 'CKPT_SeatArm_R_Out') if bpy.data.objects.get(n)]
ARM0 = {a.name: a.location.copy() for a in ARMS}
def arm_pose(a, f):
    q = list(a.get('anim_pts', ()))
    if a.get('anim_kind') != 'RXS' or len(q) < 6:                      # v4 arms: RX only
        a.rotation_euler.x = math.radians(-104.0 * f / 100.0); return
    K = [(q[i], q[i + 1], q[i + 2]) for i in range(0, len(q) - 2, 3)]
    def pw(j):
        if f <= K[0][0]: return K[0][j]
        for k0, k1 in zip(K[:-1], K[1:]):
            if f <= k1[0]: return k0[j] + (k1[j] - k0[j]) * (f - k0[0]) / max(1e-9, k1[0] - k0[0])
        return K[-1][j]
    a.rotation_euler.x = math.radians(pw(1)); a.location = ARM0[a.name] + Vector((pw(2), 0, 0))
for name, (st, eo, to, fov, fr) in VIEWS.items():
    if ONLY and name not in ONLY: continue
    t1 = time.time()
    studio(st)
    if st: studio_set(); [setattr(l, 'hide_render', False) for l in (L1, L2, L3)]; [setattr(l, 'hide_render', True) for l in LC]
    else:
        if floor: floor.hide_render = True
        [setattr(l, 'hide_render', True) for l in (L1, L2, L3)]; [setattr(l, 'hide_render', False) for l in LC]
        for o in ALL:                                                   # open the roof: hide the fuselage skin / ceiling so light gets in
            if o.name.startswith(('FUS_', 'EXT_', 'CAB_', 'CKPT_Ceil', 'OH_', 'CKPT_Lining', 'CKPT_Overhead', 'CKPT_RoofHatch', 'BAKE_', 'WING', 'ENG', 'EMP', 'NLG', 'MLG')): o.hide_render = True
    scn.frame_set(100 if name == 'obs_dep' else 0)
    for a in ARMS: arm_pose(a, fr[0] if a.name.endswith('_In') else fr[1])
    if name in CU: look(*CU[name], fov)
    elif st: look(SC + Vector(eo), SC + Vector(to), fov)
    else: look(*CTX[name], fov)
    scn.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    LOG['views'][name] = round(time.time() - t1, 1)
LOG['t'] = round(time.time() - T0, 1); LOG['engine'] = scn.render.engine
json.dump(LOG, open(os.path.join(OUT, 'render_log.json'), 'w'), indent=1)
print('SEAT_RENDER_DONE', LOG)
