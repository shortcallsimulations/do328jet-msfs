# DO328JET  -  dorsal fin v3 (v0.68, 2026-10-14; v0.74 = v3g: junction trough filled + softer plan flare, the author 2026-10-15 'Go for B').  Pure python; exec'd after tail_geom.py + emp_mesh.py into one namespace
# (NS, with NS['TG'] = NS) by fix_tail_dorsal_v3.py (pipeline step 15c).  tail_geom / emp_mesh are NOT changed: this file adds
# df_top3 / df_ring3 / dorsal_fin3 and the fin cut box FIN_CUT3; the v12.4 dorsal (emp_mesh.dorsal_fin) is superseded.
#
# Why: two independently solved side photos (D-BADA LH, camera from 18 cabin points, rms 3.4 px; OE-LJR LH, 17 points,
# rms 2.6 px; tools in the repo blender/tools/tail/) both put the dorsal top line well above the TMJ Flight Controls GA line
# the v8-v12 model followed: STA 14.3-18.1 the two photos agree within 1-3 cm; vs v12.4 +0.10 @14.5, +0.17 @15, +0.26 @16,
# +0.39 @17, +0.42 @18.  The fillet is a STRAIGHT chamfer (BADA top line + LE rows, slope 0.775 = 37.8 deg, rms 6 mm) from a
# knee at ~STA 18.1 / WL 4.64 to a corner on the fin LE at STA 19.37 / WL 5.62 (GA: 18.47 / 4.46).  The fin LE above it
# matches the model within 1-7 cm (BADA, white boot included), so the cameras are good at the tail.
# STA 12.2-14.3: OE-LJR ~4.00 (v12.4 3.908); D-BADA reads 4.02-4.13 there (wing / fairing behind?) - LJR used.
# TMJ Structures: "An increased dorsal fin improves the flight performance" - the GA line may be the 328-100's smaller fin
# (INFERRED).  Plan widths (df_hw, GA top view) and the v12.4 section logic are kept; the side profile changes.
# The chamfer edge carries NO de-icer boot (TMJ Ice & Rain Fig. 13; D-BADA x2, D-BADC, OY-NCP, OY-NCM, UP-D3001 photos: the fin
# boot stops at the corner; OE-LJR / D-CDAX paint the edge) - the author 2026-10-14.
# Junction (v3b, the author: "smoothness ... seam between dorsal and tail"): below the corner the dorsal skin is the smooth union of its
# own section and the fin's and IS the fin surface by DF3_YE; EMP_Fin is cut away underneath (Boolean 'DorsalV3' with the
# FIN_CUT3 box), so the fillet runs into the fin as one skin with no intersection line.
import math
TG = NS = globals().get('NS', globals())
_line_at = TG['line_at']; _sstep = TG['sstep']; _poly = TG['poly_fn']; _bez = TG['bez_pts']
FIN_KINK_OLD = (18.4684, 4.4575)
_LE_SLOPE = (TG['FIN_LE_TOP'][1]-FIN_KINK_OLD[1])/(TG['FIN_LE_TOP'][0]-FIN_KINK_OLD[0])
CH_M, CH_C = 0.7750728, -9.54125                     # chamfer z = m*y + c (v3f: Taos N192TS silhouette 18.2-19.0, same slope as v3)
KINK3_Y = (CH_C-FIN_KINK_OLD[1]+_LE_SLOPE*FIN_KINK_OLD[0])/(_LE_SLOPE-CH_M)
KINK3 = (KINK3_Y, FIN_KINK_OLD[1]+_LE_SLOPE*(KINK3_Y-FIN_KINK_OLD[0]))   # on the fin LE line -> fin_le() unchanged
DY, DZ = KINK3[0]-FIN_KINK_OLD[0], KINK3[1]-FIN_KINK_OLD[1]
_MID = [[14.3, 4.015], [14.4, 4.022], [14.5, 4.034], [14.6, 4.049], [14.7, 4.063], [14.8, 4.076], [14.9, 4.089], [15.0, 4.101],
        [15.1, 4.113], [15.2, 4.124], [15.3, 4.136], [15.4, 4.147], [15.5, 4.158], [15.6, 4.17], [15.7, 4.181], [15.8, 4.192],
        [15.9, 4.203], [16.0, 4.216], [16.1, 4.229], [16.2, 4.242], [16.3, 4.252], [16.4, 4.263], [16.5, 4.274], [16.6, 4.289],
        [16.7, 4.307], [16.8, 4.327], [16.9, 4.347], [17.0, 4.368], [17.1, 4.389], [17.2, 4.411], [17.3, 4.435], [17.4, 4.46],
        [17.5, 4.486], [17.6, 4.511], [17.7, 4.537], [17.8, 4.563], [17.9, 4.59]]   # mean of both photos, 5-pt smoothed
