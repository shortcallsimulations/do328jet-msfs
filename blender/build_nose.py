# DO328JET  -  NOSE DETAILS (v9, 2026-10-05).  Pipeline step 10 (after build_tail.py).
#   * FUS_Radome: separate GFRP radome STA 1.500-2.050 (FR1), baked from the FUS_Body skin, origin on an (inferred)
#     vertical hinge line on the RH side of FR1; FUS_RadomeDetails (6 bonded lightning-diverter strips with end buttons,
#     2 rotary-hook push-button releases on the LH side) is parented to it.
#   * FUS_Wiper_L/R (hub + arm + blade, origin on the splined-shaft hub), PROBE_Pitot_L/R/STBY, PROBE_AOA_L/R (vane,
#     origin on its rotation axis), PROBE_TAT (LH), PROBE_IceDetector (RH), LIGHT_WingInsp_L/R, FUS_StaticS3_L,
#     FUS_PortLow_R, FUS_DocHatch (+ well), FUS_ExtPwrDoor (+ recess).
#   * Adds its own "NoseCuts" boolean (collection CUT_Nose: radome joint, document hatch, external-power door) at the
#     END of the FUS_Body stack (Mirror, Skin, Cuts, MLGBay, NLGBay, APUCuts, NoseCuts).
# Data and sources: nose_geom.py.   Frame: X = BL (+ = LEFT), Y = STA, Z = WL.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
NG = {}; exec(open(SCR+r"\nose_geom.py", encoding="utf-8").read(), NG)
CG = {}; exec(open(SCR+r"\cockpit_geom.py", encoding="utf-8").read(), CG)
SOLVER = 'MANIFOLD'
scn = bpy.context.scene; vl = bpy.context.view_layer
TAG = "nose_v9"

def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c
def kill(o):
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
C_CUTTERS = coll("CUTTERS", scn.collection)
C_CUTN = coll("CUT_Nose", C_CUTTERS)
C_EXT = bpy.data.collections["EXT"]
C_NOSE = coll("EXT_Nose", C_EXT)
C_FUS = get_coll("EXT_Fuselage")
C_MISC = get_coll("EXT_Misc")
for o in list(C_CUTN.objects): kill(o)
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
for n in ("_tmp_body", "_tmp_cut"):
    o = bpy.data.objects.get(n)
    if o: kill(o)

def mat(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough; return m
M_CUT = mat("M_Cutter", (1.0, 0.25, 0.1, 0.35))
M_STRIP = mat("M_DiverterStrip", (0.16, 0.16, 0.17, 1), 0.7, 0.45)
M_HOLE = mat("M_HoleDark", (0.02, 0.02, 0.02, 1), 0.0, 0.8)
M_WIPER = mat("M_WiperBlack", (0.025, 0.025, 0.025, 1), 0.3, 0.5)
M_RUBBER = mat("M_WiperRubber", (0.02, 0.02, 0.02, 1), 0.0, 0.8)
M_PROBE = mat("M_ProbeDark", (0.06, 0.06, 0.06, 1), 0.6, 0.4)
M_PLATE = mat("M_ProbePlate", (0.35, 0.35, 0.36, 1), 0.8, 0.35)
M_INLET = mat("M_InletDark", (0.03, 0.03, 0.03, 1), 0.0, 0.9)
M_LENS = mat("M_LensClear", (0.95, 0.95, 0.92, 0.6), 0.0, 0.05)
M_FRAME = mat("M_LightBase", (0.15, 0.15, 0.15, 1), 0.6, 0.4)
M_PORT = mat("M_PortRing", (0.55, 0.55, 0.56, 1), 0.9, 0.3)
M_INSIDE = mat("M_WellDark", (0.08, 0.08, 0.08, 1), 0.0, 0.9)
M_CONN = mat("M_ConnDark", (0.10, 0.10, 0.11, 1), 0.2, 0.6)
M_CHROME = mat("M_LightReflector", (0.8, 0.8, 0.82, 1), 1.0, 0.15)
M_PRIMER = mat("M_FR1Primer", (0.55, 0.60, 0.45, 1), 0.0, 0.7)
M_RADAR = mat("M_RadarGrey", (0.45, 0.46, 0.48, 1), 0.3, 0.5)

# ------------------------------------------------------------------ FUS_Body skin (without this script's cuts)
fb = bpy.data.objects["FUS_Body"]
for m in list(fb.modifiers):
    if m.name in ("NoseCuts", "RadomeCut"): fb.modifiers.remove(m)
vl.update()
dg = bpy.context.evaluated_depsgraph_get()
fbe = fb.evaluated_get(dg)
body_me = bpy.data.meshes.new_from_object(fbe)
body_me.transform(fb.matrix_world)
BODY_MATS = [s.material for s in fb.material_slots]
BV = [v.co.copy() for v in body_me.vertices]
BVH = BVHTree.FromPolygons(BV, [tuple(p.vertices) for p in body_me.polygons])

def outward(p, n):
    ref = Vector((0.0, p.y, 2.0 if p.y > 1.9 else 1.85))
    if p.y < 1.9: ref = Vector((0.0, p.y+0.4, 1.85))
    return n if n.dot(p-ref) > 0 else -n
def radial(p):
    zc = 1.95+0.55*min(max((p.y-2.3)/2.2, 0.0), 1.0)      # nose centre line rising to the tube centre (WL 2.5)
    return Vector((p.x, 0.0, p.z-zc)).normalized()
def snap(p):
    """outer-skin point + outward normal: ray cast inward along the local radial (never lands on the inner skin)"""
    p = Vector(p); rd = radial(p)
    loc, n, i, d = BVH.ray_cast(p+rd*0.6, -rd, 1.2)
    if loc is None: loc, n, i, d = BVH.find_nearest(p)
    return loc, outward(loc, n.normalized())
def snap_avg(p, r=0.02):
    """skin point + normal averaged over a small patch (smoother orientation for mounts)"""
    loc, n = snap(p); acc = Vector()
    for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (0, 0)):
        u, v = basis(n)
        l2, n2 = snap(loc+u*dx+v*dy); acc += n2
    return loc, acc.normalized()
def ray_down(x, y, z0=3.8):
    loc, n, i, d = BVH.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))
    return loc, outward(loc, n.normalized())
def basis(n, fwd=Vector((0, -1, 0))):
    """u = forward direction projected into the tangent plane, v = n x u"""
    u = (fwd-n*fwd.dot(n)).normalized(); v = n.cross(u).normalized(); return u, v
def frame_matrix(origin, x, z):
    z = z.normalized(); x = (x-z*x.dot(z)).normalized(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = origin; return M
def mirror_pt(p, s): return (s*p[0], p[1], p[2])

class MB:
    def __init__(self): self.v = []; self.f = []; self.m = []; self.mats = []
    def add(self, V, F, material):
        if material not in self.mats: self.mats.append(material)
        mi = self.mats.index(material); o = len(self.v)
        self.v += [tuple(p) for p in V]; self.f += [tuple(o+i for i in f) for f in F]; self.m += [mi]*len(F)
    def build(self, name, colls, origin=None, smooth=True, sharp=40, recalc=True):
        M = origin if origin is not None else Matrix.Identity(4)
        Mi = M.inverted()
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(Mi @ Vector(p)) for p in self.v], [], self.f); me.update()
        for mm in self.mats: me.materials.append(mm)
        for p, mi in zip(me.polygons, self.m): p.material_index = mi
        if recalc:
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(name, me); o.matrix_world = M
        for c in colls: c.objects.link(o)
        o["tag"] = TAG
        return o

