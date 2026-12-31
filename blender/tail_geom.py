# DO328JET  -  tail cone + empennage geometry (pure python, no bpy).  Shared by build_fus.py, build_emp.py, build_tail.py.
# Frame: X = BL (+ = aircraft LEFT), Y = STA (m), Z = WL (m).
# Sources (all numbers below are digitised from these unless marked ESTIMATED / INFERRED):
#   * TMJ Flight Controls p27-4 Fig. 1 "General Arrangement" - VECTOR side + top views (pdfplumber paths).
#     Side view: STA = (x-34.61)/17.838+1.5, WL = 3.713-(y-199.83)/17.838.  Top view: STA = (x-35.5)/17.80+1.5,
#     BL = (y-477.35)/17.80.  The drawing's ground line is WL 0.570 and its fin top WL 7.806 -> 7.236 m, TCDS height 7.239.
#   * TMJ Dimensions & Area (ch. 06): fuselage length 20 915 (nose STA 1.500 -> end STA 22.415), HT span 6 700 /
#     9.03 m2, elevator 2 x 1.54 m2 (30 up / 25 down), VS height 4 323 above WL 3435, VS 11.06 m2, dorsal fin 1.345 m2,
#     rudder 3.92 m2 (+20/-24; spring tab stops +-21), HSS 3073 = HT tip rib.
#   * TMJ Structures 2.2.7 + Fig. 6 (APU tail cone: front part with LH access door, RH air inlet with screen, bottom
#     ground-air door, upper fairing; rear part with the waste-gas (exhaust) pipe exiting UPWARD; titanium end cap with
#     the white nav light).  FCOM APU: "exhaust is directed upwards".
#   * SRM 51-00-00 Fig. 4 sheets 2-4 (frame stations), fin rib WL table (VSS system, datum WL 2500 / STA 17050).
import math

def bez3(p0, p1, p2, p3, t):
    m = 1.0-t
    return (m**3*p0[0]+3*m*m*t*p1[0]+3*m*t*t*p2[0]+t**3*p3[0], m**3*p0[1]+3*m*m*t*p1[1]+3*m*t*t*p2[1]+t**3*p3[1])
def bez_pts(seg, n=80):
    return [bez3(*seg, i/n) for i in range(n+1)]
def lin(xs, ys, x):
    if x <= xs[0]: return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = (x-xs[i-1])/(xs[i]-xs[i-1]); return ys[i-1]+t*(ys[i]-ys[i-1])
    return ys[-1]
def poly_fn(pts):
    """pts sorted by first coord -> f(x) linear interpolation"""
    pts = sorted(pts); xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return lambda x: lin(xs, ys, x)
def sstep(a, b, x):
    t = min(max((x-a)/(b-a), 0.0), 1.0); return t*t*(3-2*t)
def line_at(p, q, v, idx_in=1, idx_out=0):
    """point on line p-q where coordinate idx_in == v -> coordinate idx_out (extrapolates)"""
    t = (v-p[idx_in])/(q[idx_in]-p[idx_in]); return p[idx_out]+t*(q[idx_out]-p[idx_out])

