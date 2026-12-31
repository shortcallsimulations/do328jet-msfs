# DO328JET  -  empennage mesh generators (pure python; exec'd by build_emp.py after tail_geom.py into one namespace,
# or imported offline for tests).  Every generator returns (V, F) for a CLOSED, manifold solid.
# Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL.
import math
try:
    TG
except NameError:
    import tail_geom as _tg
    TG = _tg.__dict__
GAP = 0.006           # visible gap round every moving surface
LIP = 0.010           # fixed-skin overhang over the nose of a rudder / elevator (cove lip)
NCH = 40              # chordwise points per airfoil side (cosine spaced)

def cosine_u(n): return [0.5*(1-math.cos(math.pi*i/n)) for i in range(n+1)]
def naca_shape(u, closed=True):
    """NACA 4-digit thickness shape normalised to 1.0 at its maximum (u = 0.2998)"""
    u = min(max(u, 0.0), 1.0)
    a4 = -0.1036 if closed else -0.1015
    return (0.2969*math.sqrt(u)-0.1260*u-0.3516*u*u+0.2843*u**3+a4*u**4)/0.100246
def naca_yt(u, t):     # half thickness / chord
    return 0.5*t*naca_shape(u)

def close_loft(rings, cap0='ngon', cap1='ngon', pole0=None, pole1=None):
    """rings: list of equal-length closed point loops (3D). Returns V, F (closed solid)."""
    V = []; F = []; idx = []
    L = len(rings[0])
    for r in rings:
        assert len(r) == L
        idx.append(len(V)); V += [tuple(float(c) for c in p) for p in r]
    for a, b in zip(idx[:-1], idx[1:]):
        for k in range(L):
            k2 = (k+1) % L; F.append((a+k, a+k2, b+k2, b+k))
    if pole0 is not None:
        p = len(V); V.append(pole0); a = idx[0]
        for k in range(L): F.append((p, a+(k+1) % L, a+k))
    elif cap0: F.append(tuple(idx[0]+k for k in reversed(range(L))))
    if pole1 is not None:
        p = len(V); V.append(pole1); a = idx[-1]
        for k in range(L): F.append((p, a+k, a+(k+1) % L))
    elif cap1: F.append(tuple(idx[-1]+k for k in range(L)))
    return V, F

# ------------------------------------------------------------------------------------------------ FIN (fixed + rudder base)
def fin_half(z, x):
    """fin half-thickness at height z, STA x (0 outside the chord)"""
    le = TG['fin_le'](z); te = TG['fin_te'](z); c = te-le
    if c <= 1e-6: return 0.0
    u = (x-le)/c
    if u <= 0 or u >= 1: return 0.0
    return TG['fin_tmax'](z)*naca_shape(u)
def fin_ring(z, n=NCH):
    le = TG['fin_le'](z); te = TG['fin_te'](z); c = te-le; tm = TG['fin_tmax'](z); us = cosine_u(n)
    up = [(tm*naca_shape(u), le+u*c, z) for u in reversed(us)]           # TE -> LE on +X
    lo = [(-tm*naca_shape(u), le+u*c, z) for u in us[1:-1]]              # LE -> TE on -X
    return up+lo
def fin_z_stations():
    zs = [3.20, 3.30]+[3.40+0.10*i for i in range(35)]
    zs += [3.3518, 3.4312, 4.4575, 5.10, 6.3623, 6.4089, 6.8774, 6.93, 7.0, 7.05, 7.10, 7.15, 7.187, 7.23, 7.30, 7.3538,
           7.40, 7.45, 7.50, 7.55, 7.60, 7.65, 7.70, 7.73, 7.75, 7.77, 7.785, 7.795, 7.801, 7.8045]
    zs = sorted(set(round(z, 4) for z in zs if 3.2 <= z <= 7.8045))
    out = []
    for z in zs:
        if not out or z-out[-1] > 0.004: out.append(z)
    return out
