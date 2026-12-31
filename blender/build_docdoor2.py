# DO328JET - LH DOCUMENT HATCH v2: round plug door that opens, alcove re-placed (2026-10-11, v0.59f).  Supersedes build_docdoor.py
# sections 1-4 (its section 5 = build_tiller.py is run on its own).  AIRFRAME geometry (not registered): run after _register /
# liner_earcut UNDO (it edits CKPT_Liner and its CKPT_Liner__src copy), before liner_earcut runs again (_tex1run step 1.5).
# the author (2026-10-11): "Yes please to the document door" + "compare with the TMJ furnishings ref photo and detail the rest of the lh
# side"; asked where the hatch should go: "Hatch at STA 3.63" (exterior side photo).
# SOURCES
#   [EXT]  ref/Left Side.jpg through its solved camera (tools/side/cam_ls, 3.7 px rms on fuselage features): hatch centre STA 3.627,
#          WL 2.552 (the model had 3.719 / 2.576); GPU-door photo agrees (just aft of the A-post, below the side window).
#   [TMJ]  TMJ Furnishing p25 (camera photosolve/tmj): the alcove floor ~0.05-0.08 m above the console top, the round door fills the
#          alcove width, its top hidden by the arch; latch plate at the top centre, three small holes, two cable clips + a knob on
#          the floor; the alcove ~0.26 m wide, arch top ~0.26 m above the floor.
#   [DUSK] refphotos/docdoor/docdoor_open_dusk.jpg: open = daylight through the round hole and the door swung DOWN inboard about
#          its bottom edge, its white outer skin facing up -> a plug door (larger than the skin hole) hinged at the bottom.
# OBJECTS
#   FUS_DocHatch          exterior plate (rebuilt at the new centre, 8 mm), origin = hinge frame; clip doc_door (RX 0 -> OPEN_DEG)
#   CUTN_DocHatch         skin cutter (CUT_Nose -> FUS_Body NoseCuts) moved to the new centre
#   CKPT_DocDoor_Inner    inside of the door: disc dia 2*RD, raised latch pad, latch slot, three holes, rim; origin = hinge frame
#                         (X forward along the hinge, Y up the door, Z into the cockpit); clip doc_door, click = open / close
#   CKPT_DocDoor_Latch    child: black lever with a red tab hanging in the slot; clip doc_latch (RX 0 latched -> -60 pulled out), click
#   CKPT_DocDoor_Frame    dark ring from the back-wall hole out to the skin hole (what you see round the open hatch)
#   CKPT_DocBackWall      light back wall of the alcove round the door
#   CKPT_DocAlcove        alcove walls / floor / arched ceiling from the lining to the back wall (level floor)
#   CKPT_DocDoor_Cable    retaining cable, two clips and the black knob on the alcove floor
#   CKPT_DocAlcoveFill    lining-colour panel closing what the v1 alcove cut left open outside the new opening
# v0.66 (2026-10-14, the author: 'You can go for it' after review/v065_dochatch_refphotos.jpg + the DenverAir close 3/4 photo): hatch centre
#   STA 3.627 / WL 2.552 -> 3.665 / 2.630.  Five photos agree the hatch top is only 0.61-0.72 hatch diameters under the window glass (ours
#   was 1.2); the stripped-fuselage side photo (camera solved without the windows) gives 3.659 / 2.629, the DenverAir 3/4 photo 3.681 /
#   2.599 (both the same 0.26 m aft / 0.116 m above the AOA vane).  Alcove: the door now sits in its upper part (TMJ p25: latch near
#   the arch top, floor ~0.05-0.08 m above the console top): floor b -0.103 -> -0.150 (WL 2.480), arch top 0.160 -> 0.107 (WL 2.737,
#   under the LH panel ledge 2.742) - in the cockpit the alcove moves only ~3 cm.  Lining: v3 cut (the v2 opening is kept as
#   LIN['doc_v2_outline']; the fill panel closes v1 + v2 minus v3) applied to CKPT_Liner and its source meshes.
import bpy, bmesh, math, time, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import numpy as np
T0 = time.time()
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
PALETTE.update({'M_CkLiner': (0.66, 0.70, 0.74, 1), 'M_DocPanel': (0.78, 0.79, 0.80, 1), 'M_DocLatch': (0.03, 0.03, 0.035, 1),
                'M_DocLatchRed': (0.60, 0.05, 0.05, 1), 'M_DocCable': (0.30, 0.20, 0.12, 1), 'M_DocClip': (0.85, 0.85, 0.86, 1),
                'M_DocHole': (0.02, 0.02, 0.02, 1), 'M_DocFrame': (0.10, 0.10, 0.11, 1), 'M_DocGap': (0.03, 0.03, 0.035, 1)})
for k_ in ('M_DocPanel', 'M_DocLatch', 'M_DocLatchRed', 'M_DocCable', 'M_DocClip', 'M_DocHole', 'M_DocFrame', 'M_DocGap'):
    m_ = mat(k_); m_.diffuse_color = PALETTE[k_]
scn = bpy.context.scene; vl = bpy.context.view_layer
C_CK = bpy.data.collections["INT_Cockpit"]
C_SW = bpy.data.collections.get("INT_SideWall") or C_CK
OPEN_DEG = float(globals().get('OPEN_DEG', 58.0))   # v0.59f: 60 deg is the most before the door edge meets the tiller (check after the chain)
HATCH_C = Vector((1.092, 3.665, 2.630))                 # [EXT] v0.66 (was 1.105 / 3.627 / 2.552)
R_HOLE, GAP = 0.090, 0.003                              # skin hole / plate gap (nose_geom DOC_HATCH)
RD = 0.097                                              # plug door radius (> skin hole: it seals from inside)
D_SKIN = 0.016                                          # door inner face / back wall: 16 mm inboard of the inner skin (v1)
AW, B0, BTOP = 0.260, -0.150, 0.107                     # alcove opening: width, floor, arch top (b about the hatch centre)  [TMJ]
                                                        # v0.66: was -0.103 / 0.160 (door now in the upper part, arch under the ledge)
