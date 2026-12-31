# DO328JET - dorsal fin v3 PROPOSAL geometry (2026-10-14).  Pure python; exec'd after tail_geom.py + emp_mesh.py into one
# namespace (NS, with NS['TG'] = NS).  Nothing in tail_geom / emp_mesh is changed: this file adds df_top3 / df_ring3 /
# dorsal_fin3 / chamfer_boot3 and leaves the v12.4 dorsal (EMP_DorsalFin) alone.
#
# Why: two independently solved side photos (D-BADA LH, camera from 18 cabin points, rms 3.4 px; OE-LJR LH, 17 points,
# rms 2.6 px) both put the dorsal top line well above the TMJ Flight Controls GA line the v8-v12 model follows:
#   STA 14.3-18.1 the two photos agree within 1-3 cm; vs the model +0.10 @14.5, +0.17 @15, +0.26 @16, +0.39 @17, +0.41 @18.
#   The fillet is a STRAIGHT chamfer (BADA top line + LE rows, slope 0.775 = 37.8 deg, rms 6 mm) from a knee at ~STA 18.1 /
#   WL 4.64 up to a corner on the fin LE at STA 19.37 / WL 5.62 (GA: corner at 18.47 / 4.46).  The fin LE above it matches
#   the model within 1-7 cm (BADA, white boot included), so the cameras are good at the tail.
#   OE-LJR shows a grey strip (de-icer boot?) along the chamfer from the knee to the corner, continuous with the fin LE boot;
#   on D-BADA the chamfer edge strip is painted yellow (seam visible) and the white fin boot starts at the corner.
#   STA 12.2-14.3: OE-LJR ~4.00 (model 3.908); D-BADA reads 4.02-4.13 there (wing / fairing behind?) - LJR used.
# TMJ Structures: "An increased dorsal fin improves the flight performance" - the GA line may be the 328-100's smaller fin
# (INFERRED).  Plan widths (df_hw, GA top view) and the section logic are kept from v12.4; only the side profile changes.
import math
TG = NS = globals().get('NS', globals())
_line_at = TG['line_at']; _sstep = TG['sstep']; _poly = TG['poly_fn']; _bez = TG['bez_pts']
FIN_KINK_OLD = (18.4684, 4.4575)
_LE_SLOPE = (TG['FIN_LE_TOP'][1]-FIN_KINK_OLD[1])/(TG['FIN_LE_TOP'][0]-FIN_KINK_OLD[0])
CH_M, CH_C = 0.7750728, -9.3961602                     # chamfer z = m*y + c (photo fit)
KINK3_Y = (CH_C-FIN_KINK_OLD[1]+_LE_SLOPE*FIN_KINK_OLD[0])/(_LE_SLOPE-CH_M)
KINK3 = (KINK3_Y, FIN_KINK_OLD[1]+_LE_SLOPE*(KINK3_Y-FIN_KINK_OLD[0]))   # on the fin LE line -> fin_le() unchanged
DY, DZ = KINK3[0]-FIN_KINK_OLD[0], KINK3[1]-FIN_KINK_OLD[1]
_MID = [[14.3, 4.015], [14.4, 4.022], [14.5, 4.034], [14.6, 4.049], [14.7, 4.063], [14.8, 4.076], [14.9, 4.089], [15.0, 4.101],
        [15.1, 4.113], [15.2, 4.124], [15.3, 4.136], [15.4, 4.147], [15.5, 4.158], [15.6, 4.17], [15.7, 4.181], [15.8, 4.192],
        [15.9, 4.203], [16.0, 4.216], [16.1, 4.229], [16.2, 4.242], [16.3, 4.252], [16.4, 4.263], [16.5, 4.274], [16.6, 4.289],
        [16.7, 4.307], [16.8, 4.327], [16.9, 4.347], [17.0, 4.368], [17.1, 4.389], [17.2, 4.411], [17.3, 4.435], [17.4, 4.46],
        [17.5, 4.486], [17.6, 4.511], [17.7, 4.537], [17.8, 4.563], [17.9, 4.59]]   # mean of both photos, 5-pt smoothed
_FWD = [(11.80, 3.84), (11.925, 3.905), (12.20, 3.935), (12.35, 3.945), (12.50, 3.985), (12.80, 4.000), (13.40, 4.005), (14.00, 4.010)]
_K0 = (17.9, 4.590); _K3 = (18.35, CH_M*18.35+CH_C)                 # knee: mid-profile slope -> chamfer slope
_KNEE = (_K0, (_K0[0]+0.15, _K0[1]+0.15*0.265), (_K3[0]-0.15, _K3[1]-0.15*CH_M), _K3)
_DF3 = list(_FWD)+[tuple(p) for p in _MID[:-1]]+_bez(_KNEE, 24)+[(y, CH_M*y+CH_C) for y in (18.5, 18.7, 18.9, 19.1, 19.3)]+[KINK3]
_df3_raw = _poly(_DF3)
def df_top3(y):
    if y <= KINK3[0]: return _df3_raw(y)
    return _line_at(KINK3, TG['FIN_LE_TOP'], y, 0, 1)
