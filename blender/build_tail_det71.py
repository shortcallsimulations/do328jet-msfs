# DO328JET v0.71 - remaining tail details (pipeline step 15e, after fix_tail_dorsal_v3.py) from TMJ Structures 4.2 + photos
# (rudder.png 328JET from below, Taos N192T / N192TS, D-BADA, FlyMex 328JET from below, 'Left Side').
# v0.71b (the author: "more detail on the elevator and trim tab hinges", "the thin plate is correct", "add the VOR antennas"):
#   EMP_HingeFair_Elev_<s>    4 elevator bearing-bracket fairings per side on the HT lower surface (TMJ: 'four bearings for each
#                             elevator half'; Fig. 13 positions |BL| 0.59 / 0.90 / 2.59 / 3.00), ending at the lip notch
#   CUT_HingeNotch_HT         -> EMP_HT boolean 'HingeNotch': the HT lower cove lip is notched 60 mm wide behind each fairing
#                             (the jog in the gap line seen from below in rudder.png / FlyMex)
#   EMP_ElevHinge_Brkt_<s>    fixed hinge brackets: tapered arm from inside the fairing up to a bearing boss on the hinge line
#   EMP_ElevHinge_Lug_<s>     elevator fork lugs + bolt with hex heads around each bearing (child of the elevator)
#   CUT_HingeSlot_Elev_<s>    -> EMP_Elevator_<s> boolean 'HingeSlot': 38 mm slot in the lower front of the elevator nose for the arm
#                             (clears the arm over +-30 deg of travel); the cutter is a child of the elevator
#   EMP_TabHinges_<s>         trim-tab hinges, elevator side (child of the elevator): fairing ending at the elevator TE + hinge lug
#   EMP_TabHingesTab_<s>      trim-tab hinges, tab side (child of the tab): short fairing, fork lugs, pin with heads
#   CUT_TabSlot_<s>           -> EMP_ElevTab_<s> boolean 'HingeSlot': pocket for the elevator lug in the tab nose (child of the tab)
#                             3 hinges per tab (TMJ 'three hinges'; Fig. 13 |BL| 0.49 / 1.37 / 1.52) on the swept tab hinge line
#   EMP_TabRodFair_<s>        double push-rod fairing at |BL| 0.37 (TMJ Fig. 13 item 5) ending at the elevator TE, dark rod opening
#   EMP_TabRods_<s>           two push rods + tab horn forks + rod-end eyes and pins (child of the tab; front ends inside the opening)
#   EMP_AirDeflector_Fin_<s>  one plate per side on the fin just below the HT root LE (unchanged from the v0.71 proposal - OK'd)
#   ANT_VORLOC_<s>            VOR/LOC antenna rebuilt as a fin-side blade (replaces the build_tail.py v12 body + rod).  Shape and size
#                             from the Sensor Systems S65-247-38 VOR/LOC blade outline drawing the author sent (balanced-loop pair, one per
#                             fin side; the author: 'I don't know if it's that exact model. But same shape'): swept parallelogram, root
#                             10.97 in, overall 13.00 in, 5.45 in out from the skin, LE + TE swept back 2.03 in, rounded outer corners,
#                             base pad 1.89 in wide x ~0.32 in, stainless gravel shield along the LE.  Thickness ESTIMATED (drawing
#                             gives no blade thickness).  Placed with the solved Taos N192T / N192TS, D-BADA and 'Left Side' cameras
#                             (all include tail points): blade plane WL 5.22 (5.20-5.24), silhouette STA 20.06-20.39 (= 13.00 in).
# All hinge sizes ESTIMATED (+-1-2 cm).  Idempotent: deletes the objects by name, drops the boolean modifiers, rebuilds.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
scn = bpy.context.scene; vl = bpy.context.view_layer
HINGES = [0.59, 0.895, 2.59, 3.00]; TABH = [0.49, 1.37, 1.52]; ROD_BL = 0.37
DEFL = dict(wl=6.82, y0=0.035, chord=0.42, span=0.15, sweep=0.10, tip_cut=0.04, t=0.012)   # y0 = start behind the fin LE
VOR = dict(wl=5.22, y0=20.06, IN=0.0254, root=10.97, length=13.00, height=5.45, sweep=2.03, te_step=0.32, r_top=0.55, sink=0.20,
           t_root=0.45, t_tip=0.30, fil_h=0.65, fil_t=0.90, fil_y=(2.3, 9.6), r_tip=0.15,
           pad=(3.05, 9.13, 1.89, 0.32, 0.45, 0.08), shield=(0.78, 1.0, 4.95))     # inches (S65-247-38 drawing); pad = y0, y1, width, height, plan r, bevel
