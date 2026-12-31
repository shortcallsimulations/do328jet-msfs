# DO328JET  -  WING PASS (v12, 2026-10-06).  Pipeline step 19 (after build_wingdet.py step 11 and build_fus2.py step 18).
#   * WING_AilFairing{Fwd,Aft}_{TabLink,Horn}_{L,R}: two small fairings under the TE just outboard of the flap end on both wings
#     (photos) = servo/trim-tab linkage (Y 6880) and aileron control horn (TMJ Flight Controls).  Fixed front part + aft part
#     parented to WING_Aileron_* (rotates with it).
#   * DOOR_Refuel_R + children: RH pressure-refuel access door on the lower side of LE part 4 (TMJ Structures 5.2.3), placard,
#     2 quarter-turn fasteners, bare-metal latch strip (TMJ Fuel Fig. 14 photo); hinge on the forward edge (INFERRED).
#     BAY_RefuelRecess_R: pocket + refuel adapter.  The pocket is cut into WING_Main and WING_DeiceBoot_R by their own
#     "RefuelDoor" EXACT boolean (collection CUTTERS/CUT_Wing2).
#   Data + sources: wing2_geom.py.  Frame: X = BL (+ = LEFT), Y = STA, Z = WL.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\wing_geom.py", encoding="utf-8").read())
init_foil(open(SCR+r"\doa5.dat", encoding="utf-8").read().split('\n'))
exec(open(SCR+r"\latch_lib.py", encoding="utf-8").read())
WG2 = {}; exec(open(SCR+r"\wing2_geom.py", encoding="utf-8").read(), WG2)
import numpy as np
T0 = time.time()
scn = bpy.context.scene; vl = bpy.context.view_layer
TAG = "wing2_v12"

def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c
def kill(o):
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
def mat(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough; return m
C_WING = get_coll("EXT_Wing")
C_DET = coll("EXT_WingDetails", C_WING)
C_CTRL = bpy.data.collections["EXT_WingControls"]
C_CUTTERS = coll("CUTTERS", scn.collection)
C_CUTW2 = coll("CUT_Wing2", C_CUTTERS)
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
for o in list(C_CUTW2.objects): kill(o)
WMAIN = bpy.data.objects["WING_Main"]; BOOT_R = bpy.data.objects.get("WING_DeiceBoot_R")
for ob in (WMAIN, BOOT_R):
    if ob is None: continue
    for m in list(ob.modifiers):
        if m.name == "RefuelDoor": ob.modifiers.remove(m)
vl.update()

M_WING = bpy.data.materials.get("M_Blockout") or mat("M_Blockout", (0.8, 0.8, 0.8, 1))
M_CTRL = bpy.data.materials.get("M_Control") or mat("M_Control", (0.72, 0.75, 0.80, 1))
M_RECESS = mat("M_RecessPrimer", (0.42, 0.45, 0.36, 1), 0.0, 0.7)     # pocket walls (zinc-chromate-like primer) - EST
M_PLACARD = mat("M_PlacardBlack", (0.03, 0.03, 0.03, 1), 0.0, 0.4)
M_ALU = bpy.data.materials.get("M_Alu") or mat("M_Alu", (0.75, 0.76, 0.78, 1), 0.9, 0.35)
M_FAST = bpy.data.materials.get("M_FastenerBake") or mat("M_FastenerBake", (0.55, 0.56, 0.58, 1), 0.8, 0.4)
M_GOLD = mat("M_AnodGold", (0.78, 0.62, 0.30, 1), 0.9, 0.35)
M_CAPD = mat("M_CapDark", (0.18, 0.18, 0.19, 1), 0.3, 0.5)
M_CUT = mat("M_Cutter", (1.0, 0.25, 0.1, 0.35))

class MB:
    def __init__(self): self.v = []; self.f = []; self.m = []; self.mats = []; self.sm = []
    def add(self, V, F, material, smooth=True):
        if material not in self.mats: self.mats.append(material)
        mi = self.mats.index(material); o = len(self.v)
        self.v += [tuple(p) for p in V]; self.f += [tuple(o+i for i in f) for f in F]; self.m += [mi]*len(F); self.sm += [smooth]*len(F)
        return self
    def build(self, name, colls, origin=None, sharp=40, recalc=True):
        M = origin if origin is not None else Matrix.Identity(4); Mi = M.inverted()
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(Mi @ Vector(p)) for p in self.v], [], self.f); me.update()
        for mm in self.mats: me.materials.append(mm)
        me.polygons.foreach_set('material_index', self.m); me.polygons.foreach_set('use_smooth', self.sm)
        if recalc:
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(name, me); o.matrix_world = M
        for c in colls: c.objects.link(o)
        o["tag"] = TAG
        return o