RA = AW/2; BS = BTOP-RA                                 # arch radius, springline
R = {'warn': []}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        for ch in list(o.children): kill(ch.name)
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def bvh_of(o, world=True):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [(oe.matrix_world @ v.co) if world else v.co.copy() for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
def tomb(w, b0, btop, n_arc=24, n_side=4, n_bot=10):
    """tombstone outline (a aft, b up), CCW seen from the cockpit side is irrelevant - consistent order"""
    ra = w/2; bs = btop-ra; P = []
    for k in range(n_bot): P.append((-w/2+w*k/n_bot, b0))                       # bottom, fwd -> aft
    for k in range(n_side): P.append((w/2, b0+(bs-b0)*k/n_side))                  # aft side up
    for k in range(n_arc): t = math.pi*k/n_arc; P.append((ra*math.cos(t), bs+ra*math.sin(t)))
    for k in range(n_side): P.append((-w/2, bs-(bs-b0)*k/n_side))                 # fwd side down
    return P
def circ2(r, n, c=(0.0, 0.0)): return [(c[0]+r*math.cos(2*math.pi*k/n), c[1]+r*math.sin(2*math.pi*k/n)) for k in range(n)]
def in_poly(pt, poly):
    x, y = pt; c = False; n_ = len(poly)
    for k in range(n_):
        (x1, y1), (x2, y2) = poly[k], poly[(k+1) % n_]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
    return c
def cdt_fill(outer, holes, extra=()):
    """triangles (index lists into the returned 2-D points) inside 'outer' and outside every hole"""
    pts = list(outer); edges = [(k, (k+1) % len(outer)) for k in range(len(outer))]
    for h in holes:
        o = len(pts); pts += list(h); edges += [(o+k, o+(k+1) % len(h)) for k in range(len(h))]
    pts += list(extra)
    res = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-7)
    vco = [(v.x, v.y) for v in res[0]]; tris = []
    for f in res[2]:
        if len(f) != 3: continue
        c = (sum(vco[i][0] for i in f)/3, sum(vco[i][1] for i in f)/3)
        if in_poly(c, outer) and not any(in_poly(c, h) for h in holes): tris.append(tuple(f))
    return vco, tris

# =================================================================== 1. skin (FUS_Body without its nose cuts), new hatch frame  [EXT]
fb = bpy.data.objects["FUS_Body"]; nc = fb.modifiers.get("NoseCuts"); was = nc.show_viewport if nc else None
if nc: nc.show_viewport = False; nc.show_render = False
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
body_me = bpy.data.meshes.new_from_object(fb.evaluated_get(dg)); body_me.transform(fb.matrix_world)
if nc: nc.show_viewport = was; nc.show_render = True
BVH = BVHTree.FromPolygons([v.co.copy() for v in body_me.vertices], [tuple(p.vertices) for p in body_me.polygons])
def radial(p):
    zc = 1.95+0.55*min(max((p.y-2.3)/2.2, 0.0), 1.0)
    return Vector((p.x, 0.0, p.z-zc)).normalized()
def outward(p, n):
    ref = Vector((0.0, p.y, 2.0 if p.y > 1.9 else 1.85))
    return n if n.dot(p-ref) > 0 else -n
def snap(p):
    p = Vector(p); rd = radial(p); loc, n, i, d = BVH.ray_cast(p+rd*0.6, -rd, 1.2)
    if loc is None: loc, n, i, d = BVH.find_nearest(p)
    return loc, outward(loc, n.normalized())
def basis(n, fwd=Vector((0, -1, 0))):
    u = (fwd-n*fwd.dot(n)).normalized(); v = n.cross(u).normalized(); return u, v
def snap_avg(p, r=0.04):
    loc, n = snap(p); acc = Vector()
    for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (0, 0)):
        u, v = basis(n); l2, n2 = snap(loc+u*dx+v*dy); acc += n2
    return loc, acc.normalized()
C0, n0 = snap_avg(HATCH_C, 0.04); u0, v0 = basis(n0)
upv = (Vector((0, 0, 1))-n0*n0.z).normalized(); fwv = upv.cross(n0).normalized()
if fwv.y < 0: fwv = -fwv                                               # a = aft
nh = Vector((n0.x, n0.y, 0.0)).normalized()                            # level depth direction (outward)
def wp(a, b, d=0.0): return C0+fwv*a+upv*b+n0*d
# inner skin: ray from inboard along +n0 (first hit = inner surface of the Skin solidify), smoothed with a quadratic in (a, b)
_S = []
for i in range(-10, 11):
    for j in range(-10, 11):
        a, b = i*0.02, j*0.02; o = wp(a, b, -0.20); h = BVH.ray_cast(o, n0, 0.4)
        if h[0] is not None: _S.append((a, b, (h[0]-o).dot(n0)-0.20))