EH = dict(notch_hw=0.030, fair_w=0.070, fair_h=0.020, fair_len=0.19, arm_hw=0.005, arm_end_hw=0.011, boss_r=0.016, ring_r=0.017,
          ring_hw=0.0065, lug_u=(0.0075, 0.0125), lug_r=0.014, bolt_r=0.0045, bolt_hw=0.0165, head_r=0.0078, head_u=(0.0125, 0.0165),
          slot_hw=0.019, slot_half=math.radians(60.0), slot_R=0.11, slot_core=0.031)
TH = dict(ef_len=0.070, ef_w=0.028, ef_h=0.010, tf_len=0.040, tf_w=0.024, tf_h=0.008, lug_hw=0.0025, lug_r=0.0055, tlug_u=(0.0040, 0.0070),
          pin_r=0.002, pin_hw=0.0085, phead_r=0.0036, phead_u=(0.0070, 0.0090), slot=(0.0035, 0.010, 0.0095))
ROD = dict(sep=0.020, r=0.0045, v0=-0.020, v_pin=0.025, eye_r=0.0065, eye_hw=0.0035, fork_u=(0.0040, 0.0065), pin_r=0.002, pin_hw=0.008,
           fair_y0=21.985, fair_w=0.046, fair_h=0.020, open_w=0.032, open_h=0.016, pin_dz=0.012)
R = {}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def drop_mod(on, mn):
    o = bpy.data.objects[on]; m = o.modifiers.get(mn)
    if m: o.modifiers.remove(m)
# ---- start clean: the ray casts must see the un-notched HT / elevators / tabs
drop_mod('EMP_HT', 'HingeNotch')
for s in ('L', 'R'):
    drop_mod('EMP_Elevator_'+s, 'HingeSlot'); drop_mod('EMP_ElevTab_'+s, 'HingeSlot')
for n in ['CUT_HingeNotch_HT', 'CUT_HingeSlot_Elev_L', 'CUT_HingeSlot_Elev_R', 'CUT_TabSlot_L', 'CUT_TabSlot_R']: kill(n)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def bvh(*names):
    V = []; P = []
    for n in names:
        o = bpy.data.objects[n].evaluated_get(dg); me = o.to_mesh(); M = o.matrix_world; k = len(V)
        V += [M @ v.co for v in me.vertices]; P += [tuple(i+k for i in p.vertices) for p in me.polygons]; o.to_mesh_clear()
    return BVHTree.FromPolygons(V, P)
def surf_lower(T, x, y):
    for dy in (0.0, -0.004, 0.004, -0.01, 0.01):
        h = T.ray_cast(Vector((x, y+dy, 5.0)), Vector((0, 0, 1)), 4.0)
        if h[0] is not None: return h[0].z
    return None
def blister(T, xc, y0, y1, w, h, nk=10, ns=12, sink=0.003):
    """streamlined fairing on a lower surface: rounded end at y0, square end at y1 (y1 may be < y0); half-ellipse sections below the skin"""
    V = []; F = []; rings = []; sgn = 1.0 if y1 > y0 else -1.0
    for i in range(ns+1):
        t = i/ns; y = y0+(y1-y0)*t
        s = max(math.sin(0.5*math.pi*min(t/0.45, 1.0))**0.6, 0.12)
        ring = []
        for k in range(nk+1):
            th = math.pi*k/nk; x = xc+0.5*w*s*math.cos(th)
            zs = surf_lower(T, x, y)
            if zs is None: zs = surf_lower(T, xc, y)
            ring.append(len(V)); V.append((x, y, zs-h*s*math.sin(th)))
        for x in (xc-0.45*w*s, xc+0.45*w*s):
            zs = surf_lower(T, x, y) or surf_lower(T, xc, y); ring.append(len(V)); V.append((x, y, zs+sink))
        rings.append(ring)
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            F.append((a[k], a[(k+1) % n], b[(k+1) % n], b[k]))
    p0 = len(V); V.append((xc, y0-sgn*0.004, sum(V[i][2] for i in rings[0])/n)); F += [(rings[0][(k+1) % n], rings[0][k], p0) for k in range(n)]
    p1 = len(V); V.append((xc, y1, sum(V[i][2] for i in rings[-1])/n)); F += [(rings[-1][k], rings[-1][(k+1) % n], p1) for k in range(n)]
    return V, F
# ---- small solid helpers: 2D profile (v, w) extruded along u in a frame (O, U, V, W)
def circ(c, r, n, a0=0.0, a1=2*math.pi, end=False):
    m = n+1 if end else n
    return [(c[0]+r*math.cos(a0+(a1-a0)*i/n), c[1]+r*math.sin(a0+(a1-a0)*i/n)) for i in range(m)]
