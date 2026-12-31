# DO328JET - CREW ROOF HATCH, OUTSIDE HANDLE v3 (2026-10-14; v2 2026-10-13).  Run after build_cuts.py (HATCH_Roof bake) and door_anim.py
# (hatch_crew clip); idempotent, the scene at frame 0 (hatch closed).  SAVE only with g['SAVE'] = True.
# the author: 'here's the emergency escape hatch. It should have a handle on the outside' + two AMSA air-to-air photos (reference only) +
# TMJ Doors Fig. (crew hatch components); v2: 'Right side makes a 90 deg angle and the left side is an arc', 'the handle is covered by a
# glass pane that should be flush with the surface of the fuselage'.
# TMJ Doors, Crew Hatch: opened from outside 'by breaking the glass and turning the hand lever counter-clockwise'; 'the fairing has an
# acrylic glass pane ... may be broken in a defined corner by hand'; 'the external hand lever below the glass pane is connected to the
# locking shaft by connecting rods and a bellcrank'; 'a label on the fairing shows how the hatch is opened from the outside'.
# Photos (both read the same way): window in the hatch's aft half, square corner at its forward-LEFT (+BL) corner, straight forward and
# left edges, the aft-right part one big arc; red lever under the glass along the left edge.  Read as: lever pivots at the square
# corner, stowed pointing aft, turned counter-clockwise (seen from above) through the arc to point right.  ~0.19 m across x ~0.15 m
# fore-aft, bounding-box centre ~0.06 m aft of the hatch centre - ESTIMATED from the photos against the 0.52 x 0.49 m hatch.
# v3 (placement check, tools/hatchpos: both AMSA photos solved on the cockpit glazing, grey-level profiles along projected roof lines):
# window STA 4.53-4.735 (straight forward edge), BL -0.135..+0.055 -> 190 x 205 mm, 40 mm RIGHT of the hatch centreline (the 328JET
# top view also shows it right of centre), aft-right arc ~150 mm radius; lever 140 mm.  Bounding-box centre 57.5 mm aft of the hatch
# centre (hatch moved to STA 4.575 by move_roofhatch.py).
#   - recess: Boolean 'ExtRecess' (DIFFERENCE, EXACT, materials TRANSFER) on HATCH_Roof with CUT_RoofHatchRecess (child of the hatch,
#     so it follows the hatch_crew clip; hidden, excluded from export by its CUT prefix); new faces get M_GripDark; 18 mm deep (the
#     modelled hatch shell is 21 mm)
#   - HATCH_Roof_ExtPane (child): 4 mm acrylic pane, top ON the hatch's outer surface (projected), 0.3 mm inside the recess walls;
#     M_LandingLens (the exporter's clear-cover glass, alpha 0.12)
#   - HATCH_Roof_ExtHandle (child): red lever along the left edge on a grey hub at the square corner, its top 10.5 mm below the local skin (v3)
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
hatch = bpy.data.objects["HATCH_Roof"]
for m in [m for m in hatch.modifiers if m.name == "ExtRecess"]: hatch.modifiers.remove(m)
for n in ("CUT_RoofHatchRecess", "HATCH_Roof_ExtHandle", "HATCH_Roof_ExtPane"):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
vl.update()
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); parent.children.link(c)
    return c
cuts = bpy.data.collections.get("CUTTERS") or coll("CUTTERS", scn.collection)
C_CUT = coll("CUT_RoofHatch", cuts)
C_DOORS = hatch.users_collection[0]
mm = 0.001
REC = dict(dv=0.0575, du=-0.040, w=0.190, l=0.205, depth=0.018)                   # dv = aft of / du = left of the hatch centre (bounding box)
# corner radii (u, v) in the order aft-left, aft-right, fwd-right, fwd-left (u = +BL = left, v = aft)
CORNERS = [(0.015, 0.015), (0.150, 0.150), (0.012, 0.012), (0.005, 0.005)]
PANE = dict(t=0.004, inset=0.0003)
HUB = dict(u=0.070, v=-0.0805, r=0.014, bolt=0.008)                                 # pivot near the square (forward-left) corner
LEV = dict(len=0.140, w=0.034, t=0.006, top=0.0105)                                  # stowed pointing aft; top below the skin plane
# ---- frame on the outer skin at the recess centre (hatch closed)
M = hatch.matrix_world
T = BVHTree.FromPolygons([M @ v.co for v in hatch.data.vertices], [tuple(p.vertices) for p in hatch.data.polygons])
c0 = M.translation.copy()                                                          # hatch origin (BL 0, STA 4.52)
h = T.ray_cast(Vector((REC.get('du', 0.0), c0.y+REC['dv'], 5.0)), Vector((0, 0, -1)), 3.0)
P0, N = h[0].copy(), h[1].normalized()
if N.z < 0: N = -N
ev = (Vector((0, 1, 0))-N*N.y).normalized()                                       # fore-aft (aft +) in the skin plane
eu = ev.cross(N).normalized()                                                      # lateral; make it point to +BL (left)
if eu.x < 0: eu = -eu
def S(u, v):
    """v3: point on the hatch's own outer surface under (u, v) - depths are measured from the local skin, not the tangent plane
    (the roof's curvature along the window put the lever's forward end 0.7 mm under the pane)"""
    q = P0+eu*u+ev*v+N*0.05; r = T.ray_cast(q, -N, 0.2)
    return r[0].copy() if r[0] is not None else P0+eu*u+ev*v