# v3c (v0.69, the author in the sim: 'Start of the dorsal fin looks rough it shouldn't start above the fuselage like that'): the fin no longer
# starts as a blunt nose 8-9 cm proud of the wing fairing at 12.12.  It grows out of the fairing crest at STA 11.2 (top line = crest
# there) as a low broad hump that narrows into the fin by ~12.9; the top line stays within 3-5 cm of OE-LJR (11.8 4.03, 12.0-12.4
# 3.92-3.96, 12.5+ 4.00; the photo's small saddle at 12.2-12.4 is smoothed) and matches the B-3987 overhead photo, where the fairing
# flows into the dorsal fin with one top line.
# v3d (v0.70, the author: 'I'm not convinced of the location of that antenna ... it looks like it's in front of the dorsal fin'): photos
# D-BADC, OY-NCM, N192TS x3, N334MS - the VHF1 blade stands on the WING FAIRING (STA ~11.7-11.9) and the dorsal fin's pointed tip
# (Taos / Advanced Air blue dorsal paint) starts 0.1-0.3 m behind its foot, at ~12.0-12.1 (GA dorsal nose 12.122).  The top line stays
# v3c's (one line, LJR 3.96-3.98 @ 11.9-12.1, i.e. the real fairing tail is ~8-10 cm higher than FUS_Dorsal there), but the front is
# now two parts: a BROAD low swell of the wing fairing's top (half-width up to 0.55, inside its shoulder) that carries the antenna -
# FUS_Dorsal itself is raised by swell_dz() (pipeline step 15c0 fix_dorsal_swell70.py, so there is no intersection line on the
# fairing) - and the narrow dorsal ridge (this mesh) growing out of it from FRONT4['y_tip'] with a rounded point in plan; the swell
# hands its height to the ridge over FRONT4['s_y'] and narrows with it, then the front blends into the pill section as before.
# v3e (the author on v3d: 'There's no hump where the antenna is and the dorsal fin itself is still starting way too high'; N192TS overhead
# photo): NO swell - FUS_Dorsal and the VHF1 blade stay as built (the blade on the fairing crest).  The dorsal ridge starts at the
# fairing crest (zero height) just behind the blade foot; its top line runs nearly level (GA dorsal top 3.908) to ~13.4 and then
# curves up into the v3 photo profile at STA 15.0, so the fin grows out of the fairing's top instead of starting above it.  (The
# photo-measured 3.96-4.00 at 12-13 is not followed here: centreline heights from the cabin-point cameras read 7-20 cm high there.)
# v3f (v0.70, the author on v3e: 'there's a bulge that's wider than the rest of the fin right at the start' + 'This is the final external
# model pass so we need it as accurate as possible'; Taos photos - the dorsal is painted navy, so its outline is unambiguous):
#  * TOP LINE from two Taos side photos whose cameras were solved on cabin AND tail points (N192TS RH, 14 pts rms 2.0 px, camera at
#    WL 4.14 = edge-on; N192T LH, 19 pts rms 2.8 px; both with radial distortion k1): the two agree within 1-2 cm along STA 12.7-18.2.
#    The v3 line (OE-LJR / D-BADA cameras solved on cabin points only) was 11-16 cm too high: those cameras drift towards the tail
#    (OE-LJR re-solved with tail points drops 5-6 cm). Chamfer slope unchanged (0.775), line 14.5 cm lower -> corner on the fin LE at
#    STA 19.09 / WL 5.25 (was 19.37 / 5.62); knee ~18.1.
#  * START: pointed tip on the fairing crest at STA 12.05 (Taos paint tip 12.0-12.2, GA nose 12.122); plan width grows monotonically
#    to the GA plan (df_hw) by 12.85 (no bulge: v3e's front was 0.17 wide vs 0.12-0.13 behind); rounded-top section blending into the
#    fairing with a small fillet, then into the pill section 12.7-13.1.
_TAB_F = [(12.05, 3.8525), (12.10, 3.8563), (12.15, 3.8598), (12.20, 3.8631), (12.25, 3.8662), (12.30, 3.8690), (12.35, 3.8716), (12.40, 3.8740), (12.45, 3.8762), (12.50, 3.8780), (12.55, 3.8795), (12.60, 3.8809), (12.65, 3.8820), (12.70, 3.8830), (12.75, 3.8839), (12.80, 3.8847), (12.85, 3.8854), (12.90, 3.8861), (12.95, 3.8865), (13.00, 3.8868), (13.05, 3.8869), (13.10, 3.8870), (13.15, 3.8871), (13.20, 3.8872), (13.25, 3.8873), (13.30, 3.8874), (13.35, 3.8875), (13.40, 3.8876), (13.45, 3.8877), (13.50, 3.8878), (13.55, 3.8886), (13.60, 3.8898), (13.65, 3.8908), (13.70, 3.8918), (13.75, 3.8926), (13.80, 3.8932), (13.85, 3.8936), (13.90, 3.8940), (13.95, 3.8943), (14.00, 3.8946), (14.05, 3.8950), (14.10, 3.8956), (14.15, 3.8963), (14.20, 3.8971), (14.25, 3.8979), (14.30, 3.8990), (14.35, 3.9008), (14.40, 3.9033), (14.45, 3.9070), (14.50, 3.9116), (14.55, 3.9166), (14.60, 3.9218), (14.65, 3.9269), (14.70, 3.9320), (14.75, 3.9371), (14.80, 3.9422), (14.85, 3.9475), (14.90, 3.9530), (14.95, 3.9585), (15.00, 3.9641), (15.05, 3.9698), (15.10, 3.9754), (15.15, 3.9810), (15.20, 3.9865), (15.25, 3.9919), (15.30, 3.9973), (15.35, 4.0026), (15.40, 4.0080), (15.45, 4.0135), (15.50, 4.0192), (15.55, 4.0252), (15.60, 4.0314), (15.65, 4.0378), (15.70, 4.0441), (15.75, 4.0502), (15.80, 4.0559), (15.85, 4.0610), (15.90, 4.0658), (15.95, 4.0703), (16.00, 4.0748), (16.05, 4.0796), (16.10, 4.0848), (16.15, 4.0904), (16.20, 4.0964), (16.25, 4.1026), (16.30, 4.1088), (16.35, 4.1149), (16.40, 4.1210), (16.45, 4.1271), (16.50, 4.1333), (16.55, 4.1399), (16.60, 4.1470), (16.65, 4.1546), (16.70, 4.1626), (16.75, 4.1711), (16.80, 4.1800), (16.85, 4.1893), (16.90, 4.1989), (16.95, 4.2086), (17.00, 4.2185), (17.05, 4.2284), (17.10, 4.2385), (17.15, 4.2489), (17.20, 4.2597), (17.25, 4.2710), (17.30, 4.2828), (17.35, 4.2949), (17.40, 4.3073), (17.45, 4.3197), (17.50, 4.3322), (17.55, 4.3448), (17.60, 4.3576), (17.65, 4.3705), (17.70, 4.3834), (17.75, 4.3963), (17.80, 4.4093), (17.85, 4.4223)]
# ^ v3f top line 12.05-17.85: PCHIP through the mean of the two Taos cameras (3-pt smoothed), the front from the fairing crest at the tip
_K0 = (17.85, 4.4223); _K3 = (18.35, CH_M*18.35+CH_C)                # knee: Taos mid-profile slope (~0.26) -> chamfer slope
_KNEE = (_K0, (_K0[0]+0.15, _K0[1]+0.15*0.26), (_K3[0]-0.15, _K3[1]-0.15*CH_M), _K3)
_DF3 = [tuple(p) for p in _TAB_F[:-1]]+_bez(_KNEE, 24)+[(y, CH_M*y+CH_C) for y in (18.5, 18.6, 18.7, 18.8, 18.9, 19.0) if y < KINK3[0]-0.02]+[KINK3]
_df3_raw = _poly(_DF3)
def df_top3(y):
    if y <= KINK3[0]: return _df3_raw(y)
    return _line_at(KINK3, TG['FIN_LE_TOP'], y, 0, 1)
