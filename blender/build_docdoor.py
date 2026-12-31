# DO328JET - LH SIDE WALL: DOCUMENT COMPARTMENT + TILLER v3 (cockpit detail pass 3, 2026-10-07).  v3.1 (2026-10-11, v0.53): tiller + knob are sim nodes (clips
# tiller / tiller_knob, make_cfg nws_components).  Pipeline step 14g (after
# build_mainpanel.py).  the author: "I uploaded a very high definition picture of the cockpit that also shows the document door and tiller".
# SOURCES
#   [UHQ]  'ultra high qualiry cockpit.jpg' (N57TT): the document compartment is an ALCOVE recessed into the LH side lining above
#          the console (tombstone opening, level floor, beige walls); its back is a lighter panel = the inside of the document door,
#          with a recessed handle cup and a black latch lever with a red tab, two small holes, and a retaining cable with two clips
#          and a black knob along its bottom.  The tiller: black handle on a bell-shaped base in a flush trim ring, neck rising from
#          the aft side of the base and curving FORWARD into a tapered grip that points forward-inboard, small black knob at the tip
#          (pedal-steering disconnect, placard "PUSH KNOB TO DISCONNECT PEDAL STEERING"); black "PRESS TO STEER" placard with a
#          LEFT / RIGHT arc arrow forward-inboard of the base, under the grip.
#   [LG64] TMJ Landing Gear Fig. 64 (steering handle, same shape and orientation); 'brown cockpit.png' (same layout).
#   [NOSE] build_nose.py / nose_geom.DOC_HATCH: exterior document hatch dia 0.18 m at (1.105, 3.719, 2.572), opens inward.
# v2 (build_nose / build_cockpit2) had the niche protruding INTO the cockpit as a black arched box and the tiller grip pointing
# aft-outboard - both corrected here.  Sizes: tiller scaled on the base (dia 84 mm, v2), proportions from the UHQ / Fig. 64 / brown
# photos; alcove 0.26 x 0.30 m (v2 niche size, matches the photo proportions) - ESTIMATED.
# OBJECTS (INT_Cockpit / INT_SideWall)
#   FUS_DocHatchWell                  deleted (v2 protruding niche); build_nose.py no longer builds it
#   CKPT_DocAlcove                    alcove walls / floor / arched ceiling from the lining back to the door panel (lining colour);
#                                     CKPT_Liner gets the tombstone opening (exact boolean, applied once - prop 'doc_alcove_cut')
#   CKPT_DocDoor_Inner                inside of the document door (light panel, handle cup, holes); origin on its centre, local Z = out
#   CKPT_DocDoor_Latch                latch lever (child of the door), origin on its pivot, rotation_euler.z (90 deg = unlatched)
#   CKPT_DocDoor_Cable                retaining cable, two clips, black knob
#   CKPT_Tiller                       v4 in build_tiller.py (exec'd from section 5); v3 was: trim ring + bell base + neck + grip + tip knob; origin on the steering axis at the
#                                     console top, steering = rotation_euler.z; child CKPT_Tiller_Knob (push -Z 3 mm along the grip)
#   CKPT_TillerPlacard                PRESS TO STEER / LEFT <-> RIGHT / PUSH KNOB TO DISCONNECT PEDAL STEERING (black, white print)
import bpy, bmesh, math, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
T0 = time.time()
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\legend_lib.py", encoding="utf-8").read())
G2 = {}; exec(open(SCR+r"\cockpit2_geom.py", encoding="utf-8").read(), G2)
PALETTE.update({'M_CkLiner': (0.66, 0.70, 0.74, 1), 'M_DocPanel': (0.78, 0.79, 0.80, 1), 'M_DocLatch': (0.03, 0.03, 0.035, 1),
                'M_DocLatchRed': (0.60, 0.05, 0.05, 1), 'M_DocCable': (0.10, 0.10, 0.11, 1), 'M_DocClip': (0.70, 0.71, 0.73, 1),
                'M_DocHole': (0.02, 0.02, 0.02, 1), 'M_TIL_Black': (0.025, 0.025, 0.028, 1), 'M_TIL_Ring': (0.45, 0.46, 0.48, 1),
                'M_PL_Dark': (0.06, 0.06, 0.07, 1), 'M_PL_TxtW': (0.90, 0.90, 0.88, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer
C_CK = bpy.data.collections["INT_Cockpit"]
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name); parent.children.link(c)
    return c
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        for ch in list(o.children): kill(ch.name)
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for n in ("FUS_DocHatchWell", "CKPT_DocAlcove", "CKPT_DocDoor_Inner", "CKPT_DocDoor_Cable", "CKPT_Tiller", "CKPT_TillerPlacard"): kill(n)
C_SW = coll("INT_SideWall", C_CK)
made = []
def wtree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
LIN = bpy.data.objects["CKPT_Liner"]
# =================================================================== 1. frame at the document hatch  [NOSE]
H = bpy.data.objects["FUS_DocHatch"]; C0 = H.matrix_world.translation.copy()
n0 = (H.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
if n0.x < 0: n0 = -n0                                                   # outward (LH = +X)
upv = (Vector((0, 0, 1))-n0*n0.z).normalized(); fwv = upv.cross(n0).normalized()    # fwv: along the wall (aft = +Y)
if fwv.y < 0: fwv = -fwv
nh = Vector((n0.x, n0.y, 0.0)).normalized()                             # alcove depth direction: level (floor flat, photo)
AW, AH = 0.260, 0.300; AY0 = -0.150                                     # tombstone opening (along fwv, upv) about the hatch centre
D_BACK = 0.020                                                          # door panel 20 mm inside the skin, parallel to it
def tomb(w, h, y0, n_arc=16, n_bot=8):
    rr = w/2; yt = y0+h-rr; P = [(w/2, y0), (w/2, yt)]
    P += [(rr*math.cos(math.pi*k/n_arc), yt+rr*math.sin(math.pi*k/n_arc)) for k in range(1, n_arc)]
    P += [(-w/2, yt), (-w/2, y0)] + [(w/2*(-1+2*k/n_bot), y0) for k in range(1, n_bot)]
    return P
def wp(x, y, d=0.0): return C0+fwv*x+upv*y+n0*d
# lining inner face: plane fitted to ray hits around the opening (cast from the cockpit side, outward along nh)
LT = wtree(LIN); hits = []
for (x, y) in tomb(AW+0.06, AH+0.06, AY0-0.03, 12, 6):
    o = wp(x, y, -0.25); h = LT.ray_cast(o, nh, 0.4)
    if h[0] is not None: hits.append(h[0])
P_ = [Vector(p) for p in hits]; cm = sum(P_, Vector())/len(P_)
import numpy as _np
A_ = _np.array([[p.x-cm.x, p.y-cm.y, p.z-cm.z] for p in P_]); _, _, vt = _np.linalg.svd(A_); nl = Vector(vt[2].tolist())
if nl.dot(nh) < 0: nl = -nl                                             # lining plane normal, outward
def on_plane(o, d, pc, pn):
    t = (pc-o).dot(pn)/d.dot(pn); return o+d*t
def front(x, y):  return on_plane(wp(x, y, -0.25), nh, cm, nl)                     # lining inner face
def backp(x, y):  return on_plane(wp(x, y, -0.25), nh, C0-n0*D_BACK, n0)          # door panel plane (fallback)
# The panel follows the skin 16 mm inboard of it (a flat plate would cross the tapering nose skin at its forward edge).
from mathutils.geometry import delaunay_2d_cdt
BODY = bpy.data.objects["FUS_Body"]; BT = wtree(BODY)
D_SKIN = 0.016
# skin depth along nh as a smooth quadratic in (x, y), fitted to ray hits around the hatch (rays through the hatch hole miss)
_S = []
for i in range(-8, 9):
    for j in range(-9, 10):
        x, y = i*0.022, j*0.022
        o = wp(x, y, -0.25); h = BT.ray_cast(o, nh, 0.6)
        if h[0] is not None and (x*x+y*y) > 0.105**2: _S.append((x, y, (h[0]-o).dot(nh)))
_A = _np.array([[1, x, y, x*x, x*y, y*y] for x, y, d in _S]); _b = _np.array([d for x, y, d in _S])
SK, *_ = _np.linalg.lstsq(_A, _b, rcond=None); SK_RMS = float(_np.sqrt(_np.mean((_A @ SK-_b)**2)))
def skin_off(x, y, extra=0.0):
    """point on the door-panel surface (skin offset D_SKIN inboard along nh) at frame coords x (aft), y (up)"""
    d = SK[0]+SK[1]*x+SK[2]*y+SK[3]*x*x+SK[4]*x*y+SK[5]*y*y
    return wp(x, y, -0.25)+nh*(d-D_SKIN-extra)
# the v10 hatch was a plug through the whole skin-to-lining depth (it would stand 5 cm into the alcove): trim it to an 8 mm plate
def trim_plate(ob, depth):
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, -depth), plane_no=(0, 0, 1), clear_inner=True)
    bnd = [e for e in bm.edges if e.is_boundary]
    if bnd: bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
    bm.to_mesh(me); bm.free(); me.update()
zmin = min(v.co.z for v in H.data.vertices)
if zmin < -0.0085: trim_plate(H, 0.008)
H["detail"] = str(H.get("detail", ""))+" | v10.1: trimmed to an 8 mm plate (build_docdoor.py)" if "v10.1" not in str(H.get("detail", "")) else H["detail"]
# =================================================================== 2. tombstone opening in the lining (exact boolean, once)
if not LIN.get('doc_alcove_cut'):
    out = tomb(AW, AH, AY0)
    ring_a = [front(x, y)-nh*0.03 for x, y in out]; ring_b = [front(x, y)+nh*0.030 for x, y in out]
    n = len(out); V = ring_a+ring_b
    F = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]+[tuple(reversed(range(n))), tuple(range(n, 2*n))]
    me = bpy.data.meshes.new("_CUT_DocAlcove"); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    cut = bpy.data.objects.new("_CUT_DocAlcove", me); scn.collection.objects.link(cut)
    md = LIN.modifiers.new("doc_alcove", 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
    vl.objects.active = LIN
    with bpy.context.temp_override(object=LIN, active_object=LIN):
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cut, do_unlink=True); bpy.data.meshes.remove(me)
    LIN['doc_alcove_cut'] = 1