# =====================================================================================================
# TAIL CONE (FUS_Body aft of STA ~14.3) - Flight Controls side + top views
# =====================================================================================================
_CROWN = bez_pts(((15.349, 3.7012), (17.3986, 3.6217), (21.82, 3.3042), (22.249, 3.2724)), 120)
_KEEL = bez_pts(((14.348, 1.2873), (15.7779, 1.2873), (17.2556, 1.7319), (18.4314, 2.0337)), 60)+[(22.2559, 3.0262)]
_END = bez_pts(((22.249, 3.2724), (22.4834, 3.2565), (22.4545, 3.0699), (22.2559, 3.0262)), 60)   # rounded end, side view
_iA = max(range(len(_END)), key=lambda i: _END[i][0])
END_TIP = (_END[_iA][0], _END[_iA][1])          # (22.415, 3.162): the fuselage end = D&A length 20.915 from the nose
_PLAN = [(14.0, 1.202), (15.1113, 1.202)]+bez_pts(((15.1113, 1.202), (15.9499, 1.202), (16.887, 1.0303), (17.1097, 0.9894)), 40)[1:]+[(18.4713, 0.7525), (20.1859, 0.4625), (20.6558, 0.382)]
fc_crown = poly_fn(_CROWN+[(14.0, 3.713)])
fc_keel = poly_fn(_KEEL+[(13.0, 1.2873)])
_hw_fc = poly_fn(_PLAN)
_HW_SLOPE = (0.382-0.4625)/(20.6558-20.1859)
Y_PLAN_END = 22.218                               # top view: end cap rounds off from BL +-0.113 at STA 22.218 to the tip
def fc_hw(y):
    """plan half-width (FC top view; under the HT the straight taper continues to the end cap)"""
    if y <= 20.6558: return _hw_fc(y)
    hw0 = 0.382+_HW_SLOPE*(min(y, Y_PLAN_END)-20.6558)
    if y <= Y_PLAN_END: return hw0
    u = min((y-Y_PLAN_END)/(END_TIP[0]-Y_PLAN_END), 1.0)
    return hw0*math.sqrt(max(1.0-u*u, 0.0))
def fc_end_top(y):
    up = _END[:_iA+1]; return poly_fn(up)(y)
def fc_end_bot(y):
    lo = _END[_iA:]; return poly_fn(lo)(y)
# the drawing's tube is 2.426 tall (D&A fuselage height) vs the model's 2.400 skin circle: the 13 mm offset is faded out
# along the cone so the cone itself keeps the drawing's absolute lines
def _off(y): return 0.013*(1.0-sstep(15.35, 18.5, y))
CONE_Y0 = 13.60                                   # model tube ends (old table) -> new lines blend in from here
def cone_top(y, old):
    if y < 13.6: return old
    if y < 15.349:                                # FC top line ahead of 15.35 is the dorsal fairing: Hermite from the
        t = (y-13.6)/1.749                        # tube top (3.700) into the drawn crown (value + slope at 15.349)
        p1 = fc_crown(15.349)-_off(15.349); m1 = -0.0388*1.749
        return (2*t**3-3*t*t+1)*3.700+(-2*t**3+3*t*t)*p1+(t**3-t*t)*m1
    if y <= 22.249: return fc_crown(y)-_off(y)
    return fc_end_top(y)
def cone_bot(y, old):
    if y < 14.35: return old
    k = sstep(14.35, 15.0, y)
    v = fc_keel(y)+_off(y) if y <= 22.2559 else fc_end_bot(y)
    return (1-k)*old+k*v
def cone_hw(y, old):
    if y < 15.11: return old
    return fc_hw(y)*(1.200/1.202)
# extra stations for the rounded end (side-view Bezier) - the end cap is titanium, rear nav light at the tip
END_STATIONS = [22.20, 22.25, 22.29, 22.325, 22.355, 22.378, 22.394, 22.405, 22.411]