_A = np.array([[1, a, b, a*a, a*b, b*b] for a, b, d in _S]); _b = np.array([d for a, b, d in _S])
SK, *_ = np.linalg.lstsq(_A, _b, rcond=None); R['inner_skin_fit_rms_mm'] = round(float(np.sqrt(np.mean((_A @ SK-_b)**2)))*1000, 2)
def d_in(a, b): return SK[0]+SK[1]*a+SK[2]*b+SK[3]*a*a+SK[4]*a*b+SK[5]*b*b    # inner-skin offset along n0 (negative = inboard)
def skin_in(a, b): return wp(a, b, d_in(a, b))
def panel(a, b, extra=0.0): return wp(a, b, d_in(a, b)-D_SKIN-extra)          # door inner face / back wall (extra = more inboard)
R['skin_thickness_mm'] = round(-d_in(0, 0)*1000, 1)
# lining surface: quadratic x(y, z) fitted to CKPT_Liner vertices round the alcove (outside both openings)
LIN = bpy.data.objects["CKPT_Liner"]; LM = LIN.matrix_world
_L = []
for v in LIN.data.vertices:
    p = LM @ v.co
    if p.x > 0.85 and 3.36 <= p.y <= 4.00 and 2.30 <= p.z <= 2.78 and not (3.45 <= p.y <= 3.92 and 2.33 <= p.z <= 2.76): _L.append(p)
_A2 = np.array([[1, p.y, p.z, p.y*p.y, p.y*p.z, p.z*p.z] for p in _L]); _b2 = np.array([p.x for p in _L])
LK, *_ = np.linalg.lstsq(_A2, _b2, rcond=None); R['lining_fit'] = dict(n=len(_L), rms_mm=round(float(np.sqrt(np.mean((_A2 @ LK-_b2)**2)))*1000, 2))
def lin_x(y, z): return LK[0]+LK[1]*y+LK[2]*z+LK[3]*y*y+LK[4]*y*z+LK[5]*z*z
_le = LIN.evaluated_get(bpy.context.evaluated_depsgraph_get()); _lm = _le.to_mesh()
LBVH = BVHTree.FromPolygons([LIN.matrix_world @ v.co for v in _lm.vertices], [tuple(pl.vertices) for pl in _lm.polygons]); _le.to_mesh_clear()
R['lining_ray_miss'] = 0
def to_lining(P, off=0.0):
    """move P along nh (level) onto the lining surface (its cockpit-side face); off > 0 = that far inboard of it.
    v0.66: ray cast onto the lining itself - the quadratic fit was up to 95 mm off round the v0.66 opening (liner_relief bulge)"""
    h = LBVH.ray_cast(P-nh*0.30, nh, 0.60)
    if h[0] is not None: return h[0]-nh*off
    R['lining_ray_miss'] += 1
    Q = P.copy()
    for _ in range(4):
        t = (Q.x-lin_x(Q.y, Q.z))/nh.x; Q = Q-nh*t
    return Q-nh*off
R['hatch_centre'] = [round(c, 4) for c in C0]; R['alcove_depth_mm'] = round((panel(0, B0)-to_lining(panel(0, B0))).length*1000, 1)

# =================================================================== 2. exterior: skin cutter + plate at the new centre
circ = circ2(1.0, 48)
def prism_vf(r, d0, d1):
    r0 = [C0+u0*(r*a)+v0*(r*b)+n0*d0 for a, b in circ]; r1 = [C0+u0*(r*a)+v0*(r*b)+n0*d1 for a, b in circ]
    V = [tuple(p) for p in r0+r1]; n_ = len(circ)
    F = [(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)]+[tuple(reversed(range(n_))), tuple(range(n_, 2*n_))]
    return V, F
def fresh_mesh(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
cut = bpy.data.objects.get("CUTN_DocHatch")
V, F = prism_vf(R_HOLE, -0.15, 0.15); cme = fresh_mesh("CUTN_DocHatch", V, F)
if cut is None:
    cut = bpy.data.objects.new("CUTN_DocHatch", cme); bpy.data.collections["CUT_Nose"].objects.link(cut); cut.display_type = 'WIRE'; cut.hide_render = True
else:
    old = cut.data; cme.materials.append(old.materials[0] if old.materials else None); cut.data = cme
    if old.users == 0: bpy.data.meshes.remove(old)
cut.matrix_world = Matrix.Identity(4); cme.name = "CUTN_DocHatch"
# hinge frame: X forward along the door's bottom edge, Y up the door, Z into the cockpit; origin on the door's inner face at its bottom
Xh = -fwv; Yh = upv; Zh = Xh.cross(Yh).normalized()
Ph = panel(0.0, -RD)
Wh = Matrix(((Xh.x, Yh.x, Zh.x, Ph.x), (Xh.y, Yh.y, Zh.y, Ph.y), (Xh.z, Yh.z, Zh.z, Ph.z), (0, 0, 0, 1)))
assert Wh.to_3x3().determinant() > 0 and Zh.dot(n0) < 0
# plate = skin intersected with a (r - gap) prism, trimmed to 8 mm
tmp = bpy.data.objects.new("_tmp_body", body_me); scn.collection.objects.link(tmp)
V, F = prism_vf(R_HOLE-GAP, -0.15, 0.15); pme = fresh_mesh("_tmp_cut", V, F)
pc = bpy.data.objects.new("_tmp_cut", pme); scn.collection.objects.link(pc)
bo = tmp.modifiers.new("X", 'BOOLEAN'); bo.operation = 'INTERSECT'; bo.object = pc
try: bo.solver = 'MANIFOLD'
except Exception: bo.solver = 'EXACT'
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
hme = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.objects.remove(pc, do_unlink=True); bpy.data.meshes.remove(pme)
Fh = Matrix(((u0.x, v0.x, n0.x, C0.x), (u0.y, v0.y, n0.y, C0.y), (u0.z, v0.z, n0.z, C0.z), (0, 0, 0, 1)))   # local z = out of the skin
hme.transform(Fh.inverted())
bm = bmesh.new(); bm.from_mesh(hme)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, -0.008), plane_no=(0, 0, 1), clear_inner=True)
bd = [e for e in bm.edges if e.is_boundary]
if bd: bmesh.ops.holes_fill(bm, edges=bd, sides=0)
bm.to_mesh(hme); bm.free(); hme.transform(Wh.inverted() @ Fh)
H = bpy.data.objects.get("FUS_DocHatch")
if H is None:
    H = bpy.data.objects.new("FUS_DocHatch", hme); bpy.data.collections["EXT_Nose"].objects.link(H)