def loop_tube(rings, cap0=True, cap1=True):
    V = []; F = []; n = len(rings[0])
    for r in rings: V += [tuple(p) for p in r]
    for j in range(len(rings)-1):
        for k in range(n):
            a = j*n+k; b = j*n+(k+1) % n; F.append((a, b, b+n, a+n))
    if cap0: F.append(tuple(reversed(range(n))))
    if cap1: F.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    return V, F
def parent_keep(ch, par):
    ch.parent = par; ch.matrix_parent_inverse = par.matrix_world.inverted()
def zl(b, x): return z_surf(sec(b), x, -1)
made = []; checks = {}; warn = []

# ================================================================== aileron underside fairings
def fair_section(b, x, w, zt, zk, n_arc=10):
    h = max(zt-zk, 0.004); hw = max(w/2, 0.0015); r = min(hw, h*0.9); zc = zk+r
    pts = [(b-hw, zt), (b-hw, zc)]
    for i in range(1, n_arc):
        a = math.pi+math.pi*i/n_arc; pts.append((b+hw*math.cos(a), zc+r*math.sin(a)))
    pts += [(b+hw, zc), (b+hw, zt)]
    return [Vector((px, x, pz)) for (px, pz) in pts]
X0, X1 = WG2['AIL_FAIR_X']; SPL = WG2['AIL_FAIR_SPLIT']; INS = WG2['AIL_FAIR_INSET']
def f_depth(x, d0):
    t = (x-X0)/(X1-X0)
    if t < 0.28: return max(d0*math.sqrt(max(1-(1-t/0.28)**2, 0.0)), 0.004)
    if t > 0.62: return max(d0*(1-((t-0.62)/0.38)**1.6), 0.004)
    return d0
def f_width(x, w0):
    t = (x-X0)/(X1-X0)
    wn = min(max(t/0.18, 0.0), 1.0)**0.5
    wt = 1.0 if t < 0.65 else max(1.0-(t-0.65)/0.35*0.75, 0.25)
    return max(w0*wn*wt, 0.004)
fair_info = {}
for sd, sg in (('L', 1), ('R', -1)):
    ail = bpy.data.objects.get(f"WING_Aileron_{sd}")
    if ail is None: warn.append("no aileron "+sd); continue
    O = ail.matrix_world.translation.copy(); A = ail.matrix_world.to_3x3().col[0].normalized()
    for nm, bc, w0, d0 in WG2['AIL_FAIRINGS']:
        t = (sg*bc-O.x)/A.x; H = O+A*t; hx, hz = H.y, H.z                 # hinge point at this BL
        xs = sorted(set([round(v, 4) for v in list(np.linspace(X0+0.004, X1-0.004, 26))+[hx-SPL, hx+SPL]]))
        rf = []; ra = []
        for x in xs:
            zt = zl(bc, x)+0.012; zk = zl(bc, x)-f_depth(x, d0); w = f_width(x, w0)
            if x <= hx+SPL+1e-6: rf.append(fair_section(sg*bc, x, w, zt, zk))
            if x >= hx-SPL-1e-6: ra.append(fair_section(sg*bc, x, max(w-2*INS, 0.003), zt, zk))
        org = Matrix.Translation(Vector((sg*bc, hx, hz)))
        V, F = loop_tube(rf); of = MB().add(V, F, M_WING).build(f"WING_AilFairingFwd_{nm}_{sd}", [C_DET], origin=org, sharp=50)
        V, F = loop_tube(ra); oa = MB().add(V, F, M_CTRL).build(f"WING_AilFairingAft_{nm}_{sd}", [C_CTRL], origin=org, sharp=50)
        parent_keep(oa, ail)
        what = ("servo/trim-tab linkage (TMJ FC: tab linked to the wing TE structure at Y 6880, just outboard of rib 18)" if nm == "TabLink"
                else "aileron control horn (TMJ FC: horn on the underside of the aileron, drive bellcrank between R19 and R20)")
        of["detail"] = (f"Aileron underside fairing, fixed front part, BL {bc} - {what}. Position: 'gear retracting' head-on photo "
                        f"(both wings) + D-BGAL from below; size/profile ESTIMATED (w {w0}, depth {d0}, STA {X0}-{X1})")
        oa["detail"] = (f"Aileron underside fairing, aft part on the aileron (child of WING_Aileron_{sd}), BL {bc}; split at the hinge "
                        f"STA {hx:.3f} (+-{SPL}); 2 mm narrower than the fixed part")
        made += [of.name, oa.name]
        fair_info[f"{nm}_{sd}"] = dict(hinge=[round(hx, 4), round(hz, 4)], keel=round(zl(bc, 0.5*(X0+X1))-d0, 4))
