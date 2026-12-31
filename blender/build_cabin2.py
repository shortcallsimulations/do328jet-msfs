# DO328JET  -  CABIN FIT CHECK (v1, 2026-10-06).  Pipeline step 20 (after build_cabin 12 + build_faseat 12b; door_anim, now
#   step 21, must be re-run after this so the Type III exits are solved against the seats).  Run from a bpy.app.timers callback.
# Builds the 31-seat layout (11 LH singles, 10 RH doubles), the aft galley (ATLAS trolleys, the author's photo), the lavatory
# (FCOM plan + iso) with its folding door, the LH entrance bulkhead and the cabin-side dressing of the forward partition, opens
# the cockpit doorway up to the ceiling (photo), steps the rear partition behind the lavatory (plan) and runs the fit checks.
# Data + sources: cabin2_geom.py.  Collections INT_Cabin/INT_Seats, INT_Galley, INT_Lav, INT_Furnishing; cutters CUTTERS/CUT_Cabin2.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
G = {}; exec(open(SCR+r"\cabin2_geom.py", encoding="utf-8").read(), G)
CG = {}; exec(open(SCR+r"\cabin_geom.py", encoding="utf-8").read(), CG)
T0 = time.time(); scn = bpy.context.scene; vl = bpy.context.view_layer
TAG = "cabin2_v1"; checks = {}; made = []; warn = []
FW = CG['FLOOR_WL']
scn.frame_set(0)

# ------------------------------------------------------------------ collections + clean-up (idempotent)
def coll(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent.children.get(c.name) is None: parent.children.link(c)
    return c
C_INT = bpy.data.collections['INT_Cabin']
C_SEAT = coll("INT_Seats", C_INT); C_GAL = coll("INT_Galley", C_INT); C_LAV = coll("INT_Lav", C_INT)
C_FURN = coll("INT_Furnishing", C_INT); C_CUT = coll("CUT_Cabin2", bpy.data.collections['CUTTERS'])
def kill(o):
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
for o in list(C_CUT.objects): kill(o)
for me in [m for m in bpy.data.meshes if m.users == 0 and m.name.startswith(("ME_Seat", "CAB_"))]: bpy.data.meshes.remove(me)
pa = bpy.data.objects['CAB_PartitionAft']
for m in [m for m in pa.modifiers if m.name == "LavStep"]: pa.modifiers.remove(m)
vl.update()

def mat(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough; return m
M_FAB = mat("M_SeatLeather", (0.08, 0.10, 0.20, 1), 0.0, 0.55)      # dark-blue leather (photo 'cockpit_doorway')
M_HEAD = mat("M_SeatHeadrest", (0.80, 0.80, 0.78, 1), 0.0, 0.7)     # light headrest cover (FCOM figs grey, photo 'fwd_rh')
M_SFRAME = mat("M_SeatFrame", (0.70, 0.71, 0.73, 1), 0.8, 0.35)
M_SPLAS = mat("M_SeatPlastic", (0.62, 0.63, 0.64, 1), 0.0, 0.5)     # tray tables (light grey, photo)
M_ARM = mat("M_SeatArmrest", (0.06, 0.06, 0.07, 1), 0.0, 0.5)       # black armrests (photo 'fwd_rh')
M_BELT = mat("M_SeatBelt", (0.12, 0.12, 0.14, 1), 0.0, 0.8)
M_CHR = bpy.data.materials.get("M_Chrome") or mat("M_Chrome", (0.8, 0.8, 0.82, 1), 1.0, 0.2)
M_PLAC = bpy.data.materials.get("M_PlacardWhite") or mat("M_PlacardWhite", (0.92, 0.92, 0.90, 1))
M_GW = mat("M_GalleyWhite", (0.86, 0.86, 0.84, 1), 0.0, 0.45)
M_GG = mat("M_GalleyGrey", (0.58, 0.59, 0.60, 1), 0.3, 0.45)
M_GIN = mat("M_GalleyInside", (0.40, 0.41, 0.42, 1), 0.2, 0.6)
M_CART = mat("M_TrolleyNavy", (0.09, 0.12, 0.20, 1), 0.0, 0.5)
M_CFR = mat("M_TrolleyFrame", (0.74, 0.75, 0.77, 1), 0.8, 0.35)
M_RED = bpy.data.materials.get("M_HandleRed") or mat("M_HandleRed", (0.75, 0.06, 0.05, 1), 0.0, 0.4)
M_DARK = bpy.data.materials.get("M_GripDark") or mat("M_GripDark", (0.10, 0.10, 0.11, 1), 0.0, 0.6)
M_BLK = mat("M_BlackPlastic", (0.03, 0.03, 0.035, 1), 0.0, 0.4)
M_LAV = mat("M_LavWhite", (0.88, 0.87, 0.84, 1), 0.0, 0.4)
M_LAVG = mat("M_LavGrey", (0.70, 0.70, 0.70, 1), 0.2, 0.4)
M_STEEL = mat("M_SteelBrushed", (0.72, 0.72, 0.74, 1), 1.0, 0.3)
M_MIR = mat("M_Mirror", (0.85, 0.88, 0.90, 1), 1.0, 0.03)
M_BLUE = mat("M_BulkheadFabric", (0.07, 0.11, 0.30, 1), 0.0, 0.85)  # blue upholstered panels (photos)
M_PART = bpy.data.materials.get("M_CabPartition") or mat("M_CabPartition", (0.70, 0.70, 0.72, 1))
M_SCR = mat("M_ScreenDark", (0.05, 0.07, 0.10, 1), 0.0, 0.1)
M_CUT = bpy.data.materials.get("M_Cutter") or mat("M_Cutter", (1.0, 0.25, 0.1, 0.35))

# ------------------------------------------------------------------ mesh builder (as door_anim)
class MB:
    def __init__(self): self.v = []; self.f = []; self.m = []; self.mats = []; self.sm = []
    def add(self, VF, material, smooth=False):
        V, F = VF
        if material not in self.mats: self.mats.append(material)
        mi = self.mats.index(material); o = len(self.v)
        self.v += [tuple(p) for p in V]; self.f += [tuple(o+i for i in f) for f in F]; self.m += [mi]*len(F); self.sm += [smooth]*len(F)
        return self
    def mesh(self, name, sharp=35, recalc=True, origin=None):
        Mi = origin.inverted() if origin is not None else Matrix.Identity(4)
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(Mi @ Vector(p)) for p in self.v], [], self.f); me.update()
        for mm in self.mats: me.materials.append(mm)
        me.polygons.foreach_set('material_index', self.m); me.polygons.foreach_set('use_smooth', self.sm)
        if recalc:
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
        return me
    def build(self, name, colls, sharp=35, recalc=True, origin=None):
        me = self.mesh(name, sharp, recalc, origin); return obj(name, me, colls, origin)
def obj(name, me, colls, M=None):
    o = bpy.data.objects.new(name, me)
    if M is not None: o.matrix_world = M
    for c in colls: c.objects.link(o)
    o["tag"] = TAG; made.append(name); return o
def parent_keep(ch, par):
    ch.parent = par; ch.matrix_parent_inverse = par.matrix_world.inverted()

# ------------------------------------------------------------------ geometry helpers
def loop_tube(rings, cap0=True, cap1=True):
    V = []; F = []; n = len(rings[0])
    for r in rings: V += [tuple(p) for p in r]
    for j in range(len(rings)-1):
        for k in range(n):
            a = j*n+k; b = j*n+(k+1) % n; F.append((a, b, b+n, a+n))
    if cap0: F.append(tuple(reversed(range(n))))
    if cap1: F.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    return V, F
def cyl(c0, c1, r, n=16):
    c0 = Vector(c0); c1 = Vector(c1); ax = (c1-c0).normalized(); e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1)
    ring = lambda c: [c+(e1*math.cos(2*math.pi*k/n)+e2*math.sin(2*math.pi*k/n))*r for k in range(n)]
    return loop_tube([ring(c0), ring(c1)])
