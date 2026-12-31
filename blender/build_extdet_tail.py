# DO328JET  -  EXTERIOR DETAILING, tail pass (pass 1, 2026-10-05).  Pipeline step 15 (after build_cockpit.py; needs the
# empennage (2), fuselage (1) and tail cone (9) in their neutral pose).  Data + sources: extdet_geom.py; toolkit: panel_lib.py.
#   EMP_DeiceBoot_Fin / EMP_DeiceBoot_HT      pneumatic boots (real geometry, 2.2 mm proud, cut from the surfaces themselves)
#   EMP_StaticWicks_Rudder / _Elev_L / _Elev_R static dischargers, parented to the moving surfaces
#   BAKE_FinPanels_L                          6 fin access panels + fastener rings (normal-map bake source)
#   BAKE_RudderCovers_L                       2 rudder access covers (bake source, parented to EMP_Rudder)
#   BAKE_TailCone                             FR50 + front/rear joints, top fairing, LH APU door + secondary door, RH inlet panel,
#                                             HP ground-connection door, quick-release fasteners (bake source)
#   DET_TailConeGrilles                       the 2 louvred grilles ahead of the HP door (dark slots = real geometry)
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
XG = {}; exec(open(SCR+r"\extdet_geom.py", encoding="utf-8").read(), XG)
TGd = {}; exec(open(SCR+r"\tail_geom.py", encoding="utf-8").read(), TGd)
PALETTE.update({'M_PanelBake': (0.74, 0.75, 0.78, 1), 'M_FastenerBake': (0.55, 0.56, 0.58, 1), 'M_SeamBake': (0.20, 0.20, 0.22, 1),
                'M_DeiceBoot': (0.06, 0.06, 0.065, 1), 'M_WickBlack': (0.03, 0.03, 0.03, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer
C_DET = coll("EXT_Details", scn.collection); C_BAKE = coll("BAKE_Panels", scn.collection)
NAMES = ["EMP_DeiceBoot_Fin", "EMP_DeiceBoot_HT", "EMP_StaticWicks_Rudder", "EMP_StaticWicks_Elev_L", "EMP_StaticWicks_Elev_R",
         "BAKE_FinPanels_L", "BAKE_RudderCovers_L", "BAKE_TailCone", "DET_TailConeGrilles"]
for n in NAMES:
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
made = []; checks = {}
for n in ("EMP_Rudder", "EMP_Elevator_L", "EMP_Elevator_R"):
    o = bpy.data.objects[n]
    checks['pose_'+n] = [round(math.degrees(a), 2) for a in o.matrix_world.to_euler()]
def finish(ob, detail, parent=None):
    ob["detail"] = detail
    if parent is not None:
        P = bpy.data.objects[parent]; ob.parent = P; ob.matrix_parent_inverse = P.matrix_world.inverted()
    made.append(ob.name); return ob
def world_mesh(name):
    o = bpy.data.objects[name]; hv = o.hide_viewport; o.hide_viewport = False; vl.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(o.matrix_world)
    o.hide_viewport = hv; return me
# ================================================================== DE-ICER BOOTS
FB = XG['FIN_BOOT']; K0 = TGd['FIN_KINK']; K1 = TGd['FIN_LE_TOP']; kf = (K1[0]-K0[0])/(K1[1]-K0[1])
fin_me = world_mesh("EMP_Fin"); mb = MB()
for (za, zb) in ((FB['z0'], FB['z_split']-FB['gap']/2), (FB['z_split']+FB['gap']/2, FB['z1'])):
    planes = [((0, K0[0]+FB['chord'], K0[1]), (0, 1, -kf)),           # chordwise end (both sides): keep STA < LE + chord
              ((0, 0, za), (0, 0, -1)), ((0, 0, zb), (0, 0, 1))]
    V, F = skin_strip(fin_me, planes, XG['BOOT_PROUD'], XG['BOOT_BACK']); mb.add(V, F, 'M_DeiceBoot', smooth=True)
o = mb.build("EMP_DeiceBoot_Fin", C_DET, sharp=50)
finish(o, "Fin LE de-icer boots LOWER FIN (WL %.2f-%.2f) and UPPER FIN (to %.2f) - TMJ Ice & Rain Fig. 13; the band starts at the "
          "dorsal kink (D-BADC photo), %.2f m aft of the LE each side (photos +-0.02); split height INFERRED; 2.2 mm proud"
          % (FB['z0'], FB['z_split'], FB['z1'], FB['chord']))
checks['fin_boot_verts'] = len(o.data.vertices); bpy.data.meshes.remove(fin_me)
HB = XG['HT_BOOT']; L0 = TGd['HT_LE0']; L1 = TGd['HT_LE1']; kl = (L1[0]-L0[0])/(L1[1]-L0[1])
zc0 = TGd['HT_Z_LE']; zc1 = TGd['HT_Z_TE']; s_ = (zc1-zc0)/(TGd['HT_TE0'][0]-L0[0])
ht_me = world_mesh("EMP_HT"); mb = MB(); seg_count = 0
for sg in (1, -1):
    for (ba, bb_) in ((HB['b0'], HB['b_split']-HB['gap']/2), (HB['b_split']+HB['gap']/2, HB['b1'])):
        for surf, (c0, c1) in (('lower', HB['lower']), ('upper', HB['upper'])):
            kc = (c1-c0)/(HB['b1']-HB['b0']); kk = kl+kc; c_at0 = c0-kc*HB['b0']
            planes = [((0, L0[0]+c_at0, 0), (-sg*kk, 1, 0)),                  # chordwise end: STA < LE(b) + c(b)
                      ((sg*ba, 0, 0), (-sg, 0, 0)), ((sg*bb_, 0, 0), (sg, 0, 0)),
                      ((0, L0[0], zc0), (0, s_, -1) if surf == 'upper' else (0, -s_, 1))]
            V, F = skin_strip(ht_me, planes, XG['BOOT_PROUD'], XG['BOOT_BACK'])
            if V: mb.add(V, F, 'M_DeiceBoot', smooth=True); seg_count += 1
o = mb.build("EMP_DeiceBoot_HT", C_DET, sharp=50)
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bm.to_mesh(o.data); bm.free()
finish(o, "HT LE de-icer boots, inner + outer section each side (TMJ Ice & Rain Fig. 13), |BL| %.2f-%.2f, split at %.2f "
          "(INFERRED); lower surface %.2f -> %.2f m aft of the LE root -> tip (IMG_7439 band), upper %.2f -> %.2f (INFERRED)"
          % (HB['b0'], HB['b1'], HB['b_split'], HB['lower'][0], HB['lower'][1], HB['upper'][0], HB['upper'][1]))
checks['ht_boot_segments'] = seg_count; bpy.data.meshes.remove(ht_me)
# ================================================================== STATIC WICKS
mb = MB()
for z in XG['WICKS_RUDDER']:
    y = TGd['fin_te'](z); wick(mb, (0.0, y, z), (0, 1, 0), (0, 0, 1), L=XG['WICK_L'])
o = mb.build("EMP_StaticWicks_Rudder", C_DET, sharp=60)
finish(o, "3 static dischargers on the rudder TE at WL 7.79 / 7.60 / 7.41 (D-BADA 5x zoom, +-2 cm), horizontal", parent="EMP_Rudder")
T0 = TGd['HT_TE0']; T1 = TGd['HT_TE1']
for sd, sg in (('L', 1), ('R', -1)):
    mb = MB()
    for b in XG['WICKS_ELEV']:
        y = T0[0]+(T1[0]-T0[0])*(b-T0[1])/(T1[1]-T0[1]); z = TGd['ht_zc'](y)
        wick(mb, (sg*b, y, z), (0, 1, 0), (0, 0, 1), L=XG['WICK_L'])
    o = mb.build("EMP_StaticWicks_Elev_"+sd, C_DET, sharp=60)
    finish(o, "4 static dischargers on the elevator TE at |BL| 1.89 / 2.76 / 3.17 / 3.34 (IMG_7439 VH-PPJ RH, +-3 cm; LH mirrored "
              "- INFERRED symmetric)", parent="EMP_Elevator_"+sd)
# ================================================================== FIN PANELS / RUDDER COVERS (bake sources)
sk_fin = Skin(["EMP_Fin"]); mb = MB(); nf = 0; np_ = 0
for k, (y, z, w, h, rot) in XG['FIN_PANELS'].items():
    sh = dict(kind='rrect', c=(y, z), w=w, h=h, r=XG['FIN_PANEL_R'], rot=rot)
    np_ += plate(mb, sk_fin, 'L', sh); nf += fasteners(mb, sk_fin, 'L', sh, inset=0.012, pitch=0.032)
o = mb.build("BAKE_FinPanels_L", C_BAKE, sharp=50)
finish(o, "6 fin access panels, LH (D-BADA + D-BADC homographies averaged, +-1..5 cm; TMJ Structures Fig. 14: 6 openings). "
          "Plates 0.6 mm proud + fastener rings at 32 mm pitch - normal-map bake source. RH side not documented")
checks['fin_panels'] = np_; checks['fin_fasteners'] = nf
sk_rud = Skin(["EMP_Rudder"]); mb = MB(); nr = 0
for k, (y, z, w, h, rot) in XG['RUDDER_COVERS'].items():
    sh = dict(kind='rrect', c=(y, z), w=w, h=h, r=XG['RUDDER_COVER_R'], rot=rot)
    nr += plate(mb, sk_rud, 'L', sh); fasteners(mb, sk_rud, 'L', sh, inset=0.010, pitch=0.030)
o = mb.build("BAKE_RudderCovers_L", C_BAKE, sharp=50)
finish(o, "2 rudder access covers (the single covers of TMJ Structures Fig. 15) located on D-BADA/D-BADC; the 3 cover pairs at "
          "the rudder's forward edge are not resolved in the photos - not modelled", parent="EMP_Rudder")
checks['rudder_covers'] = nr
# ================================================================== TAIL CONE (bake sources + grilles)
sk_c = Skin(["FUS_Body"]); mb = MB()
def zc_at(y):
    top = sk_c.ray(Vector((0.0, y, 8.0)), Vector((0, 0, -1))); bot = sk_c.ray(Vector((0.0, y, -2.0)), Vector((0, 0, 1)))
    return 0.5*(top[0].z+bot[0].z) if top and bot else 3.0
for y in (XG['FR50'], XG['CONE_JOINT']):
    H = ring_pts(sk_c, y, zc_at(y), n=120); seam3d(mb, H)
# top fairing: lower edges both sides + front / aft edges up over the crown
TF = XG['TOP_FAIRING']; nq = 0
for v, sg in (('L', 1), ('R', -1)):
    seam(mb, sk_c, v, [(TF['y0'], TF['z0']), (TF['y1'], TF['z1'])])
    nfp, nrp = XG['TOP_FAIRING_QRF']
    pts = [(TF['y0']+0.05+(XG['CONE_JOINT']-0.06-TF['y0']-0.05)*i/(nfp-1)) for i in range(nfp)]+\
          [XG['CONE_JOINT']+0.035, XG['CONE_JOINT']+0.095][:nrp]
    for y in pts:
        z = TF['z0']+(TF['z1']-TF['z0'])*(y-TF['y0'])/(TF['y1']-TF['y0'])+0.018
        hh = sk_c.proj(v, y, z)
        if hh: p, N = hh; disc(mb, p, N, 0.006, 0.0008, 'M_FastenerBake', n=12); nq += 1
for y, z in ((TF['y0'], TF['z0']), (TF['y1'], TF['z1'])):
    zc = zc_at(y); top = sk_c.ray(Vector((0.0, y, 8.0)), Vector((0, 0, -1)))
    if top is None: continue
    # sweep from the LH edge over the crown to the RH edge
    hL = sk_c.proj('L', y, z);
    if hL is None: continue
    a_edge = math.degrees(math.atan2(hL[0].x, hL[0].z-zc))
    seam3d(mb, ring_pts(sk_c, y, zc, a0=-a_edge, a1=a_edge, n=40))
checks['top_fairing_qrf'] = nq
# LH APU access door + integrated secondary door
seam(mb, sk_c, 'L', XG['APU_DOOR_L'], closed=True)
for i in range(4):
    a = XG['APU_DOOR_L'][i]; b = XG['APU_DOOR_L'][(i+1) % 4]
    def inset_pt(p, c0=(sum(q[0] for q in XG['APU_DOOR_L'])/4, sum(q[1] for q in XG['APU_DOOR_L'])/4)):
        d = Vector((c0[0]-p[0], c0[1]-p[1], 0)); d.normalize(); return (p[0]+d.x*0.015, p[1]+d.y*0.015)
    fastener_line(mb, sk_c, 'L', [inset_pt(a), inset_pt(b)], pitch=0.035)
sd_ = XG['APU_SECDOOR_L']; sh = dict(kind='rrect', c=sd_['c'], w=sd_['w'], h=sd_['h'], r=sd_['r'])
seam(mb, sk_c, 'L', shape_pts(sh, 40), closed=True)
# RH APU inlet access panel
ap = XG['APU_INLET_PANEL_R']; sh = dict(kind='rrect', c=ap['c'], w=ap['w'], h=ap['h'], r=ap['r'])
seam(mb, sk_c, 'R', shape_pts(sh, 48), closed=True); fasteners(mb, sk_c, 'R', sh, inset=0.012, pitch=0.035)
# HP ground connection door on the keel
hp = XG['HP_DOOR']; sh = dict(kind='rrect', c=hp['c'], w=hp['w'], h=hp['h'], r=hp['r'])
seam(mb, sk_c, 'B', shape_pts(sh, 48), closed=True); fasteners(mb, sk_c, 'B', sh, inset=0.012, pitch=0.030)
for bl in (0.06, -0.06):                                    # 2 quarter-turn fasteners near the free (forward) end
    hh = sk_c.proj('B', hp['c'][0]-hp['w']/2+0.035, bl)
    if hh: p, N = hh; disc(mb, p, N, 0.011, 0.0012, 'M_FastenerBake', n=16)
o = mb.build("BAKE_TailCone", C_BAKE, sharp=50)
finish(o, "Tail-cone bake source: FR50 joint (pip pins) and front/rear part joint at STA 21.04 (D-BADA), top fairing lower edges "
          "20.05/3.47 -> 21.17/3.38 (both ADAC photos) with 6+2 quick-release fasteners per side (TMJ: 12 + 4), LH APU access door "
          "with its integrated secondary door (D-BADA, +-3 cm), RH APU inlet panel, HP ground-connection door on the keel "
          "(TMJ Pneumatic photo, ESTIMATED +-5 cm) with 2 quarter-turn fasteners")
mb = MB()
for g in XG['HP_GRILLES']:
    sh = dict(kind='rrect', c=g['c'], w=g['w'], h=g['h'], r=g['r']); grille(mb, sk_c, 'B', sh, 5, along='a')
o = mb.build("DET_TailConeGrilles", C_DET, sharp=50)
finish(o, "2 louvred vent grilles on the cone underside ahead of the HP door, between the ventral strakes (TMJ Pneumatic photo), "
          "5 slots each - size/position ESTIMATED")
# ================================================================== checks
def evbvh(n):
    from mathutils.bvhtree import BVHTree
    me = world_mesh(n); t = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    bpy.data.meshes.remove(me); return t
for a, b in (("EMP_DeiceBoot_Fin", "EMP_Rudder"), ("EMP_DeiceBoot_HT", "EMP_Elevator_L"), ("EMP_DeiceBoot_HT", "EMP_Elevator_R"),
             ("EMP_DeiceBoot_HT", "EMP_Rudder"), ("EMP_StaticWicks_Rudder", "EMP_HT"), ("EMP_StaticWicks_Elev_L", "EMP_Rudder")):
    checks['overlap %s/%s' % (a, b)] = len(evbvh(a).overlap(evbvh(b)))
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks}