checks['ail_fairings'] = fair_info

# ================================================================== RH pressure-refuel access door
RD = WG2['REFUEL_DOOR']; RR = WG2['REFUEL_RECESS']; sg = -1
def SP(b, u):
    S = sec(b); x, z = sec_pts(S, [min(max(u, 0.0), 1.0)], -1); return Vector((sg*b, float(x[0]), float(z[0])))
def SN(b, u, h=0.002):
    """outward unit normal of the lower surface at (b, u)"""
    du = SP(b, u+h)-SP(b, u-h); db = SP(b+h, u)-SP(b-h, u); n = du.cross(db).normalized()
    S = sec(b); xm, zm = sec_pts(S, [min(max(u, 0.0), 1.0)], 1)            # upper point at the same u: normal points away from it
    if n.dot(SP(b, u)-Vector((sg*b, float(xm[0]), float(zm[0])))) < 0: n = -n
    return n
# outline (rounded rectangle) in metric local coords: s = arc length along the lower surface from u0 at the mid BL, b = BL
bm_ = 0.5*(RD['bl0']+RD['bl1'])
UG = np.linspace(0.0, 0.25, 2501); PTS = [SP(bm_, u) for u in UG]
ARC = np.concatenate([[0.0], np.cumsum([(PTS[i+1]-PTS[i]).length for i in range(len(PTS)-1)])])
def u_of_s(s): return float(np.interp(s, ARC, UG))
def s_of_u(u): return float(np.interp(u, UG, ARC))
S0, S1 = s_of_u(RD['u0']), s_of_u(RD['u1'])
def rrect_bs(b0, b1, s0, s1, r, n=10):
    out = []
    for (cb, cs, a0) in ((b1-r, s1-r, 0), (b0+r, s1-r, 90), (b0+r, s0+r, 180), (b1-r, s0+r, 270)):
        for k in range(n+1):
            a = math.radians(a0+90*k/n); out.append((cb+r*math.cos(a), cs+r*math.sin(a)))
    return out
def resample(loop, step):
    out = []
    for i in range(len(loop)):
        a = loop[i]; b = loop[(i+1) % len(loop)]; L = math.hypot(b[0]-a[0], b[1]-a[1]); k = max(int(L/step), 1)
        out += [(a[0]+(b[0]-a[0])*j/k, a[1]+(b[1]-a[1])*j/k) for j in range(k)]
    return out
def P_bs(b, s, off=0.0):
    u = u_of_s(s); return SP(b, u)+SN(b, u)*off
CB, CS = 0.5*(RD['bl0']+RD['bl1']), 0.5*(S0+S1)
NC = SN(CB, u_of_s(CS))                                               # pocket axis = surface normal at the door centre
checks['refuel_door'] = dict(bl=[RD['bl0'], RD['bl1']], arc_s=[round(S0, 4), round(S1, 4)], width=round(RD['bl1']-RD['bl0'], 3),
                             height_arc=round(S1-S0, 3), centre=[round(c, 4) for c in P_bs(CB, CS)], normal=[round(c, 3) for c in NC])
# ---- pocket cutter: the gap outline as a prism along NC, from 0.04 outside to 'depth' inside
G = RD['gap']
OUT_C = resample(rrect_bs(RD['bl0']-G, RD['bl1']+G, S0-G, S1+G, 0.018+G), 0.006)
def prism(loop_bs, d_out, d_in, name, colls, mtl):
    P = [P_bs(b, s) for (b, s) in loop_bs]; n = len(P)
    V = [tuple(p+NC*d_out) for p in P]+[tuple(p-NC*d_in) for p in P]
    F = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]+[tuple(range(n)), tuple(reversed(range(n, 2*n)))]
    o = MB().add(V, F, mtl, smooth=False).build(name, colls, sharp=0); return o, P
