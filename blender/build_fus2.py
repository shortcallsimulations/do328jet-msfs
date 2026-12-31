# DO328JET  -  FUSELAGE DETAIL PASS 2 (2026-10-06).  Pipeline step 18 (after build_bays.py, step 17).
#   * MLG/belly fairing: transition-fairing joints J1 7.88 / J2 8.255 / 13.40 / end 13.775 (rings round the bulge, fastener rows
#     on the removable transition fairings) and the two composite access covers P1 / P2 per side  -> bake sources (BAKE_*).
#   * Front top fairing (FR9-FR23): section joints FR9 / FR13 / FR16 / FR19 across the crown + the fastened lower-edge joint
#     -> bake sources.
#   * ECS ram-air inlets (NACA flush, both sides, just aft of FR19): real geometry DET_ECSInlet_L/R (ramp, side walls, dark
#     throat) + their own "ECSInlets" boolean on FUS_Dorsal (collection CUTTERS/CUT_ECS).
#   Data + sources: fus2_geom.py.  Frame: X = BL (+ = LEFT), Y = STA, Z = WL.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
FG = {}; exec(open(SCR+r"\fus2_geom.py", encoding="utf-8").read(), FG)
T0 = time.time()
PALETTE.update({'M_PanelBake': (0.74, 0.75, 0.78, 1), 'M_FastenerBake': (0.55, 0.56, 0.58, 1), 'M_SeamBake': (0.20, 0.20, 0.22, 1),
                'M_InletDark': (0.06, 0.06, 0.07, 1), 'M_Cutter': (1.0, 0.25, 0.1, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer
C_DET = coll("EXT_Details", scn.collection); C_BAKE = coll("BAKE_Panels", scn.collection)
C_CUTTERS = coll("CUTTERS", scn.collection); C_CUTE = coll("CUT_ECS", C_CUTTERS); clear_coll(C_CUTE)
for n in ("BAKE_FairingSeams", "BAKE_FairingPanels", "BAKE_TopFairingSeams", "DET_ECSInlet_L", "DET_ECSInlet_R"):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
dors = bpy.data.objects["FUS_Dorsal"]
for m in list(dors.modifiers):
    if m.name == "ECSInlets": dors.modifiers.remove(m)
vl.update()
made = []; checks = {}
SKB = Skin(["FUS_Body", "FUS_BellyFairing"]); SKT = Skin(["FUS_Dorsal", "FUS_Body"]); SKD = Skin(["FUS_Dorsal"])
def ring_hits(sk, y, zc, a0, a1, n, keep):
    out = []
    for i in range(n+1):
        t = math.radians(a0+(a1-a0)*i/n); d = Vector((-math.sin(t), 0.0, -math.cos(t)))
        h = sk.ray(Vector((0.0, y, zc))-d*4.0, d)
        out.append(h if (h is not None and keep(h[0])) else None)
    return out
def ring_fasteners(mb, sk, H, off, pitch, r=0.0024, h=0.0007):
    """fastener heads along a hit polyline, shifted `off` along STA and re-snapped to the skin, every `pitch` m"""
    acc = pitch; last = None; k = 0
    for hh in H:
        if hh is None: last = None; acc = pitch; continue
        p = hh[0]
        if last is not None: acc += (p-last).length
        last = p
        if acc < pitch: continue
        acc = 0.0; q, nq = sk.nearest(p+Vector((0, off, 0)))
        nq = nq.normalized()
        if nq.dot(hh[1]) < 0: nq = -nq
        v, f = cylinder(q-nq*0.0005, q+nq*h, r, n=10); mb.add(v, f, 'M_FastenerBake', smooth=True); k += 1
    return k

# ================================================================== belly fairing joints + access covers (bake)
mb = MB(); nfast = 0
for nm, (y, ztop, side) in FG['FAIR_RINGS'].items():
    H = ring_hits(SKB, y, 1.70, 35.0, 325.0, 420, lambda p, zt=ztop: p.z <= zt+0.003)
    checks['ring_'+nm] = sum(1 for h in H if h)
    seam3d(mb, H, width=0.0025, proud=0.0003)
    nfast += ring_fasteners(mb, SKB, H, side*FG['RING_FAST_OFF'], FG['RING_FAST_PITCH'])
o = mb.build("BAKE_FairingSeams", C_BAKE, sharp=50); made.append(o.name)
o["detail"] = ("MLG-fairing transition joints (TMJ Structures: removable fwd and aft transition fairings): J1 7.88, J2 8.255, 13.40, end 13.775 "
               "(D-BADA rays), fastener rows on the transition-fairing side; RH mirrored - INFERRED")
checks['ring_fasteners'] = nfast
mb = MB(); PF = FG['PANEL_FAST']
for nm, sh in FG['FAIR_PANELS'].items():
    for vw in ('L', 'R'):
        ok = plate(mb, SKB, vw, sh, proud=0.0006, rings=tuple(0.05*k for k in range(21)), step=0.008, smooth=True)   # dense: bulge curvature
        k = fasteners(mb, SKB, vw, sh, inset=PF['inset'], pitch=PF['pitch'])
        checks['panel_%s_%s' % (nm, vw)] = (ok, k)
o = mb.build("BAKE_FairingPanels", C_BAKE, sharp=50); made.append(o.name)
checks['panel_normals_set'] = bake_normals(o, SKB, ('M_PanelBake',))
o["detail"] = ("Composite access covers on the forward MLG fairing (D-BADA): P1 9.056-9.345 x WL 1.32-1.74, P2 9.55-10.00 x WL 1.305-1.87; RH "
               "mirrored - INFERRED.  MPD: battery/equipment bays 131-BL / 132-BR are in the forward MLG fairings (which cover is not documented)")

# ================================================================== front top fairing joints (bake)
mb = MB(); nfast = 0
for nm, y in FG['TOP_RINGS'].items():
    H = ring_hits(SKT, y, 2.5, -80.0, 80.0, 260, lambda p: p.z >= FG['TOP_RING_ZMIN'])
    checks['top_'+nm] = sum(1 for h in H if h)
    seam3d(mb, H, width=0.0025, proud=0.0003)
    nfast += ring_fasteners(mb, SKT, H, 0.012, 0.040)
TE = FG['TOP_EDGE']
for vw in ('L', 'R'):
    ys = [TE['y0']+(TE['y1']-TE['y0'])*k/120 for k in range(121)]
    seam(mb, SKT, vw, [(y, TE['wl']) for y in ys], width=0.0025, proud=0.0003)
    nfast += fastener_line(mb, SKT, vw, [(y, TE['wl']+TE['off']) for y in ys], pitch=TE['pitch'])
o = mb.build("BAKE_TopFairingSeams", C_BAKE, sharp=50); made.append(o.name)
o["detail"] = ("Front top fairing (TMJ Structures Fig. 7, FR9-FR23): section joints at FR9 / FR13 / FR16 / FR19 (LS 5.42 / 6.77, BADA 7.99) and the "
               "fastened lower-edge joint at WL 3.505 (LS, BADA); S4/S5/S6 joints and the inset panels not resolved - not modelled")
checks['top_fasteners'] = nfast

# ================================================================== ECS ram-air inlets (NACA flush) - real geometry + cut
EI = FG['ECS_INLET']; ORD = FG['NACA_ORD']; PAINT_D = dors.data.materials[0].name if dors.data.materials else 'M_Blockout'
def naca_w(s):
    x = min(max(s, 0.0), 1.0)*10; i = min(int(x), 9); f = x-i; return EI['half_w']*(ORD[i]+(ORD[i+1]-ORD[i])*f)
def inlet_ab(s, v): return (EI['tip'][0]+(EI['throat']-EI['tip'][0])*s, EI['tip'][1]+0.005*s+v*naca_w(s))
NS, NV = 18, 9
def build_inlet(sd):
    sx = 1 if sd == 'L' else -1; vw = sd
    # cutter: outline prism along X through the hood skin
    out = [inlet_ab(k/NS, 1.0) for k in range(NS+1)]+[inlet_ab(1.0, 1.0-2.0*j/(NV-1)) for j in range(1, NV-1)]
    out += [inlet_ab(1.0-k/NS, -1.0) for k in range(NS+1)]
    e0, e1 = (0.60, 0.88) if sx > 0 else (-0.88, -0.60); n = len(out)
    V = [(e0, a, b) for (a, b) in out]+[(e1, a, b) for (a, b) in out]
    F = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]; F.append(tuple(reversed(range(n)))); F.append(tuple(range(n, 2*n)))
    c = MB().add(V, F, 'M_Cutter', smooth=False).build("CUT_ECSInlet_"+sd, C_CUTE, sharp=0); c.display_type = 'WIRE'; c.hide_render = True
    # inlet: ramp floor descending to the throat, side walls, dark throat face
    G = [[SKD.proj(vw, *inlet_ab(i/(NS-1), -1.0+2.0*j/(NV-1))) for j in range(NV)] for i in range(NS)]
    if any(h is None for row in G for h in row): checks['inlet_miss_'+sd] = True; return None
    dep = lambda i: EI['depth']*(i/(NS-1))**1.1
    P = [[h[0] for h in row] for row in G]; N = [[h[1] for h in row] for row in G]
    Fl = [[P[i][j]-N[i][j]*dep(i) for j in range(NV)] for i in range(NS)]
    V = []; F = []; MM = []
    def vid(p): V.append(tuple(p)); return len(V)-1
    def quad(a, b, c_, d, ref, mname):
        ids = [vid(a), vid(b), vid(c_), vid(d)]
        nn = (Vector(V[ids[1]])-Vector(V[ids[0]])).cross(Vector(V[ids[3]])-Vector(V[ids[0]]))
        F.append(tuple(ids) if nn.dot(ref) >= 0 else tuple(reversed(ids))); MM.append(mname)
    axis = (P[-1][NV//2]-P[0][NV//2]).normalized()
    for i in range(NS-1):
        for j in range(NV-1):
            quad(Fl[i][j], Fl[i+1][j], Fl[i+1][j+1], Fl[i][j+1], N[i][j], PAINT_D)                            # ramp floor
        for j, toward in ((0, 1), (NV-1, NV-2)):                                                              # side walls
            ref = (P[i][toward]-P[i][j]).normalized()
            quad(P[i][j], P[i+1][j], Fl[i+1][j], Fl[i][j], ref, PAINT_D)
    for j in range(NV-1):                                                                                     # throat (dark)
        quad(Fl[-1][j], Fl[-1][j+1], P[-1][j+1], P[-1][j], -axis, 'M_InletDark')
    o = MB().add(V, F, MM, smooth=False).build("DET_ECSInlet_"+sd, C_DET, recalc=False, sharp=40)
    o["detail"] = ("ECS ram-air inlet ('NACA flush air inlet', TMJ Air Conditioning Fig. 21; photos front iso / pilot hole / co pilot front) "
                   "on the %s side of the front top fairing just aft of the FR19 joint: tip 8.054 / WL 3.761, throat 8.20 (D-BADA); "
                   "throat width 0.09, ramp depth %.3f and NACA planform ESTIMATED%s" % ("LH" if sx > 0 else "RH", EI['depth'],
                   "" if sx > 0 else "; RH mirrored - INFERRED"))
    made.append(o.name); return o
build_inlet('L'); build_inlet('R')
b = dors.modifiers.new("ECSInlets", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.operand_type = 'COLLECTION'
b.collection = C_CUTE
vl.update()

# ================================================================== checks
from mathutils.bvhtree import BVHTree
DG = bpy.context.evaluated_depsgraph_get()
def evb(n):
    ob = bpy.data.objects[n]; oe = ob.evaluated_get(DG); me = oe.to_mesh(); M = ob.matrix_world
    t_ = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); nf = len(me.polygons)
    oe.to_mesh_clear(); return t_, nf
TD, nfd = evb("FUS_Dorsal"); checks['dorsal_faces'] = nfd
for sd, sx in (('L', 1), ('R', -1)):
    a, bb = inlet_ab(0.6, 0.0); h0 = SKD.proj(sd, a, bb); h1 = TD.ray_cast(view_origin(sd, a, bb), VIEW_DIR[sd])
    checks['inlet_hole_'+sd] = (h1[0] is None) or ((h1[0]-h0[0]).length > 0.004)
    T_in, _ = evb("DET_ECSInlet_"+sd)
    for other in ("WING_Main", "FUS_Body", "ANT_VHF1", "PYL_Pylon_L" if sx > 0 else "PYL_Pylon_R"):
        if other in bpy.data.objects:
            c_ = len(T_in.overlap(evb(other)[0]))
            if c_: checks['clash_inlet_%s/%s' % (sd, other)] = c_
for bk in ("BAKE_FairingSeams", "BAKE_FairingPanels"):
    T_b, nf = evb(bk); checks['faces_'+bk] = nf
    for other in ("DOOR_HydA_L", "DOOR_HydB_R", "MLG_DoorUpper_L", "MLG_DoorUpper_R", "LIGHT_Landing_L", "LIGHT_Landing_R", "DOOR_LPAir_R"):
        if other in bpy.data.objects:
            c_ = len(T_b.overlap(evb(other)[0]))
            if c_: checks['ov_%s/%s' % (bk, other)] = c_
checks['t_s'] = round(time.time()-T0, 1)
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks}