# ------------------------------------------------------------------ primitive builders (world space)
def loop_tube(rings, cap0=True, cap1=True):
    """rings: list of equal-length closed point loops -> closed tube"""
    V = []; F = []; n = len(rings[0])
    for r in rings: V += [tuple(p) for p in r]
    for j in range(len(rings)-1):
        for k in range(n):
            a = j*n+k; b = j*n+(k+1) % n; F.append((a, b, b+n, a+n))
    if cap0: F.append(tuple(reversed(range(n))))
    if cap1: F.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    return V, F
def circle(c, a1, a2, r, n=24):
    return [c+(a1*math.cos(2*math.pi*k/n)+a2*math.sin(2*math.pi*k/n))*r for k in range(n)]
def cylinder(c0, c1, r0, r1=None, n=24, cap0=True, cap1=True):
    r1 = r0 if r1 is None else r1
    ax = (c1-c0).normalized(); a1 = ax.orthogonal().normalized(); a2 = ax.cross(a1)
    return loop_tube([circle(c0, a1, a2, r0, n), circle(c1, a1, a2, r1, n)], cap0, cap1)
def dome(c, ax, r, h, n=24, nl=6):
    """ellipsoidal cap on base circle (centre c, radius r), height h along ax"""
    ax = ax.normalized(); a1 = ax.orthogonal().normalized(); a2 = ax.cross(a1)
    rings = []
    for i in range(nl):
        ph = 0.5*math.pi*i/nl
        rings.append(circle(c+ax*(h*math.sin(ph)), a1, a2, r*math.cos(ph), n))
    V, F = loop_tube(rings, True, False)
    top = len(V); V.append(tuple(c+ax*h)); m = len(rings)-1
    for k in range(n): F.append((m*n+k, m*n+(k+1) % n, top))
    return V, F
def rrect(w, h, r, n=6):
    pts = []; r = min(r, w/2-1e-4, h/2-1e-4)
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    return pts
def prism2d(loop, c, u, v, n, d0, d1):
    r0 = [c+u*a+v*b+n*d0 for a, b in loop]; r1 = [c+u*a+v*b+n*d1 for a, b in loop]
    return loop_tube([r0, r1])
def naca_lens(c, t, m=10):
    """symmetric 4-digit section, LE at 0: list of (x, y) around the contour"""
    up = []
    for k in range(m+1):
        x = 0.5*(1-math.cos(math.pi*k/m))
        yt = 5*t*(0.2969*math.sqrt(x)-0.126*x-0.3516*x*x+0.2843*x**3-0.1036*x**4)
        up.append((x*c, max(yt*c, 0.0006)))
    lo = [(x, -y) for (x, y) in reversed(up[1:-1])]
    return up+lo
def strut(base, axis, fwd, h, c0, c1, t0, t1, le0=0.5, le1=0.5, h0=0.0):
    """airfoil strut from base along axis; chord along fwd; LE at -le*c ahead of the axis line (fwd positive)"""
    axis = axis.normalized(); f = (fwd-axis*fwd.dot(axis)).normalized(); s = axis.cross(f)
    rings = []
    for q, c, t, le in ((0.0, c0, t0, le0), (1.0, c1, t1, le1)):
        o = base+axis*(h0+(h-h0)*q)
        sec = naca_lens(1.0, t/c)
        rings.append([o+f*(le*c-x*c)+s*(y*c) for (x, y) in sec])
    return loop_tube(rings)
def sweep(path, normals, w_fn, t_fn, offset=0.0):
    """rectangular section swept along a polyline; normals give the 'thickness' direction at each node"""
    rings = []; N = len(path)
    for i, p in enumerate(path):
        tng = (path[min(i+1, N-1)]-path[max(i-1, 0)]).normalized()
        nn = (normals[i]-tng*normals[i].dot(tng)).normalized(); side = nn.cross(tng)
        w = w_fn(i/(N-1)); t = t_fn(i/(N-1))
        c = p+nn*offset
        rings.append([c+side*(-w/2)+nn*(-t/2), c+side*(w/2)+nn*(-t/2), c+side*(w/2)+nn*(t/2), c+side*(-w/2)+nn*(t/2)])
    return loop_tube(rings)

made = []
def bake_intersect(name, cutter_VF, colls, origin, mats_from_body=True):
    """FUS_Body skin (incl. Skin solidify) intersected with a closed cutter -> new object (origin matrix)"""
    tmp = bpy.data.objects.new("_tmp_body", body_me); scn.collection.objects.link(tmp)
    cme = bpy.data.meshes.new("_tmp_cut"); cme.from_pydata(cutter_VF[0], [], cutter_VF[1]); cme.update()
    bm = bmesh.new(); bm.from_mesh(cme); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cme); bm.free()
    cut = bpy.data.objects.new("_tmp_cut", cme); scn.collection.objects.link(cut)
    b = tmp.modifiers.new("X", 'BOOLEAN'); b.operation = 'INTERSECT'; b.solver = SOLVER; b.object = cut
    vl.update(); d = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(d)); me.name = name
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.objects.remove(cut, do_unlink=True); bpy.data.meshes.remove(cme)
    me.transform(origin.inverted())
    o = bpy.data.objects.new(name, me); o.matrix_world = origin
    for c in colls: c.objects.link(o)
    o["tag"] = TAG; made.append(name)
    return o
def add_cutter(name, VF):
    V, F = VF
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(M_CUT)
    o = bpy.data.objects.new(name, me); C_CUTN.objects.link(o); o.display_type = 'WIRE'; o.hide_render = True
    return o
def box_geo(c, h):
    """axis-aligned box: centre c, half sizes h"""
    return box(c.x-h[0], c.x+h[0], c.y-h[1], c.y+h[1], c.z-h[2], c.z+h[2])