def tube(pts, r, n=10):
    pts = [Vector(p) for p in pts]; rings = []; pe = None
    for i, p in enumerate(pts):
        if i == 0: t = (pts[1]-pts[0]).normalized()
        elif i == len(pts)-1: t = (pts[-1]-pts[-2]).normalized()
        else: t = ((pts[i]-pts[i-1]).normalized()+(pts[i+1]-pts[i]).normalized()).normalized()
        e1 = t.orthogonal().normalized() if pe is None else (pe-t*pe.dot(t)).normalized()
        e2 = t.cross(e1); pe = e1
        rings.append([p+(e1*math.cos(2*math.pi*k/n)+e2*math.sin(2*math.pi*k/n))*r for k in range(n)])
    return loop_tube(rings)
def box(c, ax, ay, az, hx, hy, hz):
    c = Vector(c); ax = Vector(ax); ay = Vector(ay); az = Vector(az)
    V = [c+ax*sx*hx+ay*sy*hy+az*sz*hz for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return V, F
def bx(x0, x1, y0, y1, z0, z1):
    return box(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), (1, 0, 0), (0, 1, 0), (0, 0, 1), abs(x1-x0)/2, abs(y1-y0)/2, abs(z1-z0)/2)
def close_loft(rings, cap=True):
    V = []; F = []; L = len(rings[0]); idx = []
    for r in rings: idx.append(len(V)); V += [tuple(p) for p in r]
    for a, b in zip(idx[:-1], idx[1:]):
        for k in range(L): F.append((a+k, a+(k+1) % L, b+(k+1) % L, b+k))
    if cap: F.append(tuple(idx[0]+k for k in reversed(range(L)))); F.append(tuple(idx[-1]+k for k in range(L)))
    return V, F
def prism_y(poly, y0, y1): return close_loft([[(x, y0, z) for (x, z) in poly], [(x, y1, z) for (x, z) in poly]])
def area2(P): return 0.5*sum(P[i][0]*P[(i+1) % len(P)][1]-P[(i+1) % len(P)][0]*P[i][1] for i in range(len(P)))
def ccw(P): return list(P) if area2(P) > 0 else list(P)[::-1]
def fillet(P, R, n=5):
    N = len(P); out = []
    for i in range(N):
        p0 = Vector(P[i-1]); p1 = Vector(P[i]); p2 = Vector(P[(i+1) % N]); rr = R[i] if isinstance(R, (list, tuple)) else R
        d1 = p0-p1; d2 = p2-p1
        if rr <= 0 or d1.length < 1e-6 or d2.length < 1e-6: out.append((p1.x, p1.y)); continue
        d1.normalize(); d2.normalize(); ang = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
        if ang < 1e-3 or ang > math.pi-1e-3: out.append((p1.x, p1.y)); continue
        t = rr/math.tan(ang/2); t = min(t, 0.45*(p0-p1).length, 0.45*(p2-p1).length); rr = t*math.tan(ang/2)
        a = p1+d1*t; c = p1+(d1+d2).normalized()*(rr/math.sin(ang/2)); b = p1+d2*t
        aa = math.atan2((a-c).y, (a-c).x); ab = math.atan2((b-c).y, (b-c).x); da = ab-aa
        while da > math.pi: da -= 2*math.pi
        while da < -math.pi: da += 2*math.pi
        for k in range(n+1): out.append((c.x+rr*math.cos(aa+da*k/n), c.y+rr*math.sin(aa+da*k/n)))
    return out
def resample(P, n, closed=True):
    pts = [Vector(p) for p in P]+([Vector(P[0])] if closed else [])
    L = [0.0]
    for a, b in zip(pts[:-1], pts[1:]): L.append(L[-1]+(b-a).length)
    tot = L[-1]; out = []; j = 0; m = n if closed else n-1
    for k in range(n):
        s = tot*k/m
        while j < len(L)-2 and L[j+1] < s: j += 1
        f = (s-L[j])/max(L[j+1]-L[j], 1e-12); p = pts[j].lerp(pts[j+1], min(max(f, 0.0), 1.0)); out.append((p.x, p.y))
    return out
def offset_in(P, d):
    N = len(P); out = []
    for i in range(N):
        a = Vector(P[i-1]); b = Vector(P[i]); c = Vector(P[(i+1) % N])
        e1 = (b-a); e2 = (c-b)
        e1 = e1.normalized() if e1.length > 1e-9 else e2.normalized(); e2 = e2.normalized() if e2.length > 1e-9 else e1
        n1 = Vector((-e1.y, e1.x)); n2 = Vector((-e2.y, e2.x)); m = n1+n2
        m = m.normalized() if m.length > 1e-9 else n1
        k = max(m.dot(n1), 0.35); q = b+m*(d/k); out.append((q.x, q.y))
    return out
def pillow(P, T, r, fmap, nr=3):
    """P = CCW outline (a, b); extruded along c from 0 to T with its edges rounded (radius r); fmap(a, b, c) -> world point"""
    P = ccw(P); r = min(r, 0.49*T); rings = []
    if r <= 1e-4: rings = [(P, 0.0), (P, T)]
    else:
        for k in range(nr+1):
            th = math.pi/2*k/nr; rings.append((offset_in(P, r*(1-math.sin(th))), r*(1-math.cos(th))))
        for k in range(nr, -1, -1):
            th = math.pi/2*k/nr; rings.append((offset_in(P, r*(1-math.sin(th))), T-r*(1-math.cos(th))))
    return loop_tube([[fmap(a, b, c) for (a, b) in Q] for (Q, c) in rings])
def polar(loop, c, n):
    cu, cv = c; A = sorted((math.atan2(v-cv, u-cu), math.hypot(u-cu, v-cv)) for (u, v) in resample(loop, 240))
    A = [(a-2*math.pi, r) for a, r in A[-2:]]+A+[(a+2*math.pi, r) for a, r in A[:2]]; out = []
    for k in range(n):
        t = -math.pi+2*math.pi*k/n
        for i in range(1, len(A)):
            if t <= A[i][0]:
                f = (t-A[i-1][0])/max(A[i][0]-A[i-1][0], 1e-9); r = A[i-1][1]+f*(A[i][1]-A[i-1][1]); break
        out.append((cu+r*math.cos(t), cv+r*math.sin(t)))
    return out
def plate_hole(outer, inner, t, fmap, n=40):
    cu = sum(p[0] for p in inner)/len(inner); cv = sum(p[1] for p in inner)/len(inner)
    O = polar(outer, (cu, cv), n); I = polar(inner, (cu, cv), n)
    rings = [[fmap(a, b, 0.0) for a, b in O], [fmap(a, b, t) for a, b in O], [fmap(a, b, t) for a, b in I], [fmap(a, b, 0.0) for a, b in I]]
    return loop_tube(rings+[rings[0]], False, False)
def ellipse(c, a, b, n=32): return [(c[0]+a*math.cos(2*math.pi*k/n), c[1]+b*math.sin(2*math.pi*k/n)) for k in range(n)]
def clip_half(P, keep):
    """Sutherland-Hodgman against keep(p) -> signed value (>= 0 inside)"""
    out = []
    for i in range(len(P)):
        a = P[i-1]; b = P[i]; fa = keep(a); fb = keep(b)
        if fb >= 0:
            if fa < 0: t = fa/(fa-fb); out.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
            out.append(b)
        elif fa >= 0: t = fa/(fa-fb); out.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
    return out
def clip_rect(P, x0, x1, z0, z1):
    for f in (lambda p: p[0]-min(x0, x1), lambda p: max(x0, x1)-p[0], lambda p: p[1]-z0, lambda p: z1-p[1]):
        P = clip_half(P, f)
        if len(P) < 3: return []
    return P

