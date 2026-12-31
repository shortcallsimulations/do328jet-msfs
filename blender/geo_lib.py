# DO328JET - shared geometry helpers (exec'd into a build script's globals).  The caller defines TAG, made, kill() and, for
# cutter(), a collection C_CUT.  MB.build() tags objects with the caller's TAG and appends to made.
import bpy, bmesh, math
from mathutils import Vector, Matrix
def kill(o):
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
def mat(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough; return m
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


def helix(c0, axis, r, pitch, length, rw=0.003, n=8, seg=12):
    """coiled cord: helix of radius r along axis from c0"""
    axis = Vector(axis).normalized(); e1 = axis.orthogonal().normalized(); e2 = axis.cross(e1)
    turns = length/pitch; N = max(int(turns*seg), 4); pts = []
    for k in range(N+1):
        t = k/N; a = 2*math.pi*turns*t
        pts.append(Vector(c0)+axis*(length*t)+(e1*math.cos(a)+e2*math.sin(a))*r)
    return tube(pts, rw, n)
def frame_map(o, ex, ey, ez):
    """local (a, b, c) -> world o + a*ex + b*ey + c*ez"""
    o = Vector(o); ex = Vector(ex); ey = Vector(ey); ez = Vector(ez)
    return lambda a, b, c: o+ex*a+ey*b+ez*c
def rbox(mb, c, ax, ay, az, hx, hy, hz, material, r=0.004, smooth=False):
    """rounded box via pillow (rounded edges on the az faces only) - outline in (ax, ay), extruded along az"""
    P = fillet(ccw([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]), min(r, hx*0.9, hy*0.9), 3)
    f = frame_map(Vector(c)-Vector(az)*hz, ax, ay, az)
    mb.add(pillow(P, 2*hz, min(r, hz*0.9), f), material, smooth); return mb
