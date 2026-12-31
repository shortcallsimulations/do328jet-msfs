# DO328JET - glareshield ends v7.6 shared geometry (v0.70, 2026-10-14; the author's wide photo between the seats dadcd695 + his LH phone
# photo 4c4b28ea, solved cameras).  Plain python (runs in Blender and in the cloud checks).  WORLD frame (= registered: panel group
# lifted RDZ); build_glare (panel frame) subtracts RDZ.  u = |BL|.  Exec'd with G76 (dict: GLARE, V7, V76, WING, SHOULDER, P0, TILT).
#   tongue: the navy face ends at u_tip on its top line (wide photo: tip back-projected on the face plane at BL 0.612, WL = the v7 top
#     line), lower edge rounded up over tip_a;
#   bead: v7 lip inboard of sweep_u0, swings forward to the tip, then hugs the windshield foot (2.5 cm aft / 2.85 cm above the glass's
#     lowest edge - two-view triangulation BL 0.69-0.75) out to the pillar (end_u);
#   shelf (ear): ONE ruled light-grey surface per BL from the foot line (panel shoulder / panel-wing top edge on the face plane) up to the
#     face bottom (inboard of the tip) / the bead underside (outboard), between the trim diagonal (inboard; the soffit ends on it) and
#     the line from the wing's top corner to the bead end (outboard);
#   bar: the pale strip = a light bar on the wing's top edge.
import math
G_ = G76['GLARE']; V7_ = G76['V7']; V6 = G76['V76']; W_ = G76['WING']; SH_ = G76['SHOULDER']
RDZ = V7_['reg_dz']
_TL = math.radians(G76['TILT']); _P0 = (G76['P0'][0], G76['P0'][1], G76['P0'][2]+RDZ)
_PV = (0.0, -math.sin(_TL), math.cos(_TL)); _PN = (0.0, math.cos(_TL), math.sin(_TL))
def pp(u, v, d=0.0):
    return (_P0[0]+u, _P0[1]+v*_PV[1]+d*_PN[1], _P0[2]+v*_PV[2]+d*_PN[2])
def lerp(a, b, t): return tuple(x+(y-x)*t for x, y in zip(a, b))
def sstep(e0, e1, x):
    t = max(0.0, min(1.0, (x-e0)/(e1-e0))); return t*t*(3.0-2.0*t)
# ---- v7 lines (panel frame -> world)
def zt_p(u): return V7_['zt_c']-V7_['zt_k']*max(0.0, abs(u)-V7_['zt_u0'])
def lipy(u):
    t = max(0.0, min(1.0, (abs(u)-V7_['zt_u0'])/(V7_['lip_end_u']-V7_['zt_u0']))); return V7_['lipy_c']+(V7_['lipy_end']-V7_['lipy_c'])*t
def face_y_p(zp): return G_['lip_sta']-G_['lean_k']*(zp-G_['zb_c'])
# ---- windshield foot (GLASS_Cockpit lowest edge, straight in plan to the corner; measured 2026-10-14)
def glass(u):
    a = abs(u); g = V6['glass']
    return (g[0]+g[1]*(a-g[2]), g[3]+g[4]*(a-g[2]))          # (STA, WL) world
# ---- monotone cubic (PCHIP) through (x, y) knots
def pchip(X, Y):
    n = len(X); h = [X[i+1]-X[i] for i in range(n-1)]; dl = [(Y[i+1]-Y[i])/h[i] for i in range(n-1)]; m = [0.0]*n
    m[0] = dl[0]; m[-1] = dl[-1]
    for i in range(1, n-1):
        if dl[i-1]*dl[i] <= 0: m[i] = 0.0
        else:
            w1 = 2*h[i]+h[i-1]; w2 = h[i]+2*h[i-1]; m[i] = (w1+w2)/(w1/dl[i-1]+w2/dl[i])
    def f(x):
        if x <= X[0]: return Y[0]+m[0]*(x-X[0])
        if x >= X[-1]: return Y[-1]+m[-1]*(x-X[-1])
        i = max(k for k in range(n-1) if X[k] <= x); t = (x-X[i])/h[i]; t2 = t*t; t3 = t2*t
        return ((2*t3-3*t2+1)*Y[i]+(t3-2*t2+t)*h[i]*m[i]+(-2*t3+3*t2)*Y[i+1]+(t3-t2)*h[i]*m[i+1])
    return f