# =================================================================== 3. alcove walls / floor / ceiling (lining colour)  [UHQ]
mb = MB(); out = tomb(AW-0.001, AH-0.001, AY0+0.0005); n = len(out)
fr = [front(x, y)-nh*0.002 for x, y in out]; bk = [skin_off(x, y)+nh*0.001 for x, y in out]
V = fr+bk; F = [(k+n, (k+1) % n+n, (k+1) % n, k) for k in range(n)]
axis_c = (sum(fr, Vector())+sum(bk, Vector()))/(2*n)
f0 = [V[i] for i in F[1]]; nrm0 = (f0[1]-f0[0]).cross(f0[2]-f0[0]); fc0 = sum(f0, Vector())/4
if nrm0.dot(axis_c-fc0) < 0: F = [tuple(reversed(f)) for f in F]                # normals look into the alcove
mb.add([tuple(v) for v in V], F, 'M_CkLiner', smooth=False)
ob = mb.build("CKPT_DocAlcove", C_SW, sharp=30, recalc=False); made.append(ob.name)
depth_c = (backp(0, AY0)-front(0, AY0)).length
ob["detail"] = ("Document compartment alcove in the LH side lining (UHQ photo: tombstone opening %.2f x %.2f m, level floor, lining-colour "
                "walls), from the lining face back to the inside of the document door (%.0f mm deep at the floor) - size ESTIMATED"
                % (AW, AH, depth_c*1000))