# ------------------------------------------------------------------ cabin lining law (same as build_cabin: FUS_Body section + inset)
FBM = bpy.data.objects['FUS_Body'].data
_SEC = {}
def section(y):
    key = round(y, 4)
    if key in _SEC: return _SEC[key]
    bm = bmesh.new(); bm.from_mesh(FBM)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
    P = [v.co.copy() for v in r['geom_cut'] if isinstance(v, bmesh.types.BMVert)]; bm.free()
    P = P+[Vector((-p.x, p.y, p.z)) for p in P]
    zt = max(p.z for p in P); zb = min(p.z for p in P); zc = 0.5*(zt+zb)
    A = sorted((math.atan2(p.x, p.z-zc), math.hypot(p.x, p.z-zc)) for p in P)
    A = [(a-2*math.pi, r_) for a, r_ in A[-3:]]+A+[(a+2*math.pi, r_) for a, r_ in A[:3]]
    xs = [a for a, _ in A]; rs = [r_ for _, r_ in A]
    def rf(phi):
        for i in range(1, len(xs)):
            if phi <= xs[i]:
                t = (phi-xs[i-1])/max(xs[i]-xs[i-1], 1e-9); return rs[i-1]+t*(rs[i]-rs[i-1])
        return rs[-1]
    _SEC[key] = (zc, rf); return _SEC[key]
def liner_pt(y, phi):
    zc, rf = section(y); r0 = rf(phi); z0 = zc+r0*math.cos(phi); r = r0-CG['liner_inset'](z0)
    return (r*math.sin(phi), zc+r*math.cos(phi))
_LC = {}
def liner_curve(y, s, gap=0.0):
    """inner lining on side s (+1 LH / -1 RH) from the crown (phi 0) down to the bottom, offset inward by gap"""
    key = (round(y, 4), s, round(gap, 4))
    if key in _LC: return _LC[key]
    zc = section(y)[0]; out = []
    for k in range(0, 721):
        phi = s*math.pi*k/720; x, z = liner_pt(y, phi)
        d = Vector((-x, zc-z)); d = d.normalized() if d.length > 1e-9 else Vector((0, -1))
        out.append((x+d.x*gap, z+d.y*gap))
    _LC[key] = out; return out
def liner_x(y, z, s, gap=0.0):
    C = liner_curve(y, s, gap)
    for (x0, z0), (x1, z1) in zip(C[:-1], C[1:]):
        if (z0-z)*(z1-z) <= 0 and abs(z1-z0) > 1e-12 and z0 >= z1:
            t = (z-z0)/(z1-z0); return x0+t*(x1-x0)
    return None
def furn_section(y, s, xin, ztop, gap, n=40, zf=FW):
    """region of the cabin section on side s outboard of the plane x = xin, between zf and ztop (None = up to the lining),
       inset 'gap' from the lining.  Returns a closed polygon: inboard-bottom, inboard-top, (top edge,) n resampled lining
       points down to the floor."""
    C = liner_curve(y, s, gap)
    def inside(p): return s*(p[0]-xin) >= 0 and (ztop is None or p[1] <= ztop) and p[1] >= zf
    i0 = next(i for i, p in enumerate(C) if inside(p))
    i1 = max(i for i, p in enumerate(C) if inside(p))
    def cross(a, b):        # boundary point between an outside a and an inside b
        lo, hi = Vector(a), Vector(b)
        for _ in range(40):
            m = (lo+hi)/2
            if inside((m.x, m.y)): hi = m
            else: lo = m
        return (hi.x, hi.y)
    p0 = cross(C[i0-1], C[i0]) if i0 > 0 else C[i0]
    p1 = cross(C[i1+1], C[i1]) if i1 < len(C)-1 else C[i1]
    curve = [p0]+C[i0:i1+1]+[p1]
    curve = resample(curve, n, closed=False)
    head = [(xin, zf)]
    if ztop is not None and abs(curve[0][1]-ztop) < 1e-4: head.append((xin, ztop))
    poly = head+curve
    return poly
def loft_sections(ys, fn):
    return close_loft([[(x, y, z) for (x, z) in fn(y)] for y in ys])

# ------------------------------------------------------------------ boolean helper (EXACT, applied)
def apply_bools(o, cutters, mode='DIFFERENCE'):
    for i, c in enumerate(cutters):
        m = o.modifiers.new("B%02d" % i, 'BOOLEAN'); m.operation = mode; m.solver = 'EXACT'; m.object = c
        m.material_mode = 'INDEX'; m.use_hole_tolerant = True
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    oe = o.evaluated_get(dg); me = oe.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); oe.to_mesh_clear()
    for m in list(o.modifiers): o.modifiers.remove(m)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    for c in cutters: kill(c)
def cutter(name, VF, mat_index=0):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in VF[0]], [], [tuple(f) for f in VF[1]]); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('material_index', [mat_index]*len(me.polygons))
    o = bpy.data.objects.new(name, me); C_CUT.objects.link(o); o.display_type = 'WIRE'; o.hide_render = True; return o