R_ = V7_['bead_r']; UT = V6['tip_u']; UA = V6['tip_a']; UE = V6['end_u']; US = V6['sweep_u0']; UH = V6['hug_u']
GA, GZ = V6['hug_dy'], V6['hug_dz']
def _bead_knots():
    # y: v7 lip-r to sweep_u0, the tip value, then glass foot + hug_dy; z: v7 top line + r to sweep_z1, then glass foot + hug_dz
    ky = [(US-0.05, lipy(US-0.05)-R_), (US, lipy(US)-R_), (UT, face_y_p(zt_p(UT))+V6['tip_dy']), (UH, glass(UH)[0]+GA),
          (UH+0.05, glass(UH+0.05)[0]+GA), (UE, glass(UE)[0]+GA), (UE+0.03, glass(UE+0.03)[0]+GA)]
    z0, z1 = V6['bz_blend']
    kz = [(z0-0.05, zt_p(z0-0.05)+R_+RDZ), (z0, zt_p(z0)+R_+RDZ), (z1, glass(z1)[1]+GZ), (UE, glass(UE)[1]+GZ), (UE+0.03, glass(UE+0.03)[1]+GZ)]
    return pchip([a for a, b in ky], [b for a, b in ky]), pchip([a for a, b in kz], [b for a, b in kz])
_BY, _BZ = _bead_knots()
def bead_c(u):
    """bead centre (STA, WL) world"""
    a = abs(u)
    if a <= US-0.05: return (lipy(a)-R_, zt_p(a)+R_+RDZ)
    y = _BY(a); z = _BZ(a) if a > V6['bz_blend'][0]-0.05 else zt_p(a)+R_+RDZ
    return (y, z)
# ---- face (tongue): face height h(u) = zt - zb, rounded to 0 at the tip
def zb_p(u):
    a = abs(u); zt_ = zt_p(a); u0 = UT-UA
    if a <= u0: return G_['zb_c']
    if a >= UT: return zt_
    h0 = zt_p(u0)-G_['zb_c']; x = (a-u0)/UA; h = h0*math.sqrt(max(0.0, 1.0-x*x))
    return zt_-h
def face_bot(u):
    zp = zb_p(u); return (face_y_p(zp), zp+RDZ)
def face_top(u):
    zp = zt_p(u); return (face_y_p(zp), zp+RDZ)
# ---- foot line: panel shoulder, then the panel-wing top edge, on the face plane (v at the shoulder / wing top, d = 0.0005)
def vtop(a):
    if a <= SH_[0][0]: return SH_[0][1]
    for (u1, v1), (u2, v2) in zip(SH_[:-1], SH_[1:]):
        if a <= u2: return v1+(v2-v1)*(a-u1)/(u2-u1)
    return W_['top_v0']+W_['top_slope']*(a-SH_[-1][0])
def foot(u):
    a = abs(u); p = pp(a, vtop(a), 0.0005); return (p[1], p[2])
def wing_corner_u():
    A = W_['arc_pts']; cu = SH_[-1][0]
    def s_arc(v):
        if v >= A[0][0]: return A[0][1]
        for (va, sa), (vb, sb) in zip(A[:-1], A[1:]):
            if vb <= v <= va: return sa+(sb-sa)*(v-va)/(vb-va)
        return A[-1][1]
    lo, hi = 0.0, 0.40
    for _ in range(60):
        m = 0.5*(lo+hi)
        if s_arc(W_['top_v0']+W_['top_slope']*m) > m: lo = m
        else: hi = m
    return cu+0.5*(lo+hi)
UW = wing_corner_u()
# ---- shelf top line K(u): face bottom to the tip, then the bead underside; blended over the tip
def _lip_bot(a):
    yb, zb = bead_c(a); return (yb-V6['k_dy'], zb-R_-V6['k_dz']*lipw(a))
def top_line(u):
    """face bottom inboard of the tip rounding, the lip bottom outboard of the tip (+ lip_ramp); straight across the tongue's rounded end
       (following the rounding folded the shelf)"""
    a = abs(u); u0 = UT-UA; u1 = UT+V6.get('lip_ramp', 0.03)
    if a <= u0: return face_bot(a)
    if a >= u1: return _lip_bot(a)
    f0 = face_bot(u0); f1 = _lip_bot(u1); t = (a-u0)/(u1-u0)
    return (f0[0]+(f1[0]-f0[0])*t, f0[1]+(f1[1]-f0[1])*t)