# =================================================================== 4. inside of the document door (light panel) + latch  [UHQ]
Wd = Matrix(((-fwv.x, upv.x, -n0.x, 0), (-fwv.y, upv.y, -n0.y, 0), (-fwv.z, upv.z, -n0.z, 0), (0, 0, 0, 1)))  # X fwd, Y up, Z into the cockpit
Wd.translation = skin_off(0.0, 0.0)
assert Wd.to_3x3().determinant() > 0
CUP = (0.070, 0.020, 0.064, 0.092)                                      # handle cup centre (x aft +70 mm, up 20), w x h  [UHQ]
cx, cy, cw, ch = CUP
outl = tomb(AW+0.010, AH+0.010, AY0-0.005, 16, 8)                       # (x aft, y up) m
hole = [(cx+x*mm, cy+y*mm) for x, y in rr_loop(cw*500, ch*500, 8.0, 4)]
grid = []
for i in range(-9, 10):
    for j in range(-11, 12):
        x, y = i*0.0145, AY0+0.15+j*0.0145
        grid.append((x, y))
def in_poly(pt, poly):
    x, y = pt; c = False; n_ = len(poly)
    for k in range(n_):
        (x1, y1), (x2, y2) = poly[k], poly[(k+1) % n_]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
    return c
def near_poly(pt, poly, d):
    return any((Vector(pt)-Vector(q)).length < d for q in poly)