# v3g FLARE='soft' (DEFAULT since v0.74; 'ga' = the GA plan polyline as v3f): the GA plan (df_hw) flares the dorsal from 0.190 to 0.217
# half-width over STA 17.778-18.083 (slope 0.089, kinks at both ends) - on the side a dark vertical band just ahead of the junction.
# 'soft' spreads the same flare over STA 17.40-18.65 with one cubic (end slopes = the polyline's, so it joins the GA plan smoothly):
# max slope 0.06, widths within +-6 mm of the GA plan.
FLARE = globals().get('FLARE', 'soft')                  # v0.74: the author chose B ('Go for B') - 'ga' = the v3f plan polyline
_FL = (17.40, 18.65)
def df_hw3(y):
    if FLARE != 'soft' or y <= _FL[0] or y >= _FL[1]: return TG['df_hw'](y)       # GA plan (constant 0.236 aft of 19.0)
    y0, y1 = _FL; hw = TG['df_hw']; L = y1-y0; t = (y-y0)/L
    p0, p1 = hw(y0), hw(y1); m0 = (hw(y0)-hw(y0-0.01))/0.01; m1 = (hw(y1+0.01)-hw(y1))/0.01
    h00 = 2*t**3-3*t*t+1; h10 = t**3-2*t*t+t; h01 = -2*t**3+3*t*t; h11 = t**3-t*t
    return h00*p0+h10*L*m0+h01*p1+h11*L*m1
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
DF3_YE = round(KINK3[0]+0.18, 3)                       # dorsal ends ON the fin skin 0.18 behind the corner (v3: 19.55)
UNION_K = 0.04
FIN_CUT3 = dict(y0=16.5, y1=DF3_YE, z0=2.6, z1=None, x=0.7)   # z1 = corner height (set below)
def _smax(a, b, k):
    if k <= 1e-9: return max(a, b)
    h = max(k-abs(a-b), 0.0)/k; return max(a, b)+h*h*k*0.25