# =====================================================================================================
# FIN + RUDDER (FC side view; LH side)
# =====================================================================================================
FIN_KINK = (18.4684, 4.4575)                      # dorsal fillet -> straight fin LE
FIN_LE_TOP = (20.5923, 7.187)                     # straight LE ends, curved tip corner begins
_FIN_TIPC = ((20.5923, 7.187), (20.9816, 7.6952), (21.2914, 7.8064), (21.9905, 7.8064))
FIN_TOP = 7.8064                                  # flat top 21.99 -> 22.761 (fin cap)
RUD_TE0, RUD_TE1 = (21.1542, 3.3518), (22.7611, 7.8064)     # rudder trailing edge (bottom at the cone crown)
HINGE0, HINGE1 = (20.0023, 3.4312), (21.9747, 7.3538)        # rudder split / hinge line (TE of the fin box)
# v12 (photos): the GA's horn line (21.768, 7.354)->(21.609, 7.79) sits ~0.19 m too far forward.  Two LH side photos of
# 328JETs (ADAC D-BADC '7134611.jpg', D-BADA 'Side Spoilers.jpg'; fin-plane homographies fitted to the GA fin LE, rudder
# TE, fin top + TE corner, cone crown/keel/tip, rms 0.7 px ~ 1 cm) agree within 1-4 cm: the horn's front gap runs
# (21.80, 7.79) -> (21.89, 7.51) with the same slant as the GA line, and its lower edge is a horizontal gap at WL ~7.51
# that carries on aft past the hinge line (the top of the fixed band round the HT root).
HORN0, HORN1 = (21.890, 7.510), (21.800, 7.790)                # rudder horn-balance front edge above the HT
TAB0, TAB1 = (20.9339, 3.3677), (22.1177, 6.4089)            # tab split line (spring tab lower, trim tab middle)
TAB_TOP = ((22.1177, 6.4089), (22.2458, 6.3623))             # trim-tab top edge
TAB_SPLIT = ((21.633, 5.1384), (21.7851, 5.0759))            # spring tab | trim tab
HT_FAIR_LO = [(20.5049, 7.06), (20.7592, 6.8774), (21.7363, 6.8774)]   # fin-side fairing under the HT root
FIN_SPAR_F = [(20.7592, 6.8774), (18.5686, 3.6694)]          # front spar line (structure only)
_TIPC = bez_pts(_FIN_TIPC, 120)
def fin_le(z):
    if z <= FIN_LE_TOP[1]: return line_at(FIN_KINK, FIN_LE_TOP, z)
    return poly_fn([(p[1], p[0]) for p in _TIPC])(min(z, FIN_TOP))
def fin_te(z): return line_at(RUD_TE0, RUD_TE1, z)
def hinge_x(z): return line_at(HINGE0, HINGE1, z)
def horn_x(z): return line_at(HORN0, HORN1, z)
def tab_x(z): return line_at(TAB0, TAB1, z)
def tab_split_x(z): return line_at(*TAB_SPLIT, z)
# section half-thickness: root 0.245 (top view: fin root 0.49 thick) -> 0.125 under the HT; the fin cap above the HT is
# 0.29 wide (top view, half 0.146 from STA 20.9 to 21.4).  Top closes with a rounded edge.
def fin_tmax(z):
    if z <= 6.88: return 0.245+(0.125-0.245)*(z-3.40)/(6.88-3.40)
    if z <= 7.15: return 0.125+(0.145-0.125)*sstep(6.88, 7.15, z)
    if z <= 7.75: return 0.145-0.020*sstep(7.35, 7.75, z)
    u = min((z-7.75)/(FIN_TOP-7.75), 1.0)
    return 0.125*math.sqrt(max(1.0-u*u, 0.0))
# rudder: split into a lower part (crown -> under the HT root) and an upper part (above the HT root, with the horn),
# turning on one hinge line - INFERRED from the drawing (horn above the HT, continuous TE line) + the D&A rudder area.
# v8.1: ONE-PIECE rudder (the author's photos N645HM / D-BIRD / rear view: one continuous trailing edge from the cone to the
# top).  Round the HT root it has a slot: the band WL 6.93-7.23 from the hinge back to STA 22.42 is fixed (HT root +
# fairing); the rudder runs on behind it (strip 22.42 -> TE) and above it carries the horn.  The steps in the rudder's
# front edge just above / below the HT on the photos are the ends of that slot.
RUD_LO_TOP = 6.93                                 # slot bottom (HT root lower surface ~7.01 at the hinge)
RUD_UP_BOT = 7.51                                 # slot top = horn bottom gap (v12 photos; was 7.23 = HT top, INFERRED)
RUD_SLOT_X = 22.46                                # slot aft end on the centreline (v12: 22.42 -> 22.46 so the rudder strip
                                                  # behind it clears the elevator inboard TE corners (22.40) at full 24 deg;
                                                  # its front face is an arc round the hinge axis) - INFERRED
SPRING_TAB = (3.3677, 5.10)                       # FCOM: Flettner spring tab on the LOWER rudder TE
TRIM_TAB = (5.10, 6.3623)                         # rudder trim tab on the MIDDLE TE
def crown_at(y):
    """cone crown under the rudder (for the rudder bottom rib)"""
    return fc_crown(y)-_off(y)
