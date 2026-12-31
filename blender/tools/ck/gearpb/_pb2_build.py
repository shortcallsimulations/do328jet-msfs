# DO328JET main-panel switch-light bezels "pb2" (the author 2026-10-20 on pb1: "Perfect thanks. Looking at some of the ref pics we may need to
# reduce the size of the bezel/eliminate it completely").  The 5 main-panel switch-lights (NWS, FLAPS OVR, COM1 HOT, TCAS ALRT L / R):
# the raised 21.8 x 20.9 mm bezel ring (2.4 - 3.0 mm proud, M_OH_BezelSilver / M_FGP_Bezel) is removed from the body mesh and, with
# ARGS mode = 'thin', replaced by a 0.9 mm dark frame 0.9 mm proud (19.0 x 18.0 outside); mode = 'none' leaves only the dark back plate
# (17.2 x 16.0) round the cap.  Cap, legends, lit twins, label pill and clips unchanged.  Object-local mm = the 14f switchlight() frame.
import bpy, bmesh, math, os
A_ = globals().get('ARGS', {}) or {}
MODE = A_.get('mode', 'thin')
SCR = A_.get('scr', r"C:\dev\do328jet\blender")
G_ = {}
for f_ in ('eng_lib.py', 'ctl_lib.py'):
    exec(compile(open(os.path.join(SCR, f_), encoding='utf-8').read(), f_, 'exec'), G_)
ring_loft, rr_loop, mat = G_['ring_loft'], G_['rr_loop'], G_['mat']
BEZ = bpy.data.materials.get('M_FGP_Bezel')
R_ = {'mode': MODE, 'done': {}}
for nm in ('CKPT_MP_NWS', 'CKPT_MP_FLAPS_OVR', 'CKPT_MP_COM1_HOT', 'CKPT_MP_TCAS_ALRT_L', 'CKPT_MP_TCAS_ALRT_R'):
    o = bpy.data.objects.get(nm)
    if not o: R_['done'][nm] = 'missing'; continue
    if o.data.users > 1: o.data = o.data.copy()
    me = o.data
    bez = {i for i, m in enumerate(me.materials) if m and m.name in ('M_OH_BezelSilver', 'M_FGP_Bezel')}
    bm = bmesh.new(); bm.from_mesh(me)
    dead = [f for f in bm.faces if f.material_index in bez]; nd = len(dead)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if MODE == 'thin':
        if BEZ.name not in [m.name for m in me.materials if m]: me.materials.append(BEZ)
        mi = [m.name if m else None for m in me.materials].index(BEZ.name)
        V, F, _ = ring_loft([(rr_loop(9.5, 9.0, 1.3, 4), -0.4), (rr_loop(9.5, 9.0, 1.3, 4), 0.5), (rr_loop(9.1, 8.6, 1.1, 4), 0.9),
                             (rr_loop(8.6, 8.0, 1.0, 4), 0.9), (rr_loop(8.6, 8.0, 1.0, 4), -0.4)], 'M_FGP_Bezel')
        vs = [bm.verts.new(v) for v in V]; bm.verts.ensure_lookup_table()
        for fc in F:
            f = bm.faces.new([vs[i] for i in fc]); f.material_index = mi; f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    R_['done'][nm] = dict(removed=nd, faces=len(me.polygons))
def _uses(o, names):
    ids = {i for i, m in enumerate(o.data.materials) if m and m.name in names}
    return any(p.material_index in ids for p in o.data.polygons)
left = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and _uses(o, ('M_OH_BezelSilver',)))
R_['silver_left'] = left
R_['ok'] = all(isinstance(v, dict) for v in R_['done'].values())
RESULT = R_