def fin_base():
    rings = [fin_ring(z) for z in fin_z_stations()]
    return close_loft(rings)

# ------------------------------------------------------------------------------------------------ HT base (full span)
def ht_half(b, x):
    le = TG['ht_le'](b); te = TG['ht_te'](b); c = te-le
    if c <= 1e-6: return 0.0
    u = (x-le)/c
    if u <= 0 or u >= 1: return 0.0
    return naca_yt(u, TG['HT_TC_ROOT'])*c
def ht_ring(b, n=NCH):
    le = TG['ht_le'](b); te = TG['ht_te'](b); c = te-le; t = TG['HT_TC_ROOT']; us = cosine_u(n)
    up = [(b, le+u*c, TG['ht_zc'](le+u*c)+naca_yt(u, t)*c) for u in reversed(us)]
    lo = [(b, le+u*c, TG['ht_zc'](le+u*c)-naca_yt(u, t)*c) for u in us[1:-1]]
    return up+lo
def ht_b_stations():
    tip = TG['HT_TIP']
    bs = [0.0, 0.06, 0.123, 0.146, 0.1692, 0.20, 0.283, 0.40]+[0.4+0.2*i for i in range(1, 14)]
    bs += [3.0, 3.048, 3.086, 3.12, 3.16, 3.20, 3.24, 3.28, 3.31, 3.33, 3.345, 3.355, tip]
    bs = sorted(set(round(b, 4) for b in bs if 0 <= b <= tip))
    return [-b for b in reversed(bs[1:])]+bs
def ht_base():
    rings = [ht_ring(b) for b in ht_b_stations()]
    def pole(r, s):
        return (s*(TG['HT_TIP']+0.008), sum(p[1] for p in r)/len(r), sum(p[2] for p in r)/len(r))
    return close_loft(rings, pole0=pole(rings[0], -1), pole1=pole(rings[-1], 1))

# ------------------------------------------------------------------------------------------------ cutters
def poly_offset(P, d):
    n = len(P); A = sum(P[i][0]*P[(i+1) % n][1]-P[(i+1) % n][0]*P[i][1] for i in range(n))
    s = 1.0 if A > 0 else -1.0
    out = []
    for i in range(n):
        p0 = P[i-1]; p1 = P[i]; p2 = P[(i+1) % n]
        e1 = (p1[0]-p0[0], p1[1]-p0[1]); e2 = (p2[0]-p1[0], p2[1]-p1[1])
        l1 = math.hypot(*e1) or 1e-9; l2 = math.hypot(*e2) or 1e-9
        n1 = (s*e1[1]/l1, -s*e1[0]/l1); n2 = (s*e2[1]/l2, -s*e2[0]/l2)
        bx, by = n1[0]+n2[0], n1[1]+n2[1]; bl = math.hypot(bx, by)
        if bl < 1e-9: bx, by, bl = n1[0], n1[1], 1.0
        bx /= bl; by /= bl
        m = d/max(bx*n1[0]+by*n1[1], 0.35)
        out.append((p1[0]+bx*m, p1[1]+by*m))
    return out
def nose_prof(xh, half, te, zc=0.0, nc=24, big=0.6, kx=1.0, r=None):
    """2D profile (x = chordwise, v = thickness dir) of a hinged surface: nose semicircle round (xh, zc), radius
    half-LIP, open to the trailing edge (+x).  Same layout as ctrl_geom.ail_prof.
    v12: kx = 1/cos(axis tilt) stretches the arc chordwise so that, for a hinge axis tilted in the section plane
    (rudder 26.7 deg, rudder tabs 21.3 deg), the nose is a true circular cylinder ROUND THE AXIS (horizontal sections of
    it are ellipses) and rotates inside its cove without touching.  r overrides the radius (measured square to the axis):
    a horn balance's front face is such an arc round the hinge axis with r = its distance ahead of the axis."""
    if r is None: r = max(half-LIP, 0.004)
    arc = [(xh-kx*r*math.sin(math.pi*k/nc), zc+r*math.cos(math.pi*k/nc)) for k in range(nc+1)]   # top -> nose -> bottom
    return [(xh, zc+big), (te+0.3, zc+big), (te+0.3, zc-big), (xh, zc-big)]+arc[::-1]