cut, rimP = prism(OUT_C, 0.04, RR['depth'], "CUT_RefuelPocket_R", [C_CUTW2], M_RECESS)
cut.display_type = 'WIRE'; cut.hide_render = True
# the pocket floor must stay inside the wing solid: nearest point on the BASE wing mesh, inside if (q - loc).n < 0 and > 4 mm deep
WB = WMAIN.data; MW = WMAIN.matrix_world
bvh0 = BVHTree.FromPolygons([MW @ v.co for v in WB.vertices], [tuple(p.vertices) for p in WB.polygons])
breach = 0; dmin = 9.0
for p in rimP+[P_bs(CB, CS)]:
    q = p-NC*RR['depth']; loc, nrm, idx, d = bvh0.find_nearest(q)
    if loc is None or (q-loc).dot(nrm) > -0.004: breach += 1
    else: dmin = min(dmin, d)
checks['pocket_breach_pts'] = breach; checks['pocket_floor_min_cover'] = round(dmin, 4)
cutb, _ = prism(resample(rrect_bs(RD['bl0']-G-0.001, RD['bl1']+G+0.001, S0-G-0.001, S1+G+0.001, 0.019+G), 0.006), 0.04, 0.03,
                "CUT_RefuelBoot_R", [C_CUTW2], M_CUT)
cutb.display_type = 'WIRE'; cutb.hide_render = True
bw = WMAIN.modifiers.new("RefuelDoor", 'BOOLEAN'); bw.operation = 'DIFFERENCE'; bw.solver = 'EXACT'; bw.object = cut
bw.material_mode = 'TRANSFER'
if BOOT_R:
    bb = BOOT_R.modifiers.new("RefuelDoor", 'BOOLEAN'); bb.operation = 'DIFFERENCE'; bb.solver = 'EXACT'; bb.object = cutb
    bb.material_mode = 'TRANSFER'
    try: bb.use_hole_tolerant = True
    except Exception: pass
# ---- refuel adapter in the pocket (INFERRED position): gold coupling ring + dark cap, axis along NC
RC = WG2['REFUEL_COUPLING']
pc = P_bs(RD['bl0']+RC['b']*(RD['bl1']-RD['bl0']), S0+RC['u']*(S1-S0))-NC*RR['depth']
a1 = NC.orthogonal().normalized(); a2 = NC.cross(a1)
def cyl(c0, c1, r, n=32):
    ax = (c1-c0).normalized(); e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1)
    return loop_tube([[c0+(e1*math.cos(2*math.pi*k/n)+e2*math.sin(2*math.pi*k/n))*r for k in range(n)],
                      [c1+(e1*math.cos(2*math.pi*k/n)+e2*math.sin(2*math.pi*k/n))*r for k in range(n)]])
mb = MB()
V, F = cyl(pc-NC*0.002, pc+NC*0.012, RC['ring_d']/2+0.012); mb.add(V, F, M_ALU)                     # mounting flange
V, F = cyl(pc+NC*0.012, pc+NC*(0.012+RC['len']), RC['ring_d']/2); mb.add(V, F, M_GOLD)             # coupling body
V, F = cyl(pc+NC*(0.012+RC['len']), pc+NC*(0.020+RC['len']), RC['cap_d']/2); mb.add(V, F, M_CAPD)  # dust cap
orc = mb.build("BAY_RefuelAdapter_R", [C_DET], origin=Matrix.Translation(pc), sharp=40)
orc["detail"] = ("Pressure refuel adapter behind the RH LE door (TMJ Fuel Fig. 14 photo: adapter on the front spar, coupling facing "
                 "down; TMJ Structures 5.2.3: the door gives access to the pressure refueling connection). Position in the pocket INFERRED")
made.append(orc.name)
# ---- door shell (polar rings, offsets along the local surface normal; flush with the boot surface)
IN_D = resample(rrect_bs(RD['bl0'], RD['bl1'], S0, S1, 0.018), 0.005)
RINGS = [0.05*k for k in range(1, 21)]
def door_pt(i, s_, off):
    b, s = IN_D[i]; return P_bs(CB+s_*(b-CB), CS+s_*(s-CS), off)