def box(x0, x1, y0, y1, z0, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return V, F

# ================================================================== RADOME
RY = NG['RADOME_Y']; G = NG['RADOME_GAP']
# hinge line: RH side of FR1 at the level of the widest point
hw_pts = [p for p in BV if RY-0.03 < p.y < RY-G/2 and p.x < 0]
pmin = min(hw_pts, key=lambda p: p.x)
def skin_at(z, side, y=None):
    """outer skin point at STA y (default: just ahead of the joint) at height z on the given side (+1 LH / -1 RH)"""
    y = RY-0.010 if y is None else y
    loc, nn, i, d = BVH.ray_cast(Vector((side*1.5, y, z)), Vector((-side, 0, 0)), 3.0)
    return loc
def inner_x(z, side, y0, y1, zr=0.0):
    """x of the radome inner skin (20 mm GFRP) - the most inboard value over STA y0..y1 and z +- zr (so parts stay inside)"""
    xs = []
    for y in (y0, 0.5*(y0+y1), y1):
        for dz in (-zr, 0.0, zr):
            p = skin_at(z+dz, side, y)
            if p is not None: xs.append(p.x-side*0.020)
    return min(xs) if side > 0 else max(xs)
# hinge axis: vertical, on the RH side at the OUTER skin line, just aft of the joint - the only place a single rigid pivot lets
# the radome swing out to the right without its rim cutting into the fuselage (kinematic check); the SAR photo shows the
# hinge assemblies right at the edge of the opening.
_xo = [skin_at(pmin.z+dz, -1, RY+0.012) for dz in NG['RADOME_HINGE_DZ']]
HINGE = Vector((min(p.x for p in _xo if p is not None)+NG['RADOME_HINGE_INSET'], RY+0.012, pmin.z))
M_RAD = Matrix.Translation(HINGE)
rad = bake_intersect("FUS_Radome", box(-1.6, 1.6, 1.20, RY-G/2, 0.3, 3.7), [C_FUS], M_RAD)
rad.data.materials.clear()
for m in BODY_MATS: rad.data.materials.append(m)
rad["detail"] = ("Radome STA 1.500-2.050 (FR1), GFRP (TMJ Structures 2.2.1 Fig. 3): fitted to FR1 with two hinges, held by two rotary "
                 "hooks, seal on FR1; opens SIDEWAYS to the RIGHT (hinges RH - confirmed by the author + DO 328 MPA/SAR nose photo; hook "
                 "push-button releases on the LH side).")
rad["open_motion"] = "rotate about local Z (vertical hinge line, origin) NEGATIVE = radome swings out to the RIGHT; open angle not documented (~90 deg assumed)"
rad["seal_gap_m"] = G
# radome BVH (outer surface lookup for the strips)
rme = rad.data.copy(); rme.transform(rad.matrix_world)
RBVH = BVHTree.FromPolygons([v.co for v in rme.vertices], [tuple(p.vertices) for p in rme.polygons])
def radome_hit(x, z):
    loc, n, i, d = RBVH.ray_cast(Vector((x, 1.0, z)), Vector((0, 1, 0)))
    if loc is None: return None, None
    return loc, outward(loc, n.normalized())
mb = MB(); strip_len = {}
for key, (pa, pb) in NG['STRIPS'].items():
    for s in (1, -1):
        a = Vector((s*pa[0], pa[1])); b = Vector((s*pb[0], pb[1])); d = (b-a).normalized()
        path = []; nrm = []; t = 0.0
        while t < 1.2:
            q = a+d*t; loc, n = radome_hit(q.x, q.y)
            if loc is None or loc.y > RY-0.008: break
            path.append(loc); nrm.append(n); t += 0.008
        if len(path) < 3: continue
        strip_len[f"{key}_{'L' if s > 0 else 'R'}"] = round(sum((path[i+1]-path[i]).length for i in range(len(path)-1)), 3)
        V, F = sweep(path, nrm, lambda q: NG['STRIP_W'], lambda q: NG['STRIP_H']+0.0012, offset=NG['STRIP_H']/2-0.0006)
        mb.add(V, F, M_STRIP)
        for p, n in ((path[0], nrm[0]), (path[-1], nrm[-1])):
            mb.add(*cylinder(p-n*0.001, p+n*(NG['STRIP_H']+0.0015), NG['STRIP_BUTTON'], n=16), M_STRIP)
exec(open(SCR+r"\latch_lib.py", encoding="utf-8").read())
M_LBEZEL = mat("M_LatchBezel", (0.78, 0.79, 0.81, 1), 0.9, 0.3); M_LBUTTON = mat("M_LatchButton", (0.60, 0.61, 0.63, 1), 0.8, 0.35)
for hp in NG['HOOK_HOLES']:   # rotary-hook releases = flush push-button latches (the author 2026-10-05: round button, 2 dimples, bezel)
    loc, n, i, d = RBVH.find_nearest(Vector(hp)); n = outward(loc, n)
    for V, F, role in pushbutton_parts(loc, n, Vector((0, 1, 0)), od=0.019, bd=0.013, depth=0.004, dimple_d=0.0026, dimple_sep=0.0062,
                                       top_h=0.0007, recess=0.0004):
        mb.add(V, F, {'bezel': M_LBEZEL, 'button': M_LBUTTON, 'dimple': M_HOLE}[role])
det = mb.build("FUS_RadomeDetails", [C_FUS], origin=M_RAD)
det.parent = rad; det.matrix_parent_inverse = rad.matrix_world.inverted()
det["detail"] = ("6 adhesive-bonded lightning-diverter strips (TMJ Structures 2.2.1; layout from photos: upper ~60 deg, mid ~8 deg, "
                 "lower ~57 deg below, per side, from the tip cap to the joint; lower pair seen only head-on - EST) + 2 push-button releases for the rotary hooks (LH)")
made.append(det.name); bpy.data.meshes.remove(rme)

# ---- radome hinges (RH) / rotary hooks (LH) / seal (TMJ Structures Fig. 3; MPA/SAR open-radome photo for the hinge side)
ZH = [HINGE.z+dz for dz in NG['RADOME_HINGE_DZ']]
mbr = MB(); mbf = MB()                       # mbr: on the radome (moves), mbf: on FR1 (fixed)
for zh in ZH:
    P = Vector((HINGE.x, HINGE.y, zh))      # pin centre on the hinge axis
    yb0, yb1 = RY-0.080, RY-0.030
    xin = inner_x(zh, -1, yb0, yb1, 0.040)  # RH: x < 0, inner skin
    # radome side: U-clevis (Fig. 3) - bonded base on the inner skin, two ears round the pin
    mbr.add(*box_geo(Vector((xin+0.005, 0.5*(yb0+yb1), zh)), (0.004, 0.5*(yb1-yb0), 0.040)), M_PLATE)
    ya = 0.5*(yb0+yb1); xe = xin+0.008
    for ez in (-0.019, 0.019):
        # ear: runs aft along the inside of the radome skin, then turns out to the pin through the joint (stays inside the
        # skin when closed - only the knuckle shows in the joint line)
        mbr.add(*box_geo(Vector((xe, 0.5*(ya+RY-0.003), zh+ez)), (0.004, 0.5*(RY-0.003-ya), 0.004)), M_PLATE)
        a = Vector((xe, RY-0.006, zh+ez)); b = Vector((P.x+0.004, P.y, zh+ez))
        mbr.add(*sweep([a, b], [Vector((0, 0, 1)), Vector((0, 0, 1))], lambda q: 0.012, lambda q: 0.008), M_PLATE)
        mbr.add(*cylinder(P+Vector((0, 0, ez-0.004)), P+Vector((0, 0, ez+0.004)), 0.008, n=20), M_PLATE)
    # FR1 side: lug between the clevis ears + mounting plate on the bulkhead, hinge pin
    mbf.add(*box_geo(Vector((P.x+0.040, RY+0.010, zh)), (0.016, 0.006, 0.045)), M_PLATE)               # base on FR1
    mbf.add(*box_geo(Vector((P.x+0.022, P.y, zh)), (0.022, 0.009, 0.0135)), M_PLATE)                    # lug to the pin
    mbf.add(*cylinder(P+Vector((0, 0, -0.026)), P+Vector((0, 0, 0.026)), 0.0050, n=14), M_CHROME)
for hp in NG['HOOK_HOLES']:
    zh = hp[2]; yb0, yb1 = RY-0.040, RY-0.006
    xin = inner_x(zh, 1, yb0, yb1, 0.036)
    # radome side: rotary-hook housing on the inner rim (Fig. 3), push-button outside
    mbr.add(*box_geo(Vector((xin-0.017, 0.5*(yb0+yb1), zh)), (0.015, 0.5*(yb1-yb0), 0.034)), M_PLATE)
    mbr.add(*box_geo(Vector((xin-0.022, RY-0.003, zh+0.012)), (0.006, 0.004, 0.008)), M_PROBE)       # hook nose
    # FR1 side: catch / keeper the hook engages
    mbf.add(*box_geo(Vector((xin-0.020, RY+0.006, zh+0.012)), (0.012, 0.006, 0.018)), M_PLATE)
    mbf.add(*cylinder(Vector((xin-0.028, RY+0.001, zh+0.012)), Vector((xin-0.012, RY+0.001, zh+0.012)), 0.004, n=10), M_CHROME)
hw = mbr.build("FUS_RadomeHinges", [C_FUS], origin=M_RAD, smooth=False)
hw.parent = rad; hw.matrix_parent_inverse = rad.matrix_world.inverted()
hw["detail"] = ("radome-side hinge clevises (2, RH) and rotary-hook housings (2, LH) - TMJ Structures Fig. 3; positions EST "
                "(hinges +-0.10 m about the widest point; hooks behind the LH push-buttons)")
made.append(hw.name)
# seal ring on FR1 (Fig. 3 'Seal'): black, fills the 4 mm joint gap from inside
ctr_s = Vector((0.0, RY-0.004, 1.92)); seal_o = []; seal_i = []
for k in range(96):                          # rays inside the radome rim: first hit = radome inner skin (20 mm GFRP)
    a = 2*math.pi*k/96; d = Vector((math.sin(a), 0.0, math.cos(a)))
    loc, nn, i, dd = RBVH.ray_cast(ctr_s, d, 2.0)
    p = (loc if loc is not None else ctr_s+d*0.5); p = Vector((p.x, RY, p.z))
    seal_o.append(p+d*0.014); seal_i.append(p-d*0.004)
rings = [[p+Vector((0, -G/2-0.001, 0)) for p in seal_o], [p+Vector((0, G/2+0.003, 0)) for p in seal_o],
         [p+Vector((0, G/2+0.003, 0)) for p in seal_i], [p+Vector((0, -G/2-0.001, 0)) for p in seal_i]]
mbf.add(*loop_tube(rings+[rings[0]], False, False), M_RUBBER)
o = mbf.build("FUS_RadomeHingeFittings", [C_NOSE], smooth=False)
o["detail"] = "FR1-side hinge lugs + pins (2, RH), rotary-hook keepers (2, LH) and the radome seal (TMJ Structures Fig. 3); sizes EST"
made.append(o.name)
# v0.69 (the author 2026-10-14, sim: 'hinges from radome are visible from the outside' - the RH clevis knuckles / lugs showed through the joint
# seam): every RH hinge part (clevis, lug, pin, base; not the seal) 30 mm further inboard, radially from the radome axis (WL 1.95) per
# hinge station (14 mm still showed one clevis ear in the joint; ray fans over the RH joint from 5 outside cameras: no hinge hit).  The LH hook housings sit 4-10 cm inside.
def _hinge_inset(ob, shift=0.030, za=1.95):
    me = ob.data; M = ob.matrix_world; Mi3 = M.inverted().to_3x3(); mats = [m.name if m else '' for m in me.materials]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set()
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; isl = set()
        while st:
            g = st.pop()
            if g.index in seen: continue
            seen.add(g.index); isl.add(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: st.append(h)
        if any('Rubber' in mats[ff.material_index] for ff in isl): continue
        vs = {v for ff in isl for v in ff.verts}; c = sum((M @ v.co for v in vs), Vector()) / len(vs)
        if c.x >= 0: continue
        u = Vector((c.x, 0.0, (1.80 if c.z < 1.90 else 2.00) - za)).normalized(); dl = Mi3 @ (-u * shift)
        for v in vs: v.co += dl
    bm.to_mesh(me); bm.free(); me.update()
bpy.context.view_layer.update()
_hinge_inset(hw); _hinge_inset(o)

# radome joint cutter for FUS_Body (removes everything ahead of FR1 + half the seal gap)
add_cutter("CUTN_Radome", box(-1.6, 1.6, 1.20, RY+G/2, 0.3, 3.7))

# ================================================================== WIPERS
GLASS_DROP = 0.0095          # glass sits 10 mm inside the skin plane (build_cuts GLASS_INSET)
D = NG['WIPER_DIM']; WSN = Vector(CG['WS_N']).normalized(); T_UP = Vector((0, CG['WS_KZ'], 1)).normalized()
def ws_edge(x):
    (x0, z0), (x1, z1) = CG['WS'][0], CG['WS'][1]
    z = z0+(z1-z0)*(x-x0)/(x1-x0); return Vector((x, CG['ws_y'](x, z), z))
wiper_info = {}
for s, side in ((1, 'L'), (-1, 'R')):
    sv = Vector((s, 1, 1))
    def mir(v): return Vector((s*v.x, v.y, v.z))
    nW = mir(WSN); tU = mir(T_UP)
    H0, nH = ray_down(s*NG['WIPER_HUB'][0], NG['WIPER_HUB'][1])
    b0 = mir(ws_edge(NG['WIPER_BLADE_BL'][0]))+tU*D['blade_up']
    b1 = mir(ws_edge(NG['WIPER_BLADE_BL'][1]))+tU*D['blade_up']
    e = (b1-b0).normalized(); wdir = nW.cross(e).normalized()
    mb = MB()
    # hub: boss + shaft housing along the skin normal
    mb.add(*cylinder(H0-nH*0.004, H0+nH*0.006, D['boss_r'], n=24), M_WIPER)
    mb.add(*cylinder(H0+nH*0.005, H0+nH*D['hub_h'], D['hub_r'], D['hub_r']*0.85, n=20), M_WIPER)
    # blade: rubber lip + spine, lying on the glass
    prof = [(-0.002, 0.0), (0.002, 0.0), (0.0045, 0.006), (D['blade_w']/2, 0.008), (D['blade_w']/2, D['blade_h']),
            (-D['blade_w']/2, D['blade_h']), (-D['blade_w']/2, 0.008), (-0.0045, 0.006)]
    rings = [[p+wdir*a+nW*(b+0.0005-GLASS_DROP) for (a, b) in prof] for p in (b0, b1)]
    mb.add(*loop_tube(rings), M_RUBBER)
    # arm: from the hub top over the nose skin to the bend above the blade root, then along the blade to the clip
    path = []; nrm = []
    p_top = H0+nH*(D['hub_h']-0.004)
    for k in range(0, 7):
        q = H0.lerp(b0-tU*D['blade_up'], k/6.0)
        l2, n2 = snap(q)
        path.append(l2+n2*D['arm_off'] if k > 0 else p_top); nrm.append(n2 if k > 0 else nH)
    bend = b0+nW*(D['blade_h']-GLASS_DROP+0.008)
    path[-1] = bend; nrm[-1] = nW
    clip = mir(ws_edge(NG['WIPER_CLIP_BL']))+tU*D['blade_up']+nW*(D['blade_h']-GLASS_DROP+0.008)
    for k in range(1, 6):
        path.append(bend.lerp(clip, k/5.0)); nrm.append(nW)
    # smooth the hub->bend part a little
    for it in range(2):
        for i in range(1, 6):
            path[i] = path[i]*0.5+(path[i-1]+path[i+1])*0.25
    mb.add(*sweep(path, nrm, lambda q: D['arm_w']-0.004*q, lambda q: D['arm_t']-0.002*q), M_WIPER)
    # blade clip / yoke
    mb.add(*prism2d(rrect(0.040, 0.014, 0.003), clip-nW*0.010, e, wdir, nW, -0.004, 0.006), M_WIPER)
    o = mb.build(f"FUS_Wiper_{side}", [C_NOSE], origin=frame_matrix(H0, e, nW))
    o["detail"] = ("Windshield wiper (TMJ Ice&Rain Fig. 31: splined shaft from the motor converter, arm with roller + spring, blade). "
                   "Parked: arm rises from the hub ~0.12 m below the sill, blade lies along the glass sill to the outer corner "
                   "(head-on + 3/4 photos). Hub BL from the head-on photo; arm/blade sections EST.")
    o["anim"] = "rotate about local Z (origin = shaft); axis taken normal to the windshield (INF); sweep angle not documented"
    made.append(o.name); wiper_info[side] = [round(c, 3) for c in H0]

# ================================================================== PROBES
FWD = Vector((0, -1, 0))
def pitot(name, p, detail):
    PD = NG['PITOT_DIM']
    B, n = snap_avg(p)
    sdir = Vector((n.x, 0.0, n.z)).normalized()          # strut in the frame plane -> tube stays parallel to the fuselage datum
    u, v = basis(n)
    mb = MB()
    mb.add(*prism2d(rrect(PD['plate'][0], PD['plate'][1], 0.008), B, u, v, n, -0.003, 0.003), M_PLATE)
    tip = B+sdir*PD['strut']
    mb.add(*strut(B+sdir*0.0, sdir, FWD, PD['strut'], PD['chord'][0], PD['chord'][1], PD['t'], PD['t']*0.9, 0.55, 0.5, 0.002), M_PROBE)
    r = PD['tube_d']/2
    a = tip+Vector((0, PD['tube_aft'], 0)); f0 = tip+Vector((0, -PD['tube_fwd']+0.035, 0)); f1 = tip+Vector((0, -PD['tube_fwd'], 0))
    mb.add(*dome(a, Vector((0, 1, 0)), r, 0.008, n=20), M_PROBE)
    mb.add(*cylinder(a, f0, r, n=20, cap0=False, cap1=False), M_PROBE)
    mb.add(*cylinder(f0, f1, r, r*0.62, n=20, cap0=False, cap1=True), M_PROBE)
    mb.add(*cylinder(f1+Vector((0, 0.002, 0)), f1+Vector((0, -0.0005, 0)), r*0.36, n=16), M_INLET)
    o = mb.build(name, [C_NOSE], origin=frame_matrix(B, u, n))
    o["detail"] = detail; made.append(name); return [round(c, 3) for c in B]
P = NG['PITOT_MAIN']
probe_pos = {}
probe_pos['PROBE_Pitot_L'] = pitot("PROBE_Pitot_L", P, "Pitot probe LH 3HG (Ice&Rain Fig. 25), heated; L-shaped strut + tube; position from photos (both sides symmetric within 5 cm); size EST")
probe_pos['PROBE_Pitot_R'] = pitot("PROBE_Pitot_R", mirror_pt(P, -1), "Pitot probe RH 23HG (Ice&Rain Fig. 25); size EST")
probe_pos['PROBE_Pitot_STBY'] = pitot("PROBE_Pitot_STBY", NG['PITOT_STBY'], "Standby pitot probe 33HG / T3 (Ice&Rain Fig. 25, Navigation 2.6), LH above/aft of 3HG; size EST")

def aoa(name, p, detail):
    A = NG['AOA_DIM']; B, n = snap_avg(p); u, v = basis(n); aft = -u
    mb = MB()
    mb.add(*cylinder(B-n*0.003, B+n*0.002, A['plate_r'], n=28), M_PLATE)
    mb.add(*cylinder(B+n*0.001, B+n*A['hub_h'], A['hub_r'], A['hub_r']*0.9, n=20), M_PROBE)
    t0 = A['hub_h']-0.002; t1 = t0+A['span']
    pl = [(-0.010, t0), (-0.010+A['root_c'], t0), (-0.010+A['sweep']+A['tip_c'], t1), (-0.010+A['sweep'], t1)]
    w = n.cross(aft).normalized()
    rings = [[B+aft*a+n*b+w*o for (a, b) in pl] for o in (-A['t']/2, A['t']/2)]
    mb.add(*loop_tube(rings), M_PROBE)
    o = mb.build(name, [C_NOSE], origin=frame_matrix(B, aft, n))
    o["detail"] = detail; o["anim"] = "free vane: rotate about local Z (skin normal) with angle of attack; local X = aft along the flow at 0 deg"
    made.append(name); return [round(c, 3) for c in B]
probe_pos['PROBE_AOA_L'] = aoa("PROBE_AOA_L", NG['AOA'], "AOA sensor LH 2WH (Ice&Rain Fig. 25): vane below the windshield/side-window post; vane shape EST (photos: small swept black vane, ~8 cm)")
probe_pos['PROBE_AOA_R'] = aoa("PROBE_AOA_R", mirror_pt(NG['AOA'], -1), "AOA sensor RH 12WH (Ice&Rain Fig. 25); vane shape EST")

# TAT sensor 4FA (LH upper nose)
T = NG['TAT_DIM']; B, n = ray_down(NG['TAT'][0], NG['TAT'][1]); u, v = basis(n)
mb = MB()
mb.add(*cylinder(B-n*0.003, B+n*0.003, T['plate_r'], n=24), M_PLATE)
mb.add(*strut(B, n, FWD, T['h'], T['chord'], T['chord']*0.85, T['t'], T['t']*0.9, 0.5, 0.5, 0.002), M_PROBE)
hc = B+n*T['h']
r = T['head_d']/2
ha = hc+Vector((0, T['head_aft'], 0)); hf = hc+Vector((0, -T['head_fwd'], 0))
mb.add(*dome(ha, Vector((0, 1, 0)), r, 0.008, n=20), M_PROBE)
mb.add(*cylinder(ha, hf, r, r*0.9, n=20, cap0=False, cap1=True), M_PROBE)
mb.add(*cylinder(hf+Vector((0, 0.003, 0)), hf+Vector((0, -0.0005, 0)), r*0.6, n=16), M_INLET)
o = mb.build("PROBE_TAT", [C_NOSE], origin=frame_matrix(B, u, n))
o["detail"] = ("Total air temperature sensor 4FA (Ice&Rain Fig. 25 'T' symbol): LH upper nose ahead of the windshield (T-shaped post in every "
               "LH photo; head-on photo BL ~0.5). Strut/head sizes EST (~8 cm tall, ~8 cm head)")
made.append(o.name); probe_pos['PROBE_TAT'] = [round(c, 3) for c in B]

# ice detector 6WE (RH, aft of the radome joint)
I = NG['ICE_DIM']; B, n = snap_avg(NG['ICE_DET']); u, v = basis(n)
mb = MB()
mb.add(*cylinder(B-n*0.003, B+n*0.003, I['plate_r'], n=24), M_PLATE)
mb.add(*strut(B, n, FWD, I['h'], I['chord'], I['chord']*0.8, I['t'], I['t']*0.9, 0.5, 0.5, 0.002), M_PROBE)
mb.add(*cylinder(B+n*(I['h']-0.003), B+n*(I['h']+I['rod_l']), I['rod_d']/2, n=14, cap1=False), M_PROBE)
mb.add(*dome(B+n*(I['h']+I['rod_l']), n, I['rod_d']/2, I['rod_d']/2, n=14, nl=4), M_PROBE)
o = mb.build("PROBE_IceDetector", [C_NOSE], origin=frame_matrix(B, u, n))
o["detail"] = ("Ice detector 6WE (Ice&Rain Fig. 38/39: vibrating probe through the skin on the lower nose, near the radome joint); "
               "RH only, 0.32 m aft of FR1 (RH photo, under a red cover). Shape simplified/EST")
made.append(o.name); probe_pos['PROBE_IceDetector'] = [round(c, 3) for c in B]

# ================================================================== LIGHTS + PORTS
W = NG['WING_INSP_DIM']
for s, side, fin in ((1, 'L', '4LE'), (-1, 'R', '5LE')):
    B, n = snap_avg(mirror_pt(NG['WING_INSP'], s)); u, v = basis(n)
    mb = MB()
    mb.add(*prism2d(rrect(W['frame'][0], W['frame'][1], 0.014), B, u, v, n, -0.003, 0.0015), BODY_MATS[0])
    mb.add(*cylinder(B+n*0.0005, B+n*0.0025, W['lens_r']+0.006, n=32), M_FRAME)
    mb.add(*dome(B+n*0.0018, n, W['lens_r']*0.92, W['lens_h']*0.55, n=32, nl=5), M_CHROME)
    mb.add(*dome(B+n*0.0024, n, W['lens_r'], W['lens_h'], n=32, nl=6), M_LENS)
    o = mb.build(f"LIGHT_WingInsp_{side}", [C_MISC], origin=frame_matrix(B, u, n))
    o["detail"] = (f"Wing inspection light {fin} (TMJ Lights 22, Fig. 43: floodlight in the fuselage side aft of the cockpit, aimed aft at the "
                   "wing leading edge and engine intake). Round lens in a flush frame (photos, both sides); sizes from photos")
    o["light_aim"] = "aft/outboard toward the wing LE + engine intake (Fig. 43)"
    made.append(o.name); probe_pos[o.name] = [round(c, 3) for c in B]
PD = NG['PORT_DIM']
for name, p, r, det in (("FUS_StaticS3_L", NG['STATIC_S3_L'], PD['s3_r'], "small flush port aft of the L1 door (ACA photo); position matches the standby static S3 in Navigation Fig. 5 - identity INFERRED; RH counterpart hidden by livery in the RH photo, not modelled"),
                        ("FUS_PortLow_R", NG['PORT_R_LOW'], PD['low_r'], "RH-only round flush port (dark disc, light ring) below the wing-inspection light (RH photos) - function not identified")):
    B, n = snap(p); u, v = basis(n)
    mb = MB()
    mb.add(*cylinder(B-n*0.002, B+n*0.0006, r+0.006, n=28), M_PORT)
    mb.add(*cylinder(B-n*0.001, B+n*0.0010, r, n=28), M_HOLE)
    o = mb.build(name, [C_NOSE], origin=frame_matrix(B, u, n)); o["detail"] = det
    made.append(name); probe_pos[name] = [round(c, 3) for c in B]

# ================================================================== DOCUMENT HATCH (LH)
DH = NG['DOC_HATCH']; C0, n0 = snap_avg(DH['c'], 0.04); u0, v0 = basis(n0)
circ = [(math.cos(2*math.pi*k/48), math.sin(2*math.pi*k/48)) for k in range(48)]
add_cutter("CUTN_DocHatch", prism2d([(DH['r']*a, DH['r']*b) for a, b in circ], C0, u0, v0, n0, -0.15, 0.15))
dh = bake_intersect("FUS_DocHatch", prism2d([((DH['r']-DH['gap'])*a, (DH['r']-DH['gap'])*b) for a, b in circ], C0, u0, v0, n0, -0.15, 0.15),
                    [C_NOSE], frame_matrix(C0, u0, n0))
dh.data.materials.clear()
for m in BODY_MATS: dh.data.materials.append(m)
dh["detail"] = ("Document hatch (Fairchild 'Designed for quick turns' sheet: LH nose), round, dia 0.18 m below the LH side window "
                "(ACA/GPU photos closed; D-BCAS/United/Delta photos open = black hole, so it opens INWARD). Hinge not visible - INF")
dh["open_motion"] = "opens inward: translate -local Z ~0.03 then swing inward (hinge unknown) or hide; alcove behind = build_docdoor.py"
# v10.1: keep only an 8 mm plate (the intersect made a plug down to the lining, which would stand into the cockpit alcove)
_bm = bmesh.new(); _bm.from_mesh(dh.data)
bmesh.ops.bisect_plane(_bm, geom=_bm.verts[:]+_bm.edges[:]+_bm.faces[:], plane_co=(0, 0, -0.008), plane_no=(0, 0, 1), clear_inner=True)
_bd = [e for e in _bm.edges if e.is_boundary]
if _bd: bmesh.ops.holes_fill(_bm, edges=_bd, sides=0)
_bm.to_mesh(dh.data); _bm.free(); dh.data.update()
# v10.1 (cockpit detail pass 3, 2026-10-07): the document compartment is an alcove recessed into the cockpit lining (UHQ photo),
# built by build_docdoor.py (step 14g) - this protruding v10 niche is no longer built.
if NG.get('BUILD_DOC_WELL', False):
    # well: short round tunnel through the skin/frame, then the arched document niche in the LH cockpit side console
    # (TMJ Furnishing & Equipment p25 photo, sent by the author: arched niche with a rounded top in the side panel; size EST)
    mb = MB()
    upv = (Vector((0, 0, 1))-n0*n0.z).normalized(); fwv = upv.cross(n0).normalized()
    ro = [C0+(fwv*a+upv*b)*(DH['r']+0.001) for a, b in circ]; ri = [C0+(fwv*a+upv*b)*(DH['r']-0.004) for a, b in circ]
    rings = [[p-n0*0.022 for p in ro], [p-n0*0.060 for p in ro], [p-n0*0.060 for p in ri], [p-n0*0.022 for p in ri]]
    mb.add(*loop_tube(rings + [rings[0]], False, False), M_INSIDE)
    NW, NH, ND = NG['DOC_NICHE']['w'], NG['DOC_NICHE']['h'], NG['DOC_NICHE']['d']
    arch = []                                                    # niche outline (fwd, up) about the hatch centre: flat bottom, arched top
    rr = NW/2; zb = -NH/2; zt = NH/2-rr
    arch += [(NW/2, zb), (NW/2, zt)]
    arch += [(rr*math.cos(math.pi*k/16), zt+rr*math.sin(math.pi*k/16)) for k in range(1, 16)]
    arch += [(-NW/2, zt), (-NW/2, zb)]
    arch += [(NW/2*(1-2*k/8), zb) for k in range(1, 8)]
    d0, d1 = 0.060, 0.060+ND
    face = [C0+fwv*a+upv*b-n0*d0 for a, b in arch]; back = [C0+fwv*a+upv*b-n0*d1 for a, b in arch]
    mb.add(*loop_tube([face, back], False, True), M_INSIDE)       # niche walls + back
    # front panel of the niche: annulus between the round tunnel and the arch outline (arch resampled on the circle's angles)
    def _ray_poly(poly, ang):
        dx, dy = math.cos(ang), math.sin(ang); best = None
        for (x0, y0), (x1, y1) in zip(poly, poly[1:]+poly[:1]):
            ex, ey = x1-x0, y1-y0; den = dx*ey-dy*ex
            if abs(den) < 1e-12: continue
            t = (x0*ey-y0*ex)/den; u = (x0*dy-y0*dx)/den
            if t > 0 and -1e-9 <= u <= 1+1e-9 and (best is None or t < best): best = t
        return (best*dx, best*dy)
    arch48 = [_ray_poly(arch, 2*math.pi*k/48) for k in range(48)]
    inner = [C0+(fwv*math.cos(2*math.pi*k/48)+upv*math.sin(2*math.pi*k/48))*(DH['r']+0.001)-n0*d0 for k in range(48)]
    outer = [C0+fwv*a+upv*b-n0*d0 for a, b in arch48]
    mb.add(*loop_tube([inner, outer], False, False), M_INSIDE)
    o = mb.build("FUS_DocHatchWell", [C_NOSE], origin=frame_matrix(C0, fwv, n0), smooth=False)
    o["detail"] = ("document compartment behind the hatch: round tunnel through the skin then an arched niche in the LH cockpit side "
                   "console (TMJ Furnishing & Equipment p25 photo); niche size EST %.2f x %.2f x %.2f m" % (NW, NH, ND)); made.append(o.name)

# ================================================================== EXTERNAL POWER DOOR (LH)
EP = NG['EXT_PWR']; C1, n1 = snap_avg(EP['c'], 0.05)
ua = Vector((0, 1, 0)); ua = (ua-n1*ua.dot(n1)).normalized(); vu = n1.cross(ua).normalized()
if vu.z < 0: vu = -vu
loop = rrect(EP['w'], EP['h'], EP['r'])
add_cutter("CUTN_ExtPwr", prism2d(loop, C1, ua, vu, n1, -0.15, 0.15))
hp, hn = snap(C1-vu*(EP['h']/2-EP['gap']))
ep = bake_intersect("FUS_ExtPwrDoor", prism2d(rrect(EP['w']-2*EP['gap'], EP['h']-2*EP['gap'], EP['r']-EP['gap']), C1, ua, vu, n1, -0.15, 0.15),
                    [C_NOSE], frame_matrix(hp-hn*0.010, ua, hn))
ep.data.materials.clear()
for m in BODY_MATS: ep.data.materials.append(m)
ep["detail"] = ("External power door (ground power, LH nose below the titles; Intro quick-turn sheet, Electrical 8: DC external power plug 1PD). "
                "~0.32 x 0.16 m from photos. Hinged on the BOTTOM edge: GPU-door (328-100) and D-BCAS photos show it hanging open below the receptacle")
ep["open_motion"] = "rotate about local X (hinge line along the bottom edge, origin) +180 deg = outward and down against the skin"
mb = MB()
lo = rrect(EP['w']+0.002, EP['h']+0.002, EP['r'])
ro = [C1+ua*a+vu*b for a, b in lo]; ri = [C1+ua*a*0.985+vu*b*0.97 for a, b in lo]
rings = [[p-n1*0.022 for p in ro], [p-n1*0.11 for p in ro], [p-n1*0.11 for p in ri], [p-n1*0.022 for p in ri]]
mb.add(*loop_tube(rings + [rings[0]], False, False), M_INSIDE)
mb.add(*prism2d(lo, C1, ua, vu, n1, -0.115, -0.105), M_INSIDE)
mb.add(*prism2d(rrect(0.115, 0.075, 0.010), C1+ua*0.02, ua, vu, n1, -0.106, -0.060), M_CONN)
o = mb.build("FUS_ExtPwrRecess", [C_NOSE], origin=frame_matrix(C1, ua, n1), smooth=False)
o["detail"] = "receptacle recess behind the external power door with a plain connector block (pins not resolvable in photos - simplified)"; made.append(o.name)

# ================================================================== COCKPIT WINDOW RETAINERS + SCREWS
# TMJ Windows 3.1.1/3.1.2: "Retainers and screws hold the windshields [side windows] in the frames".  Photos (ACA N424, FO close-up,
# GPU-door, D-BCAS): a lighter retainer strip round every cockpit pane with ONE row of screw heads; measured on the FO close-up
# (side window, ~4.2 mm/px): screw row ~18 mm outside the glass edge, pitch ~40 mm, strip ~30 mm wide.  Same on the windshields
# (A-post: one row along each pane).  Sizes EST from the photos.
RT = NG['RETAINER']
M_RET = mat("M_Retainer", (0.80, 0.81, 0.83, 1), 0.2, 0.45)
M_SCREW = mat("M_ScrewHead", (0.45, 0.46, 0.48, 1), 0.7, 0.4)
def surf_snap(p, nref):
    """snap p onto the FUS_Body skin along nref (falls back to the nearest point)"""
    loc, nn, i, d = BVH.ray_cast(p+nref*0.06, -nref, 0.12)
    if loc is None:
        loc, nn, i, d = BVH.find_nearest(p)
    nn = nn.normalized()
    if nn.dot(nref) < 0: nn = -nn
    return loc, nn
def offset_outline(poly, nfun, d, closed=True):
    """offset a closed 3D polyline lying on the skin outward by d (in the local tangent plane), then re-snap"""
    N = len(poly); cen = sum(poly, Vector())/N; out = []
    for i in range(N):
        a, b, c = poly[i-1], poly[i], poly[(i+1) % N]; n = nfun(b)
        t0 = (b-a).normalized(); t1 = (c-b).normalized()
        o0 = t0.cross(n).normalized(); o1 = t1.cross(n).normalized()
        if o0.dot(b-cen) < 0: o0, o1 = -o0, -o1
        m = (o0+o1); m = m.normalized() if m.length > 1e-6 else o0
        cosh = max(m.dot(o0), 0.35)
        q = b+m*(d/cosh)
        loc, nn = surf_snap(q, n); out.append(loc)
    return out
def resample(poly, step):
    pts = []; N = len(poly)
    for i in range(N):
        a, b = poly[i], poly[(i+1) % N]; L = (b-a).length; k = max(1, int(round(L/step)))
        for j in range(k): pts.append(a.lerp(b, j/k))
    return pts
def screws_on(poly, pitch, corners_idx):
    """screw positions along a closed polyline: on every listed corner, evenly between corners"""
    pos = []; N = len(poly)
    cidx = sorted(corners_idx) if corners_idx else [0]
    for j, ci in enumerate(cidx):
        cj = cidx[(j+1) % len(cidx)]
        seg = []; k = ci
        while True:
            seg.append(poly[k % N]); k += 1
            if k % N == cj % N: seg.append(poly[cj % N]); break
            if len(seg) > N+1: break
        L = [0.0]
        for p, q in zip(seg[:-1], seg[1:]): L.append(L[-1]+(q-p).length)
        n = max(1, int(round(L[-1]/pitch)))
        for m in range(n):
            t = L[-1]*m/n; s_ = 0
            while s_ < len(L)-2 and L[s_+1] < t: s_ += 1
            u = (t-L[s_])/max(L[s_+1]-L[s_], 1e-9); pos.append(seg[s_].lerp(seg[s_+1], u))
    return pos
ret_info = {}
for sgn, sd in ((1, 'L'), (-1, 'R')):
    mbr_ = MB(); mbs = MB(); cnt = 0
    def mir(v): return Vector((sgn*v[0], v[1], v[2]))
    nWS = Vector((sgn*CG['WS_N'][0], CG['WS_N'][1], CG['WS_N'][2])).normalized()
    panes = []
    # windshield: flat glass, 4 sharp corners
    ws = [mir(CG['ws_pt'](x, z)) for (x, z) in CG['WS']]
    panes.append(("WS", ws, lambda p: nWS, [0, 1, 2, 3]))
    # side window: curved glass on the skin, filleted outline; corners = the 4 fillet mid-points
    swp = [mir(CG['skin_pt'](y, z)) for (y, z) in CG['SW']]
    nfil = len(CG['SW'])//4
    panes.append(("SW", swp, lambda p: radial(p) if radial(p).length > 0 else Vector((sgn, 0, 0)), [i*nfil+nfil//2 for i in range(4)]))
    for nm, poly, nfun, corners in panes:
        dense_in = resample(offset_outline(poly, nfun, RT['band'][0]), 0.010)
        dense_out = resample(offset_outline(poly, nfun, RT['band'][1]), 0.010)
        # band: pair inner/outer samples by arc-length fraction
        def arcpar(P):
            L = [0.0]
            for p, q in zip(P, P[1:]+P[:1]): L.append(L[-1]+(q-p).length)
            return L
        Li = arcpar(dense_in); Lo = arcpar(dense_out); n = max(len(dense_in), len(dense_out))
        def at(P, L, t):
            t = t*L[-1]; k = 0
            while k < len(P)-1 and L[k+1] < t: k += 1
            a = P[k]; b = P[(k+1) % len(P)]; u = (t-L[k])/max(L[k+1]-L[k], 1e-9); return a.lerp(b, u)
        ring_i = []; ring_o = []
        for j in range(n):
            pi_ = at(dense_in, Li, j/n); po_ = at(dense_out, Lo, j/n)
            li, ni = surf_snap(pi_, nfun(pi_)); lo, no = surf_snap(po_, nfun(po_))
            ring_i.append(li+ni*RT['proud']); ring_o.append(lo+no*RT['proud'])
        V = ring_i+ring_o; F = [(j, (j+1) % n, n+(j+1) % n, n+j) for j in range(n)]
        mbr_.add(V, F, M_RET)
        # screws
        srow = offset_outline(poly, nfun, RT['screw_off'])
        for p in screws_on(srow, RT['pitch'], corners):
            loc, nn = surf_snap(p, nfun(p))
            mbs.add(*dome(loc+nn*(RT['proud']-0.0004), nn, RT['screw_r'], RT['screw_h'], n=8, nl=2), M_SCREW); cnt += 1
    o = mbr_.build(f"FUS_WinRetainer_{sd}", [C_NOSE], smooth=True, sharp=60); o["detail"] = "cockpit window retainer strips (TMJ Windows: retainers + screws); width/proud EST"; made.append(o.name)
    o = mbs.build(f"FUS_WinScrews_{sd}", [C_NOSE], smooth=True, sharp=60); o["detail"] = "retainer screw heads, one row round each cockpit pane (photos), pitch ~40 mm EST"; made.append(o.name)
    ret_info[sd] = cnt

# ================================================================== FR1 BULKHEAD + WEATHER-RADAR ANTENNA (behind the radome)
# closes the fuselage at the radome joint (seen through the seal gap / with the radome open)
yb = RY-0.0055; ctr = Vector((0.0, yb, 1.95)); ring = []   # 2.0435-2.0455: just inside the radome end, ahead of the NLG bay front wall (2.047)
for k in range(72):
    a = 2*math.pi*k/72; d = Vector((math.sin(a), 0.0, math.cos(a)))
    loc, nn, i, dd = BVH.ray_cast(ctr, d, 2.0)
    ring.append((loc if loc is not None else ctr+d*0.5)-d*0.004)
mb = MB()
mb.add(*loop_tube([[p+Vector((0, -0.001, 0)) for p in ring], [p+Vector((0, 0.001, 0)) for p in ring]]), M_PRIMER)
o = mb.build("FUS_FR1Bulkhead", [C_NOSE], smooth=False)
o["detail"] = "FR1 bulkhead face behind the radome (TMJ Structures: FR1 carries the radome hinges/hooks and the weather-radar brackets); simplified flat plate"
made.append(o.name)
# RTA (TMJ Navigation 16: WU-880 18-inch flat-plate radiator, base dia 255 mm; WU-660 12-inch also listed) - simplified
mb = MB(); ac = Vector((0.0, 1.875, 1.90)); FW = Vector((0, -1, 0))
mb.add(*cylinder(Vector((0, yb-0.002, 1.90)), Vector((0, yb-0.120, 1.90)), 0.1275, n=40), M_RADAR)        # drive / base unit
mb.add(*cylinder(Vector((0, yb-0.120, 1.90)), Vector((0, yb-0.150, 1.90)), 0.060, n=24), M_RADAR)          # gimbal hub
mb.add(*prism2d([(-0.012, -0.10), (0.012, -0.10), (0.012, 0.10), (-0.012, 0.10)], Vector((0, ac.y+0.017, 1.90)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), 0.0, yb-0.149-(ac.y+0.017)), M_RADAR)
mb.add(*cylinder(ac+Vector((0, 0.018, 0)), ac+Vector((0, -0.018, 0)), 0.2286, n=64), M_RADAR)             # 18-inch flat plate
o = mb.build("NAV_WxRadarAntenna", [C_NOSE], origin=frame_matrix(Vector((0, yb-0.135, 1.90)), Vector((1, 0, 0)), Vector((0, 0, 1))), smooth=False)
o["detail"] = "Weather radar receiver/transmitter antenna behind the radome (TMJ Navigation 16.4: WU-880, 18-in flat plate, 255 mm base); position/mount simplified - only seen with the radome open"
o["anim"] = "scan: rotate about local Z (+-60 deg), tilt about local X (+-15 deg)"
made.append(o.name)

# ================================================================== FUS_Body boolean (end of stack)
b = fb.modifiers.new("NoseCuts", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = SOLVER
b.operand_type = 'COLLECTION'; b.collection = C_CUTN
def find_lc(name, root=None):
    root = root or vl.layer_collection
    if root.name == name: return root
    for ch in root.children:
        r = find_lc(name, ch)
        if r: return r
lc = find_lc("CUT_Nose")
if lc: lc.hide_viewport = True
bpy.data.meshes.remove(body_me)
vl.update()
fbe = fb.evaluated_get(bpy.context.evaluated_depsgraph_get())
nverts = len(fbe.data.vertices)
bpy.ops.wm.save_mainfile()
result = {"screws": ret_info, "made": made, "hinge": [round(c, 3) for c in HINGE], "strips": strip_len, "wiper_hubs": wiper_info, "pos": probe_pos,
          "stack": [m.name for m in fb.modifiers], "body_verts": nverts, "radome_verts": len(rad.data.vertices)}