def cut_prof(xs, te, zc=0.0, big=0.6):
    """straight (tab) cut at xs"""
    return [(xs, zc+big), (te+0.3, zc+big), (te+0.3, zc-big), (xs, zc-big)]
def loft_cutter(stations, prof_fn, place, gap=0.0, zover=None):
    """stations: list of span params; prof_fn(s)->2D closed profile; place(s, p2d)->3D point.
       gap: offset outward + extend the span ends.  zover: {index: fn(p3d)->p3d} per-ring vertex override"""
    rings = []
    for i, s in enumerate(stations):
        P = prof_fn(s)
        if gap: P = poly_offset(P, gap)
        R = [place(s, p) for p in P]
        if zover and i in zover: R = [zover[i](q) for q in R]
        rings.append(R)
    return close_loft(rings)

# ---- fin cutters: profile in (STA, BL), placed at height z
def _fin_place(z, p): return (p[1], p[0], z)
KX_RUD = 1.0/math.cos(TG['HINGE_TILT'])
KX_TAB = 1.0/math.cos(TG['TAB_TILT'])
def rud_prof(z):
    """rudder section at height z: round nose on the hinge axis below the horn; above the horn's lower gap (WL 7.51)
    the horn balance, whose front face is an arc ROUND THE HINGE AXIS through the photo front edge (horn_x)"""
    zz = min(z, 7.80); xh = TG['hinge_x'](z)
    if z < TG['HORN0'][1]:
        return nose_prof(xh, fin_half(zz, xh), TG['fin_te'](zz), kx=KX_RUD)
    rp = (xh-TG['horn_x'](z))/KX_RUD                       # horn reach ahead of the axis, square to the axis
    return nose_prof(xh, 0.0, TG['fin_te'](zz), kx=KX_RUD, r=rp)
def rudder_cutter(gap=0.0):
    """ONE-PIECE rudder (photos: continuous trailing edge past the HT): crown -> top, horn above WL 7.51.
    v12: the whole rudder moves (no fixed band round the HT root); for the gap-grown cutter the horn step is moved down
    by 1.8 x gap so the fixed cap's top face clears the horn's lower face (it dips ~6 mm at 24 deg about the tilted axis)"""
    zh = TG['HORN0'][1]-(1.8*gap if gap > 0 else 0.0)
    zs = [3.30, 3.50]+[3.6+0.2*i for i in range(17)]+[6.93, 7.10, 7.23, 7.30, 7.40, zh-0.002, zh+0.002, 7.55, 7.60, 7.65, 7.72, 7.78, 7.95]
    zs = sorted(set(round(z, 4) for z in zs))
    def bottom(q):                                         # bottom rib follows the cone crown (v12.1: +12 mm clear; at 6 mm
        return (q[0], q[1], TG['crown_at'](q[1])+0.012-gap)   # the bottom just aft of the hinge dipped ~8 mm at 24 deg)
    return loft_cutter(zs, rud_prof, _fin_place, gap, zover={0: bottom})
def rudder_slot(grow=0.0):
    """slot round the HT root: the rudder's nose region between WL 6.93 and 7.23, from ahead of the hinge back to
    STA 22.42 (just aft of the HT root / elevator inboard TE corners), stays FIXED; the rudder runs past behind it.
    grow > 0: cutter for the rudder (gap round the band); grow < 0: the fixed band itself (shrunk by the gap)"""
    z0, z1 = TG['RUD_LO_TOP'], TG['RUD_UP_BOT']
    x1 = TG['RUD_SLOT_X']
    def pf(z, n=24):
        xh = TG['hinge_x'](z)
        rp = (x1-xh)/KX_RUD+grow                           # v12: aft face = arc round the hinge axis (the rudder strip
        vm = min(0.6, 0.995*rp)                             # behind it slides along it when the rudder swings)
        arc = [(xh+KX_RUD*math.sqrt(max(rp*rp-v*v, 0.0)), v) for v in [vm-2*vm*k/n for k in range(n+1)]]
        return [(xh-0.25, -vm), (xh-0.25, vm)]+arc
    zs = [z0-grow, 0.5*(z0+z1), z1+grow]
    return loft_cutter(zs, pf, _fin_place, 0.0)