def hull(P):
    P = sorted(set((round(p[0], 7), round(p[1], 7)) for p in P))
    def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo = []; up = []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1]+up[:-1]
def prism(fr, prof, u0, u1):
    O, U, Vv, W = fr; n = len(prof); V = []
    for u in (u0, u1):
        for v, w in prof: V.append(tuple(O+U*u+Vv*v+W*w))
    F = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] + [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
    return V, F
def tube(p0, p1, r, n=10):
    p0 = Vector(p0); p1 = Vector(p1); ax = (p1-p0).normalized(); a = ax.orthogonal().normalized(); b = ax.cross(a)
    return prism((p0, ax, a, b), circ((0, 0), r, n), 0.0, (p1-p0).length)
def build(name, parts, mats, coll, parent=None, sharp=40):
    kill(name)
    V = []; F = []; MI = []
    for pv, pf, mi in parts:
        o = len(V); V += [tuple(v) for v in pv]; F += [tuple(i+o for i in f) for f in pf]; MI += [mi]*len(pf)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    for f, mi in zip(bm.faces, MI): f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    big = [f for f in bm.faces if len(f.verts) > 4]
    if big: bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    for m in mats: me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me); bpy.data.collections[coll].objects.link(ob)
    if parent:
        P = bpy.data.objects[parent]; ob.parent = P; ob.matrix_parent_inverse = P.matrix_world.inverted()
    return ob
def cutter(name, parts, parent=None):
    ob = build(name, [(v, f, 0) for v, f in parts], ['M_Cutter'], 'CUT_Emp', parent, sharp=1)
    ob.data.shade_flat(); ob.display_type = 'WIRE'; ob.hide_render = True        # flat cutter -> flat-shaded cut walls (no smooth-normal smear)
    return ob