def lipw(a):
    """light lip under the bead: grows in over lip_ramp outboard of the tongue tip"""
    return max(0.15, sstep(UT, UT+V6.get('lip_ramp', 0.03), abs(a)))
def u_in(t): return V6['diag'][0]+(V6['diag'][1]-V6['diag'][0])*t
def u_out(t): return UW+(UE-UW)*t
def shelf(u, t):
    """shelf point (STA, WL) world at |BL| u, ruling parameter t (0 foot .. 1 top)"""
    f = foot(u); k = top_line(u); return (f[0]+(k[0]-f[0])*t, f[1]+(k[1]-f[1])*t)
def shelf_t_at_y(u, y):
    f = foot(u); k = top_line(u); return (y-f[0])/(k[0]-f[0])
def in_footprint(u, t):
    return 0.0 <= t <= 1.0 and u_in(t) <= u <= u_out(t)
# ---- airframe clamp: the photo shelf / wing corner lie up to 7 cm OUTSIDE our fuselage skin outboard of BL ~0.62 (frames at STA
#      3.156-3.35, 2026-10-14) -> the shelf keeps skin_clr below the skin's inner surface (G76['skin'](x, y) -> WL or None).  The shelf
#      is seen from BELOW (it faces aft-down, the pilot looks up at it); the airframe lining is pressed ABOVE it (towards the skin).
SKIN = G76.get('skin'); SKC = V6['skin_clr']
def _skin(sg, u, y):
    return SKIN(sg*abs(u), y) if SKIN is not None else None
def foot_c(u, sg=1.0):
    """wing / shoulder top edge on the face plane, clamped inside the skin (cap + riser + lining clearance below it)"""
    y, z = foot(u); s = _skin(sg, u, y+V6['riser'][0])
    if s is not None: z = min(z, s-SKC-V6['riser'][1])
    return (y, z)
def _ledge_w(u):
    return sstep(SH_[-1][0], SH_[-1][0]+0.015, abs(u))           # cap / riser ramp in from the panel crease
def rows(u, sg=1.0, nt=12):
    """shelf section at |BL| u, foot -> top: [cap aft-top corner, riser top] + nt ruled rows to the top line (skin-clamped).
       Returns [(t, STA, WL)] with t < 0 for the two riser rows."""
    a = abs(u); f = foot_c(a, sg); w = _ledge_w(a); (r0y, r0z), (r1y, r1z) = V6['cap_corner'], V6['riser']
    s0 = (f[0]+w*r0y, f[1]+w*r0z); s1 = (f[0]+w*r1y, f[1]+w*r1z); k = top_line(a); out = [(-0.2, s0[0], s0[1])]
    for i in range(nt+1):
        t = i/nt; y = s1[0]+(k[0]-s1[0])*t; z = s1[1]+(k[1]-s1[1])*t
        s = _skin(sg, a, y)
        if s is not None: z = min(z, s-SKC)
        out.append((t, y, z))
    return out
def shelf_c(u, t, sg=1.0):
    a = abs(u); f = foot_c(a, sg); w = _ledge_w(a); r1y, r1z = V6['riser']
    s1 = (f[0]+w*r1y, f[1]+w*r1z); k = top_line(a); y = s1[0]+(k[0]-s1[0])*t; z = s1[1]+(k[1]-s1[1])*t
    s = _skin(sg, a, y)
    if s is not None: z = min(z, s-SKC)
    return (y, z)
def shelf_z_at(u, y, sg=1.0):
    """shelf WL under STA y at |BL| u (riser rows included), None outside the footprint; second value t"""
    R = rows(u, sg)
    if y < R[0][1] or y > R[-1][1]: return None, None
    for (ta, ya, za), (tb, yb, zb) in zip(R[:-1], R[1:]):
        if ya <= y <= yb or yb <= y <= ya:
            f = 0.0 if abs(yb-ya) < 1e-9 else (y-ya)/(yb-ya); t = max(0.0, ta+(tb-ta)*f)
            if not (u_in(t) <= abs(u) <= u_out(t)): return None, t
            return za+(zb-za)*f, t
    return None, None
def cap_section(u, sg=1.0):
    """light cap bar on the wing top edge (the photo's pale strip): closed (STA, WL) loop"""
    f = foot_c(u, sg); w = _ledge_w(u)
    return [(f[0]+dy*w if dy > 0 else f[0]+dy, f[1]+dz*(w if dz > 0 else 1.0)) for dy, dz in V6['cap']]