Y_SWELL = 11.20                                         # the fairing swell starts at the crest here (zero height)
# FUS_Dorsal top surface z(x, y) behind the wing (ray casts in the v0.70 scene, x = |BL| 0..0.9 step 0.1); None = off the fairing
_FSEC_Y = [11.0, 11.2, 11.4, 11.6, 11.8, 12.0, 12.2, 12.4, 12.6, 12.8, 13.0, 13.4, 13.8]
_FSEC = [[4.0551, 4.0548, 4.054, 4.0526, 4.0507, 4.0482, 4.0451, 4.0415, 4.03, 3.9681],
         [4.0265, 4.0262, 4.0254, 4.024, 4.022, 4.0196, 4.0165, 4.0129, 4.0034, 3.9563],
         [3.989, 3.9887, 3.9878, 3.9865, 3.9845, 3.982, 3.979, 3.9754, 3.9673, 3.9315],
         [3.9259, 3.9256, 3.9248, 3.9234, 3.9214, 3.919, 3.9159, 3.9123, 3.9023, 3.8528],
         [3.8814, 3.8811, 3.8803, 3.8789, 3.8769, 3.8745, 3.8714, 3.8678, 3.8463, 3.7577],
         [3.8569, 3.8566, 3.8558, 3.8544, 3.8525, 3.8499, 3.8469, 3.8393, 3.7663, 3.5882],
         [3.8402, 3.8399, 3.839, 3.8376, 3.8356, 3.8331, 3.83, 3.7864, 3.6308, 3.3989],
         [3.8247, 3.8243, 3.8235, 3.822, 3.82, 3.8174, 3.8109, 3.7215, 3.5336, 3.3145],
         [3.8084, 3.8081, 3.8072, 3.8057, 3.8036, 3.8009, 3.7834, 3.6779, 3.497, 3.2977],
         [3.7925, 3.7922, 3.7912, 3.7896, 3.7874, 3.7845, 3.7485, 3.6305, 3.4577, None],
         [3.7765, 3.7761, 3.7751, 3.7733, 3.7708, 3.7646, 3.7016, 3.5728, 3.4137, None],
         [3.7446, 3.7441, 3.7426, 3.74, 3.7346, 3.6855, 3.5869, 3.4716, None, None],
         [3.7223, 3.7213, 3.7184, 3.7098, 3.6639, 3.5896, None, None, None, None]]