# ================================================================== 1. SEATS
S = G['SEAT']; REC = math.radians(S['back_recline']); sR, cR = math.sin(REC), math.cos(REC)
def seat_mesh(kind, stud_u=None):
    s = 1 if kind == 'S' else -1                          # LH singles: outboard +X; RH doubles: outboard -X
    L = lambda u, v, w: Vector((s*u, v, w))
    mb = MB()
    if kind == 'S': places = [(0.05, 0.51)]; arms = [(0.0, 0.05), (0.51, 0.56)]; rails = [0.05, 0.51]; u_end = 0.56; u_leg = 0.10
    else: places = [(0.05, 0.51), (0.56, 1.02)]; arms = [(0.0, 0.05), (0.51, 0.56)]; rails = [0.05, 0.535, 1.00]; u_end = 1.02; u_leg = 0.535
    # cushions (FCOM figs: bottom cushion with a raised rounded front edge)
    PC = fillet(ccw([(0.02, 0.335), (0.48, 0.335), (0.48, 0.415), (0.07, 0.447), (0.02, 0.43)]), [0.02, 0.02, 0.03, 0.05, 0.02], 4)
    PC = resample(PC, 48)
    wtop = lambda v: 0.447-0.032*(v-0.07)/0.41
    for (u0, u1) in places:
        mb.add(pillow(PC, u1-u0-0.004, 0.03, lambda a, b, c, u0=u0: L(u0+0.002+c, a, b)), M_FAB, True)
    # backs: reclined 12 deg, waisted outline with flared shoulders and a rounded top (FCOM single/double seat figures + photos)
    PB = fillet(ccw([(-0.225, -0.08), (0.225, -0.08), (0.212, 0.18), (0.236, 0.44), (0.240, 0.60), (0.20, 0.715), (-0.20, 0.715),
                     (-0.240, 0.60), (-0.236, 0.44), (-0.212, 0.18)]), [0.02, 0.02, 0, 0, 0, 0.07, 0.07, 0, 0, 0], 6)
    PB = resample(PB, 72)
    TB = 0.085; bv, bw = S['back_base']
    tb = lambda b: 0.095-0.025*min(max(b/0.715, 0.0), 1.0)
    def bmap(uc, cfun):
        return lambda a, b, c: L(uc+a, bv+b*sR+cfun(b, c)*cR, bw+b*cR-cfun(b, c)*sR)
    PH = fillet(ccw([(-0.205, 0.46), (0.205, 0.46), (0.205, 0.665), (-0.205, 0.665)]), [0.02, 0.02, 0.07, 0.07], 5)
    PT = fillet(ccw([(-0.17, 0.26), (0.17, 0.26), (0.17, 0.54), (-0.17, 0.54)]), 0.02, 4)
    PP = fillet(ccw([(-0.175, 0.04), (0.175, 0.04), (0.175, 0.23), (-0.175, 0.23)]), 0.015, 3)
    PL = ccw([(-0.07, 0.47), (0.07, 0.47), (0.07, 0.50), (-0.07, 0.50)])
    for (u0, u1) in places:
        uc = (u0+u1)/2
        mb.add(pillow(PB, TB, 0.022, bmap(uc, lambda b, c: c*tb(b)/TB)), M_FAB, True)
        mb.add(pillow(PH, 0.007, 0.003, bmap(uc, lambda b, c: c-0.005)), M_HEAD, True)            # headrest cover (front)
        mb.add(pillow(PT, 0.009, 0.003, bmap(uc, lambda b, c: tb(b)-0.002+c)), M_SPLAS, False)     # tray table (rear)
        mb.add(pillow(PL, 0.001, 0.0, bmap(uc, lambda b, c: tb(b)+0.007+c)), M_PLAC, False)        # life-vest placard
        mb.add(pillow(PP, 0.012, 0.004, bmap(uc, lambda b, c: tb(b)-0.004+c)), M_FAB, True)        # literature pocket
        m0 = bmap(uc, lambda b, c: tb(b)+c)
        mb.add(box(m0(0.0, 0.552, 0.006), (s, 0, 0), (0, cR, -sR), (0, sR, cR), 0.03, 0.008, 0.009), M_SPLAS)   # tray latch
        # lap belt: two straps from the back / cushion joint to a buckle at the centre (FCOM figs)
        for sg in (-1, 1):
            pts = [(uc+sg*0.205, 0.47), (uc+sg*0.12, 0.37), (uc+sg*0.03, 0.315)]
            for (ua, va), (ub, vb) in zip(pts[:-1], pts[1:]):
                A = L(ua, va, wtop(va)+0.004); B = L(ub, vb, wtop(vb)+0.004); ax = (B-A).normalized()
                ay = Vector((0, 0, 1)).cross(ax).normalized(); az = ax.cross(ay).normalized()
                mb.add(box((A+B)/2, ax, ay, az, (B-A).length/2+0.004, 0.022, 0.0015), M_BELT)
        mb.add(box(L(uc, 0.31, wtop(0.31)+0.009), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.035, 0.022, 0.006), M_CHR)
    # armrests (aisle + centre on the double, both sides on the single - FCOM figs) with strut and rear pivot
    PA = fillet(ccw([(0.05, 0.585), (0.47, 0.585), (0.47, 0.64), (0.05, 0.64)]), [0.025, 0.01, 0.01, 0.025], 4)
    for (a0, a1) in arms:
        ac = (a0+a1)/2
        mb.add(pillow(PA, a1-a0, 0.012, lambda a, b, c, a0=a0: L(a0+c, a, b)), M_ARM, True)
        mb.add(tube([L(ac, 0.22, 0.59), L(ac, 0.27, 0.45), L(ac, 0.30, 0.33)], 0.011), M_SFRAME)
        mb.add(cyl(L(a0+0.002, 0.445, 0.61), L(a1-0.002, 0.445, 0.61), 0.022), M_SFRAME)
    # frame: pan rails, front/rear cross tubes, leg plate (triangular hole), front stud + rear track fittings, baggage bar
    for ur in rails: mb.add(box(L(ur, 0.255, 0.312), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.010, 0.215, 0.018), M_SFRAME)
    for vt in (0.07, 0.43): mb.add(cyl(L(0.015, vt, 0.31), L(u_end-0.015, vt, 0.31), 0.016, 12), M_SFRAME)
    out = fillet(ccw([(0.03, 0.295), (0.30, 0.295), (0.17, 0.035), (0.08, 0.035)]), 0.015, 3)
    inn = fillet(ccw([(0.11, 0.25), (0.24, 0.25), (0.145, 0.10)]), 0.012, 3)
    mb.add(plate_hole(out, inn, 0.014, lambda a, b, c: L(u_leg-0.007+c, a, b)), M_SFRAME)
    mb.add(box(L(u_leg, 0.125, 0.019), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.020, 0.048, 0.016), M_SFRAME)   # front stud fitting
    mb.add(box(L(u_leg, 0.500, 0.017), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.018, 0.050, 0.014), M_SFRAME)   # rear track fitting
    mb.add(tube([L(u_leg, 0.50, 0.03), L(u_leg, 0.42, 0.295)], 0.013), M_SFRAME)
    if kind == 'S':
        bar = [(u_leg, 0.14, 0.04), (0.25, 0.13, 0.045), (0.36, 0.115, 0.055), (0.425, 0.10, 0.08), (0.46, 0.09, 0.13), (0.48, 0.08, 0.20), (0.495, 0.075, 0.29)]
    else:
        bar = [(u_leg, 0.14, 0.04), (0.70, 0.13, 0.045), (0.85, 0.115, 0.055), (0.93, 0.10, 0.075), (0.965, 0.09, 0.12), (0.985, 0.08, 0.20), (1.00, 0.075, 0.29)]
    mb.add(tube([L(*p) for p in bar], 0.013), M_SFRAME)
    if kind == 'D' and stud_u:            # side stud into the sidewall (FCOM double-seat fig. "SIDE STUD")
        mb.add(cyl(L(0.925, 0.10, 0.075), L(stud_u-0.006, 0.10, 0.075), 0.008, 10), M_SFRAME)
        mb.add(box(L(stud_u-0.006, 0.10, 0.075), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.003, 0.022, 0.022), M_SFRAME)
    return mb.mesh("ME_Seat%s" % ('Single' if kind == 'S' else 'Double'), sharp=40)
# side-stud length: lining at 0.075 above the carpet, mid STA of the doubles (constant section there)
xw = liner_x(9.0, FW+0.075-0.022, -1)             # lining at the plate's lower edge (wall slopes outward going up)
stud_u = G['RH_INB']-xw
ME_S = seat_mesh('S'); ME_D = seat_mesh('D', stud_u)
seats = []
for k, y in enumerate(G['LH_FRONT']):
    o = obj("CAB_Seat_L%02d" % (k+1), ME_S, [C_SEAT], Matrix.Translation((G['LH_INB'], y, FW)))
    o["seat"] = "L%02d" % (k+1); o["places"] = 1; o["front_sta"] = y; seats.append(o)
for k, y in enumerate(G['RH_FRONT']):
    o = obj("CAB_Seat_R%02d" % (k+1), ME_D, [C_SEAT], Matrix.Translation((G['RH_INB'], y, FW)))
    o["seat"] = "R%02d" % (k+1); o["places"] = 2; o["front_sta"] = y; seats.append(o)
for o in seats:
    o["detail"] = ("Passenger seat (FCOM E&F p11/12 figures; photos 'fwd_rh_seats', 'cockpit_doorway'): cushion 0.46 wide, back reclined "
                   "12 deg with headrest cover, tray table + literature pocket on the back, folding armrests (aisle + centre / both on "
                   "the single), leg plate on a floor track (front stud + rear track fitting), baggage-bar tube; doubles have the side "
                   "stud into the sidewall.  Position from the FCOM plan; heights / sizes ESTIMATED.  Origin = inboard-front edge on the carpet")
checks['seats'] = dict(count_objects=len(seats), places=sum(o["places"] for o in seats), lh_front=G['LH_FRONT'], rh_front=G['RH_FRONT'],
                       lh_pitch=[round(b-a, 3) for a, b in zip(G['LH_FRONT'][:-1], G['LH_FRONT'][1:])],
                       rh_pitch=[round(b-a, 3) for a, b in zip(G['RH_FRONT'][:-1], G['RH_FRONT'][1:])], side_stud_u=round(stud_u, 3))