def rudder_foot_cut():
    """v12: cut-out of the rudder's lower leading edge (photos) - prism through the rudder thickness"""
    P = TG['RUD_FOOT_CUT']
    r0 = [(-0.5, y, z) for (y, z) in P]; r1 = [(0.5, y, z) for (y, z) in P]
    return close_loft([r0, r1])
def _hull(P):
    P = sorted(set((round(x, 6), round(y, 6)) for x, y in P))
    def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo = []; up = []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1]+up[:-1]
def _resample(loop, n):
    """closed loop -> n points evenly by arc length, starting at the rearmost (max x) point"""
    i0 = max(range(len(loop)), key=lambda i: (loop[i][0], -abs(loop[i][1])))
    L = loop[i0:]+loop[:i0]+[loop[i0]]
    seg = [math.hypot(L[i+1][0]-L[i][0], L[i+1][1]-L[i][1]) for i in range(len(L)-1)]; tot = sum(seg)
    out = []; acc = 0.0; j = 0
    for k in range(n):
        t = tot*k/n
        while j < len(seg)-1 and acc+seg[j] < t: acc += seg[j]; j += 1
        f = (t-acc)/seg[j] if seg[j] > 1e-12 else 0.0
        out.append((L[j][0]+f*(L[j+1][0]-L[j][0]), L[j][1]+f*(L[j+1][1]-L[j][1])))
    return out
RUD_MAX = 24.0
def rudder_sweep_cutter(z0=6.84, z1=7.42, amax=RUD_MAX+2.0, gap=0.010, n=96):
    """v12: plan-view region swept by the rudder section at the HT (hinge -> TE, rotated -amax..+amax round the hinge,
    convex hull, + gap).  Subtracted from the HT centre section and the elevators: the HT root behind the hinge opens
    up for the rudder and each elevator's inboard TE corner gets the small chamfer the rudder travel needs."""
    rings = []
    for z in (z0, 0.5*(z0+z1), z1):
        h = TG['hinge_x'](z); te = TG['fin_te'](z); pts = []
        sec = []
        for k in range(41):
            x = h+(te-h)*k/40; t = fin_half(z, x)
            sec += [(x-h, t+gap), (x-h, -t-gap)]
        r = fin_half(z, h)+gap
        sec += [(-r*math.sin(math.pi*k/12), r*math.cos(math.pi*k/12)) for k in range(13)]
        sec += [(te-h+gap, 0.0)]
        for a in range(-int(amax), int(amax)+1, 1):
            ca = math.cos(math.radians(a)); sa = math.sin(math.radians(a))
            pts += [(h+u*ca-v*sa, u*sa+v*ca) for (u, v) in sec]
        hull = _resample(_hull(pts), n)
        rings.append([(q[1], q[0], z) for q in hull])
    return close_loft(rings)
def tab_cutter(z0, z1, gap=0.0, zlo=None, zhi=None):
    zs = [z0]+[z0+(z1-z0)*k/6 for k in range(1, 6)]+[z1]
    if gap: zs[0] -= gap; zs[-1] += gap
    def pf(z):                                             # v12: round nose on the tab hinge (was a straight cut)
        zz = min(max(z, 3.36), 7.8); xt = TG['tab_x'](z)
        return nose_prof(xt, fin_half(zz, xt), TG['fin_te'](zz), kx=KX_TAB)
    zov = {}
    if zlo: zov[0] = lambda q: (q[0], q[1], zlo(q[1])-gap)
    if zhi: zov[len(zs)-1] = lambda q: (q[0], q[1], zhi(q[1])+gap)
    return loft_cutter(zs, pf, _fin_place, gap, zover=zov)
