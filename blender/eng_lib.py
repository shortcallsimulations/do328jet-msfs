# DO328JET engine-pass Blender helpers (exec'd after eng_geom.py inside Blender)
import bpy, bmesh, math
from mathutils import Vector, Matrix

PALETTE = {   # Workbench colours (PBR materials come later)
    'M_NacPaint':   (0.86, 0.87, 0.89, 1), 'M_LipMetal':  (0.72, 0.74, 0.77, 1), 'M_Primer':   (0.66, 0.74, 0.42, 1),
    'M_DuctLiner':  (0.42, 0.44, 0.47, 1), 'M_FanBlade':  (0.55, 0.58, 0.62, 1), 'M_Spinner':  (0.80, 0.82, 0.84, 1),
    'M_Stainless':  (0.70, 0.71, 0.73, 1), 'M_CaseTeal':  (0.33, 0.58, 0.55, 1), 'M_CaseOrange': (0.66, 0.33, 0.17, 1),
    'M_Insulation': (0.80, 0.80, 0.78, 1), 'M_Harness':   (0.06, 0.06, 0.07, 1), 'M_Alu':      (0.62, 0.64, 0.67, 1),
    'M_Exciter':    (0.12, 0.24, 0.62, 1), 'M_ConnRed':   (0.70, 0.15, 0.10, 1), 'M_HotMetal': (0.30, 0.29, 0.28, 1),
    'M_Inside':     (0.10, 0.10, 0.11, 1), 'M_Rubber':    (0.70, 0.40, 0.30, 1), 'M_Yellow':   (0.85, 0.70, 0.10, 1),
    'M_Ti':         (0.48, 0.50, 0.53, 1), 'M_Blockout':  (0.82, 0.83, 0.86, 1), 'M_Dark':     (0.05, 0.05, 0.06, 1),
    'M_BlueSeal':   (0.50, 0.66, 0.86, 1), 'M_LinkGrey':  (0.32, 0.33, 0.35, 1), 'M_Label':    (0.93, 0.93, 0.90, 1),
    'M_Braid':      (0.58, 0.59, 0.60, 1), 'M_Casting':   (0.78, 0.79, 0.80, 1), 'M_Abradable': (0.84, 0.81, 0.66, 1),
}
def mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if name in PALETTE: m.diffuse_color = PALETTE[name]
    return m

class MB:
    """mesh builder: verts, faces, per-face material name and smooth flag"""
    def __init__(self): self.v = []; self.f = []; self.m = []; self.s = []
    def add(self, verts, faces, mname, smooth=True):
        """mname: one material name or a list (one per face)"""
        o = len(self.v); self.v += [tuple(p) for p in verts]
        for k, fc in enumerate(faces):
            self.f.append(tuple(i+o for i in fc)); self.m.append(mname[k] if isinstance(mname, list) else mname)
            self.s.append(smooth)
        return self
    def merge(self, other):
        o = len(self.v); self.v += other.v
        self.f += [tuple(i+o for i in fc) for fc in other.f]; self.m += other.m; self.s += other.s
        return self
    def build(self, name, coll, origin=None, frame=None, recalc=True, sharp=35.0):
        old = bpy.data.objects.get(name)
        if old:
            me0 = old.data; bpy.data.objects.remove(old, do_unlink=True)
            if me0 and me0.users == 0: bpy.data.meshes.remove(me0)
        old = bpy.data.meshes.get(name)
        if old and old.users == 0: bpy.data.meshes.remove(old)
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); me.update()
        names = []
        for n in self.m:
            if n not in names: names.append(n)
        for n in names: me.materials.append(mat(n))
        idx = {n: i for i, n in enumerate(names)}
        me.polygons.foreach_set('material_index', [idx[n] for n in self.m])
        me.polygons.foreach_set('use_smooth', self.s)
        if recalc:
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
        M = None
        if frame is not None: M = frame
        elif origin is not None: M = Matrix.Translation(Vector(origin))
        if M is not None: me.transform(M.inverted())
        ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
        if M is not None: ob.matrix_world = M
        return ob

# ------------------------------------------------------------------ surfaces
def grid(P, closed_u=False, closed_v=False):
    """P: list of rows (u) of points (v). returns verts, faces (quads)"""
    nu = len(P); nv = len(P[0]); verts = [p for row in P for p in row]; faces = []
    for i in range(nu if closed_u else nu-1):
        i2 = (i+1) % nu
        for j in range(nv if closed_v else nv-1):
            j2 = (j+1) % nv
            faces.append((i*nv+j, i*nv+j2, i2*nv+j2, i2*nv+j))
    return verts, faces
def cap_ring(verts, ring_idx, center):
    """fan a closed ring of vertex indices to a new centre vertex; returns faces, appends centre"""
    c = len(verts); verts.append(tuple(center)); n = len(ring_idx)
    return [(c, ring_idx[k], ring_idx[(k+1) % n]) for k in range(n)]