# ================================================================== 2. GALLEY (RH aft, ATLAS trolleys)
GA = G['GALLEY']; GF = G['GALLEY_FACE']; y0g, y1g = GA['y0'], GA['y1']; xin = GA['bl_in']; ztop = FW+GA['top']
gsec = lambda y: furn_section(y, -1, xin, ztop, GA['wall_gap'], n=40, zf=FW+0.002)
V, F = loft_sections([y0g, (y0g+y1g)/2, y1g], gsec)
mbg = MB().add((V, F), M_GW); body = mbg.build("CAB_Galley", [C_GAL], sharp=30)
body.data.materials.append(M_GIN)                                  # slot 1 = compartment interiors
ox = lambda o_: xin-o_                                               # face offset -> BL
cuts = []
for (a, b) in GF['bays']:
    cuts.append(cutter("cut_bay", bx(ox(b), ox(a), y1g-GF['bay_depth'], y1g+0.05, FW-0.02, FW+GF['bay_z'][1]), 1))
    cuts.append(cutter("cut_cont", bx(ox(b), ox(a), y1g-GF['cont_depth'], y1g+0.05, FW+GF['cont_z'][0], FW+GF['cont_z'][1]), 1))
o0, o1, z0, z1, dep = GF['bev']
cuts.append(cutter("cut_bev", bx(ox(o1), ox(o0), y1g-dep, y1g+0.05, FW+z0, FW+z1), 1))
apply_bools(body, cuts)
body["detail"] = ("Aft galley, RH, STA %.3f-%.3f, BL %.3f to the lining (12 mm gap), %.2f high (FCOM E&F p17).  Face per the author's photo "
                  "'galley_atlas.jpg': 2 half-size ATLAS trolley bays, container compartments, shelf, beverage recess, handset panel, "
                  "outboard column.  Aft face 6 mm ahead of the service-door clear opening" % (y0g, y1g, xin, GA['top']))
# face fittings
FACE = gsec(y1g)                                    # face outline (x, z) at the aft face
def face_panel(mb, o_a, o_b, za, zb, material, proud=0.004, inset=0.004, r=0.006):
    P = clip_rect(offset_in(ccw(FACE), 0.006), ox(o_b), ox(o_a), FW+za, FW+zb)
    if len(P) < 3: return None
    P = fillet(ccw(offset_in(ccw(P), inset)), r, 2)
    mb.add(pillow(P, proud, 0.0015, lambda a, b, c: Vector((a, y1g-0.001+c, b))), material)
    return P
mbf = MB()
for (a, b) in GF['bays']:
    oc = (a+b)/2
    for oo in (a+0.045, b-0.045):                                  # red turn latches (2 per trolley, photo)
        mbf.add(box((ox(oo), y1g+0.010, FW+1.040), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.009, 0.006, 0.040), M_RED)
        mbf.add(cyl((ox(oo), y1g-0.002, FW+1.078), (ox(oo), y1g+0.010, FW+1.078), 0.010, 10), M_RED)
    # container (one per compartment) with label window, placard, handle, latch knob (photo)
    cz0, cz1 = GF['cont_z']; cw, ch = G['CONTAINER']['w'], G['CONTAINER']['h']; czc = FW+(cz0+cz1)/2
    yc1 = y1g-0.004
    mbf.add(bx(ox(oc)-cw/2, ox(oc)+cw/2, yc1-G['CONTAINER']['d'], yc1, czc-ch/2, czc+ch/2), M_GG)
    mbf.add(bx(ox(oc)-0.075, ox(oc)+0.075, yc1, yc1+0.001, czc+0.105, czc+0.165), M_DARK)
    mbf.add(bx(ox(oc)-0.055, ox(oc)+0.055, yc1, yc1+0.001, czc+0.040, czc+0.068), M_PLAC)
    mbf.add(tube([(ox(oc)-0.055, yc1, czc-0.060), (ox(oc)-0.055, yc1+0.022, czc-0.060), (ox(oc)+0.055, yc1+0.022, czc-0.060),
                  (ox(oc)+0.055, yc1, czc-0.060)], 0.006, 8), M_STEEL)
    mbf.add(cyl((ox(oc)-0.112, yc1, czc-0.02), (ox(oc)-0.112, yc1+0.012, czc-0.02), 0.016, 14), M_STEEL)
    for oo in (a+0.004, b-0.004):                                 # red restraint pins on the compartment sides
        for zz in (czc-0.12, czc+0.10): mbf.add(cyl((ox(oo), y1g-0.002, FW+0+zz-FW), (ox(oo), y1g+0.012, zz), 0.005, 8), M_RED)
# shelf
s0, s1 = GF['shelf_z']
mbf.add(bx(ox(GF['bays'][1][1]), ox(GF['bays'][0][0]), y1g-0.05, y1g+GF['shelf_proud'], FW+s0, FW+s1), M_GW)
# beverage recess: back panel + two taps (spigot body, spout, black lever) (photo)
mbf.add(bx(ox(o1)+0.002, ox(o0)-0.002, y1g-dep, y1g-dep+0.004, FW+z0+0.002, FW+z1-0.002), M_GG)
for ot in GF['taps_o']:
    xt = ox(ot); yb = y1g-dep+0.004; zt = FW+GF['tap_z']
    mbf.add(box((xt, yb+0.030, zt), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.030, 0.030, 0.045), M_STEEL)
    mbf.add(tube([(xt, yb+0.055, zt-0.02), (xt, yb+0.085, zt-0.03), (xt, yb+0.090, zt-0.08)], 0.009, 8), M_STEEL)
    mbf.add(tube([(xt, yb+0.060, zt+0.03), (xt-0.03, yb+0.10, zt+0.07), (xt-0.05, yb+0.11, zt+0.09)], 0.010, 8), M_BLK)
# handset panel + handset with cord (photo)
p0, p1, pz0, pz1 = GF['phone']
face_panel(mbf, p0, p1, pz0, pz1, M_GW, proud=0.010, r=0.004)
xh = ox(GF['handset_o']); yh = y1g+0.012
zh = FW+GF['handset_z']
mbf.add(box((xh, yh+0.020, zh), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.040, 0.008, 0.115), M_GW)                   # cradle
mbf.add(pillow(fillet(ccw([(-0.028, -0.11), (0.028, -0.11), (0.030, 0.11), (-0.030, 0.11)]), 0.02, 3), 0.040, 0.010,
               lambda a, b, c: Vector((xh+a, yh+0.028+c, zh+b))), M_BLK, True)
mbf.add(tube([(xh, yh+0.045, zh-0.115), (xh+0.010, yh+0.050, zh-0.215), (xh-0.005, yh+0.040, zh-0.315), (xh+0.004, yh+0.030, zh-0.395)], 0.007, 8), M_BLK)
# outboard column: switch panel, doors (photo)
for (kind, za, zb) in GF['col_parts']:
    P = face_panel(mbf, GF['col_o']+0.004, 1.2, za, zb, M_GW if kind == 'door' else M_GG, proud=0.004)
    if P and kind == 'door':
        xs = [p[0] for p in P]; xm = max(xs)-0.035
        mbf.add(bx(xm-0.010, xm+0.010, y1g+0.003, y1g+0.012, FW+zb-0.06, FW+zb-0.02), M_GG)
    if P and kind == 'cb':
        xs = [p[0] for p in P]; xm = (max(xs)+min(xs))/2
        for dx in (-0.025, 0.025): mbf.add(bx(xm+dx-0.008, xm+dx+0.008, y1g+0.003, y1g+0.014, FW+za+0.035, FW+za+0.075), M_RED)
