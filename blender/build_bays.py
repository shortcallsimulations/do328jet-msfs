# DO328JET  -  BELLY-FAIRING SERVICE BAYS (v1.1, 2026-10-07; v1 2026-10-05).  Pipeline step 17 (after build_extdet_fus.py, step 16).
#   Hydraulic bay A (LH) / B (RH) aft of the MLG wells, oxygen bottle compartment + service panel (RH), LP ground-air
#   connector (RH, forward fairing).  Openings are cut in FUS_BellyFairing by its own "Bays" boolean (collection
#   CUT_Bays, EXACT, after MLGBay; then "BaysClean" GN deletes the M_Cutter pocket walls).  Doors are separate objects, origin on the hinge line, +rotation about LOCAL X opens.
#   Gauges: *_Dial (origin = dial centre, local Z out of the face, local Y = 12 o'clock) + *_Needle child (rotate about
#   local Z; props give the value -> angle law).  Reservoir sight glass: *_SightFluid child of *_SightEye, scaled in
#   local Y (1 = FULL at the top of the glass, 0 = at/below ADD).  O2 discharge disc: separate (hide = discharged).
#   Data + sources: bays_geom.py.   Pose / bake: bays_pose.py.   Frame: X = BL (+ = LEFT), Y = STA, Z = WL.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\latch_lib.py", encoding="utf-8").read())
BG = {}; exec(open(SCR+r"\bays_geom.py", encoding="utf-8").read(), BG)
T0 = time.time()
PALETTE.update({
    'M_BayBeige': (0.74, 0.68, 0.52, 1), 'M_BayWhite': (0.85, 0.86, 0.85, 1), 'M_BayGrey': (0.58, 0.60, 0.62, 1),
    'M_BayJamb': (0.72, 0.66, 0.50, 1), 'M_DoorInner': (0.64, 0.66, 0.67, 1), 'M_Seal': (0.03, 0.03, 0.03, 1),
    'M_AluTube': (0.72, 0.73, 0.75, 1), 'M_HoseWhite': (0.90, 0.90, 0.88, 1), 'M_HoseBraid': (0.52, 0.53, 0.55, 1),
    'M_HoseBlack': (0.05, 0.05, 0.05, 1), 'M_Brass': (0.74, 0.60, 0.32, 1), 'M_FittingGreen': (0.30, 0.48, 0.30, 1),
    'M_CapYellow': (0.95, 0.75, 0.10, 1), 'M_AccTan': (0.74, 0.68, 0.54, 1), 'M_AccGrey': (0.52, 0.54, 0.55, 1),
    'M_ResWhite': (0.92, 0.92, 0.90, 1), 'M_GaugeCase': (0.06, 0.06, 0.06, 1), 'M_GaugeBezel': (0.12, 0.12, 0.12, 1),
    'M_GaugeFace': (0.03, 0.03, 0.03, 1), 'M_GaugeScale': (0.95, 0.95, 0.93, 1), 'M_GaugeMark': (0.02, 0.02, 0.02, 1),
    'M_GaugeNeedle': (0.97, 0.97, 0.95, 1), 'M_GaugeGlass': (0.80, 0.85, 0.90, 0.15), 'M_FluidRed': (0.62, 0.04, 0.03, 1),
    'M_EyeBack': (0.82, 0.82, 0.80, 1), 'M_O2Green': (0.18, 0.36, 0.12, 1), 'M_O2Knob': (0.28, 0.52, 0.24, 1),
    'M_DischGreen': (0.20, 0.70, 0.25, 1), 'M_PumpGrey': (0.38, 0.40, 0.42, 1), 'M_MotorGrey': (0.30, 0.31, 0.33, 1),
    'M_Placard': (0.93, 0.93, 0.90, 1), 'M_PlacardBlack': (0.08, 0.08, 0.09, 1), 'M_LatchBezel': (0.78, 0.79, 0.81, 1),
    'M_LatchButton': (0.60, 0.61, 0.63, 1), 'M_InletDark': (0.10, 0.10, 0.11, 1), 'M_Red': (0.80, 0.08, 0.06, 1),
    'M_BlueBand': (0.20, 0.35, 0.75, 1), 'M_Cutter': (1.0, 0.25, 0.1, 1), 'M_SvcBeige': (0.80, 0.72, 0.52, 1),
    'M_Strut': (0.10, 0.10, 0.11, 1), 'M_StrutRod': (0.82, 0.83, 0.85, 1), 'M_Dark': (0.05, 0.05, 0.06, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer
C_EXT = bpy.data.collections["EXT"]; C_BAY = coll("EXT_Bays", C_EXT)
C_CUTTERS = coll("CUTTERS", scn.collection); C_CUTB = coll("CUT_Bays", C_CUTTERS)
fair = bpy.data.objects["FUS_BellyFairing"]
for m in list(fair.modifiers):
    if m.name in ("Bays", "BaysClean"): fair.modifiers.remove(m)
clear_coll(C_BAY); clear_coll(C_CUTB)
PAINT = fair.data.materials[0].name
SK = Skin(["FUS_BellyFairing"], base_only=True)
# ---- v1.1 (2026-10-07): smooth door skins.  The sim drew the two hydraulic doors and the brake panel shredded (the author's
# screenshots 'artifacting' / 'hyd door other side' / 'hyd door and brake door').  Those panels were polar fans of ~340
# slivers sampled straight off the fairing's facets at grazing projection (terraced skin, 1-5 deg creases).  Every door /
# panel is now (a) sampled from a smooth least-squares surface fitted to the fairing over its own outline (SurfFit: the raw
# facets stay within ~0.3 mm of it), (b) meshed as an even constrained-Delaunay grid, (c) cut under its latches/cam locks
# and recessed under the hydraulic doors' triangular inlet instead of laying parts a fraction of a millimetre over the skin.
import numpy as np
from mathutils.geometry import delaunay_2d_cdt
_RAW_PROJ = SK.proj
FIT = {'active': None}
class SurfFit:
    """height field h(a, b) (view L/R: BL as f(STA, WL); view B/T: WL as f(STA, BL)) fitted to the raw skin over an outline"""
    def __init__(self, view, sh, margin=0.03, step=0.006, deg=8):
        pts = shp(sh); A = [p[0] for p in pts]; B = [p[1] for p in pts]
        self.view = view; self.deg = deg
        self.a0, self.a1 = min(A)-margin, max(A)+margin; self.b0, self.b1 = min(B)-margin, max(B)+margin
        self.ac, self.bc = 0.5*(self.a0+self.a1), 0.5*(self.b0+self.b1); self.sa, self.sb = 0.5*(self.a1-self.a0), 0.5*(self.b1-self.b0)
        self.side = view in ('L', 'R')
        U = []; Vv = []; H = []; S = []; inside = []
        na = int((self.a1-self.a0)/step)+1; nb = int((self.b1-self.b0)/step)+1
        for i in range(na+1):
            a = self.a0+(self.a1-self.a0)*i/na
            for j in range(nb+1):
                b = self.b0+(self.b1-self.b0)*j/nb; h = _RAW_PROJ(view, a, b)
                if h is None: continue
                P, N = h; U.append((a-self.ac)/self.sa); Vv.append((b-self.bc)/self.sb); H.append(P.x if self.side else P.z)
                S.append(N.x if self.side else N.z); inside.append(inside2d((a, b), pts))
        U = np.array(U); Vv = np.array(Vv); H = np.array(H)
        self.ij = [(i, j) for i in range(deg+1) for j in range(deg+1-i)]
        M = np.stack([U**i*Vv**j for (i, j) in self.ij], 1)
        self.c, *_ = np.linalg.lstsq(M, H, rcond=None)
        r = M @ self.c-H; ins = np.array(inside, bool)
        self.rms = float(np.sqrt(np.mean(r[ins]**2))) if ins.any() else float(np.sqrt(np.mean(r**2)))
        self.rmax = float(np.max(np.abs(r[ins]))) if ins.any() else float(np.max(np.abs(r)))
        self.sgn = 1.0 if float(np.median(S)) > 0 else -1.0          # outward direction along the height axis
        self.n = len(H)
    def covers(self, view, a, b):
        return view == self.view and self.a0 <= a <= self.a1 and self.b0 <= b <= self.b1
    def __call__(self, a, b):
        u = (a-self.ac)/self.sa; v = (b-self.bc)/self.sb; f = fu = fv = 0.0
        for c, (i, j) in zip(self.c, self.ij):
            f += c*u**i*v**j
            if i: fu += c*i*u**(i-1)*v**j
            if j: fv += c*j*u**i*v**(j-1)
        fa = fu/self.sa; fb = fv/self.sb
        if self.side: P = Vector((f, a, b)); N = Vector((1.0, -fa, -fb))
        else: P = Vector((b, a, f)); N = Vector((-fb, -fa, 1.0))
        N.normalize()
        if (N.x if self.side else N.z)*self.sgn < 0: N = -N
        return P, N
def _proj_fit(view, a, b):
    F = FIT['active']
    if F is not None and F.covers(view, a, b): return F(a, b)
    return _RAW_PROJ(view, a, b)
SK.proj = _proj_fit
SK.proj_s = _proj_fit
FIT_LOG = {}
def fit_on(name, view, sh):
    F = SurfFit(view, sh); FIT_LOG[name] = dict(rms_mm=round(F.rms*1000, 3), max_mm=round(F.rmax*1000, 3), n=F.n)
    FIT['active'] = F if F.rmax < 0.0025 else None
    if FIT['active'] is None: FIT_LOG[name]['used'] = False
    return F
def fit_off(): FIT['active'] = None
made = []; checks = {}; warn = []

# =================================================================================================== helpers
def X3(p, sx): return Vector((sx*p[0], p[1], p[2]))
def hit(view, a, b):
    h = SK.proj(view, a, b)
    if h is None: raise RuntimeError("no skin hit %s %.3f %.3f" % (view, a, b))
    return h
def to2d(view, p): return (p.y, p.z) if view in ('L', 'R') else (p.y, p.x)
def inside2d(p, poly):
    x, y = p; c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % n]
        if (y1 > y) != (y2 > y) and x < x1+(y-y1)*(x2-x1)/(y2-y1): c = not c
    return c
def resample_n(pts, M):
    """closed outline -> exactly M points, uniform in arc length"""
    P = [Vector((a, b, 0)) for (a, b) in pts]; P.append(P[0].copy()); L = [0.0]
    for p, q in zip(P[:-1], P[1:]): L.append(L[-1]+(q-p).length)
    out = []; j = 1
    for i in range(M):
        s = L[-1]*i/M
        while j < len(L)-1 and L[j] < s: j += 1
        t = (s-L[j-1])/max(L[j]-L[j-1], 1e-12); q = P[j-1].lerp(P[j], min(max(t, 0.0), 1.0)); out.append((q.x, q.y))
    return out
def resample_open(pts, N):
    P = [Vector((p[0], p[1], 0)) for p in pts]; L = [0.0]
    for p, q in zip(P[:-1], P[1:]): L.append(L[-1]+(q-p).length)
    out = []; j = 1
    for i in range(N):
        s = L[-1]*i/(N-1)
        while j < len(L)-1 and L[j] < s: j += 1
        t = (s-L[j-1])/max(L[j]-L[j-1], 1e-12); q = P[j-1].lerp(P[j], min(max(t, 0.0), 1.0)); out.append((q.x, q.y))
    return out
def axW(P0, a):
    a_, b_, c_ = _frame_from(Vector(a)); P0 = Vector(P0)
    return lambda x, ph, r: P0+a_*x+r*(math.cos(ph)*b_+math.sin(ph)*c_)
def rev(mb, prof, P0, a, mname, n=32, cap0=True, cap1=True, smooth=True):
    v, f = revolve(prof, n=n, cap0=cap0, cap1=cap1, to_world=axW(P0, a)); mb.add(v, f, mname, smooth=smooth)
def ringband(mb, P0, a, s0, s1, r_in, r_out, mname, n=32):
    v, f = closed_revolve([(s0, r_out), (s1, r_out)], [(s0, r_in), (s1, r_in)], n=n, to_world=axW(P0, a))
    mb.add(v, f, mname, smooth=True)
def cyl(mb, p0, p1, r, mname, n=16, smooth=True, r1=None):
    v, f = cylinder(Vector(p0), Vector(p1), r, n=n, r1=r1); mb.add(v, f, mname, smooth=smooth)
def hexc(mb, p0, p1, r, mname):
    v, f = cylinder(Vector(p0), Vector(p1), r, n=6); mb.add(v, f, mname, smooth=False)
def box(mb, c, half, axes, mname, r=0.002):
    v, f = rbox(Vector(c), half, axes=axes, r=r, seg=1); mb.add(v, f, mname, smooth=False)
def hose(mb, pts, r, mname, n=10):
    v, f = tube([Vector(p) for p in pts], r, n=n, smooth=True, seg=5); mb.add(v, f, mname, smooth=True)
def frame_m(o, x, y, z):
    z = z.normalized(); x = (x-z*x.dot(z)).normalized(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(o); return M
def track(P, Q, up=Vector((0, 1, 0))):
    z = (Q-P).normalized(); x = up.cross(z)
    if x.length < 1e-6: x = Vector((1, 0, 0))
    x.normalize(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = P; return M
def cyl_patch(mb, P0, a, z0, z1, ph0, ph1, r0, r1, mname, n=8):
    """thin curved plate on a cylinder (placards, labels): axial z0..z1, angle ph0..ph1, radius r0..r1"""
    W = axW(P0, a); rows = []
    for k in range(n+1):
        ph = ph0+(ph1-ph0)*k/n; rows.append([W(z0, ph, r1), W(z1, ph, r1), W(z1, ph, r0), W(z0, ph, r0)])
    V = [tuple(p) for r in rows for p in r]; F = []
    for k in range(n):
        for s in range(4):
            s2 = (s+1) % 4; F.append((k*4+s, k*4+s2, (k+1)*4+s2, (k+1)*4+s))
    F.append((3, 2, 1, 0)); F.append((n*4, n*4+1, n*4+2, n*4+3)); mb.add(V, F, mname, smooth=False)
def ph_of(a, d):
    """revolve angle (axW frame) of direction d around axis a"""
    a_, b_, c_ = _frame_from(Vector(a)); return math.atan2(Vector(d).dot(c_), Vector(d).dot(b_))
def plate_holes(mb, pts2d, holes, to3, t, mname, nrm_hint):
    """flat plate with holes: pts2d / holes (lists of 2-D loops), to3(u, v, w) -> world (w = thickness offset)"""
    loops = [pts2d]+holes; flat = [Vector((u, v, 0)) for L in loops for (u, v) in L]
    tris = tessellate_polygon([[Vector((u, v, 0)) for (u, v) in L] for L in loops])
    n = len(flat); V = [tuple(to3(p.x, p.y, 0.0)) for p in flat]+[tuple(to3(p.x, p.y, -t)) for p in flat]; F = []
    for (a, b, c) in tris:
        nn = (Vector(V[b])-Vector(V[a])).cross(Vector(V[c])-Vector(V[a]))
        if nn.dot(nrm_hint) < 0: a, c = c, a
        F.append((a, b, c)); F.append((n+c, n+b, n+a))
    off = 0
    for L in loops:
        m = len(L)
        for i in range(m):
            a = off+i; b = off+(i+1) % m; F.append((a, b, n+b, n+a))
        off += m
    mb.add(V, F, mname, smooth=False)
def circle2d(c, r, n=24): return [(c[0]+r*math.cos(2*math.pi*k/n), c[1]+r*math.sin(2*math.pi*k/n)) for k in range(n)]
def notch_pts(sh, n_arc=10, n_notch=28):
    """rounded rectangle (a0..a1 x -hw..hw, corner r) with a semicircular skin tongue (centre (na, 0), radius nr) cut back
       into it from the a0 edge; CCW in (a, b)"""
    a0, a1, hw, r, na, nr = sh['a0'], sh['a1'], sh['hw'], max(sh['r'], 1e-4), sh['na'], sh['nr']
    def arc(ca, cb, t0, t1, m): return [(ca+r*math.cos(math.radians(t0+(t1-t0)*k/m)), cb+r*math.sin(math.radians(t0+(t1-t0)*k/m))) for k in range(m+1)]
    P = arc(a1-r, hw-r, 0, 90, n_arc)+arc(a0+r, hw-r, 90, 180, n_arc)
    if nr > a0-na:
        bi = math.sqrt(nr*nr-(a0-na)**2); ti = math.atan2(bi, a0-na)
        P += [(na+nr*math.cos(ti-2*ti*k/n_notch), nr*math.sin(ti-2*ti*k/n_notch)) for k in range(n_notch+1)]
    P += arc(a0+r, -hw+r, 180, 270, n_arc)+arc(a1-r, -hw+r, 270, 360, n_arc)[:-1]
    return P
def shp(sh, n=64): return notch_pts(sh) if sh.get('kind') == 'notch' else shape_pts(sh, n)
def inset_any(sh, d):
    if sh.get('kind') == 'notch':
        s_ = dict(sh); s_['a0'] = sh['a0']+d; s_['a1'] = sh['a1']-d; s_['hw'] = sh['hw']-d; s_['r'] = max(sh['r']-d, 0.0); s_['nr'] = sh['nr']+d
        return s_
    return shape_inset(sh, d)

# ------------------------------------------------------------------ skin-following solids
def band(mb, view, sh, d0, d1, z0, z1, mname, M=240, skip=None, step=0.008):
    """ring between the outline inset by d0 (outer edge) and d1 (inner edge), z0..z1 below the skin; sampled every `step`
       across its width too (a wide flat strip would poke through concave skin, e.g. the fairing/fuselage fillet);
       skip(a, b) -> True removes that part of the ring (open ends are capped)"""
    K = max(1, int(math.ceil((d1-d0)/step))); ds = [d0+(d1-d0)*k/K for k in range(K+1)]
    L = [resample_n(shp(inset_any(sh, d)), M) for d in ds]
    Hh = [[hit(view, a, b) for (a, b) in Lk] for Lk in L]
    rows = [[P-N*z0 for (P, N) in Hk] for Hk in Hh]+[[P-N*z1 for (P, N) in Hk] for Hk in reversed(Hh)]
    R = len(rows); V = [tuple(p) for r in rows for p in r]; F = []
    keep = [not (skip and skip(*L[0][i])) for i in range(M)]
    for i in range(M):
        j = (i+1) % M
        if not (keep[i] and keep[j]): continue
        for a in range(R):
            b = (a+1) % R; F.append((a*M+i, a*M+j, b*M+j, b*M+i))
    if not all(keep):
        for i in range(M):
            if keep[i] and not keep[(i-1) % M]: F.append(tuple(a*M+i for a in reversed(range(R))))
            if keep[i] and not keep[(i+1) % M]: F.append(tuple(a*M+i for a in range(R)))
    mb.add(V, F, mname, smooth=False)
def _seg_dist(P, A, B):
    """distance from points P (n,2) to the closed polyline with vertices A (m,2) -> (n,)"""
    Bn = np.roll(A, -1, 0); D = Bn-A; L2 = np.maximum((D*D).sum(1), 1e-18)
    t = np.clip(((P[:, None, :]-A[None])*D[None]).sum(2)/L2[None], 0.0, 1.0)
    Q = A[None]+t[..., None]*D[None]; return np.sqrt(((P[:, None, :]-Q)**2).sum(2)).min(1)
def hole3d(view, a, b, r, n=24):
    """2-D loop (drawing coordinates) of a circle of radius r drawn ON the skin round the point (a, b)"""
    P, N = smooth_hit(view, a, b); x, y, z = frame_at(P, N)
    return [to2d(view, P+r*(math.cos(2*math.pi*k/n)*x+math.sin(2*math.pi*k/n)*y)) for k in range(n)]
def shell(mb, view, sh, z_out, z_in, m_out, m_in, m_edge, step=0.008, center=None, rings=None, holes=(), grid=0.012):
    """skin-following panel (door): outer face z_out below the skin, inner face z_in below.  v1.1: even constrained-Delaunay
       triangulation (boundary every `step`, interior grid `grid`) instead of the polar fan; holes = [dict(loop=[(a, b)..],
       kind='through'|'recess', depth=.., m=..)] - 'through' cuts both skins (tube wall), 'recess' dents the outer skin only
       (wall down to a floor `depth` below the skin)."""
    B = resample(shp(sh), step); m = len(B)
    ca, cb = center if center else (sum(p[0] for p in B)/len(B), sum(p[1] for p in B)/len(B))
    pts = list(B); E = [(i, (i+1) % m) for i in range(m)]; HL = []
    for H in holes:
        L = resample(H['loop'], min(step, 0.004)) if len(H['loop']) < 12 else list(H['loop'])
        k0 = len(pts); pts += L; E += [(k0+i, k0+(i+1) % len(L)) for i in range(len(L))]; HL.append((k0, len(L), H, L))
    Ab = np.array(B); A0, A1 = Ab.min(0), Ab.max(0)
    ga = np.arange(A0[0]+grid/2, A1[0], grid); gb = np.arange(A0[1]+grid/2, A1[1], grid)
    G = np.array([(a, b) for a in ga for b in gb])
    keep = np.array([inside2d(tuple(p), B) for p in G], bool) if len(G) else np.zeros(0, bool)
    G = G[keep]
    if len(G): G = G[_seg_dist(G, Ab, Ab) > 0.5*grid]
    for (k0, n_, H, L) in HL:
        if not len(G): break
        La = np.array(L); G = G[_seg_dist(G, La, La) > 0.5*grid]
        if H.get('kind', 'through') == 'through':
            G = G[np.array([not inside2d(tuple(p), L) for p in G], bool)] if len(G) else G
    pts += [tuple(p) for p in G]
    vo, eo, fo, ov, oe, of = delaunay_2d_cdt([Vector(p) for p in pts], E, [], 0, 1e-9)
    o2 = {}
    for oi, lst in enumerate(ov):
        for k in lst: o2[k] = oi
    H3 = [hit(view, p.x, p.y) for p in vo]
    nv = len(vo); V = [tuple(P-N*z_out) for (P, N) in H3]+[tuple(P-N*z_in) for (P, N) in H3]
    F = []; MM = []
    def orient(f, ref):
        p0, p1, p2 = (Vector(V[i]) for i in f[:3]); n = (p1-p0).cross(p2-p0)
        return f if n.dot(ref) >= 0 else tuple(reversed(f))
    def where(c):
        if not inside2d(c, B): return None
        for (k0, n_, H, L) in HL:
            if inside2d(c, L): return H
        return 'skin'
    rec = {}
    for f in fo:
        c = (sum(vo[i].x for i in f)/3.0, sum(vo[i].y for i in f)/3.0); w = where(c)
        if w is None: continue
        Nf = sum((H3[i][1] for i in f), Vector((0, 0, 0)))
        if w == 'skin':
            F.append(orient(tuple(f), Nf)); MM.append(m_out)
            F.append(orient(tuple(nv+i for i in f), -Nf)); MM.append(m_in)
        elif w.get('kind', 'through') == 'recess':
            F.append(orient(tuple(nv+i for i in f), -Nf)); MM.append(m_in)
            rec.setdefault(id(w), (w, []))[1].append((f, Nf))
    def wall(loop_out, loop_in, mname, inward_to=None):
        P2 = [Vector(V[i]) for i in loop_out]; C = sum(P2, Vector((0, 0, 0)))/len(P2)
        for i in range(len(loop_out)):
            j = (i+1) % len(loop_out)
            f = (loop_out[i], loop_in[i], loop_in[j], loop_out[j]); mid = (Vector(V[loop_out[i]])+Vector(V[loop_out[j]]))*0.5
            ref = (mid-C) if inward_to is None else (C-mid)
            F.append(orient(f, ref)); MM.append(mname)
    bo = [o2[i] for i in range(m)]
    wall(bo, [nv+i for i in bo], m_edge)
    for (k0, n_, H, L) in HL:
        lo = [o2[k0+i] for i in range(n_)]
        if H.get('kind', 'through') == 'through':
            wall(lo, [nv+i for i in lo], H.get('m', m_edge), inward_to=True)
        else:
            d = H.get('depth', 0.0022); base = len(V); idx = {}
            for i in lo:
                P, N = H3[i]; idx[i] = len(V); V.append(tuple(P-N*d))
            wall(lo, [idx[i] for i in lo], H.get('m', m_edge), inward_to=True)
            for (f, Nf) in rec.get(id(H), (H, []))[1]:
                ff = []
                for i in f:
                    if i not in idx:
                        P, N = H3[i]; idx[i] = len(V); V.append(tuple(P-N*d))
                    ff.append(idx[i])
                F.append(orient(tuple(ff), Nf)); MM.append(H.get('m', m_edge))
    mb.add(V, F, MM, smooth=True)
    return (ca, cb)
def prism_cut(name, view, sh, e0, e1):
    B = resample(shp(sh), 0.010); n = len(B)
    P3 = (lambda a, b, e: (e, a, b)) if view in ('L', 'R') else (lambda a, b, e: (b, a, e))
    V = [P3(a, b, e0) for (a, b) in B]+[P3(a, b, e1) for (a, b) in B]
    F = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]; F.append(tuple(reversed(range(n)))); F.append(tuple(range(n, 2*n)))
    o = MB().add(V, F, 'M_Cutter', smooth=False).build(name, C_CUTB, sharp=0)
    o.display_type = 'WIRE'; o.hide_render = True; return o
def hinge_matrix(Pa, Pb, C_door, N_door):
    """origin mid-hinge; local X along the hinge so that +rotation moves the door centroid outward"""
    H = (Pa+Pb)/2; ex = (Pb-Pa).normalized()
    if ex.cross(C_door-H).dot(N_door) < 0: ex = -ex
    ez = (N_door-ex*N_door.dot(ex)).normalized(); ey = ez.cross(ex)
    M = Matrix((ex, ey, ez)).transposed().to_4x4(); M.translation = H; return M
LATCH_MATS = {'bezel': 'M_LatchBezel', 'button': 'M_LatchButton', 'dimple': 'M_Dark'}
def skin_normals(ob, view, mats, du=0.02):
    """custom split normals on the smooth faces of the listed materials = local skin normal (finite differences over
       +-du of the projected base skin) - removes the shading 'X' of the polar panel triangulation"""
    me = ob.data; M = ob.matrix_world; Ri = M.to_3x3().inverted(); names = [m.name if m else '' for m in me.materials]
    cache = {}; cn = [(0.0, 0.0, 0.0)]*len(me.loops); n_set = 0
    for p in me.polygons:
        if not p.use_smooth or names[p.material_index] not in mats: continue
        fn = p.normal
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            if vi not in cache:
                a, b = to2d(view, M @ me.vertices[vi].co)
                h = [SK.proj(view, a+da, b+db) for (da, db) in ((du, 0), (-du, 0), (0, du), (0, -du))]
                if any(x is None for x in h): cache[vi] = None
                else:
                    N = (h[0][0]-h[1][0]).cross(h[2][0]-h[3][0]).normalized()
                    if N.dot(h[0][1]) < 0: N = -N
                    cache[vi] = (Ri @ N).normalized()
            N = cache[vi]
            if N is None: continue
            if N.dot(fn) < 0: N = -N
            if abs(N.dot(fn)) < 0.6: continue
            cn[li] = tuple(N); n_set += 1
    me.normals_split_custom_set(cn); return n_set
def smooth_hit(view, a, b, du=0.015):
    """skin point + normal from finite differences (the facet normal of the hit can tilt a small flat part)"""
    P, N0 = hit(view, a, b); h = [hit(view, a+da, b+db)[0] for (da, db) in ((du, 0), (-du, 0), (0, du), (0, -du))]
    N = (h[0]-h[1]).cross(h[2]-h[3]).normalized(); return P, (N if N.dot(N0) > 0 else -N)
def pushbutton(mb, view, a, b, z_surf=0.0002, od=0.026, bd=0.018, housing=True, skin_t=0.003):
    P, N = smooth_hit(view, a, b); P = P-N*z_surf
    # faces sit just proud of the panel (bezel +0.7 mm, button +0.3 mm): the panel surface is not cut under the button
    for V, F, role in pushbutton_parts(P, N, Vector((0, 1, 0)), od=od, bd=bd, depth=skin_t+0.002, top_h=0.0007, recess=0.0004):
        mb.add(V, F, LATCH_MATS[role], smooth=False)
    if housing:                                    # latch body on the inner face (Fig. 2 service panel: silver housings)
        x, y, z = frame_at(P, N); box(mb, P-N*(skin_t+0.009), (0.024, 0.016, 0.0085), (x, y, z), 'M_LatchBezel', r=0.003)
    return P, N

# ------------------------------------------------------------------ bay cavity (liner) from the real fairing surface
def fair_section(y, sx, web_bl):
    """outer fairing surface in the section at STA y, from the fuselage junction (top) round to |BL| = web_bl"""
    C = Vector((0.0, y, 1.70)); pts = []; th = 40.0
    while th < 179.5:
        t = math.radians(th); d = Vector((sx*math.sin(t), 0.0, math.cos(t)))
        h = SK.ray(C+d*3.0, -d)
        ok = h is not None and math.hypot(h[0].x, h[0].z-2.5) >= 1.17
        if ok:
            p = h[0]
            if abs(p.x) <= web_bl:
                if pts:
                    q = pts[-1]; f = (abs(q[0])-web_bl)/max(abs(q[0])-abs(p.x), 1e-9); pts.append((sx*web_bl, q[1]+f*(p.z-q[1])))
                break
            pts.append((p.x, p.z))
        elif pts: break
        th += 0.4
    if len(pts) < 10: raise RuntimeError("fair_section failed at %.3f" % y)
    return pts
def inward_normals(P, Q):
    Ns = []
    for k in range(len(P)):
        a = P[max(k-1, 0)]; b = P[min(k+1, len(P)-1)]; tx, tz = b[0]-a[0], b[1]-a[1]; L = math.hypot(tx, tz) or 1.0
        nx, nz = -tz/L, tx/L
        if nx*(Q[0]-P[k][0])+nz*(Q[1]-P[k][1]) < 0: nx, nz = -nx, -nz
        Ns.append((nx, nz))
    return Ns
def bay_loop(y, sx, web_bl, r_tube, Nf=60, Nw=4, Na=18, inset=0.005):
    Fp = resample_open(fair_section(y, sx, web_bl), Nf); Q = (sx*0.80, 1.55)
    Fo = [(p[0]+n[0]*inset, p[1]+n[1]*inset) for p, n in zip(Fp, inward_normals(Fp, Q))]
    xw = abs(Fo[-1][0]); zt = 2.5-math.sqrt(r_tube**2-xw**2)
    W = [(sx*xw, Fo[-1][1]+(zt-Fo[-1][1])*k/Nw) for k in range(1, Nw+1)]
    a0 = math.asin(xw/r_tube); a1 = math.atan2(abs(Fo[0][0]), 2.5-Fo[0][1])
    A = [(sx*r_tube*math.sin(a0+(a1-a0)*k/Na), 2.5-r_tube*math.cos(a0+(a1-a0)*k/Na)) for k in range(1, Na)]
    return Fo+W+A, Nf
def liner(name, y0, y1, sx, web_bl, r_tube, holes, step=0.02, loop_fn=None, inside=None):
    ny = max(2, int(math.ceil((y1-y0)/step))); ys = [y0+(y1-y0)*j/ny for j in range(ny+1)]
    loops = [loop_fn(y) if loop_fn else bay_loop(y, sx, web_bl, r_tube) for y in ys]; Nf = loops[0][1]; M = len(loops[0][0])
    V = []
    for j, (L, _) in enumerate(loops): V += [(x, ys[j], z) for (x, z) in L]
    def quad(j, k): k2 = (k+1) % M; return (j*M+k, j*M+k2, (j+1)*M+k2, (j+1)*M+k)
    q = quad(0, Nf//2); a, b, d = Vector(V[q[0]]), Vector(V[q[1]]), Vector(V[q[3]])
    Qi = Vector((inside[0], ys[0], inside[1])) if inside else Vector((sx*0.80, ys[0], 1.55))
    flip = (b-a).cross(d-a).dot(Qi-a) < 0
    F = []; MM = []; removed = 0
    for j in range(ny):
        for k in range(M):
            f = quad(j, k); seg_f = k < Nf-1
            if seg_f and holes:
                c = sum((Vector(V[i]) for i in f), Vector())/4
                if any(inside2d(to2d(vw, c), poly) for (vw, poly) in holes): removed += 1; continue
            F.append(f[::-1] if flip else f); MM.append('M_BayBeige' if seg_f else 'M_BayWhite')
    for j, sgn in ((0, 1), (ny, -1)):
        L = loops[j][0]; tris = tessellate_polygon([[Vector((x, z, 0)) for (x, z) in L]])
        for t in tris:
            a_, b_, c_ = (j*M+t[0], j*M+t[1], j*M+t[2])
            nn = (Vector(V[b_])-Vector(V[a_])).cross(Vector(V[c_])-Vector(V[a_]))
            F.append((a_, b_, c_) if nn.y*sgn > 0 else (a_, c_, b_)); MM.append('M_BayWhite')
    o = MB().add(V, F, MM, smooth=False).build(name, C_BAY, recalc=False, sharp=30); made.append(o.name)
    checks[name+'_faces_removed'] = removed
    return o
def frame_channel(mb, y, sx, web_bl, w=0.036, depth=0.070, a=0.009, t=0.003, wi=0.024, seal=True, N=90, trim=4):
    P = resample_open(fair_section(y, sx, web_bl), N)[trim:]; Ns = inward_normals(P, (sx*0.80, 1.55))
    prof = [(-w/2, a), (w/2, a), (w/2, a+t), (t/2, a+t), (t/2, a+depth-t), (wi/2, a+depth-t), (wi/2, a+depth),
            (-wi/2, a+depth), (-wi/2, a+depth-t), (-t/2, a+depth-t), (-t/2, a+t), (-w/2, a+t)]
    def sweep_prof(prof, mname):
        m = len(prof); V = []; F = []
        for p, n in zip(P, Ns):
            V += [(p[0]+n[0]*dn, y+dy, p[1]+n[1]*dn) for (dy, dn) in prof]
        for k in range(len(P)-1):
            F += [(k*m+i, k*m+(i+1) % m, (k+1)*m+(i+1) % m, (k+1)*m+i) for i in range(m)]
        tris = tessellate_polygon([[Vector((dy, dn, 0)) for (dy, dn) in prof]])
        last = (len(P)-1)*m
        for tr in tris: F.append(tuple(tr)); F.append(tuple(last+i for i in reversed(tr)))
        mb.add(V, F, mname, smooth=False)
    sweep_prof(prof, 'M_BayWhite')
    if seal: sweep_prof([(-0.004, 0.0046), (0.004, 0.0046), (0.004, a+0.0005), (-0.004, a+0.0005)], 'M_Seal')
    return P, Ns

# ------------------------------------------------------------------ gauges
def gauge(name, C, nz, up, kind, mb_body, props, value, dial_d, bezel_d, depth):
    """static case + bezel into mb_body; returns (dial, needle) objects"""
    z = nz.normalized(); y = (up-z*up.dot(z)).normalized(); x = y.cross(z)
    Mf = Matrix((x, y, z)).transposed().to_4x4(); Mf.translation = C
    Rb = bezel_d/2; Rd = dial_d/2
    cyl(mb_body, C-z*depth, C-z*0.003, Rb-0.002, 'M_GaugeCase', n=32)
    mb_body.add(*_annulus_solid(C, x, y, z, Rb, Rd+0.0004, 0.002, -0.0035, 40), 'M_GaugeBezel', smooth=True)
    md = MB(); md.add(*_disc_solid(C, x, y, z, Rd+0.0006, -0.0025, -0.0040, 48), 'M_GaugeFace', smooth=False)
    G = props
    def ang(v): return G['deg_min']+(v-G['vmin'])/(G['vmax']-G['vmin'])*(G['deg_max']-G['deg_min'])
    def tick(v, r0, r1, wdt, mname, h=0.0002):
        th = math.radians(ang(v)); d = math.sin(th)*x+math.cos(th)*y; pp = math.cos(th)*x-math.sin(th)*y
        md.add(*rbox(C-z*(0.0025-h/2)+d*(Rd*(r0+r1)/2), (wdt/2, Rd*(r1-r0)/2, h/2), axes=(pp, d, z), r=0.0001, seg=1), mname, smooth=False)
    if kind == 'hyd':                              # white arc band with black ticks (Fig. 15 close-up)
        a0, a1 = math.radians(G['deg_min']-4), math.radians(G['deg_max']+4); n = 24; V = []; F = []
        for k in range(n+1):
            th = a0+(a1-a0)*k/n; d = math.sin(th)*x+math.cos(th)*y
            for (r, hh) in ((0.95, -0.0023), (0.60, -0.0023), (0.60, -0.0026), (0.95, -0.0026)): V.append(tuple(C+z*hh+d*Rd*r))
        for k in range(n):
            for s in range(4): s2 = (s+1) % 4; F.append((k*4+s, k*4+s2, (k+1)*4+s2, (k+1)*4+s))
        F.append((3, 2, 1, 0)); F.append((n*4, n*4+1, n*4+2, n*4+3)); md.add(V, F, 'M_GaugeScale', smooth=False)
        v = G['vmin']
        while v <= G['vmax']+1e-6:
            major = abs(v-round(v)) < 1e-6; tick(v, 0.70 if major else 0.80, 0.95, 0.0008 if major else 0.0005, 'M_GaugeMark', h=0.0004)
            v += 0.5
    else:                                          # O2: white ticks on a black face (Fig. 3 close-up)
        v = G['vmin']
        while v <= G['vmax']+1e-6:
            major = abs(v/500.0-round(v/500.0)) < 1e-6; tick(v, 0.70 if major else 0.82, 0.95, 0.0009 if major else 0.0005, 'M_GaugeScale')
            v += 125.0
    dial = md.build(name+"_Dial", C_BAY, frame=Mf, sharp=30)
    me = dial.data; uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (0.5+co.x/dial_d, 0.5+co.y/dial_d)
    mn = MB(); L1 = Rd*0.86; L0 = -Rd*0.22; w0, w1 = Rd*0.07, Rd*0.025; z0, z1 = -0.0021, -0.0015
    V = [tuple(C+z*zz+x*xx+y*yy) for zz in (z0, z1) for (xx, yy) in ((-w0, L0), (w0, L0), (w1, L1), (-w1, L1))]
    mn.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'M_GaugeNeedle', smooth=False)
    cyl(mn, C-z*0.0022, C-z*0.0010, Rd*0.11, 'M_GaugeNeedle', n=16, smooth=False)
    ndl = mn.build(name+"_Needle", C_BAY, frame=Mf, sharp=30)
    ndl.parent = dial; ndl.matrix_parent_inverse = Matrix.Identity(4); ndl.matrix_basis = Matrix.Identity(4)
    ndl.rotation_mode = 'XYZ'; ndl.rotation_euler = (0.0, 0.0, -math.radians(ang(value)))
    gl = MB(); gl.add(*_disc_solid(C, x, y, z, Rd+0.0006, -0.0004, -0.0008, 40), 'M_GaugeGlass', smooth=False)
    gls = gl.build(name+"_Glass", C_BAY, frame=Mf, sharp=0); gls.parent = dial
    gls.matrix_parent_inverse = Matrix.Identity(4); gls.matrix_basis = Matrix.Identity(4)
    for k, v in (('units', G['units']), ('vmin', G['vmin']), ('vmax', G['vmax']),
                 ('rotz_deg_at_vmin', -G['deg_min']), ('rotz_deg_at_vmax', -G['deg_max'])):
        ndl[k] = v
    ndl["anim"] = "rotate about local Z: rot_z = rotz_deg_at_vmin + (v-vmin)/(vmax-vmin)*(rotz_deg_at_vmax-rotz_deg_at_vmin)"
    ndl["preview_value"] = value
    made.extend([dial.name, ndl.name, gls.name]); return dial, ndl

# =================================================================================================== HYDRAULIC BAYS
WORLD_AX = (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
def strip4(mb, rows, mname):
    """open sweep of a 4-point section (rows[k] = [p0, p1, p2, p3]) with end caps"""
    n = len(rows); V = [tuple(p) for r in rows for p in r]; F = []
    for k in range(n-1):
        for s in range(4): s2 = (s+1) % 4; F.append((k*4+s, k*4+s2, (k+1)*4+s2, (k+1)*4+s))
    F.append((3, 2, 1, 0)); F.append(((n-1)*4, (n-1)*4+1, (n-1)*4+2, (n-1)*4+3)); mb.add(V, F, mname, smooth=False)
def tray(mb, sx, z, x0, x1, y0, y1, t=0.004, mname='M_BayWhite'):
    box(mb, Vector((sx*(x0+x1)/2, (y0+y1)/2, z-t/2)), ((x1-x0)/2, (y1-y0)/2, t/2), WORLD_AX, mname, r=0.0015)
def motor_pump(mb, sx, Dm, tray_z, name_tag):
    """horizontal (athwartships) motor-pump: motor x0..x1, pump head x1..head_x1 (|BL|), on a tray"""
    ax = Vector((sx, 0, 0)); p0 = Vector((sx*Dm['x0'], Dm['y'], Dm['z'])); Lm = Dm['x1']-Dm['x0']; rm = Dm['d']/2
    rev(mb, [(0.0, rm-0.016), (0.004, rm-0.006), (0.012, rm), (Lm-0.008, rm), (Lm, rm-0.006)], p0, ax, 'M_MotorGrey', n=36)
    nf = max(3, int((Lm-0.07)/0.028))
    for k in range(nf): ringband(mb, p0, ax, 0.035+k*0.028, 0.043+k*0.028, rm-0.002, rm+0.004, 'M_MotorGrey', n=36)
    ph0 = p0+ax*Lm; Lh = Dm['head_x1']-Dm['x1']; rh = Dm['head_d']/2
    rev(mb, [(0.0, rh+0.010), (0.010, rh+0.010), (0.010, rh), (Lh-0.006, rh), (Lh, rh-0.008)], ph0, ax, 'M_PumpGrey', n=32)
    for k in range(6):                                    # head flange bolts
        t = 2*math.pi*(k+0.5)/6; d = Vector((0, math.cos(t), math.sin(t)))
        hexc(mb, ph0+d*(rh+0.005)+ax*0.010, ph0+d*(rh+0.005)+ax*0.016, 0.0045, 'M_LatchBezel')
    top = ph0+ax*(Lh*0.55)+Vector((0, 0, rh-0.004))
    cyl(mb, top, top+Vector((0, 0, 0.026)), 0.012, 'M_PumpGrey')          # suction port (up, to the reservoir)
    hexc(mb, top+Vector((0, 0, 0.018)), top+Vector((0, 0, 0.034)), 0.013, 'M_Brass')
    side = ph0+ax*(Lh*0.55)+Vector((0, 0.0, 0))
    cyl(mb, side+Vector((0, rh-0.004, 0)), side+Vector((0, rh+0.022, 0)), 0.010, 'M_PumpGrey')   # pressure port (aft)
    box(mb, p0+ax*(Lm*0.45)+Vector((0, 0, rm+0.016)), (0.034, 0.030, 0.018), WORLD_AX, 'M_MotorGrey', r=0.004)  # terminal box
    cyl(mb, p0+ax*(Lm*0.45)+Vector((0, -0.030, rm+0.016)), p0+ax*(Lm*0.45)+Vector((0, -0.050, rm+0.016)), 0.009, 'M_HoseBlack')
    for xx in (0.05, Lm-0.05):                            # feet down to the tray
        fz0 = Dm['z']-rm+0.004; box(mb, p0+ax*xx+Vector((0, 0, (fz0+tray_z)/2)), (0.010, 0.045, (fz0-tray_z)/2), WORLD_AX, 'M_PumpGrey', r=0.002)
    return p0, ax, ph0, top+Vector((0, 0, 0.034)), side+Vector((0, rh+0.022, 0))
def build_hyd(S):
    sx = 1 if S == 'A' else -1; vw = 'L' if S == 'A' else 'R'; sd = 'L' if S == 'A' else 'R'
    sh = BG['HYD_OUTLINE']; HB = BG['HYD_BAY']; HD = BG['HYD_DOOR']; pre = "BAY_Hyd%s_" % S
    P = lambda x, y, z: Vector((sx*x, y, z))
    prism_cut("CUT_Hyd%s" % S, vw, sh, *((0.75, 1.80) if sx > 0 else (-1.80, -0.75)))
    liner(pre+"Liner", HB['y0'], HB['y1'], sx, HB['web_bl'], HB['r_tube'], [(vw, shape_pts(shape_inset(sh, -0.010), 64))])
    mj = MB()                                            # jamb: skin-edge wall + landing the door rests on
    band(mj, vw, sh, -0.0008, 0.0, 0.0, HD['skin_t'], 'M_BayJamb')
    band(mj, vw, sh, -0.025, 0.018, HD['skin_t'], HD['skin_t']+0.0045, 'M_BayJamb')
    o = mj.build(pre+"Jamb", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = "Door jamb: skin edge + 18 mm landing (tan, photos Figs. 3/14) the flush door rests on"
    # ---------------------------------------------------------------- structure: divider frame, shelf, gusset, brackets
    ms = MB()
    frame_channel(ms, HB['divider'], sx, HB['web_bl'], w=HB['div_w'], depth=HB['div_depth'])
    SH = BG['SHELF']; zt = SH['z']; R = BG['RES']
    x_in = math.sqrt(1.2**2-(2.5-zt)**2)+0.006
    ys = [SH['y0']+(SH['y1']-SH['y0'])*k/12 for k in range(13)]
    xo = [abs(hit(vw, yy, zt)[0].x)-0.040 for yy in ys]
    outline = [(SH['y0'], x_in), (SH['y1'], x_in)]+[(yy, xx) for yy, xx in reversed(list(zip(ys, xo)))]
    holes = [circle2d((R['c'][1], R['c'][0]), R['d']/2+0.004, 40),
             [(11.51+0.045*math.cos(t), 1.225+0.014*math.sin(t)) for t in [2*math.pi*k/24 for k in range(24)]]]
    plate_holes(ms, outline, holes, lambda u, v, w: Vector((sx*v, u, zt+w)), SH['t'], 'M_BayWhite', Vector((0, 0, 1)))
    strip4(ms, [[P(xx, yy, zt-SH['t']), P(xx, yy, zt-SH['t']-SH['lip']), P(xx-0.003, yy, zt-SH['t']-SH['lip']), P(xx-0.003, yy, zt-SH['t'])]
                for yy, xx in zip(ys, xo)], 'M_BayWhite')                      # turned-down outboard lip
    plate_holes(ms, [(x_in, zt-SH['t']), (1.24, zt-SH['t']), (x_in+0.03, zt-0.17)], [],
                lambda u, v, w: Vector((sx*u, SH['y0']+0.007+w, v)), 0.003, 'M_BayWhite', Vector((0, 1, 0)))   # gusset (Fig. 3)
    ST = BG['STRUT']; low = P(ST['low'][0], ST['y'], ST['low'][1])
    box(ms, P(ST['low'][0], (ST['y']+HB['y1'])/2+0.005, ST['low'][1]), (0.014, (HB['y1']-ST['y'])/2+0.004, 0.014), WORLD_AX, 'M_BayWhite')
    o = ms.build(pre+"Structure", C_BAY, sharp=35); made.append(o.name)
    o["detail"] = ("Divider frame (Fr 27, door seal against it), equipment shelf through which the reservoir passes, gusset, strut bracket "
                   "- TMJ Hydraulic Figs. 3/14/16 (positions from the photos, sizes ESTIMATED)")
    # ---------------------------------------------------------------- main reservoir + level inspection eye
    mr = MB(); rc = P(R['c'][0], R['c'][1], R['z0']); UP = Vector((0, 0, 1)); H = R['z1']-R['z0']; r = R['d']/2; rf = R['flange_d']/2; ft = R['flange_t']
    rev(mr, [(0.0, r-0.012), (0.004, r-0.004), (0.012, r), (H-ft, r), (H-ft, rf), (H, rf), (H, rf-0.012), (H+0.008, rf-0.022)], rc, UP, 'M_ResWhite', n=48)
    for k in range(10):
        t = 2*math.pi*(k+0.5)/10; q = rc+Vector((math.cos(t), math.sin(t), 0))*(rf-0.007)+UP*H
        hexc(mr, q, q+UP*0.006, 0.0045, 'M_LatchBezel')
    ringband(mr, rc, UP, zt-0.085-R['z0'], zt-0.060-R['z0'], r-0.001, r+0.003, 'M_LatchBezel', n=48)   # mounting band (below the shelf)
    inb = Vector((-sx, 0, 0)); fwd = Vector((0, -1, 0))
    for dy in (-0.03, 0.03):
        q = rc+inb*(r+0.012)+Vector((0, dy, zt-0.0725-R['z0']))
        box(mr, q, (0.014, 0.006, 0.0125), WORLD_AX, 'M_LatchBezel', r=0.002)
    lid = rc+UP*(H+0.008)
    def top_fit(dx, dy, rr, hh, mname, hexed=True):
        q = lid+inb*dx+fwd*dy
        (hexc if hexed else cyl)(mr, q-UP*0.004, q+UP*hh, rr, mname); return q+UP*hh
    f_fill = top_fit(0.020, -0.020, 0.024, 0.014, 'M_Brass'); cyl(mr, f_fill, f_fill+UP*0.016, 0.020, 'M_Brass', n=24)  # filler cap
    f_vac = top_fit(-0.040, 0.030, 0.016, 0.044, 'M_Brass', hexed=False)                          # vacuum brake relief valve
    f_fus = top_fit(0.052, 0.035, 0.010, 0.028, 'M_FittingGreen')                                 # fuselage return
    f_vent = top_fit(0.0, 0.058, 0.009, 0.026, 'M_FittingGreen')                                  # filter and vent outlet
    f_wing = top_fit(0.050, -0.048, 0.010, 0.030, 'M_FittingGreen')                               # wing return
    hose(mr, [f_fus, f_fus+UP*0.06, P(1.06, 11.50, 1.845), P(1.07, 11.44, 1.865), P(1.075, 11.30, 1.864), P(1.075, 11.141, 1.862)], 0.0075, 'M_HoseWhite')
    hose(mr, [f_vent, f_vent+UP*0.05, P(1.09, 11.48, 1.82), P(1.085, 11.40, 1.84), P(1.085, 11.30, 1.84), P(1.085, 11.141, 1.84)], 0.0065, 'M_HoseWhite')
    hose(mr, [f_wing, f_wing+UP*0.06, P(1.03, 11.70, 1.86), P(1.04, 11.80, 1.875), P(1.045, 11.855, 1.875)], 0.0075, 'M_HoseWhite')
    d_eye = Vector((sx*0.98, -0.20, 0)).normalized(); E = rc+UP*(R['eye_z']-R['z0'])+d_eye*r
    ph_e = ph_of(UP, d_eye); xr = UP.cross(d_eye); ph_p = ph_of(UP, (d_eye+xr*0.42).normalized())
    zE = R['eye_z']-R['z0']
    cyl_patch(mr, rc, UP, zE-0.016, zE+0.016, ph_p-0.19, ph_p+0.19, r-0.001, r+0.0008, 'M_Placard')          # FULL / ADD placard
    for zz in (zE+R['eye_r'], zE-R['eye_r']):                                                               # FULL / ADD marks
        cyl_patch(mr, rc, UP, zz-0.0007, zz+0.0007, ph_p-0.15, ph_p-0.02, r, r+0.0012, 'M_PlacardBlack', n=4)
    cyl_patch(mr, rc, UP, zE-0.075, zE-0.024, ph_p-0.30, ph_p+0.30, r-0.001, r+0.0008, 'M_PlacardBlack')    # Dornier data plate
    o = mr.build(pre+"Reservoir", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = ("Main reservoir (TMJ Hydraulic Fig. 9 + photos Figs. 3/14/16): 6.8 L, normal content 5.6 L (FULL), low-level switch 2.4 L; "
                   "filler cap, vacuum brake relief valve, fuselage/wing returns, filter+vent outlet on the lid; D 0.17 x H 0.31 ESTIMATED")
    # eye: hex boss with a round window (own object, frame: Z out, Y up) + red fluid child scaled in local Y
    Mf = frame_m(E+d_eye*R['eye_boss'], xr, UP, d_eye); ex_, ey_, ez_ = xr.normalized(), UP, d_eye
    me = MB(); n = 24; Oe = E+d_eye*R['eye_boss']; zb = R['eye_boss']+0.006; af = R['eye_hex']
    def hexpt(t, z):
        rr = (af/2)/math.cos((t % (math.pi/3))-math.pi/6); return Oe+ez_*z+rr*(math.cos(t)*ex_+math.sin(t)*ey_)     # flat top (photo)
    def circ(rr, z, t): return Oe+ez_*z+rr*(math.cos(t)*ex_+math.sin(t)*ey_)
    ts = [2*math.pi*k/n for k in range(n)]
    rings = [[hexpt(t, 0.0) for t in ts], [circ(R['eye_r'], 0.0, t) for t in ts], [circ(R['eye_r'], -0.010, t) for t in ts], [hexpt(t, -zb) for t in ts]]
    V = [tuple(p) for rg in rings for p in rg]; F = []
    for a in range(4):
        b = (a+1) % 4; F += [(a*n+k, a*n+(k+1) % n, b*n+(k+1) % n, b*n+k) for k in range(n)]
    me.add(V, F, 'M_AccGrey', smooth=False)
    me.add(*_disc_solid(Oe, ex_, ey_, ez_, R['eye_r']+0.0003, -0.0098, -0.0110, n), 'M_EyeBack', smooth=False)
    eye = me.build(pre+"SightEye", C_BAY, frame=Mf, sharp=40); made.append(eye.name)
    eye["detail"] = "Fluid level inspection eye: 'FULL' = top of the glass, 'ADD' = bottom (TMJ Fig. 9); refill if below ADD"
    mfl = MB(); Mfl = Mf @ Matrix.Translation((0, -R['eye_r'], 0))
    V = [tuple(Mfl @ Vector((xx, yy, zz))) for zz in (-0.0075, -0.0065) for (xx, yy) in ((-0.012, 0.0), (0.012, 0.0), (0.012, 2*R['eye_r']), (-0.012, 2*R['eye_r']))]
    mfl.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'M_FluidRed', smooth=False)
    fl = mfl.build(pre+"SightFluid", C_BAY, frame=Mfl, sharp=0)
    fl.parent = eye; fl.matrix_parent_inverse = Matrix.Identity(4); fl.matrix_basis = Matrix.Translation((0, -R['eye_r'], 0))
    fl["anim"] = "scale local Y: 1.0 = FULL (fluid fills the glass), 0.0 = at/below ADD (glass empty)"; fl["level_full_scale"] = 1.0
    fl["level_add_scale"] = 0.0; fl["note"] = "map reservoir quantity to scale in MSFS (normal 5.6 L = FULL; ADD quantity not published)"
    mg = MB(); mg.add(*_disc_solid(Oe, ex_, ey_, ez_, R['eye_r']+0.0004, -0.0020, -0.0030, n), 'M_GaugeGlass', smooth=False)
    gl = mg.build(pre+"SightGlass", C_BAY, frame=Mf, sharp=0); gl.parent = eye; gl.matrix_parent_inverse = Matrix.Identity(4); gl.matrix_basis = Matrix.Identity(4)
    made.extend([fl.name, gl.name])
    # ---------------------------------------------------------------- pumps, damper, filter package, return connector, lines
    mp = MB(); A = BG['ACMP']
    tray(mp, sx, 1.165, 0.45, 1.05, A['y']-0.075, A['y']+0.075)
    p0, ax, ph0, suct, pres = motor_pump(mp, sx, A, 1.165, 'AC')
    hose(mp, [rc+Vector((0, 0.02, -0.012)), rc+Vector((0, 0.03, -0.045)), suct+Vector((0, 0, 0.012)), suct], 0.0085, 'M_HoseWhite')   # suction
    hexc(mp, rc+Vector((0, 0.02, 0.004)), rc+Vector((0, 0.02, -0.012)), 0.013, 'M_Brass')
    Dp = BG['DAMPER']; dc = P(Dp['c'][0], Dp['c'][1], Dp['z0']); Ld = Dp['z1']-Dp['z0']; rd = Dp['d']/2
    rev(mp, [(0.0, 0.012), (0.010, rd*0.85), (0.022, rd), (Ld-0.022, rd), (Ld-0.010, rd*0.85), (Ld, 0.012)], dc, UP, 'M_PumpGrey', n=28)
    ringband(mp, dc, UP, 0.05, 0.068, rd-0.001, rd+0.003, 'M_LatchBezel', n=28)
    box(mp, P(Dp['c'][0], (Dp['c'][1]+HB['y1'])/2+0.012, Dp['z0']+0.059), (0.010, (HB['y1']-Dp['c'][1])/2-0.012, 0.009), WORLD_AX, 'M_BayWhite')
    Fd = BG['FILTER']; fz = (Fd['z0']+Fd['z1'])/2; fc = P(Fd['c'][0], Fd['c'][1], fz)
    box(mp, fc, (Fd['hx'], Fd['hy'], (Fd['z1']-Fd['z0'])/2), WORLD_AX, 'M_PumpGrey', r=0.006)
    box(mp, P(Fd['c'][0], Fd['c'][1], (Fd['z1']+zt-SH['t'])/2), (0.015, 0.030, (zt-SH['t']-Fd['z1'])/2+0.002), WORLD_AX, 'M_BayWhite')
    for dy in (-0.025, 0.025):
        b0 = P(Fd['c'][0], Fd['c'][1]+dy, Fd['z0']+0.002)
        rev(mp, [(0.0, 0.0245), (0.008, 0.0230), (Fd['bowl_l']-0.014, 0.0225), (Fd['bowl_l'], 0.010)], b0, -UP, 'M_PumpGrey', n=24)
        cyl(mp, P(Fd['c'][0]+Fd['hx']-0.003, Fd['c'][1]+dy, Fd['z1']-0.018), P(Fd['c'][0]+Fd['hx']+0.008, Fd['c'][1]+dy, Fd['z1']-0.018), 0.0055, 'M_Red')
    rcn = P(*BG['RETURN_CONN']); box(mp, rcn, (0.020, 0.026, 0.017), WORLD_AX, 'M_PumpGrey', r=0.004)
    for dy in (-0.016, 0.0, 0.016): hexc(mp, rcn+inb*0.018+Vector((0, dy, 0)), rcn+inb*0.040+Vector((0, dy, 0)), 0.007, 'M_Brass')
    hose(mp, [pres, pres+Vector((0, 0.020, -0.01)), dc+Vector((0, -0.045, 0.0)), dc+Vector((0, -0.01, -0.006)), dc+Vector((0, 0, -0.002))], 0.0075, 'M_HoseBraid')
    hose(mp, [dc+UP*(Ld+0.004), dc+UP*(Ld+0.03)+Vector((0, 0.02, 0)), fc+Vector((0, -0.02, -(Fd['z1']-Fd['z0'])/2-0.004))], 0.0065, 'M_HoseBraid')
    for k, dy in enumerate((-0.014, 0.0, 0.014)):           # pressure / return bundle forward to the MLG bay wall (via the divider)
        pts = [fc+Vector((0, -Fd['hy']-0.002, 0.012))+inb*(0.012*k-0.012), P(1.255-0.012*k, 11.66, 1.505+0.012*k), P(1.255-0.012*k, 11.45, 1.505+0.012*k),
               P(1.225-0.012*k, 11.30, 1.41+0.012*k), P(1.20-0.012*k, 11.19+dy*0.3, 1.42+0.012*k), P(1.15-0.012*k, 11.168+dy*0.4, 1.60),
               P(1.10-0.012*k, 11.166+dy*0.4, 1.76), P(1.035, 11.165+dy*0.4, 1.858-0.012*k),
               P(1.035, 11.141, 1.858-0.012*k)]
        hose(mp, pts, 0.0055, 'M_AluTube', n=8)
    hose(mp, [p0+ax*(A['x1']-A['x0'])*0.45+Vector((0, -0.05, A['d']/2+0.016)), P(0.86, 11.50, 1.35), P(0.80, 11.30, 1.38), P(0.79, 11.141, 1.40)], 0.008, 'M_HoseBlack')
    # ---------------------------------------------------------------- B only: DC standby pump + brake units (TMJ Figs. 14/15)
    if S == 'B':
        Dc = BG['DCPUMP']; tray(mp, sx, 1.180, 0.45, 0.97, Dc['y']-0.06, Dc['y']+0.06)
        q0, qax, qh, qs, qp = motor_pump(mp, sx, Dc, 1.180, 'DC')
        hose(mp, [qs, qs+Vector((0, -0.02, 0.05)), rc+Vector((0, 0.07, -0.02)), rc+Vector((0, 0.05, 0.006))], 0.0075, 'M_HoseWhite')
        hose(mp, [qp, qp+Vector((0, 0.02, 0.03)), fc+Vector((0, Fd['hy']+0.03, -0.01)), fc+Vector((0, Fd['hy']-0.004, 0))], 0.0065, 'M_HoseBraid')
        hose(mp, [q0+qax*(Dc['x1']-Dc['x0'])*0.45+Vector((0, -0.05, Dc['d']/2+0.016)), P(0.84, 11.62, 1.36), P(0.81, 11.32, 1.39), P(0.80, 11.141, 1.42)], 0.007, 'M_HoseBlack')
        for nm_, c_, hs in BG['BRAKE_UNITS']:
            q = P(*c_); box(mp, q, hs, WORLD_AX, 'M_PumpGrey' if nm_ == 'MeteringUnit' else 'M_Brass', r=0.003)
            hose(mp, [q+Vector((0, 0, hs[2])), q+Vector((0, 0, hs[2]+0.03)), P(c_[0], 11.150, c_[2]+hs[2]+0.035), P(c_[0], 11.141, c_[2]+hs[2]+0.035)], 0.004, 'M_AluTube', n=8)
    o = mp.build(pre+"Pumps", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = ("AC motor pump" + (", DC standby pump" if S == 'B' else "") + ", pulsation damper, main filter package (red DP indicators), return outboard "
                   "connector, suction/pressure hoses and the line bundle to the MLG-bay wall (TMJ Hydraulic Figs. 3/14; layout from the photos, sizes ESTIMATED)")
    # ---------------------------------------------------------------- accumulator(s) with gauge + gas pre-charge valve
    ma = MB(); AC = BG['ACC']; aax = Vector((sx*BG['ACC_AXIS'][0], BG['ACC_AXIS'][1], BG['ACC_AXIS'][2])).normalized()
    rb, rcp = AC['d_body']/2, AC['d_cap']/2; Lb = AC['L']-AC['cap_l']
    for ac in BG['ACCUMS'][S]:
        cap = P(*ac['cap']); base = cap-aax*AC['L']
        rev(ma, [(0.0, 0.020), (0.012, rb*0.75), (0.035, rb), (Lb, rb)], base, aax, 'M_AccGrey', n=36)
        rev(ma, [(Lb-0.002, rcp-0.012), (Lb+0.008, rcp), (AC['L']-0.010, rcp), (AC['L'], rcp-0.010)], base, aax, 'M_AccTan', n=40)
        for s in (0.10, 0.22):
            ringband(ma, base, aax, s, s+0.022, rb-0.001, rb+0.004, 'M_LatchBezel', n=36)
            mid = base+aax*(s+0.011); rad = Vector((mid.x, 0, mid.z-2.5)).normalized(); wall = Vector((0, mid.y, 2.5))+rad*1.198
            dn = (wall-mid); Lw = dn.length; dn.normalize(); a2 = (aax-dn*aax.dot(dn)).normalized(); a1 = a2.cross(dn)
            box(ma, mid+dn*((rb+0.004+Lw)/2), ((Lw-rb-0.004)/2, 0.008, 0.011), (dn, a1, a2), 'M_BayWhite', r=0.002)
            box(ma, wall-dn*0.003, (0.004, 0.028, 0.028), (dn, a1, a2), 'M_BayWhite', r=0.002)
        yv = (UP-aax*UP.dot(aax)).normalized(); xv = yv.cross(aax)
        Cg = cap+aax*AC['gauge_depth']-yv*0.016
        gauge(pre+"Gauge"+ac['name'], Cg, aax, UP, 'hyd', ma, BG['HYD_GAUGE'], BG['HYD_NOMINAL'][ac['name']], 0.034, AC['gauge_d'], AC['gauge_depth'])
        q = cap+yv*0.036
        hexc(ma, q-aax*0.004, q+aax*0.018, 0.0105, 'M_Brass'); hexc(ma, q+aax*0.018, q+aax*0.036, 0.0090, 'M_CapYellow')   # gas pre-charge valve
        hose(ma, [base-aax*0.004, base-aax*0.03+Vector((0, -0.02, 0)), P(abs(base.x)-0.02, 11.16, base.z-0.03), P(abs(base.x)-0.02, 11.141, base.z-0.035)], 0.005, 'M_AluTube', n=8)
    o = ma.build(pre+"Accumulators", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = ("%s with pressure gauge (dial/needle objects) and gas pre-charge valve (yellow cap), clamps + brackets to the fuselage - TMJ Figs. 3/14/15; "
                   "orientation and size ESTIMATED from the photos" % ("A-system accumulator" if S == 'A' else "B-system + emergency/park-brake accumulators"))
    # ---------------------------------------------------------------- door (top-hinged) + gas strut
    md = MB(); shd = shape_inset(sh, HD['gap']); I = BG['HYD_INLET']
    fit_on("DOOR_Hyd%s" % S, vw, sh)
    holes = [dict(loop=hole3d(vw, a, b, 0.011), kind='through') for (a, b) in BG['HYD_BUTTONS']]          # under the latch bezels
    holes.append(dict(loop=[I['tip'], I['aft_top'], I['aft_bot']], kind='recess', depth=0.0022, m='M_InletDark'))   # flush inlet
    cen = shell(md, vw, shd, 0.0002, HD['skin_t'], PAINT, 'M_DoorInner', 'M_DoorInner', holes=holes)
    band(md, vw, shd, HD['stiff_in'], HD['stiff_in']+HD['stiff_w'], HD['skin_t'], HD['skin_t']+HD['stiff_d'], 'M_DoorInner',
         skip=lambda a, b: abs(a-HB['divider']) < 0.034)                     # stiffener ring stops either side of the divider frame
    for (a, b) in BG['HYD_BUTTONS']: pushbutton(md, vw, a, b)
    seam(md, SK, vw, [I['aft_top'], I['aft_bot']], width=0.006, proud=0.0018, mname=PAINT)
    b_top = sh['c'][1]+sh['h']/2-HD['gap']; Pd, Nd = hit(vw, ST['y'], b_top-ST['door_drop']); att = Pd-Nd*(HD['skin_t']+ST['door_in'])
    box(md, att+Nd*(ST['door_in']/2), (0.012, 0.012, ST['door_in']/2), frame_at(Pd, Nd), 'M_DoorInner', r=0.002)
    a0 = sh['c'][0]-sh['w']/2+sh['r']+0.02; a1 = sh['c'][0]+sh['w']/2-sh['r']-0.02
    Pa, Na = hit(vw, a0, b_top); Pb, Nb = hit(vw, a1, b_top)
    Ha, Hb = Pa-Na*0.0002, Pb-Nb*0.0002
    for (u0, u1) in ((a0, HB['divider']-0.03), (HB['divider']+0.03, a1)):                    # piano hinge leaves either side of the divider
        Pm, Nm = hit(vw, (u0+u1)/2, b_top-0.014); exh = (Pb-Pa).normalized(); ezh = (Nm-exh*Nm.dot(exh)).normalized()
        box(md, Pm-Nm*(HD['skin_t']+0.002), ((u1-u0)/2, 0.012, 0.002), (exh, ezh.cross(exh), ezh), 'M_LatchBezel', r=0.0008)
    Cd, Ncd = hit(vw, *cen)
    M = hinge_matrix(Ha, Hb, Cd, Ncd)
    door = md.build("DOOR_Hyd%s_%s" % (S, sd), C_BAY, frame=M, sharp=40); made.append(door.name)
    checks['cn_'+door.name] = skin_normals(door, vw, {PAINT, 'M_DoorInner'}); fit_off(); door["single_sided"] = True
    door["anim"] = "door_hyd_%s" % S.lower(); door["open_deg"] = HD['open_deg']; door["hinge"] = "top edge; +rotation about local X opens (up/out)"
    door["strut_attach_local"] = list(M.inverted() @ att)
    door["detail"] = ("Hydraulic %s access door (TMJ Hydraulic: system %s in the %s MLG fairing): STA 11.16-11.84, top-hinged (gas strut), 5 push-button "
                      "latches (2-1-2 pattern, D-BADA/RH video; the author: Kartek-style buttons), triangular flush inlet; open angle ESTIMATED" % (S, S, "LH" if S == 'A' else "RH"))
    # strut: body (origin = lower pivot, local +Z toward the door fitting) + rod (origin = door fitting, +Z toward the pivot)
    for nm_, P0_, P1_, L_, rr, mname in (("StrutBody", low, att, ST['body_L'], ST['body_d']/2, 'M_Strut'), ("StrutRod", att, low, ST['rod_L'], ST['rod_d']/2, 'M_StrutRod')):
        Mt = track(P0_, P1_); zt_ = Mt.col[2].xyz; xt_ = Mt.col[0].xyz; mst = MB()
        cyl(mst, P0_-xt_*0.008, P0_+xt_*0.008, 0.0075, 'M_Strut', n=12)                     # eye
        cyl(mst, P0_, P0_+zt_*0.022, 0.0045, 'M_Strut', n=12)
        if nm_ == "StrutBody":
            rev(mst, [(0.0, rr*0.6), (0.006, rr), (L_-0.006, rr), (L_, rr*0.55)], P0_+zt_*0.020, zt_, mname, n=20)
        else:
            cyl(mst, P0_+zt_*0.020, P0_+zt_*L_, rr, mname, n=14)
        o = mst.build(pre+nm_, C_BAY, frame=Mt, sharp=40); made.append(o.name)
        o["anim"] = "aim local +Z at %s (keyed by bays_pose.py with the door)" % ("the door fitting" if nm_ == "StrutBody" else "the lower pivot")
    checks['strut_len_closed_%s' % S] = round((att-low).length, 3)
    return door

# =================================================================================================== OXYGEN (RH)
def bottom_hinged_door(name, vw, sh, HW, mb_extra=None, buttons=(), screws=False, seal=False, stiff=(0.022, 0.040, 0.011)):
    md = MB(); shd = shape_inset(sh, HW['gap'])
    fit_on(name, vw, sh)
    holes = [dict(loop=hole3d(vw, a, b, 0.010), kind='through') for (a, b) in buttons]
    cen = shell(md, vw, shd, 0.0002, HW['skin_t'], PAINT, 'M_DoorInner', 'M_DoorInner', holes=holes)
    band(md, vw, shd, stiff[0], stiff[1], HW['skin_t'], HW['skin_t']+stiff[2], 'M_DoorInner')
    if seal: band(md, vw, shd, 0.004, 0.014, HW['skin_t'], HW['skin_t']+0.0015, 'M_Seal')
    for (a, b) in buttons: pushbutton(md, vw, a, b, od=0.024, bd=0.016)
    if screws: fasteners(md, SK, vw, shd, inset=HW['screw_in'], pitch=HW['screw_pitch'], r=0.0034, h=0.0009, mname='M_LatchBezel')
    b_bot = sh['c'][1]-sh['h']/2+HW['gap']; a0 = sh['c'][0]-sh['w']/2+sh['r']+0.02; a1 = sh['c'][0]+sh['w']/2-sh['r']-0.02
    Pa, Na = hit(vw, a0, b_bot); Pb, Nb = hit(vw, a1, b_bot)
    for aa in (a0+0.03, a1-0.03):                       # hinge leaves on the inner face + knuckles on the axis
        Ph, Nh = hit(vw, aa, b_bot+0.022); x_, y_, z_ = frame_at(Ph, Nh)
        box(md, Ph-Nh*(HW['skin_t']+0.002), (0.020, 0.014, 0.002), (x_, y_, z_), 'M_LatchBezel', r=0.0008)
        Pk, Nk = hit(vw, aa, b_bot); cyl(md, Pk-Nk*0.004+Vector((0, -0.015, 0)), Pk-Nk*0.004+Vector((0, 0.015, 0)), 0.0035, 'M_LatchBezel', n=10)
    Cd, Ncd = hit(vw, *cen)
    M = hinge_matrix(Pa-Na*0.004, Pb-Nb*0.004, Cd, Ncd)
    door = md.build(name, C_BAY, frame=M, sharp=40); made.append(door.name)
    checks['cn_'+door.name] = skin_normals(door, vw, {PAINT, 'M_DoorInner'}); fit_off(); door["single_sided"] = True
    door["open_deg"] = HW['open_deg']; door["hinge"] = "bottom edge; +rotation about local X opens (out/down)"
    return door
def build_o2():
    sx = -1; vw = 'R'; OB = BG['O2_BAY']; P = lambda x, y, z: Vector((sx*x, y, z)); UP = Vector((0, 0, 1)); inb = Vector((-sx, 0, 0))
    shD = BG['O2_DOOR']; shS = BG['O2_SVC']; HW = BG['O2_DOOR_HW']; HS = BG['O2_SVC_HW']
    prism_cut("CUT_O2Door", vw, shD, -1.80, -0.80); prism_cut("CUT_O2Service", vw, shS, -1.80, -0.72)
    Dd = BG['O2_DISCH']; Pdi, Ndi = hit(vw, *Dd['c'])
    v, f = cylinder(Pdi+Ndi*0.02, Pdi-Ndi*0.02, Dd['disc_d']/2+0.0003, n=24)
    oc = MB().add(v, f, 'M_Cutter', smooth=False).build("CUT_O2Discharge", C_CUTB, sharp=0); oc.display_type = 'WIRE'; oc.hide_render = True
    liner("BAY_O2_Liner", OB['y0'], OB['y1'], sx, OB['web_bl'], OB['r_tube'],
          [(vw, shape_pts(shape_inset(shD, -0.010), 64)), (vw, shape_pts(shape_inset(shS, -0.010), 64))])
    mj = MB()
    for sh_, hw in ((shD, HW), (shS, HS)):
        band(mj, vw, sh_, -0.0008, 0.0, 0.0, hw['skin_t'], 'M_BayJamb')
        band(mj, vw, sh_, -0.025, 0.018, hw['skin_t'], hw['skin_t']+0.0045, 'M_BayJamb')
    for aa in (shS['c'][0]-shS['w']/2+shS['r']+0.05, shS['c'][0]+shS['w']/2-shS['r']-0.05):   # fixed hinge leaves (service panel, Fig. 3)
        Ph, Nh = hit(vw, aa, shS['c'][1]-shS['h']/2-0.012); x_, y_, z_ = frame_at(Ph, Nh)
        box(mj, Ph-Nh*(HS['skin_t']+0.0055), (0.020, 0.012, 0.0015), (x_, y_, z_), 'M_LatchBezel', r=0.0006)
    o = mj.build("BAY_O2_Jamb", C_BAY, sharp=40); made.append(o.name)
    # ---------------------------------------------------------------- structure: Fr 30 frame, forward bracket, saddles
    ms = MB(); frame_channel(ms, OB['frame'], sx, OB['web_bl'], w=0.030, depth=0.045, seal=False)
    BT = BG['BOTTLE']; R_ = BT['d']/2; yb = BG['O2_FWD_BRACKET']
    def axis_at(B, y):
        f = P(*B['fwd']); a = P(*B['aft']); t = (y-f.y)/(a.y-f.y); return f.lerp(a, t)
    holes = [circle2d((abs(axis_at(B, yb).x), axis_at(B, yb).z), 0.050, 28) for B in BG['BOTTLES']]
    plate_holes(ms, [(0.70, 1.40), (0.93, 1.36), (1.10, 1.56), (1.10, 1.76), (0.95, 1.78), (0.70, 1.62)], holes,
                lambda u, v, w: Vector((sx*u, yb+w, v)), 0.004, 'M_BayWhite', Vector((0, 1, 0)))
    for s in BG['STRAPS']:
        for B in BG['BOTTLES']:
            c = axis_at(B, s); xin = abs(c.x)-R_; xw = math.sqrt(1.2**2-(2.5-c.z)**2)-0.004
            box(ms, P((xin+0.004+xw)/2, s, c.z), ((xin+0.004-xw)/2, 0.016, 0.045), WORLD_AX, 'M_BayWhite', r=0.003)
    o = ms.build("BAY_O2_Structure", C_BAY, sharp=35); made.append(o.name)
    o["detail"] = "Fr 30 frame, forward bottle bracket with lightening holes, inboard bottle saddles (TMJ Oxygen Fig. 2; sizes ESTIMATED)"
    # ---------------------------------------------------------------- bottles, straps, valves
    mo = MB(); valve_pts = []
    for B in BG['BOTTLES']:
        f = P(*B['fwd']); a = P(*B['aft']); ax = (a-f).normalized(); L = (a-f).length; rn = BT['neck_d']/2
        rev(mo, [(0.0, 0.014), (0.010, R_*0.55), (0.028, R_*0.86), (0.060, R_), (L-0.062, R_), (L-0.040, R_*0.78), (L-0.020, rn+0.010), (L-0.014, rn), (L, rn)],
            f, ax, 'M_O2Green', n=48)
        upv = (UP-ax*UP.dot(ax)).normalized(); outv = ax.cross(upv)
        if outv.x*sx < 0: outv = -outv
        ph_o = ph_of(ax, outv)
        if B['name'] == '2': cyl_patch(mo, f, ax, 0.24, 0.40, ph_o-0.55, ph_o+0.55, R_-0.001, R_+0.0008, 'M_Placard', n=10)   # label (Fig. 2)
        for s in BG['STRAPS']:
            t = (s-f.y)/(a.y-f.y)*L
            ringband(mo, f, ax, t-0.0125, t+0.0125, R_-0.0006, R_+0.0028, 'M_AluTube', n=48)
            dtb = (outv*0.6+upv*0.8).normalized(); q = f+ax*t+dtb*(R_+0.010); tg = ax.cross(dtb)
            cyl(mo, q-tg*0.018, q+tg*0.018, 0.0045, 'M_AluTube', n=10); hexc(mo, q+tg*0.012, q+tg*0.022, 0.0065, 'M_LatchBezel')
        vb = a+ax*0.016
        box(mo, vb, (0.016, 0.022, 0.026), (ax, outv, upv), 'M_AluTube', r=0.004)                       # valve body
        cyl(mo, vb+ax*0.014, vb+ax*(0.014+BT['knob_l']), BT['knob_d']/2, 'M_O2Knob', n=20)            # shut-off knob (green, Fig. 3)
        for k in range(10):
            t_ = 2*math.pi*k/10; d_ = math.cos(t_)*outv+math.sin(t_)*upv
            cyl(mo, vb+ax*0.016+d_*BT['knob_d']/2, vb+ax*(0.012+BT['knob_l'])+d_*BT['knob_d']/2, 0.0025, 'M_O2Knob', n=6)
        cyl(mo, vb+outv*0.020, vb+outv*0.064, 0.020, 'M_AluTube', n=20)                               # pressure reducer
        hexc(mo, vb+outv*0.064, vb+outv*0.076, 0.009, 'M_Brass')
        cyl(mo, vb+upv*0.024, vb+upv*0.040, 0.006, 'M_Brass', n=10)                                     # safety (overboard) discharge fitting
        valve_pts.append((vb, ax, outv, upv))
    vb, ax, outv, upv = valve_pts[0]
    hose(mo, [vb+upv*0.040, vb+upv*0.075, P(1.06, 12.55, 1.80), P(1.08, 12.38, 1.82), Pdi-Ndi*0.045], 0.004, 'M_AluTube', n=8)   # to the indicator
    cyl(mo, Pdi-Ndi*0.004, Pdi-Ndi*0.045, 0.010, 'M_Brass', n=16)
    hose(mo, [vb+outv*0.076, vb+outv*0.090+ax*0.02, P(1.03, 12.80, 1.62), P(0.97, 12.90, 1.60), P(0.95, 12.98, 1.62)], 0.0065, 'M_HoseBlack')
    vb2, ax2, outv2, upv2 = valve_pts[1]
    hose(mo, [vb2+outv2*0.076, vb2+outv2*0.090+ax2*0.02, P(0.89, 12.86, 1.52), P(0.88, 12.95, 1.55)], 0.0065, 'M_HoseBlack')
    o = mo.build("BAY_O2_Bottles", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = ("2 x 77 cu ft oxygen bottles (TMJ Oxygen 3: dual-bottle installation in the sealed RH MLG-fairing compartment), straps with T-bolt "
                   "fasteners, shut-off valves (green knob, Fig. 3), pressure reducers, overboard-discharge line to the indicator; size ESTIMATED (typical 77 cu ft)")
    # ---------------------------------------------------------------- discharge indicator (skin) + green disc (own object)
    md2 = MB(); x_, y_, z_ = frame_at(Pdi, Ndi)
    md2.add(*_annulus_solid(Pdi, x_, y_, z_, Dd['bezel_d']/2, Dd['disc_d']/2, 0.0008, -0.004, 32), 'M_LatchBezel', smooth=False)
    md2.add(*_disc_solid(Pdi, x_, y_, z_, Dd['disc_d']/2+0.0002, -0.0030, -0.0045, 24), 'M_Dark', smooth=False)
    o = md2.build("BAY_O2_DischargeIndicator", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = "Oxygen overboard discharge indicator (TMJ Oxygen 3.2.3, Fig. 2): green disc above the bottle door, STA 12.25 (video)"
    mdd = MB(); mdd.add(*_disc_solid(Pdi, x_, y_, z_, Dd['disc_d']/2-0.0002, 0.0004, -0.0028, 24), 'M_DischGreen', smooth=False)
    o = mdd.build("BAY_O2_DischargeDisc", C_BAY, frame=frame_m(Pdi, x_, y_, z_), sharp=0); made.append(o.name)
    o["anim"] = "visibility: hide when a bottle has discharged overboard (frangible disc burst 2575-2775 psi at 21 C)"
    # ---------------------------------------------------------------- service area: mounting plate, filler valve, gauges, back wall
    mv = MB(); SP = BG['SVC_PLATE']; c0, c1 = shS['c']; hw_, hh_ = shS['w']/2+0.02, shS['h']/2+0.02
    Lp = [(c0-hw_, c1-hh_), (c0+hw_, c1-hh_), (c0+hw_, c1+hh_), (SP['y_split'], c1+hh_), (SP['y_split'], SP['z_split']), (c0-hw_, SP['z_split'])]
    shell(mv, vw, dict(kind='poly', pts=Lp), SP['depth'], SP['depth']+0.003, 'M_SvcBeige', 'M_SvcBeige', 'M_SvcBeige', center=(SP['y_split']+0.04, SP['z_split']-0.03))
    Pf, Nf = hit(vw, *BG['SVC_FILLER']); fb = Pf-Nf*SP['depth']; x_, y_, z_ = frame_at(Pf, Nf)
    cyl(mv, fb-Nf*0.001, fb+Nf*0.002, 0.020, 'M_Brass', n=28)                                         # round brass mount (Fig. 3)
    for k in (0, 1):
        q = fb+(x_ if k else -x_)*0.015+Nf*0.002; cyl(mv, q-Nf*0.001, q+Nf*0.0025, 0.0028, 'M_LatchBezel', n=8)
    hexc(mv, fb, fb+Nf*0.014, 0.011, 'M_Brass'); cyl(mv, fb+Nf*0.014, fb+Nf*0.024, 0.0090, 'M_Brass', n=16)   # filling valve + dust cap
    hose(mv, [fb+Nf*0.020-y_*0.009, fb+Nf*0.018-y_*0.035+x_*0.006, fb+Nf*0.014-y_*0.060+x_*0.016, fb+Nf*0.010-y_*0.072+x_*0.030,
              fb+Nf*0.008-y_*0.060+x_*0.040], 0.0013, 'M_Brass', n=6)                                  # ball chain
    Ps, Ns_ = hit(vw, *BG['SVC_SPARE']); sb = Ps-Ns_*(SP['depth']-0.0003); xs, ys_, zs = frame_at(Ps, Ns_)
    mv.add(*_disc_solid(sb, xs, ys_, zs, 0.009, 0.0002, -0.002, 20), 'M_Dark', smooth=False)
    for k in range(4):
        t_ = math.pi/4+k*math.pi/2; q = sb+0.017*(math.cos(t_)*xs+math.sin(t_)*ys_)
        mv.add(*_disc_solid(q, xs, ys_, zs, 0.0016, 0.0002, -0.002, 8), 'M_Dark', smooth=False)
    for nm_, (a, b) in BG['SVC_GAUGES']:
        Pg, Ng = hit(vw, a, b); G = BG['O2_GAUGE']
        gauge("BAY_O2_Gauge"+nm_, Pg-Ng*(SP['depth']-0.016), Ng, UP, 'o2', mv, G, BG['O2_NOMINAL'][nm_], G['dial_d'], G['bezel_d'], 0.016)
        Pl, Nl = hit(vw, a, b-0.030); xl, yl, zl = frame_at(Pl, Nl)
        box(mv, Pl-Nl*(SP['depth']-0.0004), (0.012, 0.005, 0.0004), (xl, yl, zl), 'M_Placard', r=0.0002)
    bx = SVC = BG['SVC_BACK_BL']
    plate_holes(mv, [(12.735, 1.565), (12.92, 1.565), (12.92, 1.77), (12.735, 1.77)], [],
                lambda u, v, w: Vector((sx*(bx-w), u, v)), 0.003, 'M_BayGrey', Vector((-sx, 0, 0)))
    for yy, zz, rr, mname in ((12.845, 1.70, 0.016, 'M_HoseBlack'), (12.795, 1.728, 0.011, 'M_AluTube')):
        cyl(mv, P(bx, yy, zz), P(bx+0.050, yy, zz), rr, mname, n=20)
        if mname == 'M_AluTube': ringband(mv, P(bx, yy, zz), Vector((sx, 0, 0)), 0.020, 0.030, rr-0.0005, rr+0.0015, 'M_BlueBand', n=20)
    hose(mv, [P(bx+0.050, 12.845, 1.70), P(bx+0.060, 12.87, 1.72), P(bx+0.030, 12.91, 1.74), P(bx+0.005, 12.915, 1.75)], 0.006, 'M_HoseBlack')
    hose(mv, [fb-Nf*0.004, fb-Nf*0.030, P(1.04, 12.86, 1.72), P(1.03, 12.775, 1.715), valve_pts[0][0]+valve_pts[0][3]*0.026], 0.0055, 'M_HoseBraid')
    o = mv.build("BAY_O2_ServiceArea", C_BAY, sharp=40); made.append(o.name)
    checks['cn_'+o.name] = skin_normals(o, vw, {'M_SvcBeige'})
    o["detail"] = ("Maintenance access (service) area (TMJ Oxygen Fig. 3): beige mounting plate with filling valve (brass, dust cap on a ball chain), "
                   "unused filler position, 2 PB Aero oxygen gauges (dial/needle objects), grey back wall with connector + fitting, hoses")
    # ---------------------------------------------------------------- doors
    d1 = bottom_hinged_door("DOOR_O2Bottle_R", vw, shD, HW, screws=True, seal=True)
    d1["anim"] = "door_o2_bottle"
    d1["detail"] = ("Oxygen bottle compartment door STA 11.93-12.60 (Fr 28-30) / WL 1.47-1.765 (RH video + TMJ Oxygen Fig. 2): perimeter screws, seal "
                    "(sealed compartment); hangs from its lower edge when open (Fig. 2) - hinge INFERRED")
    d2 = bottom_hinged_door("DOOR_O2Service_R", vw, shS, HS, buttons=HS['buttons'], stiff=(0.012, 0.026, 0.005))
    d2["anim"] = "door_o2_service"
    d2["detail"] = ("Oxygen maintenance access (service) panel STA 12.72-13.04 (Fr 30-31) / WL 1.507-1.775: 2 hinges on the lower edge, 2 push-button "
                    "latches near the free edge (Figs. 2/3; button positions ESTIMATED)")

# =================================================================================================== LP GROUND AIR (RH)
def build_lp():
    sx = -1; vw = 'B'; sh = BG['LP_DOOR']; HW = BG['LP_DOOR_HW']; RC = BG['LP_RECESS']; LC = BG['LP_CONN']; UP = Vector((0, 0, 1))
    prism_cut("CUT_LPAir", vw, sh, 0.85, 1.30)
    M_ = 160; Bp = resample_n(shape_pts(shape_inset(sh, -RC['expand']), 64), M_)
    bot = []; top = []
    for (a, b) in Bp:
        Pk, Nk = hit(vw, a, b); bot.append(Vector((b, a, Pk.z+0.004))); top.append(Vector((b, a, RC['ceil_z'])))
    V = [tuple(p) for p in bot+top]; F = []
    cen = Vector((sh['c'][1], sh['c'][0], RC['ceil_z']))
    for i in range(M_):
        f = (i, (i+1) % M_, M_+(i+1) % M_, M_+i)
        nn = (Vector(V[f[1]])-Vector(V[f[0]])).cross(Vector(V[f[3]])-Vector(V[f[0]]))
        F.append(f if nn.dot(Vector((cen.x, cen.y, bot[i].z))-bot[i]) > 0 else f[::-1])
    tris = tessellate_polygon([[Vector((p.x, p.y, 0)) for p in top]])
    for t in tris:
        a_, b_, c_ = (M_+t[0], M_+t[1], M_+t[2]); nn = (Vector(V[b_])-Vector(V[a_])).cross(Vector(V[c_])-Vector(V[a_]))
        F.append((a_, b_, c_) if nn.z < 0 else (a_, c_, b_))
    o = MB().add(V, F, 'M_BayGrey', smooth=False).build("BAY_LPAir_Recess", C_BAY, recalc=False, sharp=30); made.append(o.name)
    mj = MB()
    band(mj, vw, sh, -0.0008, 0.0, 0.0, HW['skin_t'], 'M_BayJamb')
    band(mj, vw, sh, -0.025, 0.015, HW['skin_t'], HW['skin_t']+0.0045, 'M_BayJamb')
    o = mj.build("BAY_LPAir_Jamb", C_BAY, sharp=40); made.append(o.name)
    # connector (8 in bayonet type) + bayonet cover (own object)
    mc = MB(); cx, cy = LC['c']; fz = RC['ceil_z']
    cyl(mc, Vector((cx, cy, fz+0.004)), Vector((cx, cy, fz-0.010)), LC['flange_d']/2, 'M_AluTube', n=48)
    for k in range(8):
        t = 2*math.pi*(k+0.5)/8; q = Vector((cx+math.cos(t)*(LC['flange_d']/2-0.010), cy+math.sin(t)*(LC['flange_d']/2-0.010), fz-0.010))
        hexc(mc, q, q-UP*0.006, 0.0055, 'M_LatchBezel')
    rb_ = LC['body_d']/2
    v, f = closed_revolve([(0.0, rb_), (fz-0.010-LC['body_z'], rb_)], [(0.0, rb_-0.007), (fz-0.010-LC['body_z'], rb_-0.007)], n=48,
                          to_world=axW(Vector((cx, cy, fz-0.010)), -UP))
    mc.add(v, f, 'M_AluTube', smooth=True)
    cyl(mc, Vector((cx, cy, fz-0.008)), Vector((cx, cy, fz-0.012)), rb_-0.006, 'M_Dark', n=40)          # duct inside (check valve beyond)
    for k in range(3):
        t = 2*math.pi*k/3; d_ = Vector((math.cos(t), math.sin(t), 0)); q = Vector((cx, cy, LC['body_z']+0.012))+d_*(rb_+0.004)
        box(mc, q, (0.006, 0.012, 0.006), (d_, UP.cross(d_), UP), 'M_AluTube', r=0.001)                 # bayonet lugs
    o = mc.build("BAY_LPAir_Connector", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = ("LP (conditioned) ground-air connector, 8 in bayonet type, facing down (TMJ Air Conditioning 1.3.4.7 + Fig. 12: ground connector, "
                   "check valve, ground supply duct, between Fr 22/23 on the forward lower RH fairing); size ESTIMATED")
    mcv = MB(); rcv = LC['cover_d']/2; ztop = LC['body_z']+0.020
    rev(mcv, [(0.0, rcv), (ztop-LC['cover_z']-0.006, rcv), (ztop-LC['cover_z'], rcv-0.008)], Vector((cx, cy, ztop)), -UP, 'M_PumpGrey', n=48)
    cyl(mcv, Vector((cx, cy, LC['cover_z']+0.001)), Vector((cx, cy, LC['cover_z']-0.010)), 0.030, 'M_PumpGrey', n=24)
    for s in (1, -1):
        q = Vector((cx+s*(rcv+0.006), cy, (ztop+LC['cover_z'])/2)); box(mcv, q, (0.007, 0.018, 0.016), WORLD_AX, 'M_LatchBezel', r=0.002)
    box(mcv, Vector((cx, cy, LC['cover_z']-0.016)), (0.045, 0.008, 0.006), WORLD_AX, 'M_LatchBezel', r=0.003)   # handle
    o = mcv.build("BAY_LPAir_Cover", C_BAY, sharp=40); made.append(o.name)
    o["removable"] = True; o["detail"] = "Bayonet cover (TMJ Air Conditioning Fig. 12 detail B) - hide/remove when the ground air hose is connected"
    # door: hinge on the inboard edge, hangs down (Fig. 12 photo)
    md = MB(); shd = shape_inset(sh, HW['gap'])
    fit_on("DOOR_LPAir_R", vw, sh)
    cen2 = shell(md, vw, shd, 0.0002, HW['skin_t'], PAINT, 'M_DoorInner', 'M_DoorInner',
                 holes=[dict(loop=hole3d(vw, a, b, 0.0075), kind='through') for (a, b) in HW['camlocks']])
    band(md, vw, shd, 0.020, 0.036, HW['skin_t'], HW['skin_t']+0.010, 'M_DoorInner')
    for (a, b) in HW['camlocks']:
        Pc, Nc = hit(vw, a, b); Pc = Pc-Nc*0.0002; x_, y_, z_ = frame_at(Pc, Nc)
        md.add(*_disc_solid(Pc, x_, y_, z_, 0.0095, 0.0003, -0.004, 24), 'M_LatchBezel', smooth=False)
        box(md, Pc+z_*0.0002, (0.007, 0.0012, 0.0003), (x_, y_, z_), 'M_Dark', r=0.0001)                 # screwdriver slot
    b_in = sh['c'][1]+sh['h']/2-HW['gap']; a0 = sh['c'][0]-sh['w']/2+sh['r']+0.02; a1 = sh['c'][0]+sh['w']/2-sh['r']-0.02
    Pa, Na = hit(vw, a0, b_in); Pb, Nb = hit(vw, a1, b_in)
    for aa in (a0+0.03, a1-0.03):                                                                      # hinge arms (Fig. 12 photo)
        Ph, Nh = hit(vw, aa, b_in-0.020); x_, y_, z_ = frame_at(Ph, Nh)
        box(md, Ph-Nh*(HW['skin_t']+0.012), (0.012, 0.007, 0.012), (x_, y_, z_), 'M_LatchBezel', r=0.002)
    Cd, Ncd = hit(vw, *cen2)
    M = hinge_matrix(Pa-Na*0.004, Pb-Nb*0.004, Cd, Ncd)
    door = md.build("DOOR_LPAir_R", C_BAY, frame=M, sharp=40); made.append(door.name)
    checks['cn_'+door.name] = skin_normals(door, vw, {PAINT, 'M_DoorInner'}); fit_off(); door["single_sided"] = True
    door["anim"] = "door_lp_air"; door["open_deg"] = HW['open_deg']; door["hinge"] = "inboard edge; +rotation about local X opens (hangs down)"
    door["detail"] = ("LP ground-air access door (TMJ Air Conditioning 1.3.4.7, FCOM Doors: flush panel with cam locks), Fr 22-23 on the forward lower RH "
                      "fairing; position / size / hinge side ESTIMATED from the text and the Fig. 12 photo (door hanging down)")

# =================================================================================================== BRAKE SYSTEM COMPARTMENT (keel)
def brake_loop(y, inset=0.005, Nf=28):
    BB = BG['BRAKE_BAY']; wb = BB['wall_bl']; rt = BB['r_tube']
    F = []
    for k in range(Nf+1):
        x = wb-2*wb*k/Nf; P, N = hit('B', y, x); F.append((P.x, P.z+inset))
    zt = 2.5-math.sqrt(rt**2-wb**2); a0 = math.asin(wb/rt)
    W1 = [(-wb, F[-1][1]+(zt-F[-1][1])*k/4) for k in range(1, 5)]
    A = [(rt*math.sin(-a0+2*a0*k/16), 2.5-rt*math.cos(-a0+2*a0*k/16)) for k in range(1, 16)]
    W2 = [(wb, zt+(F[0][1]-zt)*k/4) for k in range(0, 4)]
    return F+W1+A+W2, Nf+1
def build_brake():
    BR = BG['BRAKE']; BB = BG['BRAKE_BAY']; HW = BG['BRAKE_PANEL']; UP = Vector((0, 0, 1)); vw = 'B'
    prism_cut("CUT_BrakeBay", vw, BR, 0.85, 1.25)
    liner("BAY_Brake_Liner", BB['y0'], BB['y1'], 1, 0.0, BB['r_tube'], [(vw, shp(inset_any(BR, -0.010)))], loop_fn=brake_loop, inside=(0.0, 1.20))
    mj = MB()
    band(mj, vw, BR, -0.0008, 0.0, 0.0, HW['skin_t'], 'M_BayJamb')
    band(mj, vw, BR, -0.025, 0.018, HW['skin_t'], HW['skin_t']+0.0045, 'M_BayJamb')
    o = mj.build("BAY_Brake_Jamb", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = "Brake-system compartment opening: skin edge + nut-plate landing (TMJ Landing Gear Fig. 49)"
    # components (Fig. 49): 4 valve units on brackets under the fuselage skin, centre valve block + solenoid, tube bundle, hoses
    mc = MB(); ceil = lambda x: 2.5-math.sqrt(BB['r_tube']**2-x**2)
    for (x, y) in BG['BRAKE_VALVES']:
        zc_ = ceil(x); box(mc, Vector((x, y, zc_-0.020)), (0.036, 0.045, 0.022), WORLD_AX, 'M_BayWhite', r=0.002)
        vc = Vector((x, y, zc_-0.040-0.045)); box(mc, vc, (0.034, 0.030, 0.045), WORLD_AX, 'M_PumpGrey', r=0.004)
        box(mc, vc+Vector((0, -0.031, 0.008)), (0.022, 0.0015, 0.016), WORLD_AX, 'M_PlacardBlack', r=0.0008)
        cyl(mc, vc+Vector((0, 0.030, 0.012)), vc+Vector((0, 0.058, 0.012)), 0.010, 'M_HoseBlack', n=16)
        hexc(mc, vc+Vector((0, 0.058, 0.012)), vc+Vector((0, 0.064, 0.012)), 0.011, 'M_HoseBlack')
        for sg in (-1, 1):
            q = vc+Vector((sg*0.034, 0.0, 0.020)); hexc(mc, q, q+Vector((sg*0.014, 0, 0)), 0.007, 'M_Brass')
            hose(mc, [q+Vector((sg*0.014, 0, 0)), q+Vector((sg*0.030, -0.02, 0.03)), Vector((x+sg*0.05, 11.44, ceil(x+sg*0.05)-0.03))], 0.005, 'M_HoseBraid', n=8)
    cx, cy = BG['BRAKE_CENTRE']; vc = Vector((cx, cy, ceil(cx)-0.055))
    box(mc, Vector((cx, cy, ceil(cx)-0.020)), (0.030, 0.030, 0.022), WORLD_AX, 'M_BayWhite', r=0.002)
    box(mc, vc, (0.040, 0.022, 0.018), WORLD_AX, 'M_AluTube', r=0.003)
    cyl(mc, vc+Vector((0, 0.022, 0)), vc+Vector((0, 0.075, 0)), 0.018, 'M_HoseBlack', n=20)          # solenoid (Fig. 49)
    cyl(mc, vc+Vector((0, 0.075, 0)), vc+Vector((0, 0.090, 0)), 0.010, 'M_HoseBlack', n=12)
    for k in range(5):                                                                                # tube bundle athwartships
        yk = 11.36+0.020*k
        hose(mc, [Vector((x, yk, ceil(x)-0.014-0.004*(k % 2))) for x in [-0.44+0.11*i for i in range(9)]], 0.0048, 'M_AluTube', n=8)
    o = mc.build("BAY_Brake_Valves", C_BAY, sharp=40); made.append(o.name)
    o["detail"] = ("Brake-system compartment equipment (TMJ Landing Gear Fig. 49): 4 brake valve units on brackets, centre valve block with "
                   "solenoid, tube bundle, braided hoses - layout from the photo, sizes ESTIMATED")
    # removable screwed panel (origin at its centre, local Z = outward normal)
    md = MB(); shd = inset_any(BR, HW['gap'])
    fit_on("PANEL_BrakeBay", vw, BR)
    cen = shell(md, vw, shd, 0.0002, HW['skin_t'], PAINT, 'M_DoorInner', 'M_DoorInner', center=(11.52, 0.0))
    band(md, vw, shd, 0.020, 0.036, HW['skin_t'], HW['skin_t']+0.008, 'M_DoorInner')
    fasteners(md, SK, vw, dict(kind='poly', pts=shp(inset_any(shd, HW['screw_in']))), inset=0.0, pitch=HW['screw_pitch'], r=0.0034, h=0.0009, mname='M_LatchBezel')
    Pc, Nc = hit(vw, *cen); x_, y_, z_ = frame_at(Pc, Nc)
    o = md.build("PANEL_BrakeBay", C_BAY, frame=frame_m(Pc, x_, y_, z_), sharp=40); made.append(o.name)
    checks['cn_PANEL_BrakeBay'] = skin_normals(o, vw, {PAINT, 'M_DoorInner'}); fit_off(); o["single_sided"] = True
    o["removable"] = True; o["anim"] = "panel_brake_bay: visibility (screwed panel - removed for access)"
    o["detail"] = ("Brake-system compartment access panel on the keel aft of the MLG wells, round the skin tongue that carries the lower "
                   "anti-collision light (TMJ Landing Gear Fig. 49; photos 'bottom gear up', 'gear tucked'); size ESTIMATED")

# =================================================================================================== run
build_hyd('A'); build_hyd('B'); build_o2(); build_lp(); build_brake()
T1 = time.time()
checks['t_build_s'] = round(time.time()-T0, 1)
b = fair.modifiers.new("Bays", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.operand_type = 'COLLECTION'
b.collection = C_CUTB; b.use_hole_tolerant = True; b.material_mode = 'TRANSFER'
# the fairing + its internal lid read as a closed volume, so the EXACT difference keeps the cutter walls inside it (pocket walls,
# material M_Cutter) - a Geometry Nodes step deletes every M_Cutter face, leaving clean holes in the skin.
ng = bpy.data.node_groups.get("DO328_DeleteCutterFaces")
if ng is None:
    ng = bpy.data.node_groups.new("DO328_DeleteCutterFaces", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    sel = ng.nodes.new('GeometryNodeMaterialSelection'); sel.inputs['Material'].default_value = mat('M_Cutter')
    dl = ng.nodes.new('GeometryNodeDeleteGeometry'); dl.domain = 'FACE'
    ng.links.new(gi.outputs[0], dl.inputs['Geometry']); ng.links.new(sel.outputs['Selection'], dl.inputs['Selection'])
    ng.links.new(dl.outputs['Geometry'], go.inputs[0])
for m in list(fair.modifiers):
    if m.name == "BaysClean": fair.modifiers.remove(m)
gm = fair.modifiers.new("BaysClean", 'NODES'); gm.node_group = ng
vl.update()
# ---------------------------------------------------------------- checks: openings exist, clashes
from mathutils.bvhtree import BVHTree
DG = bpy.context.evaluated_depsgraph_get()
def evb(n):
    # to_mesh()/to_mesh_clear(): no new mesh ID -> no depsgraph re-evaluation (each re-evaluation costs ~4 s of fairing booleans)
    ob = bpy.data.objects[n]; oe = ob.evaluated_get(DG); me = oe.to_mesh(); M = ob.matrix_world
    t_ = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); nf = len(me.polygons)
    oe.to_mesh_clear(); return t_, nf
t1 = time.time(); FB, nfb = evb("FUS_BellyFairing"); checks['fairing_faces_after_cut'] = nfb; checks['t_fairing_eval_s'] = round(time.time()-t1, 1)
for nm_, vw, sh in (("HydA", 'L', BG['HYD_OUTLINE']), ("HydB", 'R', BG['HYD_OUTLINE']), ("O2Door", 'R', BG['O2_DOOR']),
                    ("O2Service", 'R', BG['O2_SVC']), ("LPAir", 'B', BG['LP_DOOR']), ("BrakeBay", 'B', dict(c=(11.55, 0.20)))):
    org = view_origin(vw, *sh['c']); h0 = SK.proj(vw, *sh['c']); h1 = FB.ray_cast(org, VIEW_DIR[vw])
    checks['open_'+nm_] = (h1[0] is None) or ((h1[0]-h0[0]).length > 0.05)
BV = {n: evb(n)[0] for n in [o.name for o in C_BAY.objects if o.type == 'MESH' and not o.name.endswith("_Glass")]}
BODY = evb("FUS_Body")[0]
def ov(a, b): return len(BV[a].overlap(BV[b] if isinstance(b, str) else b))
groups = {'A': [n for n in BV if n.startswith("BAY_HydA_") and not n.endswith(("Liner", "Jamb"))],
          'B': [n for n in BV if n.startswith("BAY_HydB_") and not n.endswith(("Liner", "Jamb"))],
          'O2': [n for n in BV if n.startswith("BAY_O2_") and not n.endswith(("Liner", "Jamb", "DischargeIndicator", "DischargeDisc"))]}
doors = {'A': "DOOR_HydA_L", 'B': "DOOR_HydB_R", 'O2': ["DOOR_O2Bottle_R", "DOOR_O2Service_R"]}
for g, names in groups.items():
    for n in names:
        c_f = len(BV[n].overlap(FB)); c_b = len(BV[n].overlap(BODY))
        if c_f: checks['clash_fairing '+n] = c_f
        if c_b: checks['touch_body '+n] = c_b
        for d in (doors[g] if isinstance(doors[g], list) else [doors[g]]):
            c_d = ov(n, d)
            if c_d: checks['clash_door %s/%s' % (n, d)] = c_d
for n in ("BAY_Brake_Valves",):
    c_f = len(BV[n].overlap(FB)); c_d = ov(n, "PANEL_BrakeBay")
    if c_f: checks['clash_fairing '+n] = c_f
    if c_d: checks['clash_panel '+n] = c_d
for n in ("BAY_LPAir_Connector", "BAY_LPAir_Cover"):
    c_d = ov(n, "DOOR_LPAir_R")
    if c_d: checks['clash_door %s' % n] = c_d
for a_, b_ in (("BAY_HydA_Pumps", "BAY_HydA_Reservoir"), ("BAY_HydB_Pumps", "BAY_HydB_Reservoir"), ("BAY_HydA_Accumulators", "BAY_HydA_Pumps"),
               ("BAY_HydB_Accumulators", "BAY_HydB_Pumps"), ("BAY_O2_Bottles", "BAY_O2_ServiceArea")):
    checks['ov %s/%s' % (a_, b_)] = ov(a_, b_)
for mlg in [o.name for o in bpy.data.objects if o.name.startswith("MLG_Door")]:
    for d in ("DOOR_HydA_L", "DOOR_HydB_R"):
        c_ = len(BV[d].overlap(evb(mlg)[0]))
        if c_: checks['clash %s/%s' % (d, mlg)] = c_
checks['t_checks_s'] = round(time.time()-T1, 1)
for o in C_BAY.objects:
    if o.name.startswith("DOOR_"): o.rotation_mode = 'XYZ'; o["rest_rot_x"] = o.rotation_euler.x
T2 = time.time(); bpy.ops.wm.save_mainfile(); checks['t_save_s'] = round(time.time()-T2, 1)
checks['t_total_s'] = round(time.time()-T0, 1)
result = {"made": len(made), "objects": made, "checks": checks, "warn": warn, "fit": FIT_LOG}