else:
    old = H.data; H.data = hme
    if old.users == 0: bpy.data.meshes.remove(old)
hme.name = "FUS_DocHatch"; hme.materials.clear()
for s_ in fb.material_slots: hme.materials.append(s_.material)
H.matrix_world = Wh
bpy.data.meshes.remove(body_me)
H["detail"] = ("Document hatch (v0.59f): round, dia %.2f m, centre STA %.3f / WL %.3f from the exterior side photo (was 3.719 / 2.576); "
               "plug door opening INWARD, hinged at its bottom (dusk photo: swung down, outer skin up) - outer skin plate 8 mm; inside "
               "= CKPT_DocDoor_Inner (same hinge, same clip)" % (2*(R_HOLE-GAP), C0.y, C0.z))
H["open_motion"] = "clip doc_door: rotation about local X (bottom hinge), 0 -> %.0f deg into the cockpit (L:DO328_DOC_DOOR)" % OPEN_DEG
H["msfs_node"] = 1; H["anim_clip"] = 'doc_door'; H["anim_kind"] = 'RX'; H["anim_keys"] = [0.0, OPEN_DEG/2, OPEN_DEG]

# =================================================================== 3. lining: cut the new opening, close the rest of the v1 opening
old_front = []
if LIN.get('doc_v1_outline'):                                          # stored on the first run (re-runs see the new alcove)
    f_ = list(LIN['doc_v1_outline']); old_front = [Vector(f_[i:i+3]) for i in range(0, len(f_), 3)]
else:
    oa = bpy.data.objects.get("CKPT_DocAlcove")
    if oa is not None and LIN.get('doc_alcove_cut', 0) != 2:
        Mo = oa.matrix_world; nfr = len(oa.data.vertices)//2
        old_front = [Mo @ oa.data.vertices[i].co for i in range(nfr)]
        LIN['doc_v1_outline'] = [round(c, 6) for p_ in old_front for c in p_]
def ab(P): d = P-C0; return (d.dot(fwv), d.dot(upv))
NEW = tomb(AW, B0, BTOP)
new_front = [to_lining(panel(a, b)) for a, b in NEW]
# v0.66: where the ray finds no lining (inside the old v1 / v2 holes) use the median lining depth of the hits (ring stays in one band)
_dep = [(panel(a, b)-q).dot(nh) for (a, b), q in zip(NEW, new_front)]
_hit = [LBVH.ray_cast(panel(a, b)-nh*0.30, nh, 0.60)[0] is not None for a, b in NEW]
_md = sorted(d_ for d_, h_ in zip(_dep, _hit) if h_)
_md = _md[len(_md)//2] if _md else 0.022
new_front = [q if h_ else panel(a, b)-nh*_md for (a, b), q, h_ in zip(NEW, new_front, _hit)]
R['front_ring'] = dict(hits=sum(_hit), n=len(NEW), median_depth_mm=round(_md*1000, 1))
CUT_V = 3                                                              # v0.66: lining cut version for the current opening
old2_front = []
if LIN.get('doc_v2_outline'):
    f_ = list(LIN['doc_v2_outline']); old2_front = [Vector(f_[i:i+3]) for i in range(0, len(f_), 3)]
elif LIN.get('doc_alcove_cut', 0) == 2:                                # first v0.66 run: the v0.59f alcove front ring = the v2 opening
    oa = bpy.data.objects.get("CKPT_DocAlcove")
    if oa is not None:
        Mo = oa.matrix_world; nfr = len(oa.data.vertices)//2
        old2_front = [Mo @ oa.data.vertices[i].co for i in range(nfr)]
        LIN['doc_v2_outline'] = [round(c, 6) for p_ in old2_front for c in p_]
if LIN.get('doc_alcove_cut', 0) != CUT_V:
    # v0.66: a deep prism from 0.25 m on the cockpit side to the back wall (the lining is cut wherever it crosses the alcove tube; the
    # old v1 / v2 holes leave no lining to land a thin ring on)
    # (planar: a prism whose rings follow the curved door plane came out as a broken operand - EXACT emptied the lining)
    _P0 = panel(0, 0); _d0 = (_P0-C0).dot(nh)
    def _pl(a, b, d): return C0+fwv*a+upv*b+nh*(_d0+d)
    ring_a = [_pl(a, b, -0.25) for a, b in NEW]; ring_b = [_pl(a, b, 0.03) for a, b in NEW]; n_ = len(NEW)
    ca = sum(ring_a, Vector())/n_; cb = sum(ring_b, Vector())/n_                     # v0.66: caps as triangle fans (non-planar n-gon caps
    V = [tuple(p) for p in ring_a+ring_b]+[tuple(ca), tuple(cb)]                    # can leave the prism inside-out -> the EXACT cut
    F = [(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)]                   # emptied the lining in the first v0.66 run)
    F += [((k+1) % n_, k, 2*n_) for k in range(n_)]+[(n_+k, n_+(k+1) % n_, 2*n_+1) for k in range(n_)]
    cme2 = fresh_mesh("_CUT_DocAlcove3", V, F)
    co = bpy.data.objects.new("_CUT_DocAlcove3", cme2); scn.collection.objects.link(co)
    bmc = bmesh.new(); bmc.from_mesh(cme2); bmesh.ops.triangulate(bmc, faces=bmc.faces[:])
    vol = sum(f.verts[0].co.dot(f.verts[1].co.cross(f.verts[2].co)) for f in bmc.faces)/6.0
    if vol < 0:
        for f in bmc.faces: f.normal_flip()
    R['lining_cutter'] = dict(n=n_, vol_l=round(abs(vol)*1000, 3), flipped=vol < 0, manifold=all(e.is_manifold for e in bmc.edges))
    bmc.to_mesh(cme2); bmc.free()
    def apply_cut(obj):                                                # EXACT difference applied on the object (as v0.59f)
        md = obj.modifiers.new("doc_alcove3", 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co
        vl.objects.active = obj
        with bpy.context.temp_override(object=obj, active_object=obj):
            bpy.ops.object.modifier_apply(modifier=md.name)
    cuts = {}
    nv0 = len(LIN.data.vertices); keep_me = LIN.data.copy(); keep_me.name = '_lin_pre_v066'
    apply_cut(LIN); nv1 = len(LIN.data.vertices); cuts[LIN.data.name] = (nv0, nv1)
    if nv1 < 0.9*nv0 or nv1 > 1.5*nv0:                                  # a failed EXACT cut empties an open shell - put it back, stop
        bad = LIN.data; LIN.data = keep_me; keep_me.name = bad.name; bpy.data.meshes.remove(bad)
        bpy.data.objects.remove(co, do_unlink=True); bpy.data.meshes.remove(cme2)
        raise RuntimeError('lining cut failed: %d -> %d verts (restored)' % (nv0, nv1))
    bpy.data.meshes.remove(keep_me)
    # liner_earcut / liner_relief start from these source meshes: carry the cut over (a copy on a temp object, applied, swapped in)
    for sn in ('CKPT_Liner__src', 'CKPT_Liner__src_prerelief'):
        sm = bpy.data.meshes.get(sn)
        if sm is None or sm is LIN.data: continue
        cp = sm.copy(); t = bpy.data.objects.new("__tmp_doccut", cp); scn.collection.objects.link(t); t.matrix_world = LIN.matrix_world
        n0_ = len(cp.vertices); apply_cut(t); n1_ = len(cp.vertices); bpy.data.objects.remove(t, do_unlink=True)
        if n1_ < 0.9*n0_ or n1_ > 1.5*n0_:
            bpy.data.meshes.remove(cp); R['warn'].append('%s cut failed (%d -> %d) - left uncut' % (sn, n0_, n1_)); continue
        sm.name = sn+'__old'; sm.use_fake_user = False
        cp.name = sn; cp.use_fake_user = True
        for k_ in sm.keys(): cp[k_] = sm[k_]
        if sm.users == 0: bpy.data.meshes.remove(sm)
        cuts[sn] = (n0_, n1_)
    bpy.data.objects.remove(co, do_unlink=True); bpy.data.meshes.remove(cme2)
    LIN['doc_alcove_cut'] = CUT_V; R['lining_cut'] = cuts
else:
    R['lining_cut'] = 'already v%d' % CUT_V
# fill panel: the v1 opening (+8 mm) minus the new one, on the lining 0.4 mm proud
kill("CKPT_DocAlcoveFill")
def hull2(P):                                                          # convex hull (monotone chain), CCW
    P = sorted(set((round(x, 7), round(y, 7)) for x, y in P))
    def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for p_ in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p_) <= 0: lo.pop()
        lo.append(p_)
    for p_ in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p_) <= 0: up.pop()
        up.append(p_)
    return lo[:-1]+up[:-1]