fit = mbf.build("CAB_GalleyFittings", [C_GAL], sharp=40)
fit["detail"] = "Galley face fittings (the author's photo): red trolley latches, containers, shelf, taps, handset, column doors - sizes ESTIMATED"
# ATLAS half-size trolleys (separate objects, removable)
TR = G['TROLLEY']
for k, (a, b) in enumerate(GF['bays']):
    oc = (a+b)/2; xc = ox(oc); yf_ = y1g-TR['face_in']; mt = MB()
    w2 = TR['w']/2; zb0 = FW+0.055; zb1 = FW+TR['h']
    mt.add(bx(xc-w2, xc+w2, yf_-TR['d'], yf_, zb0, zb1), M_CFR)
    mt.add(bx(xc-w2+0.014, xc+w2-0.014, yf_, yf_+0.003, zb0+0.020, zb1-0.025), M_CART)                    # navy door panel
    mt.add(bx(xc-0.065, xc+0.065, yf_+0.003, yf_+0.004, zb0+0.66, zb0+0.74), M_DARK)                     # label window
    mt.add(bx(xc-0.060, xc+0.060, yf_+0.003, yf_+0.004, zb0+0.58, zb0+0.61), M_PLAC)                     # placard
    mt.add(bx(xc-0.045, xc+0.045, yf_+0.003, yf_+0.010, zb0+0.27, zb0+0.47), M_STEEL)                    # latch plate
    mt.add(box((xc, yf_+0.016, zb0+0.40), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.030, 0.006, 0.012), M_STEEL)
    for dx in (-w2+0.04, w2-0.04):
        for yy in (yf_-0.04, yf_-TR['d']+0.04):
            mt.add(cyl((xc+dx-0.012, yy, FW+TR['wheel_r']), (xc+dx+0.012, yy, FW+TR['wheel_r']), TR['wheel_r'], 14), M_BLK)
            mt.add(bx(xc+dx-0.016, xc+dx+0.016, yy-0.02, yy+0.02, FW+0.045, zb0), M_CFR)
    mt.add(bx(xc-0.05, xc+0.05, yf_+0.0, yf_+0.025, FW+0.010, FW+0.025), M_RED)                          # brake pedal
    ot = mt.build("CAB_GalleyTrolley_%d" % (k+1), [C_GAL], sharp=40)
    ot["detail"] = "ATLAS half-size trolley 0.302 x 0.405 x 1.031 (standard dims), navy door, latch plate - the author's galley photo"

# ================================================================== 3. LAVATORY (RH aft, self-contained cabinet)
LV = G['LAV']; y0l, y1l = LV['y0'], LV['y1']; WT = LV['wall_t']; xl = LV['bl_in']
lsec_o = lambda y: furn_section(y, -1, xl, None, LV['gap'], n=48, zf=FW+0.002)
lsec_i = lambda y: furn_section(y, -1, xl-WT, None, LV['gap']+WT, n=48, zf=FW-0.08)
V, F = loft_sections([y0l, 0.5*(y0l+y1l), y1l], lsec_o)
shell = MB().add((V, F), M_LAV).build("CAB_LavShell", [C_LAV], sharp=30)
V, F = loft_sections([y0l+WT, 0.5*(y0l+y1l), y1l-WT], lsec_i)
c_in = cutter("cut_lav_in", (V, F))
DR = LV['door']
c_dr = cutter("cut_lav_door", bx(DR['x_out'], DR['x_in'], y0l-0.05, y0l+WT+0.02, FW+DR['sill'], FW+DR['h']))
apply_bools(shell, [c_in, c_dr])
shell["detail"] = ("Lavatory cabinet, RH aft (FCOM plan + E&F p19 iso): STA %.3f-%.3f, inboard face BL %.3f, walls %d mm, full height to "
                   "the lining; door opening on the forward face BL %.3f..%.3f x %.2f.  Aft wall at 15.40 = the plan's stepped rear "
                   "partition (CAB_PartitionAft cut behind the lavatory)." % (y0l, y1l, xl, WT*1000, DR['x_in'], DR['x_out'], DR['h']))
# interior: toilet compartment (shroud + seat + lid), vanity (counter, basin, faucet, doors), mirror cabinet, floor pan
mbl = MB()
yt0 = y0l+WT; yt1 = LV['toilet_y1']
Pin = furn_section(yt1, -1, xl-WT, None, LV['gap']+WT+0.003, n=48)
Pshr = clip_rect(Pin, LV['toilet_wall'], -2.0, FW, FW+LV['toilet_h'])
mbl.add(prism_y(Pshr, yt0, yt1), M_LAV)
SE = LV['seat']; zt_ = FW+LV['toilet_h']
ring_o = ellipse(SE['c'], SE['a'], SE['b'], 40); ring_i = ellipse(SE['c'], SE['a']-0.06, SE['b']-0.055, 40)
mbl.add(plate_hole(ring_o, ring_i, 0.020, lambda a, b, c: Vector((a, b, zt_+c)), n=40), M_LAVG)
mbl.add(pillow(ellipse(SE['c'], SE['a']+0.004, SE['b']+0.004, 40), 0.016, 0.006, lambda a, b, c: Vector((a, b, zt_+0.021+c))), M_LAVG, True)
mbl.add(bx(SE['c'][0]-SE['a']-0.035, SE['c'][0]-SE['a']+0.005, SE['c'][1]-0.08, SE['c'][1]+0.08, zt_, zt_+0.045), M_LAVG)  # hinge block
VA = LV['vanity']; yv0 = VA['y0']; yv1 = y1l-WT
Pv = clip_rect(furn_section(yv1, -1, xl-WT, None, LV['gap']+WT+0.003, n=48), LV['toilet_wall'], xl-WT-0.001, FW, FW+VA['h'])
van = MB().add(prism_y(Pv, yv0, yv1), M_LAV).build("CAB_LavVanity", [C_LAV], sharp=30)
van.data.materials.append(M_STEEL)
bxc, byc, ba, bb, bd = VA['basin']
sph = bmesh.new(); bmesh.ops.create_uvsphere(sph, u_segments=32, v_segments=16, radius=1.0)
for v in sph.verts: v.co = Vector((bxc+v.co.x*ba, byc+v.co.y*bb, FW+VA['h']+v.co.z*bd))
mtmp = bpy.data.meshes.new("cut_basin"); sph.to_mesh(mtmp); sph.free()
mtmp.polygons.foreach_set('material_index', [1]*len(mtmp.polygons))
c_b = bpy.data.objects.new("cut_basin", mtmp); C_CUT.objects.link(c_b); c_b.hide_render = True
apply_bools(van, [c_b])
van["detail"] = "Vanity across the aft end (FCOM plan: front edge STA 15.14, basin BL -0.315); counter height 0.86 ESTIMATED; steel basin"
xf = bxc; yf2 = yv1-0.03
mbl.add(cyl((xf, yf2, FW+VA['h']), (xf, yf2, FW+VA['h']+0.06), 0.018, 14), M_STEEL)                         # faucet
mbl.add(tube([(xf, yf2, FW+VA['h']+0.05), (xf, yf2-0.05, FW+VA['h']+0.09), (xf, yf2-0.09, FW+VA['h']+0.07)], 0.009, 10), M_STEEL)
for (xa, xb) in ((-0.060, -0.330), (-0.345, -0.600)):                                                        # cabinet doors
    mbl.add(bx(xb, xa, yv0-0.004, yv0, FW+0.08, FW+VA['h']-0.08), M_LAVG)
    mbl.add(bx((xa+xb)/2-0.02, (xa+xb)/2+0.02, yv0-0.012, yv0-0.004, FW+VA['h']-0.13, FW+VA['h']-0.11), M_STEEL)
MI = LV['mirror']
mbl.add(bx(MI['x'][1], MI['x'][0], yv1-0.050, yv1, FW+MI['z'][0], FW+MI['z'][1]), M_LAV)                     # mirror cabinet
mbl.add(bx(MI['x'][1]+0.015, MI['x'][0]-0.015, yv1-0.053, yv1-0.050, FW+MI['z'][0]+0.015, FW+MI['z'][1]-0.015), M_MIR)
Pfl = clip_rect(lsec_i(y1l-WT), -2.0, xl-WT, FW+0.002, FW+0.012)            # narrowest (aft) section
if len(Pfl) >= 3: mbl.add(prism_y(Pfl, y0l+WT, y1l-WT), M_LAVG)                                              # floor pan
VN = LV['vent']                                                                                               # vent slider + grille
mbl.add(bx(xl, xl+0.004, VN['y'][0], VN['y'][1], FW+VN['z'][0], FW+VN['z'][1]), M_LAVG)
for k in range(5):
    zz = FW+VN['z'][0]+0.016+k*0.022
    mbl.add(bx(xl+0.004, xl+0.008, VN['y'][0]+0.01, VN['y'][1]-0.06, zz, zz+0.008), M_DARK)