grid = [g_ for g_ in grid if in_poly(g_, outl) and not in_poly(g_, hole) and not near_poly(g_, outl, 0.008) and not near_poly(g_, hole, 0.006)]
pts2 = outl+hole+grid; no, nhl = len(outl), len(hole)
edges = [(k, (k+1) % no) for k in range(no)]+[(no+k, no+(k+1) % nhl) for k in range(nhl)]
faces_c = [list(range(no)), list(range(no, no+nhl))]
res_ = delaunay_2d_cdt([Vector(q) for q in pts2], edges, faces_c, 1, 1e-6)
vco = res_[0]
tri = [f for f in res_[2] if len(f) == 3 and in_poly(tuple(sum((vco[i] for i in f), Vector((0, 0)))/3), outl)
       and not in_poly(tuple(sum((vco[i] for i in f), Vector((0, 0)))/3), hole)]
P3 = [skin_off(v.x, v.y) for v in vco]
dm = MB()
ctr = skin_off(0.0, AY0+0.15)-nh*0.2
F3 = []
for f in tri:
    if len(f) < 3: continue
    q = [P3[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0])
    F3.append(tuple(f) if nrm.dot(-nh) > 0 else tuple(reversed(f)))      # face the cockpit
dm.add([tuple(p) for p in P3], F3, 'M_DocPanel', smooth=True)
# handle cup: walls 7 mm deep into the door + floor
cr0 = [skin_off(x, y) for x, y in hole]; cr1 = [skin_off(x, y)+nh*0.007 for x, y in hole]
nH = len(hole); Vc = cr0+cr1; Fc = [(k, (k+1) % nH, nH+(k+1) % nH, nH+k) for k in range(nH)]
cc = sum(cr0, Vector())/nH
q = [Vc[i] for i in Fc[0]]
if ((q[1]-q[0]).cross(q[2]-q[0])).dot(cc-(q[0]+q[2])/2) < 0: Fc = [tuple(reversed(f)) for f in Fc]
Fc.append(tuple(range(nH, 2*nH)))
fl = [Vc[i] for i in Fc[-1]]
if ((fl[1]-fl[0]).cross(fl[2]-fl[0])).dot(-nh) < 0: Fc[-1] = tuple(reversed(Fc[-1]))
dm.add([tuple(v) for v in Vc], Fc, 'M_DocPanel', smooth=False)
for (hx, hy) in ((0.010, 0.062), (0.045, -0.085)):                     # two small holes (dark discs)
    c_ = skin_off(hx, hy, 0.0003); v_, f_ = cylinder(c_+nh*0.0004, c_-nh*0.0002, 0.0032, n=16); dm.add(v_, f_, 'M_DocHole', smooth=False)
ob = dm.build("CKPT_DocDoor_Inner", C_SW, frame=Wd, sharp=40, recalc=False); made.append(ob.name)
ob["detail"] = ("Inside of the LH document door (UHQ photo: light panel at the back of the alcove with a handle cup and a latch lever, two "
                "small holes), following the skin %.0f mm inboard of it; exterior = FUS_DocHatch (dia 0.18 m, opens inward) - ESTIMATED" % (D_SKIN*1000))