mb = MB(); m = len(IN_D); V = []; F = []
def add_row(rw): base = len(V); V.extend([tuple(p) for p in rw]); return base
po = RD['proud']; pi_ = RD['proud']-RD['t']
c0 = len(V); V.append(tuple(P_bs(CB, CS, po))); bo = [add_row([door_pt(i, s_, po) for i in range(m)]) for s_ in RINGS]
Fo = [(c0, bo[0]+i, bo[0]+(i+1) % m) for i in range(m)]
for b0_, b1_ in zip(bo[:-1], bo[1:]): Fo += [(b0_+i, b1_+i, b1_+(i+1) % m, b0_+(i+1) % m) for i in range(m)]
c1 = len(V); V.append(tuple(P_bs(CB, CS, pi_))); bi = [add_row([door_pt(i, s_, pi_) for i in range(m)]) for s_ in RINGS]
Fi = [(c1, bi[0]+(i+1) % m, bi[0]+i) for i in range(m)]
for b0_, b1_ in zip(bi[:-1], bi[1:]): Fi += [(b0_+i, b0_+(i+1) % m, b1_+(i+1) % m, b1_+i) for i in range(m)]
Fi += [(bo[-1]+i, bi[-1]+i, bi[-1]+(i+1) % m, bo[-1]+(i+1) % m) for i in range(m)]
# outer face = the dark-navy "PRESSURE FUELING" placard ([RF1]/[RF2]) - its own material for the decal; inner face + edge primer
M_REFPL = mat("M_RefuelPlacard", (0.04, 0.05, 0.09, 1), 0.0, 0.45)
mb.v = [tuple(p) for p in V]; mb.f = [tuple(f) for f in Fo+Fi]; mb.mats = [M_REFPL, M_RECESS]
mb.m = [0]*len(Fo)+[1]*len(Fi); mb.sm = [True]*len(Fo)+[True]*len(Fi)
# hinge line: forward edge (s = S0) on the inner face; local X along +X (aircraft left), local Z = outward normal at the hinge
H0 = P_bs(RD['bl0']+0.02, S0, pi_); H1 = P_bs(RD['bl1']-0.02, S0, pi_); HM = 0.5*(H0+H1)
hx_ = Vector((1, 0, 0)); hz_ = SN(CB, RD['u0']); hz_ = (hz_-hx_*hz_.dot(hx_)).normalized(); hy_ = hz_.cross(hx_)
HMAT = Matrix((hx_, hy_, hz_)).transposed().to_4x4(); HMAT.translation = HM
door = mb.build("DOOR_Refuel_R", [C_DET], origin=HMAT, sharp=45)
# opening sense: the aft edge must move OUT of the wing
aft = P_bs(CB, S1, po); loc = HMAT.inverted() @ aft
def rot_pt(deg): return HMAT @ (Matrix.Rotation(math.radians(deg), 4, 'X') @ loc)
sense = 1.0 if (rot_pt(10.0)-aft).dot(NC) > 0 else -1.0
# open angle: the door HANGS STRAIGHT DOWN in the refuelling photos -> the angle that puts hinge -> free-edge vertical
best = None
for k in range(40, 141):
    v_ = (rot_pt(sense*k)-HM).normalized(); err = abs(v_.dot(Vector((0, 0, -1)))-1.0)
    if v_.z < 0 and (best is None or err < best[0]): best = (err, k)
open_deg = float(best[1]) if best else RD['open_deg']
checks['refuel_open_deg_hanging'] = open_deg
door["open_deg"] = sense*open_deg; door["rest_rot_x"] = door.rotation_euler.x; door["anim"] = "refuel_door"
door["open_motion"] = (f"RH pressure-refuel access door, hinged on its forward edge (RF1/RF2 photos): rotate about local X by {sense*open_deg:+.0f} deg "
                       "(rotation_euler.x = rest_rot_x + angle) to open; it then hangs straight down with the placard facing forward")
door["detail"] = ("RH LE part 4 lower-side access door to the pressure refuel connection (TMJ Structures 5.2.3). Outer face = dark-navy "
                  "'PRESSURE FUELING' placard (C-146A refuelling photos RF1/RF2 + TMJ Fuel Fig. 14 inset); hinged on the forward edge, hangs "
                  "straight down when open; 2 wing-head fasteners near the free edge. BL 6.43-6.76 (D-BGAL solved camera, ends at the rib-18 "
                  "boot joint), 2-11 % chord on the lower LE; height/width from the photos ESTIMATED (+-0.05)")