def revolve(profile, n=48, phi0=0.0, phi1=2*math.pi, cap0=False, cap1=False, to_world=None):
    """profile: list of (x, r) in engine-local coords. full revolution if phi1-phi0 == 2pi"""
    full = abs((phi1-phi0)-2*math.pi) < 1e-9
    m = n if full else n+1
    phis = [phi0+(phi1-phi0)*k/n for k in range(m)]
    W = to_world or eng_world
    P = [[W(x, ph, r) for ph in phis] for (x, r) in profile]
    v, f = grid(P, closed_u=False, closed_v=full)
    if full and cap0 and profile[0][1] > 1e-6:
        f += [tuple(reversed(fc)) for fc in cap_ring(v, list(range(m)), W(profile[0][0], 0, 0))]
    if full and cap1 and profile[-1][1] > 1e-6:
        base = (len(profile)-1)*m
        f += cap_ring(v, [base+k for k in range(m)], W(profile[-1][0], 0, 0))
    return v, f
def closed_revolve(outer, inner, n=48, to_world=None):
    """solid of revolution between an outer and an inner profile (both listed front->aft); closed at the ends"""
    loop = list(outer)+list(reversed(inner))
    full_phis = [2*math.pi*k/n for k in range(n)]
    W = to_world or eng_world
    P = [[W(x, ph, r) for ph in full_phis] for (x, r) in loop]
    return grid(P, closed_u=True, closed_v=True)

# ------------------------------------------------------------------ primitives
def _frame_from(axis, up=Vector((0, 0, 1))):
    a = Vector(axis).normalized()
    if abs(a.dot(up)) > 0.95: up = Vector((0, 1, 0))
    b = a.cross(up).normalized(); c = b.cross(a)
    return a, b, c
def cylinder(p0, p1, r, n=16, cap=True, r1=None):
    """closed cylinder/cone from p0 to p1"""
    p0 = Vector(p0); p1 = Vector(p1); a, b, c = _frame_from(p1-p0); r1 = r if r1 is None else r1
    v = []
    for P, R in ((p0, r), (p1, r1)):
        for k in range(n):
            t = 2*math.pi*k/n; v.append(tuple(P+R*(math.cos(t)*b+math.sin(t)*c)))
    f = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
    if cap:
        f.append(tuple(reversed(range(n)))); f.append(tuple(range(n, 2*n)))
    return v, f
def rbox(center, size, axes=None, r=0.01, seg=3):
    """rounded box: half-size (hx,hy,hz) along axes (3 orthonormal vectors); edge radius r"""
    C = Vector(center); ax = axes or (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
    hx, hy, hz = size; r = min(r, hx*0.99, hy*0.99, hz*0.99)
    ix, iy, iz = hx-r, hy-r, hz-r
    # cube-sphere: project a subdivided cube onto the rounded box
    N = 2*seg+2; verts = []; faces = []; idx = {}
    def P(u, v, w):
        # u,v,w in [-1,1] on the cube surface
        cx = max(-ix, min(ix, u*hx)); cy = max(-iy, min(iy, v*hy)); cz = max(-iz, min(iz, w*hz))
        d = Vector((u*hx-cx, v*hy-cy, w*hz-cz))
        if d.length > 1e-9: d = d.normalized()*r
        q = Vector((cx, cy, cz))+d
        return C+q.x*ax[0]+q.y*ax[1]+q.z*ax[2]
    def key(u, v, w): return (round(u, 6), round(v, 6), round(w, 6))
    def vid(u, v, w):
        k = key(u, v, w)
        if k not in idx: idx[k] = len(verts); verts.append(tuple(P(u, v, w)))
        return idx[k]
    ts = [-1+2*i/N for i in range(N+1)]
    for axis in range(3):
        for sgn in (-1, 1):
            for i in range(N):
                for j in range(N):
                    def pt(a, b):
                        q = [0, 0, 0]; q[axis] = sgn; o = [d for d in range(3) if d != axis]
                        q[o[0]] = a; q[o[1]] = b; return vid(*q)
                    a0, a1, b0, b1 = ts[i], ts[i+1], ts[j], ts[j+1]
                    fc = (pt(a0, b0), pt(a1, b0), pt(a1, b1), pt(a0, b1))
                    faces.append(fc if sgn > 0 else tuple(reversed(fc)))
    return verts, faces
def catmull(points, seg=6):
    """smooth a polyline through points (Catmull-Rom), returns dense list"""
    P = [Vector(p) for p in points]
    if len(P) < 3: return P
    out = []
    for i in range(len(P)-1):
        p0 = P[i-1] if i > 0 else P[i]+(P[i]-P[i+1]); p1 = P[i]; p2 = P[i+1]
        p3 = P[i+2] if i+2 < len(P) else P[i+1]+(P[i+1]-P[i])
        for k in range(seg):
            t = k/seg; t2 = t*t; t3 = t2*t
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3))
    out.append(P[-1]); return out