def W(u, v, d): return S(u, v)-N*d                                                 # d = depth below the local skin
def outline(inset=0.0):
    """window outline (u, v): rectangle w x l with elliptical corners CORNERS (square forward-left, big arc aft-right), inset inward"""
    w2, l2 = REC['w']/2-inset, REC['l']/2-inset; pts = []
    for (su, sv, a0), (ru, rv) in zip(((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)), CORNERS):
        ru, rv = max(ru-inset, 0.0005), max(rv-inset, 0.0005); cu, cv = su*(w2-ru), sv*(l2-rv); n = max(3, int(24*max(ru, rv)/0.1)+3)
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((cu+ru*math.cos(a), cv+rv*math.sin(a)))
    out = []                                                                       # v3: straight runs every 10 mm (the floor / pane follow
    for i in range(len(pts)):                                                      # the curved roof only between points)
        a, b = pts[i], pts[(i+1) % len(pts)]; m = max(1, int(math.hypot(b[0]-a[0], b[1]-a[1])/0.010+0.5))
        out += [(a[0]+(b[0]-a[0])*k/m, a[1]+(b[1]-a[1])*k/m) for k in range(m)]
    clean = []
    for p in out:
        if not clean or math.hypot(p[0]-clean[-1][0], p[1]-clean[-1][1]) > 1e-6: clean.append(p)
    if math.hypot(clean[0][0]-clean[-1][0], clean[0][1]-clean[-1][1]) < 1e-6: clean.pop()
    return clean
def mat(name, rgba, rough=0.5, metal=0.0):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.diffuse_color = rgba
        m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
        if b: b.inputs["Base Color"].default_value = rgba; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
        m.metallic = metal; m.roughness = rough                                      # the exporter reads the viewport values
    return m
M_REC = bpy.data.materials.get("M_GripDark") or mat("M_GripDark", (0.08, 0.08, 0.085, 1), 0.6)
M_RED = bpy.data.materials.get("M_HandleRed") or mat("M_HandleRed", (0.65, 0.04, 0.03, 1), 0.45)
M_HUB = bpy.data.materials.get("M_HatchHub") or mat("M_HatchHub", (0.45, 0.46, 0.48, 1), 0.4, 1.0)
M_HUB.metallic = 1.0; M_HUB.roughness = 0.4
M_PANE = bpy.data.materials.get("M_LandingLens") or mat("M_LandingLens", (0.90, 0.93, 0.96, 0.12), 0.05)
def build(name, verts, faces, mats, fmat, coll_):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
    for m in mats: me.materials.append(m)
    for i, p in enumerate(me.polygons): p.material_index = fmat[i]
    me.validate(); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll_.objects.link(o)
    o.parent = hatch; o.matrix_parent_inverse = hatch.matrix_world.inverted()
    return o
# ---- cutter: 20 mm above the skin down to a floor that follows the skin (v3: CDT grid, 10 mm) - a flat floor through the outline
# points lies deeper than 18 mm under the crowned middle and cut through the 20 mm hatch shell
from mathutils.geometry import delaunay_2d_cdt
def inside2d(p, poly):
    x, y = p; c = False; m_ = len(poly)
    for i in range(m_):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % m_]
        if (y1 > y) != (y2 > y) and x < x1+(y-y1)*(x2-x1)/(y2-y1): c = not c
    return c
B = outline(); n = len(B); g = 0.010
pts = list(B)
for i in range(-12, 13):
    for j in range(-14, 15):
        q = (i*g, j*g)
        if inside2d(q, B) and min(math.hypot(q[0]-a_[0], q[1]-a_[1]) for a_ in B) > 0.6*g: pts.append(q)