HINGE_TILT = math.atan2(HINGE1[0]-HINGE0[0], HINGE1[1]-HINGE0[1])     # rudder hinge axis: 26.7 deg aft of vertical
TAB_TILT = math.atan2(TAB1[0]-TAB0[0], TAB1[1]-TAB0[1])
# v12 rudder foot: the photos show the lowest hinge bracket at the rudder's lower leading edge (D-BADA panel lines from
# (20.244, 3.805); VH-PPJ IMG_7437 bracket).  v12.1 (the author: "there shouldn't be a gaping square hole"): only a NARROW notch -
# the rudder nose inside the cove plus 4 cm behind the hinge line, from the crown up to WL 3.78 - so the bracket shows in a
# slot and the rudder's bottom nose clears the crown at full deflection.  Polygon (STA, WL), cut through the rudder.
def _hx(z): return HINGE0[0]+(HINGE1[0]-HINGE0[0])*(z-HINGE0[1])/(HINGE1[1]-HINGE0[1])
RUD_FOOT_CUT = [(19.70, 3.30), (_hx(3.78)-0.30, 3.78), (_hx(3.78)+0.04, 3.78), (_hx(3.30)+0.04, 3.30)]
RUD_FOOT_BRACKET = dict(y=20.10, z=3.60, h=0.07)                  # lowest rudder hinge fitting in the notch (IMG_7437) - INFERRED size
# v12 VOR/LOC antenna (TMJ Communication Fig. 4 "Antenna Locations": VOR/LOC on the fin): one horizontal element each side
# of the fin.  Photos (D-BADC, D-BADA LH; VH-PPJ RH; BA close-up RH): a silver body 20.10 -> 20.27 with a thin rod on to 20.41,
# WL 5.29 (+-1.5 cm); the BA close-up shows it standing off the skin on a blade.  Section sizes ESTIMATED from the photos.
VORLOC = dict(y0=20.10, y1=20.27, y2=20.41, z=5.29, body_d=0.024, rod_d=0.009, stand=0.050, blade_t=0.012)
# v12 logo lights (TMJ Lights 21: "two logo lights are installed in the bottom surface of the horizontal stabilizer ...
# illuminate the logo on the vertical stabilizer").  Flush round lens on the HT lower surface: VH-PPJ underside photo
# (IMG_7439, planform homography rms 0.7 px) STA 21.41 / BL 1.00 (+-0.15); the TMJ Fig. 41 front-view schematic shows them
# further out (~BL 1.6) - photo used.  Lens d 0.08 in a 0.11 bezel (photo, ESTIMATED).
LOGO_LIGHT = dict(y=21.41, b=1.00, d_lens=0.080, d_bezel=0.110)
# v12 rudder tab drive fairings (LH side; D-BADC + D-BADA homographies agree +-2 cm; not seen on the RH photos): oval blisters
# on the rudder skin just ahead of the tab hinge line - spring-tab linkage (centre 20.87/3.50, 0.20 x 0.12) and trim-tab
# actuator (21.63/5.41, 0.18 x 0.13; the photo oval runs on over the tab to 21.79).  Height off the skin ESTIMATED 0.03.
RUD_FAIRINGS = [dict(y0=20.775, y1=20.975, z=3.505, h=0.120, c=0.030), dict(y0=21.540, y1=21.715, z=5.410, h=0.130, c=0.030)]