def tube(points, r, n=12, smooth=True, seg=6, caps=True, radii=None):
    """swept tube along a path with rotation-minimising frames"""
    pts = catmull(points, seg) if smooth else [Vector(p) for p in points]
    m = len(pts); T = []
    for i in range(m):
        d = (pts[min(i+1, m-1)]-pts[max(i-1, 0)]); T.append(d.normalized() if d.length > 1e-9 else Vector((0, 1, 0)))
    a, b, c = _frame_from(T[0]); N = b
    frames = []
    for i in range(m):
        if i > 0:
            v1 = pts[i]-pts[i-1]
            if v1.length > 1e-9:
                c1 = v1.dot(v1); rL = N-(2/c1)*v1.dot(N)*v1; tL = T[i-1]-(2/c1)*v1.dot(T[i-1])*v1
                v2 = T[i]-tL; c2 = v2.dot(v2)
                N = rL-(2/c2)*v2.dot(rL)*v2 if c2 > 1e-12 else rL
        B = T[i].cross(N).normalized(); N = B.cross(T[i]).normalized(); frames.append((N, B))
    rr = radii if radii else [r]*m
    if radii and len(radii) != m:
        rr = [radii[0]+(radii[-1]-radii[0])*i/(m-1) for i in range(m)]
    v = []
    for i, p in enumerate(pts):
        N, B = frames[i]
        for k in range(n):
            t = 2*math.pi*k/n; v.append(tuple(p+rr[i]*(math.cos(t)*N+math.sin(t)*B)))
    f = []
    for i in range(m-1):
        for k in range(n):
            k2 = (k+1) % n; f.append((i*n+k, i*n+k2, (i+1)*n+k2, (i+1)*n+k))
    if caps:
        f += [tuple(reversed(fc)) for fc in cap_ring(v, list(range(n)), pts[0])]
        f += cap_ring(v, [(m-1)*n+k for k in range(n)], pts[-1])
    return v, f
def torus_ring(center_x, r_major, r_minor, n=64, m=8, to_world=None):
    """a circumferential bead / flange ring around the engine axis"""
    W = to_world or eng_world; v = []
    for i in range(n):
        ph = 2*math.pi*i/n
        for k in range(m):
            t = 2*math.pi*k/m
            v.append(W(center_x+r_minor*math.sin(t), ph, r_major+r_minor*math.cos(t)))
    f = []
    for i in range(n):
        i2 = (i+1) % n
        for k in range(m):
            k2 = (k+1) % m; f.append((i*m+k, i*m+k2, i2*m+k2, i2*m+k))
    return v, f
def flange(x, r_in, r_out, w, n=72, to_world=None):
    """flat annular flange (closed solid)"""
    return closed_revolve([(x-w/2, r_out), (x+w/2, r_out)], [(x-w/2, r_in), (x+w/2, r_in)], n, to_world)
def shell_patch(fn_outer, fn_inner, us, vs):
    """closed thin solid from two param surfaces over the same (u,v) grid: rims stitched"""
    A = [[fn_outer(u, v) for v in vs] for u in us]; B = [[fn_inner(u, v) for v in vs] for u in us]
    nu, nv = len(us), len(vs); verts = [p for row in A for p in row]+[p for row in B for p in row]; off = nu*nv
    faces = []
    for i in range(nu-1):
        for j in range(nv-1):
            a = i*nv+j; faces.append((a, a+1, a+nv+1, a+nv)); faces.append((off+a, off+a+nv, off+a+nv+1, off+a+1))
    for i in range(nu-1):         # rims along v=0 and v=end
        for j in (0, nv-1):
            a = i*nv+j; b = (i+1)*nv+j
            faces.append((a, b, off+b, off+a) if j == 0 else (b, a, off+a, off+b))
    for j in range(nv-1):         # rims along u=0 and u=end
        for i in (0, nu-1):
            a = i*nv+j; b = i*nv+j+1
            faces.append((b, a, off+a, off+b) if i == 0 else (a, b, off+b, off+a))
    return verts, faces
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c
def clear_coll(c):
    for o in list(c.objects):
        me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def hinge_frame(p_in, p_out, up=Vector((0, 0, 1))):
    p_in = Vector(p_in); p_out = Vector(p_out); ex_ = (p_out-p_in).normalized()
    ez = (up-ex_*up.dot(ex_)).normalized(); ey = ez.cross(ex_)
    M = Matrix((ex_, ey, ez)).transposed().to_4x4(); M.translation = p_in; return M