if old_front or old2_front:
    def grow(P, d, c):
        out = []
        for x, y in P:
            vx, vy = x-c[0], y-c[1]; L = math.hypot(vx, vy) or 1.0; out.append((x+vx/L*d, y+vy/L*d))
        return out
    ALL = []
    for fr_ in (old_front, old2_front):                                # v0.66: v1 and v2 openings, each grown 8 mm
        if not fr_: continue
        O_ = [ab(p) for p in fr_]; c_ = (sum(p[0] for p in O_)/len(O_), sum(p[1] for p in O_)/len(O_)); ALL += grow(O_, 0.008, c_)
    ALL += grow(NEW, 0.010, (0.0, (B0+BTOP)/2))                      # the hole must lie inside the outer boundary
    H_ = hull2(ALL)
    outer = []                                                         # resample the hull every 8 mm (CDT boundary)
    for k in range(len(H_)):
        a_, b_ = H_[k], H_[(k+1) % len(H_)]; n_ = max(1, int(math.hypot(b_[0]-a_[0], b_[1]-a_[1])/0.008))
        outer += [(a_[0]+(b_[0]-a_[0])*t/n_, a_[1]+(b_[1]-a_[1])*t/n_) for t in range(n_)]
    hole = grow(NEW, -0.0008, (0.0, (B0+BTOP)/2))
    grid = [(i*0.012, j*0.012) for i in range(-30, 31) for j in range(-25, 26)]
    grid = [g for g in grid if in_poly(g, outer) and not in_poly(g, hole)
            and min(math.hypot(g[0]-q[0], g[1]-q[1]) for q in outer+hole) > 0.005]
    vco, tris = cdt_fill(outer, [hole], grid)
    if tris:
        # v0.66: points over the old holes find no lining - give them the inverse-distance depth of the hits round them
        _B = [C0+fwv*a+upv*b for a, b in vco]
        _H = [LBVH.ray_cast(q-nh*0.30, nh, 0.60)[0] for q in _B]
        _ok = [(vco[i], (_H[i]-_B[i]).dot(nh)) for i in range(len(vco)) if _H[i] is not None]
        def _idw(ab_):
            ws_ = 0.0; ds_ = 0.0
            for (a2, b2), d2 in _ok:
                w_ = 1.0/((a2-ab_[0])**2+(b2-ab_[1])**2+1e-6)**1.5; ws_ += w_; ds_ += w_*d2
            return ds_/ws_
        P3 = [(_H[i]-nh*0.0004) if _H[i] is not None else ((_B[i]+nh*(_idw(vco[i])-0.0004)) if _ok else to_lining(_B[i], 0.0004)) for i in range(len(vco))]
        R['fill_hits'] = [len(_ok), len(vco)]
        Ftri = []
        for f in tris:
            q = [P3[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0])
            Ftri.append(f if nrm.dot(-nh) > 0 else tuple(reversed(f)))
        used = sorted({i for f in Ftri for i in f}); remap = {i: k for k, i in enumerate(used)}
        fm = MB(); fm.add([tuple(P3[i]) for i in used], [tuple(remap[i] for i in f) for f in Ftri], 'M_CkLiner', smooth=True)
        ob = fm.build("CKPT_DocAlcoveFill", C_SW, recalc=False, sharp=None)
        ob["detail"] = ("Lining-colour panel over what the v1 (STA 3.59-3.87, floor WL 2.376) and v0.59f alcove cuts leave open outside the "
                        "v0.66 opening (their convex hull + 8 mm), 0.4 mm proud of the lining (build_docdoor2.py)")
        R['fill_tris'] = len(Ftri)