_SHOULDER = _poly([(11.0, 0.80), (11.6, 0.78), (11.8, 0.74), (12.0, 0.70), (12.2, 0.64), (12.4, 0.60), (12.6, 0.56), (12.8, 0.53),
                   (13.0, 0.50), (13.4, 0.42), (13.8, 0.33)])          # |BL| where the fairing's flat top rolls off
def fair_z(x, y):
    """FUS_Dorsal top at (|x|, y), bilinear in the table (inside the flat top only)"""
    x = min(abs(x), 0.9); y = min(max(y, _FSEC_Y[0]), _FSEC_Y[-1])
    j = max(i for i in range(len(_FSEC_Y)) if _FSEC_Y[i] <= y); j = min(j, len(_FSEC_Y)-2)
    ty = (y-_FSEC_Y[j])/(_FSEC_Y[j+1]-_FSEC_Y[j]); k = min(int(x/0.1), 8); tx = x/0.1-k
    def row(r):
        a, b = _FSEC[r][k], _FSEC[r][k+1]
        if a is None: a = b if b is not None else 3.40
        if b is None: b = a-0.05
        return a+(b-a)*tx
    return row(j)*(1-ty)+row(j+1)*ty
def fair_crest(y): return fair_z(0.0, y)
FRONT4 = dict(y_tip=12.05, tip_len=0.80, blend=(12.85, 13.25), e=0.005, u_max=1.08, p=1.3)
FRONT3 = dict(blend=FRONT4['blend'])                     # df_ring3 reads the blend range from here
def _front_parts(y):
    """v3f: ridge over the unchanged fairing; plan half-width = GA plan x a pointed taper (never wider than the section behind)"""
    T = df_top3(y); h = max(T-fair_crest(y), 0.0)
    t = min(max((y-FRONT4['y_tip'])/FRONT4['tip_len'], 0.0), 1.0)
    b = TG['df_hw'](max(y, 12.60))*math.sin(0.5*math.pi*t)
    return T, 0.0, h, max(b, 0.004), b