def _line_z(p, q): return lambda x: p[1]+(q[1]-p[1])*(x-p[0])/(q[0]-p[0])
def spring_tab_cutter(gap=0.0):
    zsplit = _line_z(*TG['TAB_SPLIT'])
    return tab_cutter(3.25, TG['SPRING_TAB'][1], gap, zhi=lambda x: zsplit(x))
def trim_tab_cutter(gap=0.0):
    zsplit = _line_z(*TG['TAB_SPLIT']); ztop = _line_z(*TG['TAB_TOP'])
    return tab_cutter(TG['TRIM_TAB'][0], TG['TRIM_TAB'][1], gap, zlo=lambda x: zsplit(x), zhi=lambda x: max(ztop(x), 6.30))

# ---- HT cutters: profile in (STA, WL), placed at BL b*side
def _ht_place(side):
    return lambda b, p: (side*b, p[0], p[1])
def elev_prof(b):
    bb = min(b, TG['HT_TIP']-0.002)
    xh = TG['ELEV_X']; zc = TG['ht_zc'](xh)
    if bb <= TG['ELEV_B1']:
        return nose_prof(xh, ht_half(bb, xh), TG['ht_te'](bb), zc)
    # v12: tip horn balance - front face is an arc round the elevator hinge axis (was a nose centred on the horn front)
    return nose_prof(xh, 0.0, TG['ht_te'](bb), zc, r=xh-TG['HORN_X'])
def elevator_cutter(side, gap=0.0):
    b0, b1 = TG['ELEV_B0'], TG['ELEV_B1']
    bh = b1-(1.5*gap if gap > 0 else 0.0)                 # v12: horn step moved inboard on the grown cutter (no coincident faces)
    def prof(b): return elev_prof(b if b < bh else max(b, b1+0.001))
    bs = [b0-gap, 0.30, 0.6, 1.0, 1.4, 1.8, 2.2, 2.6, 2.9, bh-0.002, bh+0.002, 3.15, 3.22, 3.28, 3.33, TG['HT_TIP']+0.05]
    return loft_cutter(bs, prof, _ht_place(side), gap)
def etab_cutter(side, gap=0.0):
    b0, b1 = TG['ETAB_B']
    bs = [b0-gap]+[b0+(b1-b0)*k/5 for k in range(1, 5)]+[b1+gap]
    def pf(b):
        xs = TG['etab_x'](b); return cut_prof(xs, TG['ht_te'](b), TG['ht_zc'](xs))
    return loft_cutter(bs, pf, _ht_place(side), gap)

# ------------------------------------------------------------------------------------------------ dorsal fin
_DFI = {}
def _df_top_inv(z):
    """station where the dorsal top line (rising fillet, then the fin LE) reaches height z; None below the fillet"""
    k0 = TG['FIN_KINK']
    if z >= k0[1]: return TG['fin_le'](z)
    if z < 3.99: return None
    key = round(z, 5)
    if key in _DFI: return _DFI[key]
    lo, hi = 17.0, k0[0]
    if TG['df_top'](lo) > z: _DFI[key] = None; return None
    for _ in range(40):
        m = 0.5*(lo+hi)
        if TG['df_top'](m) < z: lo = m
        else: hi = m
    _DFI[key] = 0.5*(lo+hi); return _DFI[key]