vo, eo, fo, ov, oe, of_ = delaunay_2d_cdt([Vector(p) for p in pts], [(i, (i+1) % n) for i in range(n)], [], 2, 1e-9)   # 2 = inside the outline only
o2 = {}
for oi, lst in enumerate(ov):
    for k in lst: o2[k] = oi
bot = [W(p.x, p.y, REC['depth']) for p in vo]; nb_ = len(bot)
V = bot+[W(u, v, -0.020) for (u, v) in B]
F = [tuple(f) for f in fo]                                                        # (a centroid filter dropped slivers on the straight edge -> open cutter)
F += [(o2[k], o2[(k+1) % n], nb_+(k+1) % n, nb_+k) for k in range(n)]+[tuple(nb_+k for k in range(n))]
cut = build("CUT_RoofHatchRecess", V, F, [M_REC], [0]*len(F), C_CUT); cut.display_type = 'WIRE'; cut.hide_render = True
b = hatch.modifiers.new("ExtRecess", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.operand_type = 'OBJECT'; b.object = cut
b.material_mode = 'TRANSFER'
if hatch.data.materials.find(M_REC.name) < 0: hatch.data.materials.append(M_REC)     # the exporter reads the object's slots: the recess
                                                                                    # faces keep M_GripDark only if the hatch has that slot
# ---- handle: hub (cylinder down to the floor) + lever (rounded bar, half-round ends) pointing aft + bolt head on the pivot
V = []; F = []; FM = []
def cyl(cu, cv, r, d0, d1, mi, seg=24):
    o_ = len(V)
    for k in range(seg):
        a = 2*math.pi*k/seg; V.append(W(cu+r*math.cos(a), cv+r*math.sin(a), d0)); V.append(W(cu+r*math.cos(a), cv+r*math.sin(a), d1))
    for k in range(seg):
        k2 = (k+1) % seg; F.append((o_+2*k, o_+2*k2, o_+2*k2+1, o_+2*k+1)); FM.append(mi)
    F.append(tuple(o_+2*k for k in range(seg))); FM.append(mi); F.append(tuple(o_+2*k+1 for k in reversed(range(seg)))); FM.append(mi)
cyl(HUB['u'], HUB['v'], HUB['r'], LEV['top']+LEV['t']-0.001, REC['depth']-0.0005, 1)
cyl(HUB['u'], HUB['v'], HUB['bolt'], LEV['top']-0.001, LEV['top']+0.001, 1, 16)
a_ = Vector((0.0, 1.0)); p_ = Vector((-1.0, 0.0)); hw = LEV['w']/2
E0 = Vector((HUB['u'], HUB['v'])); E1 = E0+a_*LEV['len']
# v3: the lever's top / bottom are strips every 10 mm + fans at the round ends (one 18-gon cap was a chord under the curved roof
# and its bottom came through the hatch's inner face)
nseg = max(2, int(round(LEV['len']/0.010)))
Ls = [E0+a_*(LEV['len']*k/nseg)+p_*hw for k in range(nseg+1)]                    # p_ side
Rs = [E0+a_*(LEV['len']*k/nseg)-p_*hw for k in range(nseg+1)]
arc0 = [E0+(a_*math.cos(t)+p_*math.sin(t))*hw for t in [math.pi/2+math.pi*k/8 for k in range(1, 8)]]     # p_ -> back -> -p_
arc1 = [E1+(a_*math.cos(t)+p_*math.sin(t))*hw for t in [-math.pi/2+math.pi*k/8 for k in range(1, 8)]]    # -p_ -> front -> p_
P2 = Ls+Rs+arc0+arc1+[E0, E1]; nl = nseg+1
iL = lambda k: k; iR = lambda k: nl+k; iA0 = lambda k: 2*nl+k; iA1 = lambda k: 2*nl+7+k; iE0 = 2*nl+14; iE1 = iE0+1
cap = [(iL(k), iL(k+1), iR(k+1), iR(k)) for k in range(nseg)]
fan0 = [iL(0)]+[iA0(k) for k in range(7)]+[iR(0)]
fan1 = [iR(nseg)]+[iA1(k) for k in range(7)]+[iL(nseg)]
cap += [(iE0, fan0[k], fan0[k+1]) for k in range(len(fan0)-1)]+[(iE1, fan1[k], fan1[k+1]) for k in range(len(fan1)-1)]
ring = fan0+[iR(k) for k in range(1, nseg)]+fan1+[iL(k) for k in range(nseg-1, 0, -1)]   # boundary loop
o_ = len(V); m2 = len(P2)
V += [W(q.x, q.y, LEV['top']) for q in P2]+[W(q.x, q.y, LEV['top']+LEV['t']) for q in P2]
for f in cap:
    F.append(tuple(o_+i for i in f)); FM.append(0); F.append(tuple(o_+m2+i for i in reversed(f))); FM.append(0)
for k in range(len(ring)):
    a, b = ring[k], ring[(k+1) % len(ring)]; F.append((o_+a, o_+b, o_+m2+b, o_+m2+a)); FM.append(0)
hd = build("HATCH_Roof_ExtHandle", V, F, [M_RED, M_HUB], FM, C_DOORS)
hd["detail"] = ("Crew hatch external hand lever under the breakable acrylic pane (TMJ Doors, Crew Hatch; AMSA photos): red lever pivoting at the "
                "window's square forward-left corner, stowed pointing aft, turned counter-clockwise to open; window %.0f x %.0f mm, %.0f mm aft of "
                "the hatch centre, %.0f mm deep (limited by the 21 mm hatch shell) - sizes ESTIMATED" % (REC['w']/mm, REC['l']/mm, REC['dv']/mm, REC['depth']/mm))
# ---- pane: top on the hatch's own outer surface (base mesh, before the recess), 4 mm thick, 0.3 mm inside the walls
B2 = outline(PANE['inset']); n2 = len(B2); top = []
for (u, v) in B2:
    q = W(u, v, -0.03); r = T.ray_cast(q, -N, 0.1)
    top.append(r[0].copy() if r[0] is not None else W(u, v, 0.0))
cu_ = sum(u for u, v in B2)/n2; cv_ = sum(v for u, v in B2)/n2
r = T.ray_cast(W(cu_, cv_, -0.03), -N, 0.1); ctop = r[0].copy() if r[0] is not None else W(cu_, cv_, 0.0)
V = top+[p-N*PANE['t'] for p in top]+[ctop, ctop-N*PANE['t']]                   # fan centres (top follows the skin's curve)
F = [(k, (k+1) % n2, n2+(k+1) % n2, n2+k) for k in range(n2)]
F += [(2*n2, k, (k+1) % n2) for k in range(n2)]+[(2*n2+1, n2+(k+1) % n2, n2+k) for k in range(n2)]
pane = build("HATCH_Roof_ExtPane", V, F, [M_PANE], [0]*len(F), C_DOORS)
pane["detail"] = ("Crew hatch acrylic glass pane over the external hand lever, flush with the fairing; 'may be broken in a defined corner by "
                  "hand' (TMJ Doors).  4 mm, ESTIMATED")
hatch["ext_handle"] = "v2 2026-10-13: recess Boolean 'ExtRecess' (CUT_RoofHatchRecess) + HATCH_Roof_ExtHandle + HATCH_Roof_ExtPane"
vl.update()
# ---- checks: hatch still closed (no holes through the inner face), handle inside the recess, below the skin
dg = bpy.context.evaluated_depsgraph_get(); he = hatch.evaluated_get(dg); hm = he.to_mesh()
bm = bmesh.new(); bm.from_mesh(hm); nb = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
TH = BVHTree.FromPolygons([he.matrix_world @ v.co for v in hm.vertices], [tuple(p.vertices) for p in hm.polygons]); he.to_mesh_clear()
hits = []
q = W(0, 0, -0.05)
for k in range(4):
    r = TH.ray_cast(q, -N, 0.3)
    if r[0] is None: break
    hits.append(round((r[0]-P0).dot(-N)*1000, 1)); q = r[0]-N*1e-4
# lever / bolt tops vs the pane bottom (clearance along N), pane top vs the skin
PB = BVHTree.FromPolygons([pane.matrix_world @ v.co for v in pane.data.vertices], [tuple(p.vertices) for p in pane.data.polygons])
clr = []
for v in hd.data.vertices:
    q = hd.matrix_world @ v.co; r = PB.ray_cast(q, N, 0.05)
    if r[0] is not None: clr.append((r[0]-q).length)
ch = {'non_manifold_edges': nb, 'depths_mm_at_centre': hits, 'lever_to_pane_min_mm': round(min(clr)*1000, 2) if clr else None}
if globals().get('SAVE', False): bpy.ops.wm.save_mainfile()
result = {'made': ["CUT_RoofHatchRecess", "HATCH_Roof_ExtHandle", "HATCH_Roof_ExtPane"], 'checks': ch, 'P0': list(P0), 'N': list(N)}