Y_NOSE3 = FRONT4['y_tip']                                # this mesh (the ridge) starts at its plan tip
def swell_dz(x, y):
    """v3e: no swell (kept for fix_dorsal_swell70.py compatibility)"""
    return 0.0
def fair_raised(x, y): return fair_z(x, y)+swell_dz(x, y)
def _front_half(y, n_cap):
    """v3f front (the ridge): fairing + h_r (1-(x/b)^2)^p - e (x/Xm)^4, landing ~5 mm under the raised fairing at
    Xm = u_max * b, then straight down, buried.  Same point count as the pill section (31)."""
    T, hb, hr, Bs, b = _front_parts(y); um = FRONT4['u_max']; e = FRONT4['e']; bb = max(b, 0.004); Xm = um*bb
    sink = 0.003*(1.0-min(hr/0.01, 1.0))                                            # tip starts 3 mm under the fairing (no z-fight)
    def z_at(x): return fair_raised(x, y)+hr*max(1.0-(x/bb)**2, 0.0)**FRONT4['p']-e*(x/Xm)**4-sink
    us = [0.80*(1-math.cos(0.5*math.pi*i/n_cap)) for i in range(n_cap+1)]          # cap: 17 points, dense near the top
    us += [0.80+(um-0.80)*k/6 for k in range(1, 7)]                                  # first 6 wall slots: rest of the flank
    pts = [(u*bb, y, z_at(u*bb)) for u in us]
    zb = 3.615; zl = z_at(Xm)
    pts += [(Xm, y, zl+(zb+0.04-zl)*k/6) for k in range(1, 7)]
    pts += [(Xm*0.97, y, zb+0.04), (Xm*0.6, y, zb)]
    return pts
def _df_ring3_v3f(y, n_cap=16):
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
                f = kr*_sstep(3.78, 4.10, z); x = x*(1-f)+min(x, t)*f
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
    fb = _sstep(FRONT3['blend'][0], FRONT3['blend'][1], y)        # v3c: front hump -> pill section
    if fb < 1.0:
        fr = _front_half(y, n_cap)
        half = fr if fb <= 0.0 or df_hw3(y) <= 0.004 else [(a[0]*(1-fb)+c[0]*fb, y, a[2]*(1-fb)+c[2]*fb) for a, c in zip(fr, half)]
        zb = 3.615
    return half+[(0.0, y, zb)]+[(-x, yy, z) for (x, yy, z) in reversed(half[1:])]
# v3g (the author 2026-10-15, on the v0.70 tail: the vertical 'wrinkle' at the dorsal / fin joint): at WL 4.15-4.95 the v3f side swelled
# to a crest at STA ~18.7 (the nose from the chamfer meeting the GA plan hump), dipped ~1 cm by 18.9-19.0 (the v3b edge slide /
# union handing over to the still-thin fin) and swelled again onto the fin by DF3_YE - a vertical trough that catches the light.
# Fix: the trough is FILLED.  For every height the v3f half-width along the STA, x(y), is replaced by min(max of x ahead, max of x
# behind) ("water filling": only local dips rise; crests, monotone stretches and the end ring on the fin are untouched), the fill's
# corners are rounded along the STA (sigma 3 cm, never below the fill) and it is added to the v3f ring points.  Top line, chamfer,
# front, joint with the fin and (FLARE='ga') the plan width stay v3f.  Option FLARE='soft' also softens the plan flare (df_hw3).
FILL = dict(y0=17.80, dy=0.01, z0=3.40, dz=0.01, sigma=0.03)
_FILLG = {}
def _x_at_half(half, z):
    best = None
    for a, b in zip(half[:-1], half[1:]):
        if (a[2]-z)*(b[2]-z) <= 0 and a[2] != b[2]:
            t = (z-a[2])/(b[2]-a[2]); x = a[0]+(b[0]-a[0])*t
            best = x if best is None else max(best, x)
    return best
