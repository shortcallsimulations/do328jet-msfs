# DO328JET  -  exterior detailing toolkit (v1, 2026-10-05).  exec() inside Blender AFTER blender_lib.py and eng_lib.py
# (uses MB, rbox, cylinder, tube, cap_ring from eng_lib).
#
# Outlines are given in 2-D DRAWING coordinates of a view and projected onto the skin by ray casting:
#   view 'L' : (STA, WL)  seen from the LEFT  (+X), rays travel -X       view 'R' : (STA, WL) seen from the RIGHT, rays +X
#   view 'T' : (STA, BL)  seen from ABOVE,         rays travel -Z       view 'B' : (STA, BL) seen from BELOW,     rays +Z
# so a panel traced on a side view / plan view / photo-rectified view lands on the real curved surface.
#
# Bake sources vs real geometry (MSFS): panel plates, seams and fastener heads are high-poly BAKE sources (normal/AO maps)
# - built into objects named BAKE_* ; antennas, masts, lights, grilles, scoops, handles are real geometry (DET_*).
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

FAR = 6.0
VIEW_DIR = {'L': Vector((-1, 0, 0)), 'R': Vector((1, 0, 0)), 'T': Vector((0, 0, -1)), 'B': Vector((0, 0, 1)), 'F': Vector((0, 1, 0))}
def view_origin(view, a, b):
    if view == 'L': return Vector((FAR, a, b))
    if view == 'R': return Vector((-FAR, a, b))
    if view == 'T': return Vector((b, a, FAR+3.0))
    if view == 'B': return Vector((b, a, -FAR))
    if view == 'F': return Vector((a, -FAR, b))       # front view: (BL, WL), rays travel +Y (aft)
    raise ValueError(view)
MIRROR_VIEW = {'L': 'R', 'R': 'L', 'T': 'T', 'B': 'B', 'F': 'F'}
def mirror_ab(view, a, b):
    """2-D coordinates of the mirror image (aircraft mirrored about BL 0)"""
    return (a, b) if view in ('L', 'R') else (a, -b)