mbl.add(bx(xl+0.004, xl+0.012, VN['y'][1]-0.05, VN['y'][1]-0.02, FW+VN['z'][0]+0.03, FW+VN['z'][1]-0.03), M_STEEL)
mbl.add(bx(xl, xl+0.002, VN['y'][0]+0.02, VN['y'][1]-0.02, FW+VN['z'][1]+0.02, FW+VN['z'][1]+0.06), M_PLAC)   # KEEP VENTILATOR OPEN
lint = mbl.build("CAB_LavInterior", [C_LAV], sharp=40)
lint["detail"] = ("Toilet (shroud outboard of BL -0.626 to STA 15.155, seat ring + lid, FCOM plan), faucet, cabinet doors, mirror cabinet, "
                  "floor pan, vent slider + grille + placard on the inboard wall (E&F p19) - sizes ESTIMATED")
# folding door: two equal leaves.  Leaf A pivots at mid-thickness 3 mm + t/2 inboard of the outboard jamb (its hinge edge turns
# in place), leaf B hangs on a hinge along A's free edge on the VESTIBULE face, so the leaves fold INTO the lavatory with their
# vestibule faces closing together and B's free edge staying on the door line (guide pin in a header track - track not
# modelled).  FCOM: 'folding door'; fold direction + 2-leaf split INFERRED.
t_ = DR['t']; ym = y0l+WT/2; xpa = DR['x_out']+t_/2+0.003; wl = ((DR['x_in']-0.003)-xpa)/2
zl0, zl1 = DR['sill']+0.003, DR['h']-0.004
def leaf(ya, yb, x0, extra=None):
    m = MB(); Pd = fillet(ccw([(x0, zl0), (wl, zl0), (wl, zl1), (x0, zl1)]), 0.006, 2)
    m.add(pillow(Pd, yb-ya, 0.003, lambda a, b, c: Vector((a, ya+c, b))), M_LAV)
    if extra: extra(m)
    return m
def leafA_extra(m):
    m.add(cyl((0.0, 0.0, zl0+0.02), (0.0, 0.0, zl1-0.02), 0.005, 10), M_STEEL)                         # jamb pivot pins (axis)
def leafB_extra(m):
    for zz in (zl0+0.25, (zl0+zl1)/2, zl1-0.25):                                                       # fold hinges (vestibule face)
        m.add(cyl((0.0, 0.0, zz-0.04), (0.0, 0.0, zz+0.04), 0.0045, 10), M_STEEL)
    m.add(bx(wl-0.075, wl-0.025, -0.006, 0.0, 1.02, 1.07), M_STEEL)                                    # OCCUPIED/VACANT lock
    m.add(bx(wl-0.070, wl-0.030, -0.007, -0.006, 1.035, 1.055), M_RED)
    m.add(bx(wl-0.070, wl-0.030, -0.004, 0.0, 0.86, 0.98), M_DARK)                                     # grip recess
la = leaf(-t_/2, t_/2, 0.0, leafA_extra).build("CAB_LavDoorA", [C_LAV], sharp=40)
lb = leaf(0.0, t_, 0.001, leafB_extra).build("CAB_LavDoorB", [C_LAV], sharp=40)
MA = Matrix.Translation((xpa, ym, FW)); MBm = Matrix.Translation((xpa+wl, ym-t_/2, FW))
la.matrix_world = MA; lb.matrix_world = MBm; parent_keep(lb, la)
for o in (la, lb): o.rotation_mode = 'XYZ'
TH = math.radians(DR['open_deg'])
def rpz(f): t = min(max(f/100.0, 0.0), 1.0); return t*t*(3-2*t)
for o in (la, lb):
    if o.animation_data: o.animation_data_clear()
for f in range(0, 101, 5):
    th = TH*rpz(f); la.rotation_euler = (0, 0, th); lb.rotation_euler = (0, 0, -2*th)
    la.keyframe_insert('rotation_euler', frame=f); lb.keyframe_insert('rotation_euler', frame=f)
la.rotation_euler = (0, 0, 0); lb.rotation_euler = (0, 0, 0)
for o in (la, lb):
    nm = "door_lav_"+o.name; a_old = bpy.data.actions.get(nm)
    if a_old and a_old != o.animation_data.action: bpy.data.actions.remove(a_old)
    o.animation_data.action.name = nm; o["anim"] = "door_lav"; o["anim_seconds"] = 1.5
la["anim_note"] = ("door_lav 0-100: bi-fold door folds into the lavatory, leaf A 0 -> %d deg about its jamb pivot (local Z), leaf B "
                   "(child, hinged on A's vestibule face) -2x, so its free edge stays on the door line.  FCOM: 'folding door'; fold "
                   "direction and the 2-leaf split INFERRED" % DR['open_deg'])