def df_hw3(y):
    return TG['df_hw'](y)                               # GA plan (constant 0.236 aft of 19.0)
_DFI3 = {}
def _df_top_inv3(z):
    if z >= KINK3[1]: return TG['fin_le'](z)
    key = round(z, 5)
    if key in _DFI3: return _DFI3[key]
    lo, hi = 12.2, KINK3[0]                             # v3b: whole rising line (v3: from 17.0 -> ledge at WL 4.37)
    if df_top3(lo) > z: _DFI3[key] = None; return None
    for _ in range(44):
        m = 0.5*(lo+hi)
        if df_top3(m) < z: lo = m
        else: hi = m
    _DFI3[key] = 0.5*(lo+hi); return _DFI3[key]
DF3_YE = 19.55                                         # dorsal ends ON the fin skin here (fin panel bakes start at 19.62)
UNION_K = 0.04
FIN_CUT3 = dict(y0=16.5, y1=DF3_YE, z0=2.6, z1=None, x=0.7)   # z1 = corner height (set below)
def _smax(a, b, k):
    if k <= 1e-9: return max(a, b)
    h = max(k-abs(a-b), 0.0)/k; return max(a, b)+h*h*k*0.25
def df_ring3(y, n_cap=16):
    """emp_mesh.df_ring (v12.4) with the new top line and every kink-related range shifted by (DY, DZ)"""
    fin_half = NS['fin_half']; naca_shape = NS['naca_shape']
    T = df_top3(y); w = max(df_hw3(y), 0.004)
    zb = TG['crown_at'](y)-(0.073+0.047*_sstep(15.35, 16.0, y)) if y > 15.35 else 3.615
    rc = min(0.9*w, max(T-zb-0.05, 0.01))
    k = _sstep(18.30+DY, 18.85+DY, y)
    rc = rc*(1-k)+0.07*k
    T = T-0.03*k
    pts = []
    for i in range(n_cap+1):
        th = 0.5*math.pi*i/n_cap; pts.append((w*math.sin(th), y, T-rc*(1-math.cos(th))))
    for t in [i/13 for i in range(1, 13)]:                # v12.4 had 2 wall points; the walls now carry the fin surface too
        pts.append((w, y, (T-rc)+(zb+0.04-(T-rc))*t))
    pts += [(w*0.97, y, zb+0.04), (w*0.6, y, zb)]
    # the chamfer is a swept leading edge: from the knee on, the ridge takes the fin's LE section measured back from the top line
    kr = _sstep(17.95, 18.30, y)
    if kr > 0:
        cl = []
        for (x, yy, z) in pts:
            yt = _df_top_inv3(z)
            if yt is not None and y >= yt:
                # fin LE section measured back from the chamfer, held at the fin's max thickness further back (v3b: no ledge)
                le = TG['fin_le'](z); c = max(TG['fin_te'](z)-le, 0.5)
                # v3b: towards DF3_YE the section's reference edge slides from the chamfer back onto the fin LE, so the LE region
                # becomes the fin's own section by the end ring (fades in over 10 cm behind the fin LE line - no jump there)
                ye = yt+max(le-yt, 0.0)*_sstep(DF3_YE-0.55, DF3_YE-0.05, y)*_sstep(0.0, 0.10, y-le)
                t = TG['fin_tmax'](z)*naca_shape(min((y-ye)/c, 0.2998))
                f = kr*_sstep(3.93, 4.25, z); x = x*(1-f)+min(x, t)*f
            cl.append((x, yy, z))
        pts = cl
    # v3b (the author: "smoothness of the new mesh ... seam between dorsal and tail"): no more running out UNDER the fin skin.  Below the
    # corner height the dorsal skin is the smooth union of its own section and the fin's (polynomial smooth max, blend 4 cm), and it
    # takes the fin's surface exactly by DF3_YE; the fin (+ its boot) is cut away inside the box STA <= DF3_YE, WL <= corner
    # (FIN_CUT3), so one continuous skin carries the fillet into the fin with no intersection line.  Above the corner the dorsal
    # stays 4 mm under the fin skin as before.
    ZC = KINK3[1]; ry = _sstep(DF3_YE-0.55, DF3_YE-0.05, y)
    cl = []
    for (x, yy, z) in pts:
        fh = fin_half(z, y)
        if fh > 0:
            if z >= ZC:
                x = min(x, max(fh-0.004, 0.0))
            else:
                f = ry*_sstep(0.10, 0.16, fh)               # only the thick part (the LE region is handled by the edge slide above)
                x = x*(1-f)+min(x, max(fh-UNION_K-0.002, 0.0))*f
                ke = UNION_K*_sstep(0.0, 0.03, fh)*(1.0-_sstep(ZC-0.25, ZC-0.02, z))
                x = _smax(x, fh, ke)
        cl.append((x, yy, z))
    half = cl
    return half+[(0.0, y, zb)]+[(-x, yy, z) for (x, yy, z) in reversed(half[1:])]
