# DO328JET switch-light bezels "pb3" (the author 2026-10-20 on pb1: "Perfect thanks. Looking at some of the ref pics we may need to reduce the
# size of the bezel/eliminate it completely" -> option A "Let's go with A and you can carry that size to the glareshield warn/caut and
# glideslope ones as well" + "I'd like the grey block off plates we have next to nws to be color matched panel blanks like in the ref
# photos").  Main panel NWS / FLAPS OVR / COM1 HOT / TCAS ALRT L / R and glareshield GS_MWC_L / R + GS_GSCNCL_L / R (same 14f / glare
# switchlight geometry; the glareshield bezels were made dark in gs8); the two blank covers CKPT_MP_Blanks -> the panel paint M_CkPanel.  The 5 main-panel switch-lights (NWS, FLAPS OVR, COM1 HOT, TCAS ALRT L / R):
# the raised 21.8 x 20.9 mm bezel ring (2.4 - 3.0 mm proud, M_OH_BezelSilver / M_FGP_Bezel) is removed from the body mesh and, with
# ARGS mode = 'thin', replaced by a 0.9 mm dark frame 0.9 mm proud (19.0 x 18.0 outside); mode = 'none' leaves only the dark back plate
# (17.2 x 16.0) round the cap.  Cap, legends, lit twins, label pill and clips unchanged.  Object-local mm = the 14f switchlight() frame.
# mode = 'thin21' (photos: the unit stays ~21 mm square - same as the blank covers - with only a thin dark frame and a bigger cap):
# 1.0 mm dark frame 0.8 mm proud at 21.0 x 20.4 outside (UHQ size), cap 18.6 x 18.0 (was 16.3 x 15.1), dark back plate 19.0 x 18.4.
import bpy, bmesh, math, os
A_ = globals().get('ARGS', {}) or {}
MODE = A_.get('mode', 'thin21')
SCR = A_.get('scr', r"C:\dev\do328jet\blender")
G_ = {}
for f_ in ('eng_lib.py', 'ctl_lib.py'):
    exec(compile(open(os.path.join(SCR, f_), encoding='utf-8').read(), f_, 'exec'), G_)
ring_loft, rr_loop, mat = G_['ring_loft'], G_['rr_loop'], G_['mat']
BEZ = bpy.data.materials.get('M_FGP_Bezel')
R_ = {'mode': MODE, 'done': {}}
NAMES = ('CKPT_MP_NWS', 'CKPT_MP_FLAPS_OVR', 'CKPT_MP_COM1_HOT', 'CKPT_MP_TCAS_ALRT_L', 'CKPT_MP_TCAS_ALRT_R',
         'GS_MWC_L', 'GS_MWC_R', 'GS_GSCNCL_L', 'GS_GSCNCL_R')
for nm in NAMES:
    o = bpy.data.objects.get(nm)
    if not o: R_['done'][nm] = 'missing'; continue
    if o.get('pb3'): R_['done'][nm] = 'already: %s' % o.get('pb3'); continue
    if o.data.users > 1: o.data = o.data.copy()
    me = o.data
    bez = {i for i, m in enumerate(me.materials) if m and m.name in ('M_OH_BezelSilver', 'M_FGP_Bezel')}
    bm = bmesh.new(); bm.from_mesh(me)
    dead = [f for f in bm.faces if f.material_index in bez]; nd = len(dead)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if MODE == 'thin21':
        back = {i for i, m in enumerate(me.materials) if m and m.name == 'M_OH_Back'}
        dead2 = [f for f in bm.faces if f.material_index in back]; bmesh.ops.delete(bm, geom=dead2, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        if BEZ.name not in [m.name for m in me.materials if m]: me.materials.append(BEZ)
        mi = [m.name if m else None for m in me.materials].index(BEZ.name); mb_ = min(back) if back else mi
        V, F, _ = ring_loft([(rr_loop(10.5, 10.2, 1.3, 4), -0.4), (rr_loop(10.5, 10.2, 1.3, 4), 0.45), (rr_loop(10.15, 9.85, 1.1, 4), 0.8),
                             (rr_loop(9.5, 9.2, 1.0, 4), 0.8), (rr_loop(9.5, 9.2, 1.0, 4), -0.4)], 'M_FGP_Bezel')
        V2, F2, _ = G_['loft']([(rr_loop(9.5, 9.2, 1.0, 4), -0.2), (rr_loop(9.5, 9.2, 1.0, 4), 0.05)], True, True, ('M_OH_Back',)*3)
        for (VV, FF, mi_) in ((V, F, mi), (V2, F2, mb_)):
            vs = [bm.verts.new(v) for v in VV]; bm.verts.ensure_lookup_table()
            for fc in FF:
                f = bm.faces.new([vs[i] for i in fc]); f.material_index = mi_; f.smooth = False
        cap = bpy.data.objects.get(nm+'_Cap')
        if cap:                                                         # bigger cap (same frame, same materials, same z)
            cm = G_['MB'](); G_['Acc'](G_['I4'], cm).add(G_['prism'](rr_loop(9.3, 9.0, 0.9, 3), -2.0, 3.6, bev=0.35, nb=2,
                                                                       mats=('M_OH_CapBody', 'M_OH_CapBody', 'M_OH_Lens')), True)
            cme = bpy.data.meshes.new(cap.name+'_pb2'); cme.from_pydata(cm.v, [], cm.f); cme.update()
            names = []
            for n_ in cm.m:
                if n_ not in names: names.append(n_)
            for n_ in names: cme.materials.append(mat(n_))
            cme.polygons.foreach_set('material_index', [names.index(n_) for n_ in cm.m]); cme.polygons.foreach_set('use_smooth', cm.s)
            b2 = bmesh.new(); b2.from_mesh(cme); bmesh.ops.recalc_face_normals(b2, faces=b2.faces); b2.to_mesh(cme); b2.free()
            cme.set_sharp_from_angle(angle=math.radians(40.0)); old = cap.data; cap.data = cme
            if old.users == 0: bpy.data.meshes.remove(old)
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
    o['pb3'] = 'switch-light bezel %s (2026-10-20)' % MODE
# blank covers right of NWS: panel paint (the ref photos show them in the panel colour)
bo = bpy.data.objects.get('CKPT_MP_Blanks'); PAN = bpy.data.materials.get('M_CkPanel')
if bo and PAN:
    sw = [i for i, m in enumerate(bo.data.materials) if m and m.name == 'M_MP_Blank']
    for i in sw: bo.data.materials[i] = PAN
    bo['detail'] = "Two blank switch-light covers right of NWS in the panel paint (ref photos; were light plates)"
    R_['blanks'] = len(sw)
else: R_['blanks'] = 'missing'
def _uses(o, names):
    ids = {i for i, m in enumerate(o.data.materials) if m and m.name in names}
    return any(p.material_index in ids for p in o.data.polygons)
left = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and _uses(o, ('M_OH_BezelSilver',)))
R_['silver_left'] = left
R_['ok'] = all(isinstance(v, dict) or str(v).startswith('already') for v in R_['done'].values()) and R_.get('blanks') != 'missing'
RESULT = R_