# rear partition: remove the part behind the lavatory (plan: stepped partition, the lav aft wall closes the section at 15.40)
cs = cutter("CAB_PartitionAft_LavStep", bx(-1.6, xl, 15.20, 15.45, FW-0.2, 3.9))
cs.hide_viewport = False; cs["tag"] = TAG
m = pa.modifiers.new("LavStep", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = cs

# ================================================================== 4. LH entrance bulkhead + forward partition dressing + doorway
BH = G['BULKHEAD_L']
Pbh = furn_section(BH['y'], 1, BH['bl_in'], None, 0.006, n=40, zf=FW+0.002)
zsplit = FW+BH['blue_top']                                   # blue upholstery below, light closeout above (photos)
mbb = MB().add(prism_y(clip_rect(Pbh, -9, 9, FW, zsplit), BH['y'], BH['y']+BH['t']), M_BLUE)
mbb.add(prism_y(clip_rect(Pbh, -9, 9, zsplit, 9.0), BH['y'], BH['y']+BH['t']), M_LAV)
ztr = liner_curve(BH['y'], 1, 0.008); ztr = max(z for (x, z) in ztr if x >= BH['bl_in']+BH['trim_w'])
mbb.add(bx(BH['bl_in']-0.004, BH['bl_in']+BH['trim_w'], BH['y']-0.004, BH['y']+BH['t']+0.004, FW+0.002, ztr), M_LAV)
bh = mbb.build("CAB_BulkheadEntranceL", [C_FURN], sharp=30)
bh["detail"] = ("LH entrance bulkhead aft of the passenger door (FCOM plan 'BULKHEAD', STA 5.90-6.14 -> %.3f, BL %.2f to the lining); "
                "blue upholstery up to the LH bin line with a light closeout above and a light inboard edge trim (photos 'fwd_rh_seats', 'cockpit_doorway'); full height INFERRED" % (BH['y'], BH['bl_in']))
PR = G['PART_RH']; yp = CG['FWD_PARTITION']
mbp = MB()
Psec = furn_section(yp+0.01, -1, -0.02, None, 0.004, n=60, zf=FW+0.002)
Pw = clip_rect(Psec, PR['white'][1], PR['white'][0], FW, 9.0)
mbp.add(prism_y(Pw, yp+0.0005, yp+0.006), M_LAV)
gx0, gx1, gz0, gz1 = PR['grille']
mbp.add(bx(gx1, gx0, yp+0.006, yp+0.009, FW+gz0, FW+gz1), M_LAVG)
for k in range(int((gz1-gz0-0.02)/0.022)):
    zz = FW+gz0+0.012+k*0.022; mbp.add(bx(gx1+0.008, gx0-0.008, yp+0.009, yp+0.014, zz, zz+0.007), M_LAV)
mx0, mx1, mz0, mz1 = PR['monitor']
mbp.add(bx(mx1, mx0, yp+0.006, yp+0.030, FW+mz0, FW+mz1), M_BLK)
mbp.add(bx(mx1+0.008, mx0-0.008, yp+0.030, yp+0.031, FW+mz0+0.008, FW+mz1-0.008), M_SCR)
bx0, bz0, bz1 = PR['blue']
Pbl = clip_rect(Psec, -2.0, bx0, FW+bz0, FW+bz1)
if len(Pbl) >= 3: mbp.add(prism_y(fillet(ccw(Pbl), 0.02, 2), yp+0.0005, yp+0.012), M_BLUE)
pf = mbp.build("CAB_PartitionFwdTrim", [C_FURN], sharp=40)
pf["detail"] = ("Forward partition cabin side, RH of the cockpit doorway (photos 'cockpit_doorway', 'fwd_rh_seats'): white face next to the "
                "doorway with a louvred grille and a small monitor, dark-blue upholstered panel behind the first RH row - sizes ESTIMATED")
# cockpit doorway up to the ceiling (photo): rebuild the partition's doorway cutter in place
cf = bpy.data.objects.get("CAB_PartitionFwd_cut")
if cf:
    FD = CG['FWD_DOOR']; t = CG['PARTITION_T']; yfc = CG['FWD_PARTITION']-t/2
    z0 = FW-CG['AISLE']['depth']-0.01; zt2 = FW+G['FWD_DOOR_TOP']
    dpoly = [(FD['cbl']-FD['w']/2, z0), (FD['cbl']+FD['w']/2, z0), (FD['cbl']+FD['w']/2, zt2), (FD['cbl']-FD['w']/2, zt2)]
    V, F = prism_y(dpoly, yfc-t, yfc+t); me = cf.data; me.clear_geometry()
    me.from_pydata([tuple(cf.matrix_world.inverted() @ Vector(v)) for v in V], [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    bpy.data.objects['CAB_PartitionFwd']["detail"] = ("Forward partition / flight-compartment wall, aft face STA 4.9865 (Intro p17 dims). Doorway "
        "BL -0.31..+0.26 (TMJ Furnishing Fig. 2 passage) from the floor up to the ceiling arc (the author's photo 'cockpit_doorway.jpg', v1.2)")
vl.update()

# ================================================================== 5. CHECKS
dg = bpy.context.evaluated_depsgraph_get()
_B = {}
def obvh(o):
    if o.name in _B: return _B[o.name]
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    _B[o.name] = (BVHTree.FromPolygons(V, F), V); return _B[o.name]
def overlaps(A, B):
    out = {}
    for a in A:
        ba = obvh(a)[0]
        for b in B:
            if b is a or b.type != 'MESH': continue
            k = len(ba.overlap(obvh(b)[0]))
            if k: out[a.name+'/'+b.name] = k
    return out
OB = lambda *n: [bpy.data.objects[x] for x in n if bpy.data.objects.get(x)]
cab_fixed = OB("CAB_Liner", "CAB_Frames", "CAB_Floor", "CAB_Bin_L", "CAB_Bin_R", "CAB_PartitionFwd", "CAB_PartitionAft", "CAB_FASeatUnit",
               "CAB_FASeatCushions", "CAB_FASeatPan", "CAB_FASeatPanel", "HATCH_TypeIII_L", "HATCH_TypeIII_R", "HATCH_TypeIII_L_Trim",
               "HATCH_TypeIII_R_Trim", "DOOR_Main_L", "DOOR_Service_R", "DOOR_ServiceArm_R", "FUS_Body")
furn = [o for c in (C_GAL, C_LAV, C_FURN) for o in c.objects]
checks['seat_clash'] = overlaps(seats, cab_fixed+furn+seats)
on_floor = [o for o in cab_fixed if o.name != 'CAB_Floor']        # galley / lav / bulkhead stand on the carpet
checks['galley_clash'] = overlaps(list(C_GAL.objects), on_floor)
checks['lav_clash_closed'] = overlaps(list(C_LAV.objects), on_floor+[o for o in C_GAL.objects])
checks['furn_clash'] = overlaps(list(C_FURN.objects), on_floor)
# clearance seat -> lining / bins (min over vertices)
lin_b = obvh(bpy.data.objects['CAB_Liner'])[0]
def min_clear(o, tree):
    best = 9.0
    for p in obvh(o)[1]:
        r = tree.find_nearest(p, 0.3)
        if r[0] is not None and r[3] < best: best = r[3]
    return round(best, 4)
checks['seat_to_lining_min'] = {o.name: min_clear(o, lin_b) for o in seats}
def bbw(o):
    V = obvh(o)[1]; return [min(v.x for v in V), max(v.x for v in V), min(v.y for v in V), max(v.y for v in V), min(v.z for v in V), max(v.z for v in V)]
BB = {o.name: bbw(o) for o in seats}
lh = [BB[o.name] for o in seats if o["places"] == 1]; rh = [BB[o.name] for o in seats if o["places"] == 2]
checks['aisle_width'] = round(min(b[0] for b in lh)-max(b[1] for b in rh), 3)
checks['seat_back_top_above_carpet'] = round(max(b[5] for b in lh)-FW, 3)
checks['seat_unit_x'] = dict(LH=[round(lh[0][0], 3), round(lh[0][1], 3)], RH=[round(rh[0][0], 3), round(rh[0][1], 3)])
# exits
L07 = bpy.data.objects['CAB_Seat_L07']; L08 = bpy.data.objects['CAB_Seat_L08']; R01 = bpy.data.objects['CAB_Seat_R01']
yb07 = max(v.y for v in obvh(L07)[1] if v.z > FW+0.30); yf08 = min(v.y for v in obvh(L08)[1])
checks['exit_L'] = dict(L07_back_max_y=round(yb07, 3), L08_front=round(yf08, 3), passage=round(yf08-yb07, 3),
                        cutout=(11.682, 12.242), lining_clear=(11.708, 12.216),
                        L08_ahead_of_cutout_aft_edge=round(12.242-yf08, 3),
                        L08_armrest_in_exit_zone=round(12.216-min(v.y for v in obvh(L08)[1] if v.z > FW+0.45 and v.x > 0.95), 3))
checks['exit_R'] = dict(partition=CG['FWD_PARTITION'], R01_front=round(min(v.y for v in obvh(R01)[1]), 3),
                        passage=round(min(v.y for v in obvh(R01)[1])-CG['FWD_PARTITION'], 3), cutout=(5.170, 5.730))
R10 = bpy.data.objects['CAB_Seat_R10']; L11 = bpy.data.objects['CAB_Seat_L11']; L01 = bpy.data.objects['CAB_Seat_L01']
checks['galley'] = dict(R10_back_max_y=round(max(v.y for v in obvh(R10)[1]), 3), galley_front=y0g,
                        gap_R10=round(y0g-max(v.y for v in obvh(R10)[1]), 3), aft_face=y1g, svc_clear_fwd=13.851,
                        fittings_max_y=round(max(v.y for v in obvh(fit)[1]), 3))
checks['lav'] = dict(front=y0l, svc_clear_aft=14.359, vestibule=round(y0l-y1g, 3), L11_back_max_y=round(max(v.y for v in obvh(L11)[1]), 3),
                    L11_to_rear_partition=round(CG['AFT_PARTITION']-max(v.y for v in obvh(L11)[1]), 3))
checks['bulkhead'] = dict(y=BH['y'], L01_front=G['LH_FRONT'][0], legroom=round(G['LH_FRONT'][0]-BH['y']-BH['t'], 3))
# lav door swing
leaves = [la, lb]; lav_parts = [shell, lint, van]; sw = {}
for f in (0, 25, 50, 75, 100):
    scn.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    for k in [k for k in _B if k in ("CAB_LavDoorA", "CAB_LavDoorB")]: del _B[k]
    r = overlaps(leaves, lav_parts+[o for o in C_GAL.objects]); r.update(overlaps([la], [lb]))
    if r: sw[f] = r
scn.frame_set(0); vl.update()
checks['lav_door_swing_clash'] = sw
checks['t_s'] = round(time.time()-T0, 1)
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks, "warn": warn}