else:
    R['warn'].append('no v1 alcove to close (CKPT_DocAlcove missing)')

# =================================================================== 4. alcove walls / floor / ceiling, back wall, door frame ring
for n_ in ("CKPT_DocAlcove", "CKPT_DocDoor_Inner", "CKPT_DocDoor_Latch", "CKPT_DocDoor_Cable", "CKPT_DocBackWall", "CKPT_DocDoor_Frame"): kill(n_)
made = []
fr = [p-nh*0.002 for p in new_front]; bk = [panel(a, b, -0.001) for a, b in NEW]; n_ = len(NEW)
V = [tuple(p) for p in fr+bk]; F = [(k+n_, (k+1) % n_+n_, (k+1) % n_, k) for k in range(n_)]
axis_c = (sum(fr, Vector())+sum(bk, Vector()))/(2*n_)
q = [Vector(V[i]) for i in F[n_//2]]
if ((q[1]-q[0]).cross(q[2]-q[0])).dot(axis_c-sum(q, Vector())/4) < 0: F = [tuple(reversed(f)) for f in F]
ob = MB().add(V, F, 'M_CkLiner', smooth=False).build("CKPT_DocAlcove", C_SW, recalc=False, sharp=30); made.append(ob.name)
ob["detail"] = ("Document alcove v0.59f [TMJ]: tombstone %.2f wide, floor %.3f below / arch top %.3f above the hatch centre (floor WL %.3f, "
                "%.0f mm deep), level floor, lining colour" % (AW, -B0, BTOP, panel(0, B0).z, R['alcove_depth_mm']))
# back wall: tombstone (2 mm under the walls) minus the door hole (2 mm gap)
outer = tomb(AW+0.004, B0-0.002, BTOP+0.002, 32, 6, 12); hole = circ2(RD+0.002, 72)
grid = [(i*0.012, j*0.012) for i in range(-12, 13) for j in range(-10, 16)]
grid = [g for g in grid if in_poly(g, outer) and not in_poly(g, hole) and min(math.hypot(g[0]-q_[0], g[1]-q_[1]) for q_ in outer+hole) > 0.004]
vco, tris = cdt_fill(outer, [hole], grid)
P3 = [panel(a, b) for a, b in vco]; Ftri = []
for f in tris:
    q = [P3[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0]); Ftri.append(f if nrm.dot(-n0) > 0 else tuple(reversed(f)))
ob = MB().add([tuple(p) for p in P3], Ftri, 'M_DocPanel', smooth=True).build("CKPT_DocBackWall", C_SW, recalc=False, sharp=None); made.append(ob.name)
ob["detail"] = "Back wall of the document alcove round the round door (light panel, 2 mm gap to the door) [TMJ]"
# frame ring: back-wall hole -> inner skin (dark), then the step down to the skin hole
fmb = MB(); NC = 72; cr = circ2(1.0, NC)
def ring_pts(r, depth_from_inner):    # depth_from_inner > 0 = inboard of the inner skin
    return [wp(r*a, r*b, d_in(r*a, r*b)-depth_from_inner) for a, b in cr]
skin_t = max(-d_in(0.0, 0.0), 0.0015)
rings = [ring_pts(RD+0.002, D_SKIN+0.0005), ring_pts(RD+0.002, 0.0), ring_pts(R_HOLE+0.0005, 0.0), ring_pts(R_HOLE+0.0005, -(skin_t-0.001))]
Vf = [tuple(p) for r_ in rings for p in r_]; Ff = []
for i in range(len(rings)-1):
    for k in range(NC): Ff.append((i*NC+k, i*NC+(k+1) % NC, (i+1)*NC+(k+1) % NC, (i+1)*NC+k))
fmb.add(Vf, Ff, 'M_DocFrame', smooth=False)
ob = fmb.build("CKPT_DocDoor_Frame", C_SW, recalc=False, sharp=30); made.append(ob.name)
# faces must look at the hatch axis / into the cockpit: flip if the first band faces outward
me = ob.data; p0 = me.polygons[0]; cpos = ob.matrix_world @ p0.center; nrm = ob.matrix_world.to_3x3() @ p0.normal
if nrm.dot(wp(0, 0)-cpos) < 0:
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
ob["detail"] = "Dark frame ring of the hatch opening: back-wall hole (dia %.3f) to the inner skin, then the step to the skin hole (dia %.2f)" % (2*(RD+0.002), 2*R_HOLE)

# =================================================================== 5. the door (inside), latch, holes
WhI = Wh.inverted()
def door_pt(a, b, extra=0.0): return WhI @ panel(a, b, extra)                  # door-local (hinge frame) metres
dm = MB()
# inner face: polar grid on the panel surface, with the latch pad / slot cut out (pad built on top)
PAD = (0.0, 0.030, 0.064, 0.098, 0.010)                                       # pad centre a, b, w, h, corner r   [TMJ]
SLOT = (0.0, 0.054, 0.034, 0.044, 0.006)                                      # latch slot in the pad top
pad_loop = [(PAD[0]+x, PAD[1]+y) for x, y in rr_loop(PAD[2]/2, PAD[3]/2, PAD[4], 4)]
slot_loop = [(SLOT[0]+x, SLOT[1]+y) for x, y in rr_loop(SLOT[2]/2, SLOT[3]/2, SLOT[4], 4)]
HOLES = [(0.054, 0.022), (-0.053, 0.033), (0.020, -0.062)]                    # three small holes  [TMJ]
disc = circ2(RD, 96)
grid = [(i*0.011, j*0.011) for i in range(-9, 10) for j in range(-9, 10)]
grid = [g for g in grid if math.hypot(*g) < RD-0.004 and not in_poly(g, pad_loop) and min(math.hypot(g[0]-q_[0], g[1]-q_[1]) for q_ in pad_loop) > 0.003
        and all(math.hypot(g[0]-hx, g[1]-hy) > 0.006 for hx, hy in HOLES)]
hole_loops = [circ2(0.0032, 12, h) for h in HOLES]
vco, tris = cdt_fill(disc, [pad_loop]+hole_loops, grid)
P3 = [door_pt(a, b) for a, b in vco]; Ftri = []
for f in tris:
    q = [P3[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0]); Ftri.append(f if nrm.z > 0 else tuple(reversed(f)))
dm.add([tuple(p) for p in P3], Ftri, 'M_DocPanel', smooth=True)
for hx, hy in HOLES:                                                          # dark hole bottoms 3 mm in
    hl = circ2(0.0032, 12, (hx, hy)); r0 = [door_pt(a, b) for a, b in hl]; r1 = [door_pt(a, b, -0.003) for a, b in hl]
    Vh = [tuple(p) for p in r0+r1]; m_ = len(hl)
    Fh_ = [(k, m_+k, m_+(k+1) % m_, (k+1) % m_) for k in range(m_)]+[tuple(range(2*m_-1, m_-1, -1))]
    dm.add(Vh, Fh_, 'M_DocHole', smooth=False)
# pad: raised 3 mm, walls; slot 5 mm deep into the pad (dark), floor
def lift(loop, extra): return [door_pt(a, b, extra) for a, b in loop]
pr0 = lift(pad_loop, 0.0); pr1 = lift(pad_loop, 0.003); m_ = len(pad_loop)
dm.add([tuple(p) for p in pr0+pr1], [(k, (k+1) % m_, m_+(k+1) % m_, m_+k) for k in range(m_)], 'M_DocPanel', smooth=False)
grid = [(PAD[0]+i*0.008, PAD[1]+j*0.008) for i in range(-5, 6) for j in range(-7, 8)]
grid = [g for g in grid if in_poly(g, pad_loop) and not in_poly(g, slot_loop) and min(math.hypot(g[0]-q_[0], g[1]-q_[1]) for q_ in pad_loop+slot_loop) > 0.003]
vco, tris = cdt_fill(pad_loop, [slot_loop], grid)
P3 = [door_pt(a, b, 0.003) for a, b in vco]; Ftri = []
for f in tris:
    q = [P3[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0]); Ftri.append(f if nrm.z > 0 else tuple(reversed(f)))
dm.add([tuple(p) for p in P3], Ftri, 'M_DocPanel', smooth=False)
sr0 = lift(slot_loop, 0.003); sr1 = lift(slot_loop, -0.002); m_ = len(slot_loop)
dm.add([tuple(p) for p in sr0+sr1], [(k, m_+k, m_+(k+1) % m_, (k+1) % m_) for k in range(m_)]+[tuple(range(2*m_-1, m_-1, -1))], 'M_DocGap', smooth=False)
# rim (door edge) from the inner face out to the inner skin, and the back face
rim0 = [door_pt(a, b) for a, b in disc]; rim1 = [WhI @ wp(a, b, d_in(a, b)) for a, b in disc]; m_ = len(disc)
dm.add([tuple(p) for p in rim0+rim1], [(k, m_+k, m_+(k+1) % m_, (k+1) % m_) for k in range(m_)], 'M_DocGap', smooth=True)
cb = WhI @ wp(0, 0, d_in(0, 0))
dm.add([tuple(p) for p in rim1]+[tuple(cb)], [((k+1) % m_, k, m_) for k in range(m_)], 'M_DocPanel', smooth=False)
door = dm.build("CKPT_DocDoor_Inner", C_SW, frame=None, recalc=False, sharp=40)
door.matrix_world = Wh; made.append(door.name)
door["detail"] = ("Inside of the LH document door v0.59f [TMJ]: round plug door dia %.3f (skin hole %.2f), light, raised latch pad with the "
                  "latch slot at the top, three small holes; hinged at its bottom edge (origin, local X), opens %.0f deg into the cockpit "
                  "with FUS_DocHatch (clip doc_door, L:DO328_DOC_DOOR) - sizes ESTIMATED" % (2*RD, 2*R_HOLE, OPEN_DEG))
door["control"] = 'DOC_DOOR'; door["motion"] = 'rotation_euler.x 0 -> %.0f deg (bottom hinge)' % OPEN_DEG; door["rest"] = '0 (closed)'
door["msfs_node"] = 1; door["anim_clip"] = 'doc_door'; door["anim_kind"] = 'RX'; door["anim_keys"] = [0.0, OPEN_DEG/2, OPEN_DEG]
# latch lever: pivot near the slot top, lever hanging down in the slot, red tab; rotates in the door plane (local Z)
piv = panel(SLOT[0], SLOT[1]+SLOT[3]/2-0.009, 0.001)
Wl = Matrix(((Xh.x, Yh.x, Zh.x, piv.x), (Xh.y, Yh.y, Zh.y, piv.y), (Xh.z, Yh.z, Zh.z, piv.z), (0, 0, 0, 1)))
lm = MB(); la = Acc(Wl, lm)
la.add(lathe([(-1.0, 0.0), (-1.0, 6.0), (3.0, 5.5), (4.0, 0.0)], 20, mat='M_DocLatch'), True)                       # pivot boss
la.add(prism([(x, y-15.0) for x, y in rr_loop(6.5, 17.0, 5.0, 4)], 0.5, 4.5, bev=1.2, nb=2, mats=('M_DocLatch',)*3), True)
la.add(box(-5.5, 5.5, -33.0, -27.0, 4.0, 5.5, 'M_DocLatchRed', r=1.2))                                             # red tab
lo = lm.build("CKPT_DocDoor_Latch", C_SW, frame=Wl, sharp=40); made.append(lo.name)
lo.parent = door; lo.matrix_parent_inverse = door.matrix_world.inverted()
lo["detail"] = "Document-door latch lever (black, red tab) in the slot at the top of the latch pad [TMJ] [UHQ]; origin on the pivot"
lo["control"] = 'DOC_DOOR_LATCH'; lo["motion"] = 'rotation_euler.x 0 latched -> -60 deg (lever pulled out of its slot = unlatched, INFERRED)'; lo["rest"] = '0'
lo["msfs_node"] = 1; lo["anim_clip"] = 'doc_latch'; lo["anim_kind"] = 'RX'; lo["anim_keys"] = [0.0, -30.0, -60.0]
# cable on the alcove floor near the back wall: from the aft wall to the clips, the black knob on the floor  [TMJ]
def floor_pt(a, depth_from_back, up=0.0):
    P = panel(a, B0)-nh*depth_from_back; return P+Vector((0, 0, 1))*up
cm_ = MB()
DEP = R['alcove_depth_mm']/1000.0                                              # floor depth (lining -> back wall)
cab = [floor_pt(0.128, 0.004, 0.0015), floor_pt(0.090, 0.005, 0.0015), floor_pt(0.050, 0.006, 0.0016), floor_pt(0.025, 0.007, 0.0016),
       floor_pt(0.004, min(0.010, DEP*0.45), 0.0016)]
v_, f_ = tube(cab, 0.0013, 8); cm_.add(v_, f_, 'M_DocCable', smooth=True)
for a_ in (0.050, 0.025):
    c_ = floor_pt(a_, 0.0055, 0.0); v_, f_ = cylinder(c_, c_+Vector((0, 0, 0.007)), 0.0035, n=8); cm_.add(v_, f_, 'M_DocClip', smooth=False)
kn = floor_pt(-0.012, min(0.014, DEP*0.55), 0.0); v_, f_ = cylinder(kn-Vector((0, 0, 0.001)), kn+Vector((0, 0, 0.011)), min(0.0065, DEP*0.25), n=20)
cm_.add(v_, f_, 'M_DocLatch', smooth=True)
ob = cm_.build("CKPT_DocDoor_Cable", C_SW, sharp=40); made.append(ob.name)
ob["detail"] = "Door retaining cable, two white clips and a black knob on the alcove floor [TMJ] - ESTIMATED"

# =================================================================== 6. checks: the open door vs the cockpit (needs the registered tiller / console)
def door_open_overlaps(deg, names):
    Mr = Wh @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Wh.inverted()
    dme = door.data; Vd = [Mr @ (Wh @ v.co) for v in dme.vertices]; Td = BVHTree.FromPolygons(Vd, [tuple(p.vertices) for p in dme.polygons])
    out = {}
    for n_ in names:
        o = bpy.data.objects.get(n_)
        if o is None or o.type != 'MESH': continue
        k = len(Td.overlap(bvh_of(o)))
        if k: out[n_] = k
    return out
CHK = ['CKPT_Tiller', 'CKPT_Tiller_Knob', 'CKPT_SideConsole_L', 'CKPT_StowageLid_L', 'CKPT_TillerPlacard', 'CKPT_MicCord_L', 'CKPT_DocAlcove',
       'CKPT_DocBackWall', 'CKPT_Liner', 'CKPT_DocDoor_Frame', 'CKPT_ConsLt_L', 'CKPT_HandMic_L']
R['open_overlaps'] = {str(d): door_open_overlaps(d, CHK) for d in (0.0, OPEN_DEG/2, OPEN_DEG)}
R['closed_overlaps_static'] = {}
for n_ in ('CKPT_DocAlcove', 'CKPT_DocBackWall', 'CKPT_DocDoor_Frame', 'CKPT_DocDoor_Cable', 'CKPT_DocAlcoveFill'):
    o = bpy.data.objects.get(n_)
    if o is None: continue
    t_ = bvh_of(o); hits = {}
    for m_n in ('CKPT_SideConsole_L', 'CKPT_StowageLid_L', 'CKPT_Tiller', 'CKPT_ConsLt_L', 'CKPT_HandMic_L', 'CKPT_MicHolder_L', 'CKPT_EFBMount_L'):
        mo = bpy.data.objects.get(m_n)
        if mo is not None and mo.type == 'MESH':
            k = len(t_.overlap(bvh_of(mo)))
            if k: hits[m_n] = k
    if hits: R['closed_overlaps_static'][n_] = hits
R.update(made=made, door_centre=[round(c, 4) for c in panel(0, 0)], hinge=[round(c, 4) for c in Ph], floor_wl=round(panel(0, B0).z, 4),
         arch_top_wl=round(panel(0, BTOP).z, 4), open_deg=OPEN_DEG, t=round(time.time()-T0, 1))
vl.update()
DOCDOOR2 = R
result = R