def _fill_grid():
    if _FILLG: return _FILLG
    ny = int(round((DF3_YE-FILL['y0'])/FILL['dy']))+1; ys = [FILL['y0']+FILL['dy']*i for i in range(ny)]; ys[-1] = DF3_YE
    nz = int(round((KINK3[1]-FILL['z0'])/FILL['dz'])); zs = [FILL['z0']+FILL['dz']*k for k in range(nz)]
    halves = []
    for y in ys:
        r = _df_ring3_v3f(y); halves.append(r[:len(r)//2])
    D = []
    sg = FILL['sigma']/FILL['dy']; W = int(3*sg)+1; ker = [math.exp(-0.5*(i/sg)**2) for i in range(-W, W+1)]
    for z in zs:
        xs = [(_x_at_half(h, z) or 0.0) for h in halves]
        L = []; m = 0.0
        for x in xs: m = max(m, x); L.append(m)
        Rr = [0.0]*ny; m = 0.0
        for i in range(ny-1, -1, -1): m = max(m, xs[i]); Rr[i] = m
        d = [max(min(L[i], Rr[i])-xs[i], 0.0) for i in range(ny)]
        if max(d) < 1e-5: D.append(None); continue
        ds = []
        for i in range(ny):
            s = w = 0.0
            for j, kv in enumerate(ker):
                ii = i+j-W
                if 0 <= ii < ny: s += d[ii]*kv; w += kv
            ds.append(max(s/w, d[i]))                      # never below the fill itself (no new dips), corners rounded outward
        ds[-1] = 0.0                                       # the end ring stays on the fin skin
        D.append(ds)
    _FILLG.update(ys=ys, zs=zs, D=D, ny=ny); return _FILLG
def fill_dx(y, z):
    G = _fill_grid()
    if y < FILL['y0'] or y > DF3_YE or z < FILL['z0'] or z >= KINK3[1]: return 0.0
    fy = (y-FILL['y0'])/FILL['dy']; i = min(int(fy), G['ny']-2); ty = fy-i
    fz = (z-FILL['z0'])/FILL['dz']; k = min(int(fz), len(G['zs'])-2); tz = fz-k
    def at(kk):
        r = G['D'][kk] if 0 <= kk < len(G['D']) else None
        return 0.0 if r is None else r[i]*(1-ty)+r[i+1]*ty
    return at(k)*(1-tz)+at(k+1)*tz
def df_ring3(y, n_cap=16):
    """v3g: the v3f ring with the junction trough filled (fill_dx); RH side = mirror of the LH half as in v3f"""
    r = _df_ring3_v3f(y, n_cap)
    if y < FILL['y0']: return r
    nh = len(r)//2                                      # r[:nh] LH half (top -> bottom), r[nh] bottom centre, then the mirror
    half = [((x+fill_dx(y, z)) if x > 0 else x, yy, z) for (x, yy, z) in r[:nh]]
    return half+[r[nh]]+[(-x, yy, z) for (x, yy, z) in reversed(half[1:])]
DF3_STATIONS = sorted(set([round(Y_NOSE3+0.02+0.05*i, 3) for i in range(36)]+[12.7, 13.0, 13.4, 13.8, 14.2, 14.6, 15.0, 15.5, 16.0, 16.5,
                           16.9, 17.1, 17.3, 17.5, 17.7, round(KINK3[0], 4), DF3_YE]
                          + [round(17.8+0.025*i, 3) for i in range(70) if 17.8+0.025*i < DF3_YE-0.005]))
FIN_CUT3['z1'] = KINK3[1]
def dorsal_fin3():
    rings = [df_ring3(y) for y in DF3_STATIONS]
    r0 = rings[0]
    pole0 = (0.0, Y_NOSE3-0.01, sum(p[2] for p in r0)/len(r0))
    return NS['close_loft'](rings, pole0=pole0, cap1='ngon')