# =====================================================================================================
# DORSAL FIN (FC side outline + top view)
# =====================================================================================================
# side: top line (11.925, 3.908) (14.336, 3.908) (14.489, 3.921) (17.223, 3.981), then the fillet into the fin LE.
# The drawing shows the fillet as a straight chamfer (17.223,3.981)->(18.468,4.458); the photos show a smooth concave
# sweep, so it is drawn as a cubic tangent to the strake line and to the fin LE that stays within ~5 cm of the chamfer.
# v12.4 (2026-10-07): the curve now ENDS AT THE KINK (tangent to the LE there).  v12 ran it on to (18.65, 4.69), so the dorsal's
# top passed up to 7 cm ahead of the fin LE between STA 18.2 and 18.65 and covered the lower 0.23 m of the fin boot (the author's
# sim shot); D-CDAX ('Dorsal Fin.JPG') shows the boot starting where the fillet meets the LE.
_DF_FILLET = ((16.90, 3.9738), (17.40, 3.9850), (18.30, line_at(FIN_KINK, FIN_LE_TOP, 18.30, 0, 1)), FIN_KINK)
_DF_TOP = [(11.80, 3.84), (11.925, 3.908), (14.336, 3.908), (14.489, 3.921)]+[(y, 3.921+(3.981-3.921)*(y-14.489)/(17.223-14.489)) for y in (15.5, 16.5)]+bez_pts(_DF_FILLET, 40)
df_top_raw = poly_fn(_DF_TOP)
def df_top(y):
    if y <= FIN_KINK[0]: return df_top_raw(y)
    return line_at(FIN_KINK, FIN_LE_TOP, y, 0, 1)
# plan half-width: rounded nose at 12.122 -> 0.122 at 12.489 -> 0.132 at 13.643 -> 0.19 at 17.778 -> fin root 0.217 / 0.245
def df_hw(y):
    if y <= 12.122: return 0.0
    if y <= 12.489:
        u = (12.489-y)/(12.489-12.122); return 0.122*math.sqrt(max(1-u*u, 0.0))
    return lin([12.489, 13.643, 17.778, 18.083, 18.65, 19.0], [0.122, 0.132, 0.190, 0.217, 0.235, 0.236], y)
DF_Y0, DF_Y1 = 12.10, 19.00

# =====================================================================================================
# HORIZONTAL TAIL (FC top view; left half, BL +) + side-view root/tip profiles
# =====================================================================================================
HT_LE0, HT_LE1 = (20.5912, 0.0), (21.2061, 3.0481)          # (STA, BL) straight LE
_HT_TIPC = ((21.2061, 3.0481), (21.2635, 3.3661), (21.5739, 3.3565), (22.1711, 3.3693))
HT_TE0, HT_TE1 = (22.4012, 0.1692), (22.1711, 3.3693)       # TE (elevator TE)
HT_NOTCH = (22.178, 0.123)                                   # root TE cut back inside the rudder slot
HT_TIP = 3.362                                               # tip edge BL (curve flattens at ~3.36; span 6.70-6.73)
HT_Z_LE, HT_Z_TE = 7.085, 7.104                              # side view: chord line LE / TE (incidence ~ -0.6 deg)
HT_TC_ROOT, HT_TC_TIP = 0.140, 0.140                         # side view: root 0.256/1.87, tip 0.16/1.08 -> symmetric ~14 %
ELEV_X = 21.947                                              # elevator split / hinge line (constant STA)
ELEV_B0, ELEV_B1 = 0.172, 3.086                              # elevator span (HSS 3073 = tip rib)
HORN_X = 21.598                                              # elevator horn balance front edge, BL 3.086 -> tip
ETAB0, ETAB1 = (22.249, 0.279), (22.153, 1.743)              # elevator trim tab split line (each elevator)
ETAB_B = (0.283, 1.747)
_HTT = bez_pts(_HT_TIPC, 200)
def ht_le(b):
    b = abs(b)
    if b <= HT_LE1[1]: return line_at(HT_LE0, HT_LE1, b)
    # tip corner: first branch of the curve (BL rising)
    best = None
    for (y, bb) in _HTT:
        if bb >= b: best = y; break
    return best if best is not None else _HTT[-1][0]
def ht_te(b):
    b = abs(b)
    if b >= HT_TE0[1]: return line_at(HT_TE0, HT_TE1, b)
    if b <= HT_NOTCH[1]: return HT_NOTCH[0]
    return line_at(HT_NOTCH, HT_TE0, b)
def ht_zc(y):
    """chord-plane height at STA y (side view LE 7.085 -> TE 7.104)"""
    return HT_Z_LE+(HT_Z_TE-HT_Z_LE)*(y-20.5912)/(22.4012-20.5912)
def elev_x(b):
    return ELEV_X if abs(b) <= ELEV_B1 else HORN_X
def etab_x(b): return line_at(ETAB0, ETAB1, abs(b))