door = ob
cfl = skin_off(cx, cy+ch/2-0.018)+nh*0.007                              # latch pivot on the cup floor near its top
Wl = Wd.copy(); Wl.translation = cfl
lm = MB(); la = Acc(Wl, lm)
la.add(lathe([(0.0, 0.0), (0.0, 9.0), (5.0, 8.0), (6.0, 0.0)], 24, mat='M_DocLatch'), True)                  # pivot boss
la.add(prism([(x, y-26.0) for x, y in rr_loop(9.0, 27.0, 7.5, 4)], 0.5, 6.0, bev=1.5, nb=2, mats=('M_DocLatch',)*3), True)   # lever
la.add(box(-6.5, 6.5, -50.0, -40.0, 5.5, 7.0, 'M_DocLatchRed', r=1.5))                                       # red tab
lo = lm.build("CKPT_DocDoor_Latch", C_SW, frame=Wl, sharp=40); made.append(lo.name)
lo.parent = door; lo.matrix_parent_inverse = door.matrix_world.inverted()
lo["detail"] = "Document-door latch lever (black, red tab) in the handle cup (UHQ photo); origin on the pivot - ESTIMATED"
lo["control"] = 'DOC_DOOR_LATCH'; lo["motion"] = 'rotation_euler.z: 0 latched, 90 deg unlatched (INFERRED)'; lo["rest"] = '0'
# retaining cable + clips + knob along the bottom of the door panel  [UHQ]
cm_ = MB()
cab = [skin_off(x, y, z) for x, y, z in ((0.118, -0.128, 0.006), (0.060, -0.126, 0.007), (0.0, -0.124, 0.007), (-0.055, -0.128, 0.008), (-0.092, -0.134, 0.012))]
v_, f_ = tube(cab, 0.0012, 8); cm_.add(v_, f_, 'M_DocCable', smooth=True)
for x_ in (0.055, 0.015):
    v_, f_ = cylinder(skin_off(x_, -0.126, 0.0), skin_off(x_, -0.126, 0.005), 0.0045, n=6); cm_.add(v_, f_, 'M_DocClip', smooth=False)
kn = skin_off(-0.100, -0.136, 0.0)
v_, f_ = cylinder(kn+nh*0.002, kn-nh*0.016, 0.0095, n=24); cm_.add(v_, f_, 'M_DocLatch', smooth=True)
ob = cm_.build("CKPT_DocDoor_Cable", C_SW, sharp=40); made.append(ob.name)
ob["detail"] = "Door retaining cable with two clips and a black knob along the bottom of the door panel (UHQ photo) - ESTIMATED"
# =================================================================== 5. tiller -> build_tiller.py (v4, 2026-10-11: TMJ Furnishing p25 + tan photos)
_gt = {'__name__': '__main__'}; exec(open(SCR+r"\build_tiller.py", encoding="utf-8").read(), _gt); made += _gt['TILLER']['made']
_ls = bpy.data.scenes.get('_LEG_SCENE')
if _ls: bpy.data.scenes.remove(_ls)
vl.update()
# =================================================================== checks
OT = {n: wtree(bpy.data.objects[n]) for n in made if bpy.data.objects.get(n) and len(bpy.data.objects[n].data.polygons)}
FIX = ["CKPT_Liner", "CKPT_SideConsole_L", "CKPT_StowageLid_L", "CKPT_ConsoleFwdUnit_L", "CKPT_PanelWing_L", "CKPT_Seat_L", "FUS_Body",
       "FUS_DocHatch", "CKPT_MaskNiche_L", "CKPT_EFBMount_L"]
FT = {n: wtree(bpy.data.objects[n]) for n in FIX if bpy.data.objects.get(n)}
X = {}
for a, t in OT.items():
    for b, tf in FT.items():
        k = len(t.overlap(tf))
        if k: X[a+"|"+b] = k
bpy.ops.wm.save_mainfile()
result = {"skin_fit_rms_mm": round(SK_RMS*1000, 2), "hatch_zmin_was": round(zmin, 4), "overlaps": X, "alcove_depth_floor_mm": round(depth_c*1000, 1), "lining_plane_n": [round(c, 3) for c in nl], "hits": len(hits),
          "made": made, "t": round(time.time()-T0, 1)}