DF3_STATIONS = sorted(set([12.13, 12.16, 12.22, 12.30, 12.40, 12.489, 12.7, 13.0, 13.4, 13.8, 14.2, 14.6, 15.0, 15.5, 16.0, 16.5,
                           16.9, 17.1, 17.3, 17.5, 17.7, round(KINK3[0], 4), DF3_YE]
                          + [round(17.8+0.025*i, 3) for i in range(70) if 17.8+0.025*i < DF3_YE-0.005]))
FIN_CUT3['z1'] = KINK3[1]
def dorsal_fin3():
    rings = [df_ring3(y) for y in DF3_STATIONS]
    r0 = rings[0]
    pole0 = (0.0, 12.10, sum(p[2] for p in r0)/len(r0))
    return NS['close_loft'](rings, pole0=pole0, cap1='ngon')
# ------------------------------------------------------------------ chamfer boot (OE-LJR grey strip): knee -> corner
BOOT3 = dict(y0=18.12, back=0.13, proud=0.0022, under=0.0015)
def _half_section(y):
    r = df_ring3(y); n = len(r)//2
    return r[:n]                                        # top centre -> side (+X) ... -> buried bottom
def chamfer_boot3(n=60):
    """thin closed strip over the chamfer edge: in each y-section it covers the ridge from the top down to where the section is
    `back` m behind the edge (z_b = top line at y - back), 2.2 mm proud, 1.5 mm under the dorsal skin."""
    y0, y1 = BOOT3['y0'], KINK3[0]
    rings = []
    for i in range(n+1):
        y = y0+(y1-y0)*i/n
        zb = df_top3(y-BOOT3['back'])
        hs = [(p[0], p[2]) for p in _half_section(y)]
        arc = [hs[0]]
        for a, b in zip(hs[:-1], hs[1:]):
            if b[1] >= zb: arc.append(b); continue
            if a[1] > zb:
                t = (a[1]-zb)/(a[1]-b[1]); arc.append((a[0]+t*(b[0]-a[0]), zb))
            break
        # resample the arc to 9 points by arc length
        L = [0.0]
        for a, b in zip(arc[:-1], arc[1:]): L.append(L[-1]+math.hypot(b[0]-a[0], b[1]-a[1]))
        res = []
        for k in range(9):
            s = L[-1]*k/8
            j = max(i2 for i2 in range(len(L)) if L[i2] <= s+1e-12); j = min(j, len(arc)-2)
            t = (s-L[j])/max(L[j+1]-L[j], 1e-9); res.append((arc[j][0]+t*(arc[j+1][0]-arc[j][0]), arc[j][1]+t*(arc[j+1][1]-arc[j][1])))
        # 2D outward normals (x>0 side; top point normal straight up)
        def nrm(k):
            a = res[max(k-1, 0)]; b = res[min(k+1, 8)]; tx, tz = b[0]-a[0], b[1]-a[1]; l = math.hypot(tx, tz) or 1.0
            nx, nz = tz/l, -tx/l
            if nz < 0 and nx < 0: nx, nz = -nx, -nz
            return (nx, nz) if k else (0.0, 1.0)
        N = [nrm(k) for k in range(9)]
        outer = [(p[0]+BOOT3['proud']*q[0], p[1]+BOOT3['proud']*q[1]) for p, q in zip(res, N)]
        inner = [(p[0]-BOOT3['under']*q[0], p[1]-BOOT3['under']*q[1]) for p, q in zip(res, N)]
        loop = [(-x, z) for (x, z) in reversed(outer[1:])]+outer+[(x, z) for (x, z) in reversed(inner)]+[(-x, z) for (x, z) in inner[1:]]
        rings.append([(x, y, z) for (x, z) in loop])
    return NS['close_loft'](rings, cap0='ngon', cap1='ngon')