# =====================================================================================================
# VENTRAL STRAKES (FC side view, projected outline); anhedral 30 deg is the earlier estimate (no front/rear view)
# =====================================================================================================
VS_ROOT = [(17.8582, 2.0098), (19.9326, 2.5172)]             # root line in side projection
VS_LOW = [(17.8582, 2.0098), (18.224, 1.8543), (18.6743, 1.928), (18.9329, 1.9703), (20.0172, 2.2444)]  # outer edge (side)
VS_AFT = [(20.0172, 2.2444), (19.9326, 2.5172)]
VS_ANHEDRAL = 30.0
VS_T = 0.040                                                 # plate thickness (ESTIMATED, photo)

# =====================================================================================================
# APU (tail cone)  -  positions measured on two side-on photos (OY-NCM RH side, D-BADC LH side); ESTIMATED +-5 cm
# =====================================================================================================
APU_EXH = dict(y0=21.86, y1=22.14, hw=0.085, lip_f=0.018, lip_a=0.040)   # oval opening on the crown, raised stainless lip
# v8.2: TMJ APU Fig. 4 close-up photo (RH side, scaled on the front-tail-cone joints Fr 50 19.902 / Fr 52A ~21.10 and the
# cone height): slot 0.14 x 0.29 in a 0.29 x 0.43 panel, centre STA ~20.62 / WL ~3.00; round mesh intake d 0.18 at
# ~20.21 / 2.85 (FORWARD of the slot).  OY-NCM photo agrees within ~0.08 m.  ESTIMATED +-3 cm.
APU_INLET = dict(y=20.62, z=3.00, w=0.14, h=0.29)                       # RH side: vertical slot with black screen
APU_PORT = dict(y=20.21, z=2.85, d=0.18)                                # RH side: round flush mesh intake
BEACON = dict(y=21.65, r=0.045, h=0.055)                                # red anti-collision beacon on the fin cap (v12: D-BADC/
                                                                        # D-BADA homographies 21.648/21.647; was 21.45)
NAV_LIGHT = dict(y=END_TIP[0], z=END_TIP[1], r=0.030)                   # rear white nav light in the end cap

# =====================================================================================================
# window / door stations (SRM Fig. 4 sheets 2/3: LH side; windows sit centred between frame pairs)
# =====================================================================================================
FRAMES = {'15': 6.411, '16': 6.806, '17': 7.201, '18': 7.596, '19': 7.991, '20': 8.386, '21': 8.781, '22': 9.176,
          '23': 9.535, '24': 10.057, '25': 10.585, '26': 11.012, '27': 11.423, '28': 11.834, '29': 12.245, '30': 12.656,
          '31': 13.066, '32': 13.395, '33A': 13.645, '33': 13.785, '34': 14.180, '35': 14.391, '35A': 14.531, '36': 14.926,
          '37A': 15.130, '37': 15.270, '38': 15.610, '39': 15.950, '40': 16.292, '40A': 16.432, '41': 16.694,
          '42': 17.096, '43': 17.498, '44A': 17.842, '44': 17.902, '45': 18.065, '46': 18.355, '47': 18.6574, '48': 19.103,
          '49': 19.553, '50': 19.902, '50A': 19.936, '50C': 20.068, '51': 20.676, '51A': 20.704, '52': 21.087, '52B': 21.122}
def bay(a, b): return round(0.5*(FRAMES[a]+FRAMES[b]), 3)
WIN_L = [bay('15', '16'), bay('17', '18'), bay('19', '20'), bay('21', '22'), bay('23', '24'), bay('24', '25'), bay('26', '27'),
         bay('30', '31'), bay('33', '34'), bay('35A', '36')]
WIN_R = [bay('15', '16'), bay('17', '18'), bay('19', '20'), bay('21', '22'), bay('23', '24'), bay('24', '25'), bay('26', '27'),
         bay('28', '29'), bay('30', '31')]
TYPE3_L = 11.962                                 # SRM sheet 3: hatch (and its window) centre
SERVICE_R = 14.105                               # SRM sheet 3: RH service door (dashed) centre, STA 13.83-14.39 outline