made.append(door.name)
# piano hinge along the forward edge (inner side) + 2 wing-head quarter-turn fasteners near the free edge (children of the door)
mb = MB(); hb0 = RD['bl0']+0.015; hb1 = RD['bl1']-0.015; nk = 9
for k in range(nk):                                                    # alternating knuckles, door / wing side
    b0k = hb0+(hb1-hb0)*k/nk; b1k = hb0+(hb1-hb0)*(k+1)/nk-0.0015
    c0k = P_bs(b0k, S0, pi_-0.003); c1k = P_bs(b1k, S0, pi_-0.003)
    V, F = cyl(c0k, c1k, 0.0032, n=12); mb.add(V, F, M_ALU)
V, F = cyl(P_bs(hb0-0.004, S0, pi_-0.003), P_bs(hb1+0.004, S0, pi_-0.003), 0.0012, n=8); mb.add(V, F, M_FAST)   # hinge pin
ohg = mb.build("DOOR_RefuelHinge_R", [C_DET], sharp=40); parent_keep(ohg, door)
ohg["detail"] = "piano hinge along the door's forward edge (RF1/RF2 photos: door hangs from its forward edge); knuckle layout ESTIMATED"
made.append(ohg.name)
mb = MB()
for (bf, sf) in WG2['REFUEL_FASTENERS']:
    b = RD['bl0']+bf*(RD['bl1']-RD['bl0']); s = S0+sf*(S1-S0); u = u_of_s(s); p = SP(b, u)+SN(b, u)*po; n = SN(b, u)
    e1 = Vector((1, 0, 0)); e1 = (e1-n*e1.dot(n)).normalized(); e2 = n.cross(e1)
    V, F = cyl(p-n*0.002, p+n*0.0008, 0.0075, n=20); mb.add(V, F, M_ALU)                  # receptacle/head disc
    # wing head: a thin tab standing on the head, chordwise, rounded top (RF2: silver loops proud of the door)
    prof = [(-0.008, 0.0), (-0.008, 0.003)]+[(0.008*math.cos(math.pi-math.pi*k/8), 0.003+0.003*math.sin(math.pi*k/8)) for k in range(9)][1:-1]+[(0.008, 0.003), (0.008, 0.0)]
    tab = []
    for t_ in (-0.0008, 0.0008):
        tab.append([p+n*0.0008+e2*a+n*h+e1*t_ for (a, h) in prof])
    V, F = loop_tube(tab); mb.add(V, F, M_FAST, smooth=False)
ofa = mb.build("DOOR_RefuelFasteners_R", [C_DET], sharp=30); parent_keep(ofa, door)
ofa["detail"] = ("2 wing-head quarter-turn fasteners near the door's free (aft) edge (RF2 photo; TMJ Fuel Fig. 14 inset: two heads) - "
                 "head size ESTIMATED")
made.append(ofa.name)

# ================================================================== checks (one depsgraph, to_mesh)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def evmesh(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; Fp = [tuple(p.vertices) for p in me.polygons]; mi = [p.material_index for p in me.polygons]
    names = [m.name if m else '' for m in oe.data.materials]; oe.to_mesh_clear(); return V, Fp, mi, names
V, Fp, mi, names = evmesh(WMAIN)
checks['wing_faces'] = len(Fp); checks['wing_recess_faces'] = sum(1 for k in mi if names[k] == 'M_RecessPrimer')
bvh = BVHTree.FromPolygons(V, Fp)
hc = P_bs(CB, CS, 0.0)-NC*0.01
hit = bvh.ray_cast(hc+NC*0.3, -NC)            # from outside: first hit should be the pocket floor (deep), not the skin
checks['door_hole_open'] = bool(hit[0] is not None and (hit[0]-hc).dot(NC) < -0.05)
if BOOT_R:
    Vb, Fb, _, _ = evmesh(BOOT_R); bb_ = BVHTree.FromPolygons(Vb, Fb); h2 = bb_.ray_cast(hc+NC*0.3, -NC)
    checks['boot_hole_open'] = bool(h2[0] is None or (h2[0]-hc).dot(NC) < -0.03)
# door vs the CUT wing skin (pocket walls excluded - the door sits in the hole, its inner face 0.8 mm below the old skin line)
Vd, Fd, _, _ = evmesh(door); inside = 0
for p in Vd:
    loc, nrm, idx, d = bvh.find_nearest(p)
    if loc is None or names[mi[idx]] == 'M_RecessPrimer': continue
    if (p-loc).dot(nrm) < -0.0002 and d < 0.0025: inside += 1          # true contact only (3 mm gap)
checks['door_verts_inside_skin'] = inside
checks['t_s'] = round(time.time()-T0, 1)
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks, "warn": warn}