def df_ring(y, n_cap=10):
    T = TG['df_top'](y); w = max(TG['df_hw'](y), 0.004)
    # buried bottom: v12.2 kept above the cabin ceiling lining (WL 3.595 at the crown) over the cabin (y <= 15.35);
    # aft (baggage compartment / cone) it blends back to 0.12 below the crown
    zb = TG['crown_at'](y)-(0.073+0.047*TG['sstep'](15.35, 16.0, y)) if y > 15.35 else 3.615
    rc = min(0.9*w, max(T-zb-0.05, 0.01))
    k = TG['sstep'](18.30, 18.85, y)                       # top hugs the fin LE near the aft end
    rc = rc*(1-k)+0.07*k
    T = T-0.03*k
    pts = []
    for i in range(n_cap+1):                                # top centre -> side (+X)
        th = 0.5*math.pi*i/n_cap; pts.append((w*math.sin(th), y, T-rc*(1-math.cos(th))))
    for t in (0.33, 0.66):
        pts.append((w, y, (T-rc)+(zb+0.04-(T-rc))*t))
    pts += [(w*0.97, y, zb+0.04), (w*0.6, y, zb)]
    # v12.4b (2026-10-07): approaching the kink the dorsal's top ridge takes the fin's own LE section, measured back from the
    # dorsal top line (where the top line reaches that height), so the ridge narrows smoothly into the fin LE at the kink instead
    # of being pinched there.
    kr = TG['sstep'](17.70, 18.25, y)
    if kr > 0:
        cl = []
        for (x, yy, z) in pts:
            yt = _df_top_inv(z)
            if yt is not None and y >= yt:
                c = max(TG['fin_te'](z)-TG['fin_le'](z), 0.5); t = TG['fin_tmax'](z)*naca_shape(min((y-yt)/c, 1.0))
                x = x*(1-kr)+min(x, t)*kr
            cl.append((x, yy, z))
        pts = cl
    # aft end: blend every point into the fin's own section so the fillet runs out INSIDE the fin skin (no end step)
    kc = TG['sstep'](18.40, 18.95, y)
    if kc > 0:
        cl = []
        for (x, yy, z) in pts:
            fh = max(fin_half(z, y)-0.004, 0.0)
            cl.append((x*(1-kc)+min(x, fh)*kc, yy, z))
        pts = cl
    # v12.4 (2026-10-07, the author's sim shot: the dorsal fin hid the lower end of the fin LE de-icer boot): above WL 4.30 every
    # point inside the fin's chord is pulled under the fin skin (4 mm) by WL 4.45, so the fillet runs out just below the boot's
    # lower edge (WL 4.4575 at the kink) and the boot shows from the kink up, as on D-CDAX ('Dorsal Fin.JPG').
    if y >= 18.0:
        cl = []
        for (x, yy, z) in pts:
            kz = TG['sstep'](4.38, 4.452, z); f0 = fin_half(z, y)
            if kz > 0 and f0 > 0:
                fh = max(f0-0.004, 0.0); x = x*(1-kz)+min(x, fh)*kz
            cl.append((x, yy, z))
        pts = cl
    # no near-coincident skins (the sim z-fights a few mm): where the fillet lies within 4 mm of the fin skin, put it 4 mm inside
    if y >= 18.2:
        cl = []
        for (x, yy, z) in pts:
            fh = fin_half(z, y)
            if fh > 0 and abs(x-fh) < 0.004: x = max(fh-0.004, 0.0)
            cl.append((x, yy, z))
        pts = cl
    half = pts
    return half+[(0.0, y, zb)]+[(-x, yy, z) for (x, yy, z) in reversed(half[1:])]
def dorsal_fin():
    ys = [12.13, 12.16, 12.22, 12.30, 12.40, 12.489, 12.7, 13.0, 13.4, 13.8, 14.2, 14.6, 15.0, 15.5, 16.0, 16.5, 16.9,
          17.1, 17.3, 17.5, 17.7, 17.9, 18.1, 18.3, 18.45, 18.6, 18.72, 18.85, 18.95, 19.05]
    # v12.4: dense rings round the kink so the run-out under the fin skin is sharp (the boot starts at the kink)
    ys = sorted(set(ys+[18.36, 18.40, 18.43, 18.45, 18.46, 18.4684, 18.475, 18.485, 18.50, 18.52, 18.55, 18.58]))
    rings = [df_ring(y) for y in ys]
    r0 = rings[0]; r1 = rings[-1]
    pole0 = (0.0, 12.10, sum(p[2] for p in r0)/len(r0))
    return close_loft(rings, pole0=pole0, cap1='ngon')