class Skin:
    """BVH over the evaluated world-space meshes of the named objects (booleans / mirror applied)."""
    def __init__(self, names, base_only=False):
        vl = bpy.context.view_layer; V = []; P = []; self.names = list(names)
        for n in names:
            o = bpy.data.objects[n]; hv = o.hide_viewport; o.hide_viewport = False; vl.update()
            if base_only:
                tmp = o.copy(); tmp.data = o.data.copy(); bpy.context.scene.collection.objects.link(tmp)
                for m in list(tmp.modifiers):
                    if m.type != 'MIRROR': tmp.modifiers.remove(m)
                vl.update(); src = tmp
            else:
                src = o
            me = bpy.data.meshes.new_from_object(src.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            me.transform(src.matrix_world)
            if base_only:
                d = tmp.data; bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.meshes.remove(d)
            o.hide_viewport = hv
            off = len(V); V += [v.co.copy() for v in me.vertices]; P += [tuple(off+i for i in p.vertices) for p in me.polygons]
            bpy.data.meshes.remove(me)
        self.bvh = BVHTree.FromPolygons(V, P); self.V = V; self.P = P; self._fn = None; self._cn = {}
    # ---- smooth (shading) normals: corner normals split at edges sharper than SHARP_DEG, like the skin's own shading
    SHARP_DEG = 50.0
    def _faces(self):
        V, P = self.V, self.P; fn = []; fa = []; vf = [[] for _ in V]
        for f, p in enumerate(P):
            n = Vector((0.0, 0.0, 0.0)); m = len(p)
            for i in range(m):
                a = V[p[i]]; b = V[p[(i+1) % m]]
                n.x += (a.y-b.y)*(a.z+b.z); n.y += (a.z-b.z)*(a.x+b.x); n.z += (a.x-b.x)*(a.y+b.y)
            L = n.length; fn.append(n/L if L > 0 else Vector((0, 0, 1))); fa.append(0.5*L)
            for i in p: vf[i].append(f)
        self._fn, self._fa, self._vf = fn, fa, vf; self._cs = math.cos(math.radians(self.SHARP_DEG))
    def corner_normal(self, f, vi):
        k = (f, vi)
        if k in self._cn: return self._cn[k]
        fn, fa = self._fn, self._fa; n0 = fn[f]; s = Vector((0.0, 0.0, 0.0))
        for g in self._vf[vi]:
            if fn[g].dot(n0) > self._cs: s += fn[g]*fa[g]
        s = s.normalized() if s.length > 0 else n0.copy(); self._cn[k] = s; return s
    def smooth_normal(self, f, loc):
        """interpolated shading normal of skin face f at point loc"""
        if self._fn is None: self._faces()
        p = self.P[f]; w = poly_3d_calc([self.V[i] for i in p], loc); N = Vector((0.0, 0.0, 0.0))
        for wi, vi in zip(w, p): N += self.corner_normal(f, vi)*wi
        return N.normalized() if N.length > 0 else self._fn[f].copy()
    def ray_s(self, org, d):
        h = self.bvh.ray_cast(org, d)
        if h[0] is None: return None
        N = self.smooth_normal(h[2], h[0])
        if N.dot(d) > 0: N = -N
        return h[0], N
    def proj_s(self, view, a, b):
        return self.ray_s(view_origin(view, a, b), VIEW_DIR[view])
    def nearest_s(self, p):
        h = self.bvh.find_nearest(p); return h[0], self.smooth_normal(h[2], h[0])
    def ray(self, org, d):
        h = self.bvh.ray_cast(org, d)
        if h[0] is None: return None
        N = h[1].normalized()
        if N.dot(d) > 0: N = -N
        return h[0], N
    def proj(self, view, a, b):
        return self.ray(view_origin(view, a, b), VIEW_DIR[view])
    def nearest(self, p):
        h = self.bvh.find_nearest(p); return h[0], h[1]

# ------------------------------------------------------------------ 2-D shapes (drawing coordinates)
def shape_pts(sh, n=48):
    """closed outline (list of (a, b)) for a shape dict:
       kind 'rrect': c=(a,b), w, h, r (corner radius), rot (deg) ;  'ellipse': c, w, h, rot ;  'poly': pts (already a loop)"""
    k = sh.get('kind', 'rrect')
    if k == 'poly': return list(sh['pts'])
    ca, cb = sh['c']; w, h = sh['w'], sh['h']; rot = math.radians(sh.get('rot', 0.0))
    out = []
    if k == 'ellipse':
        for i in range(n):
            t = 2*math.pi*i/n; out.append((0.5*w*math.cos(t), 0.5*h*math.sin(t)))
    else:
        r = min(sh.get('r', 0.0), 0.5*w-1e-4, 0.5*h-1e-4); m = max(2, n//4)
        for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            cx = sx*(0.5*w-r); cy = sy*(0.5*h-r)
            for j in range(m+1):
                t = math.radians(a0+90*j/m); out.append((cx+r*math.cos(t), cy+r*math.sin(t)))
    cr, sr = math.cos(rot), math.sin(rot)
    return [(ca+x*cr-y*sr, cb+x*sr+y*cr) for (x, y) in out]
def shape_inset(sh, d):
    s = dict(sh); s['w'] = sh['w']-2*d; s['h'] = sh['h']-2*d
    if 'r' in sh: s['r'] = max(sh['r']-d, 0.0)
    return s
def resample(pts, step, closed=True):
    P = [Vector((a, b, 0)) for (a, b) in pts]
    if closed: P = P+[P[0]]
    L = [0.0]
    for p, q in zip(P[:-1], P[1:]): L.append(L[-1]+(q-p).length)
    if L[-1] < 1e-9: return [tuple(P[0][:2])]
    n = max(int(round(L[-1]/step)), 3 if closed else 1); out = []
    for i in range(n if closed else n+1):
        s = L[-1]*i/n; j = 1
        while j < len(L)-1 and L[j] < s: j += 1
        t = (s-L[j-1])/max(L[j]-L[j-1], 1e-12); q = P[j-1].lerp(P[j], t); out.append((q.x, q.y))
    return out

# ------------------------------------------------------------------ bake sources: plates, seams, fasteners
def plate(mb, sk, view, sh, proud=0.0006, back=0.0015, mname='M_PanelBake', rings=(0.0, 0.2, 0.4, 0.6, 0.75, 0.87, 0.95, 1.0), n=48,
          step=0.010, smooth=False):
    """access-panel plate: a closed shell patch following the skin, `proud` outside it, `back` inside (star-shaped outline).
       The outline is resampled every `step` m so long straight edges follow the curved skin (no chord dips under it).
       smooth=True: offsets along the skin's interpolated SHADING normal and the faces are smooth - call bake_normals() on
       the built object so the plate shades (and bakes) exactly like the skin under it (no facet streaks)."""
    B = resample(shape_pts(sh, n), step); ca = sum(p[0] for p in B)/len(B); cb = sum(p[1] for p in B)/len(B)
    pj = sk.proj_s if smooth else sk.proj
    def P(s, i, off):
        a = ca+s*(B[i][0]-ca); b = cb+s*(B[i][1]-cb); h = pj(view, a, b)
        if h is None: return None
        return h[0]+h[1]*off
    R = [r for r in rings if r > 0]
    out_rows = []; in_rows = []
    for s in R:
        ro = [P(s, i, proud) for i in range(len(B))]; ri = [P(s, i, -back) for i in range(len(B))]
        if any(p is None for p in ro+ri): return False
        out_rows.append(ro); in_rows.append(ri)
    hc = pj(view, ca, cb)
    if hc is None: return False
    co = hc[0]+hc[1]*proud; ci = hc[0]-hc[1]*back
    V = []; F = []; m = len(B)
    def add_row(r): base = len(V); V.extend([tuple(p) for p in r]); return base
    # outer surface
    c0 = len(V); V.append(tuple(co)); bases = [add_row(r) for r in out_rows]
    F += [(c0, bases[0]+i, bases[0]+(i+1) % m) for i in range(m)]
    for b0, b1 in zip(bases[:-1], bases[1:]): F += [(b0+i, b1+i, b1+(i+1) % m, b0+(i+1) % m) for i in range(m)]
    # inner surface (reversed)
    c1 = len(V); V.append(tuple(ci)); ibases = [add_row(r) for r in in_rows]
    F += [(c1, ibases[0]+(i+1) % m, ibases[0]+i) for i in range(m)]
    for b0, b1 in zip(ibases[:-1], ibases[1:]): F += [(b0+i, b0+(i+1) % m, b1+(i+1) % m, b1+i) for i in range(m)]
    # edge wall
    bo, bi = bases[-1], ibases[-1]
    F += [(bo+i, bi+i, bi+(i+1) % m, bo+(i+1) % m) for i in range(m)]
    mb.add(V, F, mname, smooth=smooth); return True
def bake_normals(ob, sk, mats, min_dot=0.6):
    """custom split normals on the smooth faces of the listed materials = the skin's interpolated shading normal at the
       nearest skin point (flipped for faces looking inward); faces across the surface (edge walls) keep their own"""
    me = ob.data; M = ob.matrix_world; Ri = M.to_3x3().inverted(); names = [m.name if m else '' for m in me.materials]
    cn = [(0.0, 0.0, 0.0)]*len(me.loops); cache = {}; n_set = 0
    for p in me.polygons:
        if not p.use_smooth or names[p.material_index] not in mats: continue
        fw = (M.to_3x3() @ p.normal).normalized()
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            if vi not in cache: cache[vi] = sk.nearest_s(M @ me.vertices[vi].co)[1]
            N = cache[vi]; d = N.dot(fw)
            if abs(d) < min_dot: continue
            if d < 0: N = -N
            cn[li] = tuple((Ri @ N).normalized()); n_set += 1
    me.normals_split_custom_set(cn); return n_set
def fasteners(mb, sk, view, sh, inset=0.012, pitch=0.035, r=0.0024, h=0.0007, mname='M_FastenerBake', n=10):
    """fastener heads along an inset copy of the outline"""
    pts = resample(shape_pts(shape_inset(sh, inset) if sh.get('kind', 'rrect') != 'poly' else sh, 96), pitch); k = 0
    for (a, b) in pts:
        hh = sk.proj(view, a, b)
        if hh is None: continue
        p, N = hh; v, f = cylinder(p-N*0.0005, p+N*h, r, n=n); mb.add(v, f, mname, smooth=True); k += 1
    return k
def fastener_line(mb, sk, view, pts2d, pitch=0.025, r=0.002, h=0.0006, mname='M_FastenerBake', n=8):
    k = 0
    for (a, b) in resample(pts2d, pitch, closed=False):
        hh = sk.proj(view, a, b)
        if hh is None: continue
        p, N = hh; v, f = cylinder(p-N*0.0005, p+N*h, r, n=n); mb.add(v, f, mname, smooth=True); k += 1
    return k
def seam(mb, sk, view, pts2d, width=0.0025, proud=0.0003, closed=False, step=0.01, mname='M_SeamBake'):
    """panel joint line: a thin strip on the skin (dark), `proud` outside it"""
    pts = resample(pts2d, step, closed=closed)
    H = [sk.proj(view, a, b) for (a, b) in pts]
    H = [h for h in H if h is not None]
    if len(H) < 2: return False
    if closed: H = H+[H[0]]
    V = []; F = []
    for i, (p, N) in enumerate(H):
        q0 = H[max(i-1, 0)][0]; q1 = H[min(i+1, len(H)-1)][0]; T = (q1-q0)
        if T.length < 1e-9: T = Vector((0, 1, 0))
        T.normalize(); Bn = N.cross(T).normalized()
        c = p+N*proud; V += [tuple(c-Bn*width/2), tuple(c+Bn*width/2), tuple(c+Bn*width/2-N*(proud+0.0008)), tuple(c-Bn*width/2-N*(proud+0.0008))]
    for i in range(len(H)-1):
        a = 4*i; b = 4*(i+1)
        F += [(a, a+1, b+1, b), (a+1, a+2, b+2, b+1), (a+2, a+3, b+3, b+2), (a+3, a, b, b+3)]
    if not closed: F += [(0, 3, 2, 1), (4*(len(H)-1), 4*(len(H)-1)+1, 4*(len(H)-1)+2, 4*(len(H)-1)+3)]
    mb.add(V, F, mname, smooth=False); return True

# ------------------------------------------------------------------ real geometry helpers
def frame_at(P, N, fwd=Vector((0, -1, 0))):
    """orthonormal frame on the skin: x = fwd projected in the tangent plane, z = N, y = z x x"""
    z = N.normalized(); x = (fwd-fwd.dot(z)*z)
    if x.length < 1e-6: x = Vector((1, 0, 0))-Vector((1, 0, 0)).dot(z)*z
    x.normalize(); y = z.cross(x); return x, y, z
def lens_section(c, t, n=10):
    """symmetric lens/airfoil-ish section: chord c (along x, 0 at LE), max thickness t -> list of (x, y) loop"""
    up = []; lo = []
    for i in range(n+1):
        u = i/n; x = c*(1-math.cos(math.pi*u))/2; y = 0.5*t*(1.0-((2*x/c)-1.0)**2)**0.6 if c > 0 else 0.0
        up.append((x, y)); lo.append((x, -y))
    return up+lo[-2:0:-1]
def blade(mb, P, N, h, c_root, c_tip, sweep_deg, t_root, t_tip=None, fwd=Vector((0, -1, 0)), rake_deg=0.0, base=None,
          mname='M_AntWhite', mbase='M_AntBase', bury=0.004, n=10):
    """blade antenna / mast: lens sections lofted from the root (buried `bury` into the skin) to the tip.
       sweep = LE sweep (deg, aft positive); rake = tilt of the whole blade aft about the root LE."""
    t_tip = t_root*0.7 if t_tip is None else t_tip
    x, y, z = frame_at(P, N, fwd)            # x points FORWARD
    rk = math.radians(rake_deg); zr = z*math.cos(rk)-x*math.sin(rk)
    rows = []
    for j in range(7):
        s = j/6; hh = -bury+(h+bury)*s; c = c_root+(c_tip-c_root)*s; t = t_root+(t_tip-t_root)*s
        le = P+zr*hh-x*(hh*math.tan(math.radians(sweep_deg)))+x*(c_root*0.35)
        rows.append([le-x*px+y*py for (px, py) in lens_section(c, t, n)])
    L = len(rows[0]); V = []; F = []
    for r in rows: V += [tuple(p) for p in r]
    for j in range(len(rows)-1):
        F += [(j*L+i, j*L+(i+1) % L, (j+1)*L+(i+1) % L, (j+1)*L+i) for i in range(L)]
    top = [(len(rows)-1)*L+i for i in range(L)]; F.append(tuple(top)); F.append(tuple(reversed(range(L))))
    mb.add(V, F, mname, smooth=True)
    if base:                                    # base plate (doubler) under the blade
        bl, bw, bt = base; v, f = rbox(P+z*(bt/2-0.0005)+x*(c_root*0.35-c_root/2), (bl/2, bw/2, bt/2), axes=(x, y, z), r=min(bt/2, 0.004))
        mb.add(v, f, mbase, smooth=False)
    return x, y, z
def disc(mb, P, N, r, h, mname, n=32, bury=0.001):
    v, f = cylinder(P-N*bury, P+N*h, r, n=n); mb.add(v, f, mname, smooth=False)
def dome(mb, sk, view, c, w, l, h, mname='M_AntWhite', n=24, rings=6, rot=0.0):
    """low elliptical radome (e.g. TCAS) following the skin: footprint w x l in the drawing coords, height h"""
    sh = dict(kind='ellipse', c=c, w=w, h=l, rot=rot); B = shape_pts(sh, n); ca, cb = c
    V = []; F = []
    hc = sk.proj(view, ca, cb)
    if hc is None: return False
    for k in range(rings+1):
        s = 1.0-k/rings
        for i in range(n):
            a = ca+s*(B[i][0]-ca); b = cb+s*(B[i][1]-cb); hh = sk.proj(view, a, b)
            if hh is None: return False
            V.append(tuple(hh[0]+hh[1]*(h*(1-s**2)**0.5 if s < 1 else 0.0)))
    V.append(tuple(hc[0]+hc[1]*h))
    for k in range(rings):
        F += [(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for i in range(n)]
    top = rings*n; c0 = len(V)-1
    F += [(top+i, top+(i+1) % n, c0) for i in range(n)]
    F.append(tuple(reversed(range(n))))
    mb.add(V, F, mname, smooth=True); return True
def grille(mb, sk, view, sh, n_slots, along='a', slot_frac=0.55, proud=0.0008, mframe='M_PanelBake', mslot='M_Dark'):
    """louvred grille on a panel: plate + n dark slots (bake source plate, slots as real dark geometry)"""
    plate(mb, sk, view, sh, proud=proud, mname=mframe)
    ca, cb = sh['c']; w, h = sh['w'], sh['h']
    for k in range(n_slots):
        if along == 'a':
            sa = ca-w/2+w*(k+0.5)/n_slots; s = dict(kind='rrect', c=(sa, cb), w=w/n_slots*slot_frac, h=h*0.8, r=0.003, rot=sh.get('rot', 0))
        else:
            sb = cb-h/2+h*(k+0.5)/n_slots; s = dict(kind='rrect', c=(ca, sb), w=w*0.8, h=h/n_slots*slot_frac, r=0.003, rot=sh.get('rot', 0))
        plate(mb, sk, view, s, proud=proud+0.0004, back=0.0005, mname=mslot, rings=(0.0, 0.6, 1.0), n=16, step=0.006)
def ring_pts(sk, sta, zc, a0=-180.0, a1=180.0, n=96, xoff=0.0):
    """points round the section at STA `sta` by rays from outside toward the axis (BL xoff, WL zc); angle 0 = top, +90 = LH"""
    out = []
    for i in range(n+1):
        t = math.radians(a0+(a1-a0)*i/n); d = Vector((-math.sin(t), 0, -math.cos(t)))
        h = sk.ray(Vector((xoff, sta, zc))-d*4.0, d)
        out.append(h)
    return out
def seam3d(mb, H, width=0.0025, proud=0.0003, mname='M_SeamBake'):
    """seam strip along a list of (point, normal) hits (None entries break the strip)"""
    runs = []; cur = []
    for h in H:
        if h is None:
            if len(cur) > 1: runs.append(cur)
            cur = []
        else: cur.append(h)
    if len(cur) > 1: runs.append(cur)
    for R in runs:
        V = []; F = []
        for i, (p, N) in enumerate(R):
            q0 = R[max(i-1, 0)][0]; q1 = R[min(i+1, len(R)-1)][0]; T = (q1-q0)
            if T.length < 1e-9: T = Vector((0, 1, 0))
            T.normalize(); Bn = N.cross(T).normalized(); c = p+N*proud
            V += [tuple(c-Bn*width/2), tuple(c+Bn*width/2), tuple(c+Bn*width/2-N*(proud+0.0008)), tuple(c-Bn*width/2-N*(proud+0.0008))]
        for i in range(len(R)-1):
            a = 4*i; b = 4*(i+1)
            F += [(a, a+1, b+1, b), (a+1, a+2, b+2, b+1), (a+2, a+3, b+3, b+2), (a+3, a, b, b+3)]
        F += [(0, 3, 2, 1), (4*(len(R)-1), 4*(len(R)-1)+1, 4*(len(R)-1)+2, 4*(len(R)-1)+3)]
        mb.add(V, F, mname, smooth=False)
    return len(runs)
def fastener_hits(mb, H, every=1, r=0.0024, h=0.0007, mname='M_FastenerBake', n=10):
    k = 0
    for i, hh in enumerate(H):
        if hh is None or i % every: continue
        p, N = hh; v, f = cylinder(p-N*0.0005, p+N*h, r, n=n); mb.add(v, f, mname, smooth=True); k += 1
    return k
def skin_strip(src_me, planes, proud=0.0022, back=0.003, feather=0.4):
    """boot / doubler from an existing surface: copy the faces of `src_me` (world space bmesh source), cut by `planes`
       [(co, no)] keeping the side AGAINST each normal, then thicken: outer = +proud along the vertex normal, inner = -back.
       Returns (V, F)."""
    bm = bmesh.new(); bm.from_mesh(src_me)
    for co, no in planes:
        geom = bm.verts[:]+bm.edges[:]+bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector(co), plane_no=Vector(no), clear_outer=True, clear_inner=False, dist=1e-6)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.normal_update()
    vs = list(bm.verts); idx = {v: i for i, v in enumerate(vs)}; n = len(vs)
    edge_v = set()
    for e in bm.edges:
        if e.is_boundary: edge_v.add(e.verts[0]); edge_v.add(e.verts[1])
    V = []
    for v in vs:
        k = feather if v in edge_v else 1.0
        V.append(tuple(v.co+v.normal*proud*k))
    for v in vs:
        V.append(tuple(v.co-v.normal*back))
    F = []
    for f in bm.faces:
        ids = [idx[v] for v in f.verts]; F.append(tuple(ids)); F.append(tuple(n+i for i in reversed(ids)))
    for e in bm.edges:
        if e.is_boundary:
            a, b = idx[e.verts[0]], idx[e.verts[1]]
            # orient the wall with the adjacent face's winding
            f = e.link_faces[0]; fv = [x for x in f.verts]; ia = fv.index(e.verts[0]); ib = fv.index(e.verts[1])
            if (ia+1) % len(fv) == ib: F.append((b, a, n+a, n+b))
            else: F.append((a, b, n+b, n+a))
    bm.free(); return V, F
def wick(mb, root, dirv, up, L=0.155, base=0.05, mname='M_WickBlack'):
    """static discharger: holder clamped on the TE + tapered rod + tip (same sizes as WING_StaticWicks)"""
    d = Vector(dirv).normalized(); p_te = Vector(root)
    p0 = p_te-d*0.03; p1 = p_te+d*0.02; p2 = p_te+d*L
    v, f = cylinder(p0, p1, 0.0045, n=10, r1=0.0040); mb.add(v, f, mname, smooth=True)
    v, f = cylinder(p1, p2, 0.0030, n=8, r1=0.0024); mb.add(v, f, mname, smooth=True)
    v, f = cylinder(p2, p2+d*0.010, 0.0024, n=8, r1=0.0006); mb.add(v, f, mname, smooth=True)
def tear_pts(c, L, W, n=40):
    """teardrop outline (a = along STA, rounded front at -a, point aft), length L, width W, centred on c (planform)"""
    ca, cb = c; out = []
    for i in range(n):
        t = 2*math.pi*i/n; ct, st = math.cos(t), math.sin(t)
        a = -0.5*L*ct                                     # t=0 -> front (rounded), t=pi -> aft point
        f = (1.0-ct)/2.0                                  # 0 at the front, 1 at the aft end
        b = 0.5*W*st*(1.0-0.65*f**1.5)
        out.append((ca+a, cb+b))
    return out
def dome_pts(mb, sk, view, B, c, h, mname='M_AntWhite', rings=6, power=0.5):
    """low radome over outline B (drawing coords) around centre c; height profile h*(1-s^2)^power"""
    n = len(B); ca, cb = c; V = []; F = []
    hc = sk.proj(view, ca, cb)
    if hc is None: return False
    for k in range(rings+1):
        s = 1.0-k/rings
        for i in range(n):
            a = ca+s*(B[i][0]-ca); b = cb+s*(B[i][1]-cb); hh = sk.proj(view, a, b)
            if hh is None: return False
            V.append(tuple(hh[0]+hh[1]*(h*max(1.0-s*s, 0.0)**power - (0.002 if k == 0 else 0.0))))
    V.append(tuple(hc[0]+hc[1]*h))
    for k in range(rings):
        F += [(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for i in range(n)]
    top = rings*n; c0 = len(V)-1
    F += [(top+i, top+(i+1) % n, c0) for i in range(n)]
    F.append(tuple(reversed(range(n))))
    mb.add(V, F, mname, smooth=True); return True