def add_bool(on, mn, cut):
    m = bpy.data.objects[on].modifiers.new(mn, 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = cut
    return m
def box(x0, x1, y0, y1, z0, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    return V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
T_HT = bvh('EMP_HT'); T_FIN = bvh('EMP_Fin')
EX = Vector((1, 0, 0)); EY = Vector((0, 1, 0)); EZ = Vector((0, 0, 1))
TE = {}; HG = {}; TBH = {}; notch_parts = []; PARTS = {}
for s, sg in (('L', 1.0), ('R', -1.0)):
    el = bpy.data.objects['EMP_Elevator_'+s]; tab = bpy.data.objects['EMP_ElevTab_'+s]
    Ay, Az = el.matrix_world.translation.y, el.matrix_world.translation.z
    T_EL = bvh('EMP_Elevator_'+s); T_TAB = bvh('EMP_ElevTab_'+s)
    # ---- 1. elevator hinges: fairing -> lip notch -> bracket arm -> bearing boss; elevator fork lugs + bolt; nose slot
    fair = []; brk = []; lug = []; bolt = []; slot = []; hg = []
    for h in HINGES:
        hx = sg*h; fr = (Vector((hx, Ay, Az)), EX, EY, EZ)
        hit = T_HT.ray_cast(Vector((hx, Ay-0.15, Az)), EY, 0.3); cove = hit[0].y
        ny0 = cove+0.010; zl = surf_lower(T_HT, hx, ny0)
        fair.append(blister(T_HT, hx, ny0-EH['fair_len'], ny0, EH['fair_w'], EH['fair_h']))
        notch_parts.append(box(hx-EH['notch_hw'], hx+EH['notch_hw'], ny0, ny0+0.08, zl-0.05, Az-0.006))
        ve, we = ny0-0.022-Ay, zl-0.009-Az; d = math.hypot(ve, we); dv, dw = ve/d, we/d; pv, pw = -dw, dv
        arm = hull(circ((0, 0), EH['boss_r'], 20)+[(ve+pv*EH['arm_end_hw'], we+pw*EH['arm_end_hw']), (ve-pv*EH['arm_end_hw'], we-pw*EH['arm_end_hw'])])
        brk.append(prism(fr, arm, -EH['arm_hw'], EH['arm_hw'])); brk.append(prism(fr, circ((0, 0), EH['ring_r'], 20), -EH['ring_hw'], EH['ring_hw']))
        lp = hull(circ((0, 0), EH['lug_r'], 18)+[(0.05, 0.018), (0.05, -0.018)])
        for a, b in (EH['lug_u'], (-EH['lug_u'][1], -EH['lug_u'][0])):
            lug.append(prism(fr, lp, a, b))
        bolt.append(prism(fr, circ((0, 0), EH['bolt_r'], 10), -EH['bolt_hw'], EH['bolt_hw']))
        for a, b in (EH['head_u'], (-EH['head_u'][1], -EH['head_u'][0])):
            bolt.append(prism(fr, circ((0, 0), EH['head_r'], 6, math.pi/6), a, b))
        ac = math.atan2(we, ve); a0 = ac-EH['slot_half']; a1 = ac+EH['slot_half']
        kp = circ((0, 0), EH['slot_R'], 14, a0, a1, end=True)+circ((0, 0), EH['slot_core'], 24, a1, a0+2*math.pi)[1:]
        slot.append(prism(fr, kp, -EH['slot_hw'], EH['slot_hw']))
        hg.append(dict(bl=h, cove=round(cove, 4), notch_y0=round(ny0, 4), skin_z=round(zl, 4), arm_deg=round(math.degrees(ac), 1)))
    o = build('EMP_HingeFair_Elev_'+s, [(v, f, 0) for v, f in fair], ['M_Blockout'], 'EXT_Details')
    o['detail'] = ("Elevator bearing-bracket fairings (TMJ Structures 4.2.1: four bearings per elevator half; Fig. 13 positions |BL| %s) on the HT "
                   "lower surface, 70 x 190 mm, 20 mm deep, ending at the 60 mm lip notch (EMP_HT boolean HingeNotch) - ESTIMATED from rudder.png / "
                   "FlyMex (gap line jogs at each bracket)" % ' / '.join('%.2f' % x for x in HINGES))
    o = build('EMP_ElevHinge_Brkt_'+s, [(v, f, 0) for v, f in brk], ['M_Alu'], 'EXT_Details')
    o['detail'] = "Elevator hinge brackets (fixed): 10 mm tapered arm from inside the fairing to a 34 mm bearing boss on the hinge line - ESTIMATED"
    o = build('EMP_ElevHinge_Lug_'+s, [(v, f, 0) for v, f in lug]+[(v, f, 1) for v, f in bolt], ['M_Alu', 'M_Chrome'], 'EXT_Details', parent='EMP_Elevator_'+s)
    o['detail'] = "Elevator hinge fork lugs (2 x 5 mm) + 9 mm bolt with hex heads, moves with the elevator - ESTIMATED"
    c = cutter('CUT_HingeSlot_Elev_'+s, slot, parent='EMP_Elevator_'+s); add_bool('EMP_Elevator_'+s, 'HingeSlot', c)
    HG[s] = hg
    # ---- 2. trim-tab hinges along the swept tab hinge line
    Mt = tab.matrix_world; Ot = Mt.translation.copy(); Ut = Mt.col[0].xyz.normalized(); Vt = Mt.col[1].xyz.normalized(); Wt = Mt.col[2].xyz.normalized()
    def station(t):
        u = (t-Ot.x)/Ut.x; P = Ot+Ut*u
        h1 = T_EL.ray_cast(P+Vt*0.003, -Vt, 0.05); vte = 0.003-h1[3]
        h2 = T_TAB.ray_cast(P-Vt*0.02, Vt, 0.06); vtf = -0.02+h2[3]
        return P, vte, vtf
    efair = []; elug = []; tfair = []; tlug = []; tpin = []; tslot = []; tb = []
    for t in TABH:
        P, vte, vtf = station(sg*t); fr = (P, Ut, Vt, Wt)
        efair.append(blister(T_EL, P.x, P.y+vte-TH['ef_len'], P.y+vte-0.0015, TH['ef_w'], TH['ef_h'], nk=8, ns=8))
        elug.append(prism(fr, hull(circ((0, 0), TH['lug_r'], 16)+[(vte-0.02, 0.008), (vte-0.02, -0.008)]), -TH['lug_hw'], TH['lug_hw']))
        tfair.append(blister(T_TAB, P.x, P.y+TH['tf_len'], P.y+max(vtf, 0.0)+0.0015, TH['tf_w'], TH['tf_h'], nk=8, ns=6))
        tl = hull(circ((0, 0), TH['lug_r'], 16)+[(0.03, 0.008), (0.03, -0.008)])
        for a, b in (TH['tlug_u'], (-TH['tlug_u'][1], -TH['tlug_u'][0])):
            tlug.append(prism(fr, tl, a, b))
        tpin.append(prism(fr, circ((0, 0), TH['pin_r'], 10), -TH['pin_hw'], TH['pin_hw']))
        for a, b in (TH['phead_u'], (-TH['phead_u'][1], -TH['phead_u'][0])):
            tpin.append(prism(fr, circ((0, 0), TH['phead_r'], 12), a, b))
        su, sv, sw = TH['slot']
        tslot.append(prism(fr, [(-sv, -sw), (sv, -sw), (sv, sw), (-sv, sw)], -su, su))
        tb.append(dict(bl=t, axis_y=round(P.y, 4), v_te=round(vte, 4), v_tab=round(vtf, 4)))
    # ---- 3. double push rod at |BL| 0.37: fairing to the elevator TE with a dark opening; rods + horn forks on the tab
    P, vte, vtf = station(sg*ROD_BL); fr = (P, Ut, Vt, Wt)
    y1 = P.y+vte-0.0015
    rfair = [blister(T_EL, P.x, ROD['fair_y0'], y1, ROD['fair_w'], ROD['fair_h'])]
    zt = surf_lower(T_EL, P.x, y1-0.002)-0.003
    hp = [(P.x+0.5*ROD['open_w']*math.cos(math.pi*k/12), zt-ROD['open_h']*math.sin(math.pi*k/12)) for k in range(13)]
    V = [(x, y1+dy, z) for dy in (-0.0004, 0.0008) for x, z in hp]; n = len(hp)
    ropen = (V, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(k, k+1, n+k+1, n+k) for k in range(n-1)]+[(n-1, 0, n, 2*n-1)])
    w_el = surf_lower(T_EL, P.x, P.y+vte-0.004)-P.z; w_pin = w_el-ROD['pin_dz']
    w_t1 = surf_lower(T_TAB, P.x, P.y+0.012)-P.z; w_t2 = surf_lower(T_TAB, P.x, P.y+0.045)-P.z
    horns = []; rods = []
    for c in (-ROD['sep'], ROD['sep']):
        horn = hull(circ((ROD['v_pin'], w_pin), ROD['eye_r'], 16)+[(0.012, w_t1+0.004), (0.045, w_t2+0.004)])
        for a, b in (ROD['fork_u'], (-ROD['fork_u'][1], -ROD['fork_u'][0])):
            horns.append(prism(fr, horn, c+a, c+b))
        rods.append(prism(fr, circ((ROD['v_pin'], w_pin), ROD['eye_r'], 14), c-ROD['eye_hw'], c+ROD['eye_hw']))
        rods.append(prism(fr, circ((ROD['v_pin'], w_pin), ROD['pin_r'], 8), c-ROD['pin_hw'], c+ROD['pin_hw']))
        rods.append(tube(P+Ut*c+Vt*ROD['v0']+Wt*w_pin, P+Ut*c+Vt*ROD['v_pin']+Wt*w_pin, ROD['r'], 10))
    o = build('EMP_TabHinges_'+s, [(v, f, 0) for v, f in efair]+[(v, f, 1) for v, f in elug], ['M_Control', 'M_Alu'], 'EXT_Details', parent='EMP_Elevator_'+s)
    o['detail'] = ("Elevator trim-tab hinges, elevator side (TMJ Structures 4.2.1.1: three hinges; Fig. 13 |BL| 0.49 / 1.37 / 1.52): 28 x 70 mm "
                   "fairing to the elevator TE + 5 mm hinge lug on the swept tab hinge line - ESTIMATED")
    o = build('EMP_TabHingesTab_'+s, [(v, f, 0) for v, f in tfair]+[(v, f, 1) for v, f in tlug]+[(v, f, 2) for v, f in tpin],
              ['M_Control', 'M_Alu', 'M_Chrome'], 'EXT_Details', parent='EMP_ElevTab_'+s)
    o['detail'] = "Elevator trim-tab hinges, tab side: 24 x 40 mm fairing, 2 x 3 mm fork lugs, 4 mm pin with heads; moves with the tab - ESTIMATED"
    c = cutter('CUT_TabSlot_'+s, tslot, parent='EMP_ElevTab_'+s); add_bool('EMP_ElevTab_'+s, 'HingeSlot', c)
    o = build('EMP_TabRodFair_'+s, [(v, f, 0) for v, f in rfair]+[(ropen[0], ropen[1], 1)], ['M_Control', 'M_Dark'], 'EXT_Details', parent='EMP_Elevator_'+s)
    o['detail'] = ("Elevator trim-tab double push-rod fairing at |BL| 0.37 (TMJ Structures 4.2.1.1 / Fig. 13 item 5; lower side INFERRED from the "
                   "drawing and the fitting near the root in rudder.png), 46 x 20 mm, open (dark) aft end at the elevator TE - ESTIMATED")
    o = build('EMP_TabRods_'+s, [(v, f, 0) for v, f in horns]+[(v, f, 1) for v, f in rods], ['M_Alu', 'M_Chrome'], 'EXT_Details', parent='EMP_ElevTab_'+s)
    o['detail'] = ("Elevator trim-tab double push rods (2 x 9 mm, 40 mm apart) to horn forks on the tab lower surface; front ends inside the "
                   "fairing opening over the full tab travel - ESTIMATED")
    TBH[s] = dict(hinges=tb, rod=dict(axis_y=round(P.y, 4), v_te=round(vte, 4), v_tab=round(vtf, 4), w_pin=round(w_pin, 4)))
    PARTS[s] = dict(fair=fair, brk=brk, lug=lug, bolt=bolt, efair=efair, elug=elug, tfair=tfair, tlug=tlug, tpin=tpin, rfair=rfair, horns=horns, rods=rods)
    # ---- 4. fin air deflector plate just below the HT root LE (unchanged)
    D = DEFL; z = D['wl']
    def fin_x(y, zz=z):
        hh = T_FIN.ray_cast(Vector((sg*1.5, y, zz)), Vector((-sg, 0, 0)), 2.0); return abs(hh[0].x) if hh[0] is not None else None
    le = None
    for k in range(400):
        y = 20.0+0.0025*k
        if fin_x(y) is not None: le = y; break
    y0 = le+D['y0']; y1d = y0+D['chord']; n = 14
    root = [(y0+(y1d-y0)*i/n) for i in range(n+1)]
    tip0 = y0+D['sweep']; tip1 = y1d-D['tip_cut']
    V = []; F = []
    for zz in (z-D['t']/2, z+D['t']/2):
        for i, y in enumerate(root):
            V.append((sg*(fin_x(y)-0.006), y, zz))
        for i in range(n+1):
            y = tip1-(tip1-tip0)*i/n; V.append((sg*(fin_x(y)+D['span']), y, zz))
    m = 2*(n+1)
    F.append(tuple(range(0, m)) if sg > 0 else tuple(reversed(range(0, m))))
    F.append(tuple(reversed(range(m, 2*m))) if sg > 0 else tuple(range(m, 2*m)))
    for k in range(m):
        F.append((k, (k+1) % m, m+(k+1) % m, m+k))
    o4 = build('EMP_AirDeflector_Fin_'+s, [(V, F, 0)], ['M_Blockout'], 'EXT_Details')
    o4['detail'] = ("Air deflector plate on the fin side just below the HT root LE (TMJ Structures 4.2.2: air deflectors in the upper fourth of the "
                    "fin; photos rudder.png / Taos N192T / D-BADA show one per side): WL %.2f, %.2f m chord from %.2f m behind the fin LE, %.2f m "
                    "out from the skin, 12 mm thick - ESTIMATED (Taos N192T solved camera +-5 cm)" % (z, D['chord'], D['y0'], D['span']))
    TE[s] = dict(fin_le=round(le, 3), y0=round(y0, 3), y1=round(y1d, 3))
    # ---- 5. VOR/LOC antenna: S65-247-38-style blade on the fin side, lofted along s (distance out from the skin, inches in the drawing).
    #         Sections: chord from the filleted planform, lens thickness (rounded LE / TE), root fillet, rounded top edge; + base pad
    A = VOR; z0 = A['wl']; IN = A['IN']; H = A['height']
    def fillet(Pa, Pb, Pc, r, k=6):
        a = Vector((Pa[0]-Pb[0], Pa[1]-Pb[1])).normalized(); c = Vector((Pc[0]-Pb[0], Pc[1]-Pb[1])).normalized()
        th = math.acos(max(-1.0, min(1.0, a.dot(c)))); tl = r/math.tan(th/2); B = Vector(Pb)
        p1 = B+a*tl; p2 = B+c*tl; ctr = B+(a+c).normalized()*(r/math.sin(th/2))
        a1 = math.atan2(p1.y-ctr.y, p1.x-ctr.x); a2 = math.atan2(p2.y-ctr.y, p2.x-ctr.x)
        da = (a2-a1+math.pi) % (2*math.pi)-math.pi
        return [(ctr.x+r*math.cos(a1+da*i/k), ctr.y+r*math.sin(a1+da*i/k)) for i in range(k+1)]
    LE0 = (0.0, 0.0); LE1 = (A['sweep'], H); TE1 = (A['length'], H); TE0 = (A['root'], A['te_step'])
    PL = [(0.0, -A['sink']), LE0]+fillet(LE0, LE1, TE1, A['r_top'], 8)+fillet(LE1, TE1, TE0, A['r_top'], 8)+[TE0, (A['root'], 0.0), (A['root'], -A['sink'])]
    def chord(sv):
        xs = []
        for (ya, sa), (yb, sb) in zip(PL, PL[1:]+PL[:1]):
            if (sa-sv)*(sb-sv) <= 0 and sa != sb: xs.append(ya+(yb-ya)*(sv-sa)/(sb-sa))
        return min(xs), max(xs)
    def lens(u): return max(0.0, 1.0-abs(2*u-1)**3)**0.5
    def thick(sv, yv):
        tb = A['t_root']+(A['t_tip']-A['t_root'])*max(sv, 0.0)/H
        if sv < A['fil_h']:
            w = min(1.0, max(0.0, (yv-A['fil_y'][0])/0.6), max(0.0, (A['fil_y'][1]-yv)/0.6))
            tb += (A['fil_t']-tb)*w*(1.0-max(sv, 0.0)/A['fil_h'])**2
        rt = A['r_tip']
        if sv > H-rt: tb *= math.sqrt(max(0.0, 1.0-((sv-(H-rt))/rt)**2))
        return tb
    lv = [-A['sink'], 0.0, 0.1, 0.2, A['te_step'], 0.45, 0.65, 0.9, 1.25, 1.75, 2.3, 2.9, 3.5, 4.0, 4.4, 4.7, 4.9, 5.05, 5.17, 5.26, 5.33, 5.38,
          5.415, 5.44, H]
    NU = 18; us = [0.5-0.5*math.cos(math.pi*i/NU) for i in range(NU+1)]
    bm = bmesh.new(); rings = []
    for sv in lv:
        ya, yb = chord(min(sv, H-1e-6)); ring = []
        for sgn in (1.0, -1.0):
            seq = us if sgn > 0 else list(reversed(us))[1:-1]
            for u in seq:
                yv = ya+(yb-ya)*u; ring.append(bm.verts.new((yv, sv, sgn*0.5*thick(sv, yv)*lens(u))))
        rings.append(ring)
    m = len(rings[0])
    bm.faces.new(rings[0])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(m):
            bm.faces.new((ra[k], ra[(k+1) % m], rb[(k+1) % m], rb[k]))
    # gravel shield (stainless) along the LE: material 1 on the faces within 0.78 in of the LE line, s 1.0-4.95 in
    dle = Vector((A['sweep'], H)).normalized()
    for f in bm.faces:
        c = f.calc_center_median(); dist = c.x*dle.y-c.y*dle.x
        f.material_index = 1 if (dist < A['shield'][0] and A['shield'][1] <= c.y <= A['shield'][2]) else 0
    # base pad: rounded rectangle in plan (y, z), s from -sink to the pad height, top edges bevelled
    py0, py1, pw, ph, pr, pb = A['pad']
    pp = []
    for cy, cz, a0 in ((py1-pr, pw/2-pr, 0.0), (py0+pr, pw/2-pr, 0.5*math.pi), (py0+pr, -pw/2+pr, math.pi), (py1-pr, -pw/2+pr, 1.5*math.pi)):
        pp += [(cy+pr*math.cos(a0+0.5*math.pi*i/6), cz+pr*math.sin(a0+0.5*math.pi*i/6)) for i in range(7)]
    vb = [bm.verts.new((y, -A['sink'], zz)) for y, zz in pp]; vt = [bm.verts.new((y, ph, zz)) for y, zz in pp]; n = len(pp)
    fb = bm.faces.new(vb); ft = bm.faces.new(vt)
    side = [bm.faces.new((vb[k], vb[(k+1) % n], vt[(k+1) % n], vt[k])) for k in range(n)]
    for f in [fb, ft]+side: f.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(ft.edges), offset=pb, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    for v in bm.verts:
        yv, sv, zv = v.co; yw = A['y0']+yv*IN
        v.co = Vector((sg*(fin_x(yw, z0)+sv*IN), yw, z0+zv*IN))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    big = [f for f in bm.faces if len(f.verts) > 4]
    if big: bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    kill('ANT_VORLOC_'+s); me = bpy.data.meshes.new('ANT_VORLOC_'+s); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    me.materials.append(bpy.data.materials['M_Antenna']); me.materials.append(bpy.data.materials['M_Alu'])
    ob = bpy.data.objects.new('ANT_VORLOC_'+s, me); bpy.data.collections['EXT_Misc'].objects.link(ob)
    ob['detail'] = ("VOR/LOC antenna, fin-side blade shaped as the Sensor Systems S65-247-38 outline drawing (the author 2026-10-15: 'same shape'): swept "
                    "parallelogram, root 10.97 in, overall 13.00 in, 5.45 in out from the skin, LE/TE swept back 2.03 in, rounded outer corners, "
                    "1.89 in base pad, stainless gravel shield on the LE (material 2).  Blade plane WL %.2f, root LE at STA %.2f (solved cameras "
                    "Taos N192T / N192TS, D-BADA, 'Left Side', all with tail points).  Blade thickness %.2f-%.2f in ESTIMATED" % (z0, A['y0'], A['t_tip'], A['t_root']))
c = cutter('CUT_HingeNotch_HT', notch_parts); add_bool('EMP_HT', 'HingeNotch', c)
R['deflector'] = TE; R['hinges'] = HG; R['tab'] = TBH
# ---- checks: moving parts vs fixed parts over the travel (elevator 30 up / 25 down, tab -6.5 / +10; both directions tested)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def obvh(n, D=None):
    o = bpy.data.objects[n]; oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world if D is None else D @ o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
def pbvh(parts, D=None):
    V = []; F = []
    for pv, pf in parts:
        o = len(V); V += [Vector(v) if D is None else D @ Vector(v) for v in pv]; F += [tuple(i+o for i in f) for f in pf]
    return BVHTree.FromPolygons(V, F)
def delta(o, a):       # rest world -> world with o rotated a deg about its own local X (hinge line)
    return o.matrix_world @ Matrix.Rotation(math.radians(a), 4, 'X') @ o.matrix_world.inverted()
chk = {}
for s in ('L', 'R'):
    el = bpy.data.objects['EMP_Elevator_'+s]; tab = bpy.data.objects['EMP_ElevTab_'+s]; PT = PARTS[s]
    T_ht = obvh('EMP_HT'); T_brk = pbvh(PT['brk']); T_fair = pbvh(PT['fair'])
    for a in (-30.0, -15.0, 0.0, 15.0, 25.0, 30.0):
        D = delta(el, a); e = obvh('EMP_Elevator_'+s, D)
        chk['elev_vs_bracket_%s_%+d' % (s, a)] = len(T_brk.overlap(e))
        chk['elev_vs_fairing_%s_%+d' % (s, a)] = len(T_fair.overlap(e))
        lg = pbvh(PT['lug']+PT['bolt'], D)
        chk['lugs_vs_HT_%s_%+d' % (s, a)] = len(T_ht.overlap(lg))
        chk['lugs_vs_bracket_%s_%+d' % (s, a)] = len(T_brk.overlap(pbvh(PT['lug'], D)))
    T_el = obvh('EMP_Elevator_'+s); T_es = pbvh(PT['efair']+PT['elug']); T_ef = pbvh(PT['efair']); T_rf = pbvh(PT['rfair'])
    for a in (-10.0, -6.5, 0.0, 6.5, 10.0):
        D = delta(tab, a); tb = obvh('EMP_ElevTab_'+s, D)
        chk['tab_vs_elev_%s_%+.1f' % (s, a)] = len(tb.overlap(T_el))
        chk['tab_vs_elevside_hinge_%s_%+.1f' % (s, a)] = len(tb.overlap(T_es))
        chk['tabfair_vs_elevfair_%s_%+.1f' % (s, a)] = len(pbvh(PT['tfair'], D).overlap(T_ef))
        chk['tablugs_pins_vs_elev_%s_%+.1f' % (s, a)] = len(pbvh(PT['tlug']+PT['tpin'], D).overlap(T_el))
        chk['tablugs_vs_elevlug_%s_%+.1f' % (s, a)] = len(pbvh(PT['tlug'], D).overlap(pbvh(PT['elug'])))
        chk['horns_rods_vs_elev_%s_%+.1f' % (s, a)] = len(pbvh(PT['horns']+PT['rods'], D).overlap(T_el))
        chk['horns_vs_rodfair_%s_%+.1f' % (s, a)] = len(pbvh(PT['horns'], D).overlap(T_rf))
        # rod front ends must stay inside the fairing opening: distance of the rod end centres behind the opening plane
        chk['rods_vs_rodfair_expected_%s_%+.1f' % (s, a)] = len(pbvh(PT['rods'], D).overlap(T_rf))
    chk['deflector_vs_HT_'+s] = len(obvh('EMP_AirDeflector_Fin_'+s).overlap(obvh('EMP_HT')))
    chk['deflector_vs_rudder_'+s] = len(obvh('EMP_AirDeflector_Fin_'+s).overlap(obvh('EMP_Rudder')))
    chk['vor_vs_rudder_'+s] = len(obvh('ANT_VORLOC_'+s).overlap(obvh('EMP_Rudder')))
R['checks'] = chk
R['nonzero'] = {k: v for k, v in chk.items() if v and 'expected' not in k}
R['verts'] = {n: len(bpy.data.objects[n].data.vertices) for n in bpy.data.objects.keys() if n.startswith(('EMP_HingeFair', 'EMP_ElevHinge', 'EMP_Tab',
              'EMP_AirDeflector', 'ANT_VORLOC', 'CUT_Hinge', 'CUT_Tab'))}
def nfaces(n):
    oe = bpy.data.objects[n].evaluated_get(dg); me = oe.to_mesh(); k = len(me.polygons); oe.to_mesh_clear(); return k
R['eval_faces'] = {n: nfaces(n) for n in ('EMP_HT', 'EMP_Elevator_L', 'EMP_Elevator_R', 'EMP_ElevTab_L', 'EMP_ElevTab_R')}
result = R