# ------------------------------------------------------------------------------------------------ ventral strakes
def _bez(p0, p1, p2, p3, n):
    return [TG['bez3'](p0, p1, p2, p3, i/n) for i in range(n+1)]
def strake_outline():
    """side-projected lower edge of the strake: Bezier 'v' then 'y' segments of the FC path"""
    a = (17.8582, 2.0098); b1 = (18.224, 1.8543); e1 = (18.6743, 1.928)
    c1 = (18.9329, 1.9703); e2 = (20.0172, 2.2444)
    return _bez(a, a, b1, e1, 30)+_bez(e1, c1, e2, e2, 30)[1:]
def cone_section(y):
    """(top, bot, hw) of the new cone at STA y (model values)"""
    return (TG['cone_top'](y, 3.70), TG['cone_bot'](y, 1.30), TG['cone_hw'](y, 1.2))
def cone_x_at(y, z):
    """|BL| of the cone's LOWER-half ellipse surface at height z"""
    t, bo, w = cone_section(y); zc = 0.5*(t+bo); a = zc-bo
    q = (zc-z)/a
    return w*math.sqrt(max(1.0-q*q, 0.0))
def strake(side, n_c=14):
    an = math.radians(TG['VS_ANHEDRAL']); cs, sn = math.cos(an), math.sin(an)
    r0, r1 = TG['VS_ROOT']
    zroot = lambda y: r0[1]+(r1[1]-r0[1])*(y-r0[0])/(r1[0]-r0[0])
    out = strake_outline()
    # span s(y) along the lower edge
    sp = [(y, (zroot(y)-z)/sn) for (y, z) in out]
    s_tip = max(s for _, s in sp[len(sp)//2:])
    s_le_end = sp[30][1]                                    # end of the leading-edge curve (18.674)
    def le_at(s):                                           # first point of the LE curve reaching span s
        for (y, ss) in sp[:31]:
            if ss >= s: return y
        return sp[30][0]
    ae0 = (20.0172, s_tip); ae1 = (r1[0], 0.0)             # aft edge (straight), tip -> root end
    def te_at(s): return ae1[0]+(ae0[0]-ae1[0])*s/s_tip
    t_half = 0.5*TG['VS_T']
    ss = [-0.06, 0.0, 0.05, 0.12, 0.2, 0.28, 0.36, 0.44, 0.50, 0.535, min(s_le_end, s_tip)-0.005]
    rings = []
    for s in ss:
        sl = max(s, 0.0)
        le = le_at(sl); te = te_at(sl); c = max(te-le, 0.02); us = cosine_u(n_c)
        R = []
        def P(u, v):
            y = le+u*c; xr = cone_x_at(y, zroot(y))
            return (side*(xr+s*cs+v*sn), y, zroot(y)-s*sn+v*cs)
        up = [P(u, t_half*naca_shape(u, closed=False)*0.999+0.0015) for u in reversed(us)]
        lo = [P(u, -(t_half*naca_shape(u, closed=False)*0.999+0.0015)) for u in us[1:-1]]
        R = up+lo
        if side < 0: R = R[::-1]
        rings.append(R)
    return close_loft(rings), s_tip

# ------------------------------------------------------------------------------------------------ checks (offline)
def manifold_report(V, F):
    from collections import Counter
    E = Counter()
    for f in F:
        for i in range(len(f)):
            a, b = f[i], f[(i+1) % len(f)]
            E[(min(a, b), max(a, b))] += 1
    bad = sum(1 for v in E.values() if v != 2)
    return dict(verts=len(V), faces=len(F), edges=len(E), nonmanifold=bad)
