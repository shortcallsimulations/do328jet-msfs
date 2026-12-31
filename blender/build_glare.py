# DO328JET - COCKPIT PASS 2b: standby compass, window pillars (glazing seals), glareshield (2026-10-07).
# v6.1 (texture plan phase 1, item E, 2026-10-11): FGP push centres larger (CRS / HDG face 0.62 R, DH / BARO 0.74 Ri) with lettering that
#   fills them, as on the photos (PUSH_K / CONC_K).  Knob diameters unchanged (they match).
# v5.7 (glareshield pass, 2026-10-09, the author: 'the F/O side should match the captain side; the dash itself should have no bends in it;
# the chronometers should sit flush with the panel'): face = one plane (no 8 deg crease, straight top / bottom edges, the top edge tapers
# to a point outboard of each chronometer as in the UHQ photo), rings mirrored about BL 0, LC-60s set 5.4 mm into the face
# (mainpanel_geom.py GLARE v5.7).  Re-run build_wsframe.py afterwards (it reads the glareshield's lower edge / brow).
# v5.6 (cockpit pass, 2026-10-08, the author: 'get the annunciator panel ... working', glareshield WARN / CAUTN lights that light and reset
# when pushed): master warning / caution switch-lights lettered per TMJ 31 Fig. 42 ('WARN' red / 'CAUTN' amber, was WARNING / CAUTION),
# cap = node GS_MWC_<L|R>_Cap (push clip mwc_<l|r>, click = L:DO328_CAS_MWC_RESET) with lit twins _Cap_LegU_Lit (L:DO328_LT_MW) and
# _Cap_LegL_Lit (L:DO328_LT_MC); all switch-light legends now lettered dead front (overhead style) instead of tinted plates.
# v5.5 (2026-10-08, the author: 'Can you do another pass on the compass? This time with max detail' + TMJ Navigation fig. 24): standby compass
# rebuilt from the TMJ front view and the 'cockpit main panel' close-up - mounting plate with the engraved B / C corrector scale and fixing
# screws, yoke with the corrector housing and keys, black bowl with the card window, flange, white lubber, conical card, lamp housing,
# side bracket (section 7); deviation-card holder and eye-position indicator moved up under it as in the photo (section 8).
# v5.4 (PFD / AFCS pass, the author: 'basic modes of autopilot ... HDG, V/S, and ALT'): the GP-300 controls become sim nodes - every button
# cap pushes 1.5 mm (clip fgp_b_<id>), knobs turn (fgp_k_<id>, RZ, one turn = frames 0..100), push centres push 1.2 mm (fgp_p_<id>),
# DH / MDA and BARO selector rings swing 90 deg between their two labels (fgp_r_<id>), pitch wheel turns about its axle (fgp_pitch, RX);
# lit twins GS_FGP_<id>_BarLit (green mode bars) and GS_FGP_<AP|YD|CPL>_Arrow<L|R>_Lit (coupling arrows) for the visibility code
# (make_cfg.py fgp_components, ApLogic.ts lights).  No geometry moved.
# v5.3 (the author: "the gap in between the glareshield and the panel, and also the thickness of the black part on top of the dash" + "the
# pilot should be able to see everything under the glareshield" (X-Plane 12 328 screenshot)): glareshield face / lip 0.13 m further
# forward (lip STA 3.270) and 22 mm higher (face bottom WL 2.752), FGP / chronometers / switch-lights 16.5 mm higher with it, black
# padded coaming 13 mm instead of 49 mm (brow 6 mm) - numbers and reasoning in mainpanel_geom.py GLARE (v5.3).  From the design eye the
# lip now clears the whole warning-light / switch-light row and every DU top.
# v5.2 (v0.21 bug report, 2026-10-07): FGP / EFIS buttons black, bigger NOSE DN / UP wheel, bigger ASTRO TECH logo, chronometer cover
# glass (DU glass material), glass-ball standby compass with a working card (node CKPT_StbyCompass_Card), eye-position indicator detail.
# v4 (cockpit detail pass 3, the author: "run another detail pass on the glareshield and main panel ... since you know the dimensions of
# the screens and crono please try to make it as accurate as possible"; scale question answered "LC-60 + standards"):
#   * scale K = 0.8895 (mainpanel_geom.py): the handout layout is kept but drawn at 1295/K px/m - the LC-60 is its data-sheet
#     57.4 mm octagon WITHOUT the v3 adapter bezel (the UHQ / 'cockpit main panel' photos show the LCD filling 81 % of the octagon,
#     as on the data sheet), FGP 0.392 m (photo ratio FGP / LC-60 = 6.74 -> 0.387), switch-lights unchanged (overhead size; the
#     photos give 21.4 x 21.8 mm).
#   * fore-aft / height from the 'cockpit main panel.jpg' solve with the EXIF focal length (photosolve/solveB.py): FGP face 0.202 m
#     aft of the DU bezel fronts -> lip STA 3.400 (v3 3.315); FGP centre 0.237 m above the DU row -> WL 2.777 (v3 2.825).
#   * chronometers at BL +-0.306 (photos: 55-58 mm outboard of the switch-light column; handout 0.316); WARNING/CAUTION and GS CNCL
#     38.3 mm apart (photo; handout 32.7) with the white 'GS CNCL' label pill between them, centred on the chronometer height.
#   * under the lip (UHQ): two flood-light housings and two small spot lamps (over FLAPS OVR / COM1 HOT) - positions ESTIMATED.
# v5 (2026-10-07, the author: "give the glareshield another pass.  The buttons on the crono need correcting they're currently beyond the
# border of the instrument, also you can detail the afcs panel.  After that you can wire in the crono"):
#   * LC-60 face re-measured on the data-sheet face drawing (lc60/face.png, 10.47 px/mm, octagon centre = case centre): LCD centre
#     +7.8 mm (v4 +3.0), RESET / START-STOP at (-17.9 / +17.7, -15.3), MODE at (0, -21.3), buttons 10.5 x 8.6 mm (v4 used -20.1 / -26.2
#     from the installation drawing's origin - MODE stood 2.3 mm past the octagon edge).  Face lettering: CHRONOMETER, ASTROTECH logo,
#     LC-60, button legends (photo 'cockpit main panel').  LCD = gauge screen $CHRONO_L / $CHRONO_R (UV 0-1 over 45.1 x 17.0 mm;
#     DO328/Chrono gauge), buttons animated (anim props -> msfs_export clips chr_<side>_<button>, make_cfg chrono_components).
#   * GP-300 flight guidance controller (FCOM Autoflight p18-20; photo 'cockpit main panel' close-up; handout label positions):
#     white legend frames + lettering on every button (BRG circle / diamond symbols), push-centre lettering PUSH DIR / PUSH SYNC /
#     PUSH PRE (FCOM - v4 said PUSH TEST) / PUSH STD, panel lettering CRS IAS HDG ALT, - PFD -, -- BRG --, DH MDA, BARO IN hPa,
#     NOSE DN / NOSE UP, Honeywell.
# Pipeline step 14e (after build_overhead.py and build_efb.py).
# v3 (the author: "It confirmed my suspicion that the glareshield as a whole might be a bit too large. In the photos there's not much
# space on the top and bottom of the chronometer unit"; "The side pillars don't need the black rectangular piece" = the sun-visor
# rails; "The middle should be the outermost point and the section with the chrono and the master caution should be angle very
# slightly outward"):
#   * scale: measured on 'panel.jpg' against the DU bezels / standby instruments (same depth), the FGP is 2.5 DU-bezel widths and
#     the clock octagon is as big as the 3ATI standby ADI - the glareshield IS at the handout's main-panel scale (1295 px/m, FGP
#     0.440 m); the clock's visible octagon is ~67 mm (handout 87 px; photo: the LCD fills only ~60 % of it vs 79 % on the data
#     sheet) -> the LC-60 (57.4 mm) sits in an octagonal adapter bezel.  (A 1516 px/m re-scale on the bare LC-60 was tried and
#     dropped.)
#   * face outline from the handout at 1295 px/m: 0.110 m at the centre (v1 had 0.130 - the 'too much space'), ~0.090 m at the
#     chronometers, ~0.036 m at the ends.
#   * fore-aft: lip at STA 3.315 (was 3.200) - solved from 'panel.jpg' (overhangs the DUs ~0.12 m, as the photos show).
#   * photo line overlay ('panel.jpg', camera solved in photosolve/solve2.py): face bottom / top on the photo within 1 px / 7 mm;
#     padded rim raised to 55 mm above the face top (coaming silhouette was 19-26 px low) and shaped as a rounded brow overhanging
#     the face by 22 mm (the author's close-up from the captain's seat); navy face ends in a rounded tip at
#     BL +-0.60, black coaming on to +-0.70.
#   * plan: the FGP section is the most aft part; outboard of the crease (|BL| 0.235) the face angles FORWARD by sweep_fwd so the
#     chronometer / MASTER WARNING-CAUTION sections face slightly outboard (towards each pilot) - kept aft of the windshield.
# CKPT_Glareshield is rebuilt here (no longer build_cockpit's v1 body).  CKPT_SunVisorRails_L/R deleted.  Uses ctl_lib.py (geometry toolkit) and ckpt_geom.py (glareshield shape).
# the author: "Once you're done with that you can move to the compass, window pillars and glareshield" and "When you reach the
# glareshield I've uploaded 'LC-60 Chronometer' it has the dimensions and exact layout of the glareshield chrono".
# SOURCES
#   [CH-2]  Colour handout 328-300, Main Instruments Panel (refdocs\cockpit\ch-02.png, 2339 x 1653, 1295 px/m - the FGP is
#           x 882-1452 = 0.440 m, same scale as ch-02_v at 886 px/m): glareshield outline, flight guidance panel (3 sections,
#           every knob / button position), WARNING / CAUTION + GS CNCL buttons, LC-60 positions.
#   [LC60]  AvtechTyee / Transicoil LC-60 chronometer data sheet (ARINC 2ATI case): bezel 2.260 in (57.4 mm) square, face
#           2.175 in (55.3 mm), 2.585 in (65.6 mm) across the corner flats; LCD 45.1 x 17.0 mm, 3.0 mm above centre; RESET /
#           START-STOP 10.3 x 8.4 mm at (-/+17.8, -20.1), MODE at (0, -26.2); flange 4.6 mm, face plate 1.9 mm, buttons 2.6 mm
#           proud (measured on the installation diagram at 0.0958 mm/px).
#   [PH]    photos 'panel.jpg', 'cockpit mx.jpg' (glareshield: black padded top, navy face, LC-60 at both ends; centre post with
#           the compass at the top, deviation-card holder and a small two-knob bracket below it), Hainan B-3972 (planespotters:
#           the standby compass = wet compass with a drum card behind a curved window, hanging under the overhead front on the
#           post; orange deviation card in a black holder; bracket with two knobs + lamp), 'cockpit overhead trim.jpg'.
# OBJECTS (collection INT_Cockpit / INT_Glareshield unless noted)
#   CKPT_Glareshield            materials re-assigned: black padded top / rim (M_GS_Top), navy face (M_CkGlare), dark underside
#   CKPT_GlareshieldUnits       deleted (v1 blocks)
#   GS_FGP                      flight guidance panel body (3 sections) + fixed bezels; controls as child objects:
#                               GS_FGP_<ID> knob / button cap / ring (origin on the pivot, axes = FGP axes: X right as seen by the
#                               pilots, Y up the face, Z out of the face), _Push (knob push centre), _Inner, _Leg (legend node),
#                               _Bar (mode-annunciator bar node), _Arrow*, GS_FGP_PITCH_WHEEL (rotation_euler.x)
#   GS_Chrono_L / _R            LC-60 body; _LCD (display node), _RESET / _MODE / _STARTSTOP buttons (push -Z)
#   GS_MWC_L / _R, GS_GSCNCL_L / _R   WARN/CAUTN and GS CNCL switch-lights (v5.6: GS_MWC_<s>_Cap node, clip mwc_<s>, lit twins)
#   CKPT_StbyCompass            (INT_Cockpit) v5.5: plate + adapter to the header, yoke with corrector housing / keys, bowl with the
#                               card window, glass, lubber, flange, lamp housing, side bracket; child CKPT_StbyCompass_Card (clip compass_card)
#   CKPT_PostPlacards           (INT_Cockpit) rebuilt: deviation-card holder + two-knob / lamp bracket on the post
#   CKPT_Seal_<reveal>          (INT_Cockpit) black glazing seal along the glass edge of each windshield / side-window reveal
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
T0 = time.time()
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\legend_lib.py", encoding="utf-8").read())
KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
CK = {}; exec(open(SCR+r"\cockpit_geom.py", encoding="utf-8").read(), CK)
MPG = {}; exec(open(SCR+r"\mainpanel_geom.py", encoding="utf-8").read(), MPG); K = MPG['K']
PALETTE.update({
    'M_GS_Top': (0.035, 0.035, 0.04, 1), 'M_GS_Under': (0.04, 0.06, 0.14, 1), 'M_CkGlare': (0.09, 0.14, 0.34, 1),
    'M_FGP_Body': (0.10, 0.10, 0.11, 1), 'M_FGP_Bezel': (0.05, 0.05, 0.055, 1), 'M_FGP_Btn': (0.035, 0.035, 0.04, 1),   # v5.2: black (was maroon)
    'M_FGP_Leg': (0.30, 0.30, 0.31, 1), 'M_FGP_Bar': (0.62, 0.63, 0.61, 1), 'M_FGP_Arrow': (0.42, 0.42, 0.42, 1),   # v5: unlit coupling arrows grey (photo)  # v7.0: unlit mode bars light grey (photo; the author)
    'M_LC60_Body': (0.05, 0.05, 0.055, 1), 'M_LC60_Face': (0.09, 0.09, 0.10, 1), 'M_LC60_LCD': (0.02, 0.03, 0.03, 1),
    'M_LC60_Btn': (0.13, 0.13, 0.14, 1),
    'M_OH_Knob': (0.06, 0.06, 0.065, 1), 'M_OH_KnobLine': (0.92, 0.92, 0.90, 1), 'M_OH_Chrome': (0.82, 0.83, 0.85, 1),
    'M_OH_LensGrey': (0.62, 0.64, 0.66, 1), 'M_OH_CapBody': (0.03, 0.03, 0.035, 1), 'M_OH_Lens': (0.015, 0.015, 0.02, 1),
    'M_OH_BezelSilver': (0.55, 0.57, 0.60, 1), 'M_OH_Back': (0.02, 0.02, 0.025, 1), 'M_OH_LegW': (0.07, 0.07, 0.075, 1),
    'M_OH_LegA': (0.10, 0.055, 0.015, 1), 'M_OH_LegR': (0.12, 0.018, 0.02, 1),          # v5.2: unlit legends dimmer (as build_overhead v0.22)
    'M_CMP_Body': (0.03, 0.03, 0.035, 1), 'M_CMP_Card': (0.86, 0.85, 0.80, 1), 'M_CMP_Glass': (0.80, 0.85, 0.90, 0.25),
    # v5.2 glass-ball compass card (black, white graduations) and the eye-position indicator balls
    'M_CMP_CardBlk': (0.018, 0.018, 0.02, 1), 'M_CMP_CardInk': (0.90, 0.90, 0.88, 1), 'M_EPI_Ball': (0.03, 0.05, 0.16, 1),
    'M_EPI_BallW': (0.85, 0.82, 0.72, 1), 'M_EPI_Plate': (0.62, 0.64, 0.66, 1),
    'M_CMP_Lubber': (0.93, 0.93, 0.90, 1),                                            # v5.5: white (photo; was orange)
    'M_CMP_Plate': (0.60, 0.63, 0.66, 1), 'M_CMP_Engrave': (0.02, 0.02, 0.022, 1), 'M_CMP_Interior': (0.008, 0.008, 0.009, 1),
    'M_CMP_Bayonet': (0.16, 0.16, 0.17, 1), 'M_CMP_DevCard': (0.70, 0.36, 0.12, 1), 'M_CMP_Lamp': (0.90, 0.88, 0.80, 1),
    'M_SealRubber': (0.025, 0.025, 0.03, 1), 'M_GS_Label': (0.05, 0.05, 0.055, 1), 'M_GS_Flood': (0.03, 0.03, 0.035, 1),
    'M_GS_FloodLens': (0.90, 0.88, 0.80, 1),
    'M_FGP_LegW': (0.86, 0.86, 0.85, 1), 'M_FGP_Paint': (0.88, 0.88, 0.87, 1),                     # v5: legends / panel lettering
    'M_OH_LitG': (0.25, 1.0, 0.30, 1), 'M_OH_LitY': (1.0, 0.80, 0.10, 1),                          # v5.4: lit mode bars / coupling arrows
    'M_OH_LitR': (1.0, 0.10, 0.08, 1), 'M_OH_LitA': (1.0, 0.55, 0.05, 1),                          # v5.6: WARN / CAUTN lit twins
    'M_LC60_Paint': (0.90, 0.90, 0.89, 1), 'M_LC60_LCD_L': (0.01, 0.012, 0.012, 1), 'M_LC60_LCD_R': (0.01, 0.012, 0.012, 1),
})
# v5: small flat artwork helpers (mm, local frame, faces +Z)
def ring_vfm(cx, cy, ro, ri, z, mat, n=28):
    V = []; F = []
    for k in range(n):
        t = 2*math.pi*k/n; c, s_ = math.cos(t), math.sin(t)
        V += [((cx+ro*c)*mm, (cy+ro*s_)*mm, z*mm), ((cx+ri*c)*mm, (cy+ri*s_)*mm, z*mm)]
    for k in range(n):
        a, b = 2*k, 2*((k+1) % n); F.append((a, b, b+1, a+1))
    return V, F, [mat]*n
def outline_vfm(pts, t, z, mat):
    """closed polyline (mm, CCW) drawn as a band of width t inside the outline"""
    n = len(pts); cx = sum(p[0] for p in pts)/n; cy = sum(p[1] for p in pts)/n
    inn = [(cx+(x-cx)*(1-t/max(1e-6, math.hypot(x-cx, y-cy))), cy+(y-cy)*(1-t/max(1e-6, math.hypot(x-cx, y-cy)))) for x, y in pts]
    V = [(x*mm, y*mm, z*mm) for x, y in pts]+[(x*mm, y*mm, z*mm) for x, y in inn]
    F = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
    return V, F, [mat]*n
scn = bpy.context.scene; vl = bpy.context.view_layer
C_CK = bpy.data.collections["INT_Cockpit"]
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name); parent.children.link(c)
    return c
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for n in ["CKPT_GlareshieldUnits", "CKPT_StbyCompass", "CKPT_PostPlacards", "CKPT_SunVisorRails_L", "CKPT_SunVisorRails_R"]+[o.name for o in bpy.data.objects if o.name.startswith(("GS_", "CKPT_Seal_"))]:
    kill(n)
for me in [m for m in bpy.data.meshes if m.name.startswith(("GS_", "CKPT_Seal_")) and m.users == 0]: bpy.data.meshes.remove(me)
C_GS = coll("INT_Glareshield", C_CK)
def wtree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), V
LT, _ = wtree(bpy.data.objects["CKPT_Liner"])
def link_part(ob, parent, W, PW):
    ob.parent = parent; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = PW.inverted() @ W
made = []
# =================================================================== 1. glareshield body (v3, rebuilt)  [CH-2 at 1295 px/m] [PH]
GL = dict(MPG['GLARE'])                                            # v4 (see header); v3: lip 3.315, face 2.7716-2.8813
def glass_bottom(u):
    x = max(abs(u), 0.06); (x0, z0), (x1, z1) = CK['WS'][0], CK['WS'][1]
    z = z0+(z1-z0)*(x-x0)/(x1-x0); return CK['ws_y'](x, z), z
def g_h(u):
    """v5.7: navy face height - full to taper_u0, smoothstep taper to nothing at tip_u (UHQ: the top edge runs down to a point)"""
    a = abs(u); H0 = GL['zt_c']-GL['zb_c']
    if GL.get('taper_lin'):
        # v5.8 (the author: 'no curve on the top of the dash'): straight taper from taper_u0 to the tip, the corner rounded over +-taper_b (C1)
        # v6.0: down to h_tip (44.5 mm, gs_front photo) at the tip, nothing outboard of it (the face ends in a short edge)
        u0, b = GL['taper_u0'], GL['taper_b']; ht = GL.get('h_tip', 0.0); s_ = (H0-ht)/(GL['tip_u']-u0)
        if a > GL['tip_u']+1e-6: return 0.0
        if a <= u0-b: return H0
        if a <= u0+b: return H0-s_*(a-(u0-b))**2/(4*b)
        return max(0.0, H0-s_*(a-u0))
    if a <= GL['taper_u0']: return H0
    k = min(1.0, (a-GL['taper_u0'])/(GL['tip_u']-GL['taper_u0'])); return H0*(1.0-k*k*(3.0-2.0*k))
def g_zb(u): return GL['zb_c']                                        # v5.7: straight bottom edge (was an 8.9 mm droop outboard)
def g_zt(u): return GL['zb_c']+max(0.003, g_h(u))                     # face top; beyond the tip the black coaming carries on 3 mm up
def g_lip(u):
    """v5.7: one plane at lip_sta (no plan crease); outboard of the tip the coaming follows the windshield (12 mm clear), joined to
       the face line by a quadratic blend over +-lip_k (C1)"""
    gy, gz = glass_bottom(u); h = g_zt(u)-g_zb(u)
    lip = GL['lip_sta']-max(0.0, abs(u)-GL['flat_u'])*math.tan(math.radians(GL['sweep_fwd']))
    clr = gy+0.012+GL['rim_fwd']+GL['lean_k']*h; d = clr-lip; k = GL['lip_k']
    return lip if d <= -k else clr if d >= k else lip+(d+k)**2/(4*k)
if GL.get('v7'):
    exec(open(SCR+(r"\glare_v76.py" if GL['v7'].get('v76') else r"\glare_v7.py"), encoding="utf-8").read())   # v7 body + ears (2026-10-11); v7.6 ends (v0.70)
else:
    H_END = 0.0
    # v5.7: rings mirrored about BL 0 (v5.6 sampled -0.697 + 0.02 k: the two sides fell on different BLs, so the faceting of the outboard
    # wing differed left / right); finer outboard of the face tip where the coaming turns along the windshield
    _up = sorted(set([round(0.02*k, 4) for k in range(int(GL['tip_u']/0.02)+1)] +
                     [GL['flat_u'], GL['taper_u0'], GL['tip_u'], 0.06, GL['half_span']] + [round(GL['taper_u0']+d_, 4) for d_ in (-0.03, -0.015, 0.015, 0.03)] +
                     [round(GL['taper_u0']+(GL['tip_u']-GL['taper_u0'])*k/12, 4) for k in range(1, 12)] +
                     [round(GL['tip_u']+(GL['half_span']-GL['tip_u'])*k/14, 4) for k in range(1, 14)]))
    us = sorted(set([-u for u in _up if u > 0] + _up))
    RINGS = []
    for u in us:
        lip = g_lip(u); zb = g_zb(u); zt = g_zt(u); ft_y = lip-GL['lean_k']*(zt-zb); rim_y = ft_y-GL['rim_fwd']
        gy, gz = glass_bottom(u); dy = min(gy+0.006, rim_y-0.006)
        ru = GL['rim_up']; bo = GL['brow']                                  # padded brow overhanging the face (the author's photo)
        RINGS.append([(u, lip, zb), (u, ft_y, zt), (u, ft_y+0.45*bo, zt+0.004), (u, ft_y+0.95*bo, zt+0.30*ru), (u, ft_y+bo, zt+0.60*ru),
                      (u, ft_y+0.55*bo, zt+0.93*ru), (u, ft_y-0.10*bo, zt+ru), (u, rim_y, zt+ru), (u, dy, gz-0.006), (u, dy, zb)])
    NR = len(RINGS[0])
    SEGM = ['M_CkGlare']+['M_GS_Top']*(NR-2)+['M_GS_Under']
    Vg = [p for r in RINGS for p in r]; Fg = []; Mg = []
    for i in range(len(RINGS)-1):
        a0, a1 = NR*i, NR*(i+1)
        for k in range(NR):
            Fg.append((a0+k, a0+(k+1) % NR, a1+(k+1) % NR, a1+k))
            tip = abs(RINGS[i][0][0]) >= GL['tip_u']-1e-6 and abs(RINGS[i+1][0][0]) >= GL['tip_u']-1e-6
            Mg.append('M_GS_Under' if (k == 0 and tip) else SEGM[k])
    Fg.append(tuple(reversed(range(NR)))); Mg.append('M_GS_Top'); Fg.append(tuple(range(NR*(len(RINGS)-1), NR*len(RINGS)))); Mg.append('M_GS_Top')
    kill("CKPT_Glareshield")
    gb = MB(); gb.add(Vg, Fg, Mg, smooth=False)
    gob = gb.build("CKPT_Glareshield", C_CK, sharp=30); made.append(gob.name)
    gob["detail"] = ("Glareshield v5.7 (colour handout outline at the main-panel scale 1295 px/m, 'panel.jpg'; v5.7 the author: no bends, F/O = "
                     "captain side; UHQ photo): navy face %.3f-%.3f (%.0f mm) as ONE plane at lip STA %.3f with straight top and bottom "
                     "edges out to |BL| %.3f, then the top edge runs straight down (v5.8, rounded start) to a point at |BL| %.3f; black padded "
                     "coaming on to the windshield corners, following the windshield bottom 12 mm clear outboard of the tips; mirrored ring layout"
                     % (GL['zb_c'], GL['zt_c'], (GL['zt_c']-GL['zb_c'])*1000, GL['lip_sta'], GL['taper_u0'], GL['tip_u']))
    cnt = [Mg.count('M_CkGlare'), Mg.count('M_GS_Top'), Mg.count('M_GS_Under')]
# =================================================================== 2. face frames
def gpt(u, z):
    return Vector((u, g_lip(u)-GL['lean_k']*(z-g_zb(u)), z))
def gframe(u, z, d=0.0):
    """origin on the glareshield face at (BL u, WL z); X = right as seen by the pilots (towards the F/O), Y = up the face,
       Z = out of the face (aft / up)"""
    e = 1e-4; p = gpt(u, z)
    Tu = (gpt(u+e, z)-gpt(u-e, z)); Tv = (gpt(u, z+e)-gpt(u, z-e))
    Z = Tv.cross(Tu).normalized(); X = -Tu.normalized(); Y = Z.cross(X).normalized()
    M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = p+Z*d
    return M
HPX = 1295.0/K; HX0 = 1167.0; HY0 = 416.5; FGP_Z = GL['fgp_wl']      # v4: handout at 1295/K px/m, FGP centre from the photo solve
SC = K                                                 # knob / button sizes were taken at the handout's 1295 px/m
def h2uz(x, y): return (HX0-x)/HPX, FGP_Z+(HY0-y)/HPX
# =================================================================== 3. generic parts
class Part:
    def __init__(s, name, W, parent, **props): s.name, s.W, s.parent, s.props = name, W, parent, props; s.acc = Acc(W); s.rest = None
PARTS = []
def part(name, W, parent=None, **props):
    p = Part(name, W, parent, **props); PARTS.append(p); return p.acc
def realize(body_name, body_mb, body_W, coll_):
    ob = body_mb.build(body_name, coll_, frame=body_W, sharp=40); made.append(ob.name)
    objs = {body_name: (ob, body_W)}
    for p in [p for p in PARTS if p.props.get('_body') == body_name]:
        o = p.acc.mb.build(p.name, coll_, frame=p.W, sharp=40)
        par, PW = objs.get(p.parent or body_name, (ob, body_W))
        link_part(o, par, p.W, PW)
        if p.rest is not None: o.rotation_mode = 'XYZ'; o.rotation_euler = p.rest
        for k, v in p.props.items():
            if not k.startswith('_'): o[k] = v
        objs[p.name] = (o, p.W); made.append(o.name)
    return ob
def legend_plate(acc, hx, hy, y0, y1, z0, z1, m, r=0.5):
    acc.add(box(-hx, hx, y0, y1, z0, z1, m, r=r))
# ---- switch-light (same as the overhead: 21.8 x 20.9 mm bezel, 16.3 x 15.1 mm cap)
# v5.6: lettered dead-front legends (legend_lib text; cap heights per legend) and, with live = (clip, (lamp upper, lamp lower)), a cap
# node with a 1.8 mm push clip and lit twins 0.1 mm above the legends
def switchlight(body, name, W, leg, col, push=True, k=1.0, live=None, caps=(2.5, 2.4)):
    n = 4; stat = Acc(W @ Matrix.Diagonal((k, k, 1.0, 1.0)), body)
    seq = [(rr_loop(10.9, 10.45, 1.6, n), -0.4), (rr_loop(10.9, 10.45, 1.6, n), 2.4), (rr_loop(10.3, 9.85, 1.0, n), 3.0),
           (rr_loop(9.0, 8.4, 1.4, n), 3.0), (rr_loop(8.6, 8.0, 1.0, n), 2.6), (rr_loop(8.6, 8.0, 1.0, n), -0.4)]
    stat.add(ring_loft(seq, 'M_OH_BezelSilver'))
    stat.add(loft([(rr_loop(8.6, 8.0, 1.0, n), -0.2), (rr_loop(8.6, 8.0, 1.0, n), 0.05)], True, True, ('M_OH_Back',)*3))
    props = dict(_body=BODY, control=name, part='cap', motion='push: location.z -1.8 mm', rest='out (0)')
    if live: props.update(msfs_node=1, anim_clip=live[0], anim_kind='LZ', anim_keys=[0.0, -0.0009, -0.0018])
    cap = part(name, W, None, **props)
    cap.add(prism(rr_loop(8.15*k, 7.55*k, 0.8, 3), -2.0, 3.6, bev=0.35, nb=2, mats=('M_OH_CapBody', 'M_OH_CapBody', 'M_OH_Lens')), True)
    for j, (suf, txt, c_, yc) in enumerate((('_LegU', leg[0], col[0], 3.35*k), ('_LegL', leg[1], col[1], -3.35*k))):
        if not txt: continue
        lg = part(name+suf, W, name, _body=BODY, control=name, part='legend', legend=txt, colour=c_, motion='rides with its cap', rest='-')
        lg.add(text_vfm(txt, caps[j], 0.0, yc, 3.70, 'M_OH_Leg'+c_, wmax=13.0*k))
        if live:
            lt = part(name+suf+'_Lit', W, name, _body=BODY, control=name, part='lamp', lamp=live[1][j], colour=c_, msfs_node=1,
                      motion='rides with its cap; visible while %s = 1' % live[1][j], rest='-')
            lt.add(text_vfm(txt, caps[j], 0.0, yc, 3.80, 'M_OH_Lit'+c_, wmax=13.0*k))
# =================================================================== 4. flight guidance panel  [CH-2]
# v7.0 (v0.87, 2026-10-19, the author: final pass on the guidance panel): GP-300 rebuilt from the rectified 'cockpit main panel' photo in
# fgp_v7.py (layout, 71.3 mm frame, 24 mm knobs, 3.6 x 7.5 mm coupling arrows, lettering); the v6 code moved verbatim to fgp_v6.py
BODY = None
uC, zC = h2uz(1167.0, 416.5); WF = gframe(uC, zC)                  # FGP centre on the face (= v6 frame)
exec(open(SCR+(r"\fgp_v7.py" if GL.get('fgp_v7', True) else r"\fgp_v6.py"), encoding="utf-8").read())
# =================================================================== 5. LC-60 chronometers  [LC60] [CH-2]
CHR_SINK = -0.0054
def octa(half, cut):
    h, c = half, cut
    return [(h, -h+c), (h, h-c), (h-c, h), (-h+c, h), (-h, h-c), (-h, -h+c), (-h+c, -h), (h-c, -h)]
def chrono(tag, u, z):
    global BODY
    # v5.7 (the author: 'the chronometers should sit flush with the panel'; UHQ photo): set into the face - the case frame 5.4 mm deeper, so
    # the flange (1.5-4.6) is inside the glareshield and the face plate (4.4-6.5) stands 1.1 mm proud; buttons 3.7 mm proud
    W = gframe(u, z, CHR_SINK); body = MB(); BODY = 'GS_Chrono_'+tag; st = Acc(W, body)
    o0 = resample(octa(33.6, 12.9), 64); o1 = resample(octa(28.7, 11.0), 64); o2 = resample(octa(27.65, 10.6), 64)
    st.add(prism(o1, -1.0, 1.6, bev=0.0, nb=1, mats=('M_LC60_Body',)*3), True)                       # v4: no adapter bezel - case flange on the face
    st.add(prism(o1, 1.5, 4.6, bev=0.6, nb=2, mats=('M_LC60_Body',)*3), True)                        # LC-60 flange 57.4 mm
    st.add(prism(o2, 4.4, 6.5, bev=0.4, nb=2, mats=('M_LC60_Face',)*3), True)                        # face plate 55.3 mm
    LY = 7.8                                                                                          # v5: LCD centre (face drawing)
    lw = rr_loop(22.55, 8.5, 1.5, 3); lwo = rr_loop(23.6, 9.55, 2.0, 3)
    st.add(ring_loft([([(x, y+LY) for x, y in lwo], 6.3), ([(x, y+LY) for x, y in lwo], 6.8), ([(x, y+LY) for x, y in lw], 6.8),
                      ([(x, y+LY) for x, y in lw], 6.3)], 'M_LC60_Body'))                             # LCD bezel
    lcd = part('GS_Chrono_%s_LCD' % tag, W, None, _body=BODY, control='LC60_'+tag, part='display', legend='88:88:88 + LT UTC FLIGHT SW DC DATE',
               colour='LCD', motion='-', rest='-', screen='$CHRONO_'+tag)
    # v5.1 (the author: chrono buttons work but nothing on screen): the LCD front was at z 6.25, BEHIND the face plate's front (6.5) - the
    # gauge was running but hidden.  Now 6.7 (0.1 below the LCD bezel lip 6.8) and 0.1 mm inside the bezel wall (no side z-fight)
    lcd.add(box(-22.45, 22.45, LY-8.4, LY+8.4, 5.4, 6.7, 'M_LC60_LCD_'+tag, r=1.4))
    # face lettering (photo / data sheet): ASTROTECH wedge logo, CHRONOMETER, LC-60
    # v5.2 (the author: 'Astrotech logo on the chronometer can be bigger'): wedge 9.7 -> 15.4 mm, lettering cap 0.75 -> 1.2 mm
    st.add(_poly_vfm([(-7.6, 23.4), (7.8, 22.1), (7.8, 24.7)], 6.55, 'M_LC60_Paint'))
    st.add(text_vfm('ASTRO TECH', 1.2, -0.3, 26.15, 6.55, 'M_LC60_Paint'))
    # v5.2 (the author: 'chronometer glass should be as dark as main panel glass'): cover glass over the LCD window, the DU-870 glass
    # material (M_CkGlass: metallic, nearly black - msfs_export GLASS_PBR); 0.15 mm in front of the LCD, inside the bezel lip
    st.add(([((x)*mm, (y+LY)*mm, 6.85*mm) for x, y in rr_loop(22.5, 8.45, 1.45, 3)], [tuple(range(len(rr_loop(22.5, 8.45, 1.45, 3))))],
            ['M_CkGlass']))
    st.add(text_vfm('CHRONOMETER', 2.0, 0.0, 19.0, 6.55, 'M_LC60_Paint', wmax=30.0))
    st.add(text_vfm('LC-60', 2.3, 0.0, -8.6, 6.55, 'M_LC60_Paint'))
    for nm, bx_, by_, lab in (('RESET', -17.9, -15.3, ['RESET']), ('STARTSTOP', 17.7, -15.3, ['START', 'STOP']), ('MODE', 0.0, -21.3, ['MODE'])):
        Wb = W @ T(bx_, by_, 6.5)
        Acc(Wb, body).add(ring_loft([(rr_loop(5.25, 4.3, 1.6, 3), -0.2), (rr_loop(5.25, 4.3, 1.6, 3), 0.3), (rr_loop(4.85, 3.9, 1.4, 3), 0.5),
                                     (rr_loop(4.85, 3.9, 1.4, 3), -0.2)], 'M_LC60_Body'))
        b_ = part('GS_Chrono_%s_%s' % (tag, nm), Wb, None, _body=BODY, control='LC60_'+tag, part='button', legend=' / '.join(lab),
                  motion='push: location.z -1.0 mm', rest='out (0)', msfs_node=1,
                  anim_clip=('chr_%s_%s' % (tag, nm)).lower(), anim_kind='LZ', anim_keys=[0.0, -0.0005, -0.001])
        b_.add(prism(rr_loop(4.65, 3.7, 1.2, 3), -1.5, 2.6, bev=0.4, nb=2, mats=('M_LC60_Btn',)*3), True)
        if len(lab) == 1: b_.add(text_vfm(lab[0], 1.25, 0.0, 0.0, 2.63, 'M_LC60_Paint', wmax=7.4))
        else:
            b_.add(text_vfm(lab[0], 1.1, 0.0, 0.85, 2.63, 'M_LC60_Paint', wmax=7.4)); b_.add(text_vfm(lab[1], 1.1, 0.0, -0.85, 2.63, 'M_LC60_Paint', wmax=7.4))
    ob = realize(BODY, body, W, C_GS)
    lo = bpy.data.objects['GS_Chrono_%s_LCD' % tag]; me = lo.data; uvl = me.uv_layers.new(name='UVMap')      # v5: gauge UVs 0-1
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; x0_, x1_, y0_, y1_ = min(xs), max(xs), min(ys), max(ys)
    for lp in me.loops:
        co = me.vertices[lp.vertex_index].co; uvl.data[lp.index].uv = ((co.x-x0_)/(x1_-x0_), (co.y-y0_)/(y1_-y0_))
    ob["detail"] = ("LC-60 chronometer (AvtechTyee data sheet, ARINC 2ATI case): bezel 57.4 mm octagon, face 55.3 mm, LCD 45.1 x 17.0 mm "
                    "7.8 mm above centre (gauge $CHRONO_%s), RESET / START-STOP at (-/+17.8, -15.3), MODE at (0, -21.3) - v5 from the "
                    "data-sheet face drawing, inside the octagon; mounted straight on the face (v4: no adapter - UHQ / 'cockpit main "
                    "panel' photos); BL %+.3f WL %.3f (photo solve)" % (tag, u, z))
    return ob
CHR_U = 0.304; CHR_Z = FGP_Z-0.0075                     # v4: photo solves 'cockpit main panel' 0.305 / UHQ 0.299 (handout 0.316)
for tag, sg in (('L', 1), ('R', -1)):
    chrono(tag, sg*CHR_U, CHR_Z)
# =================================================================== 6. WARNING / CAUTION and GS CNCL  [CH-2]
SWL_U = (1167.0-804.3)/HPX; SWL_DZ = 0.0383*math.cos(math.radians(15.0))/2      # handout column BL 0.249; 38.3 mm apart (photo)
for tag, sg in (('L', 1), ('R', -1)):
    # v5.6: WARN / CAUTN per TMJ 31 Fig. 42 (live: push clip mwc_<l|r>, lit twins from L:DO328_LT_MW / _MC); GS CNCL static for now
    for nm, dz, leg, col in (('MWC', SWL_DZ, ('WARN', 'CAUTN'), ('R', 'A')), ('GSCNCL', -SWL_DZ, ('GS', 'CNCL'), ('W', 'W'))):
        u_, z_ = sg*SWL_U, CHR_Z+dz; W = gframe(u_, z_); body = MB(); BODY = 'GS_%s_%s' % (nm, tag)
        if nm == 'MWC': switchlight(body, BODY+'_Cap', W, leg, col, live=('mwc_%s' % tag.lower(), ('L:DO328_LT_MW', 'L:DO328_LT_MC')), caps=(3.1, 3.1))
        else: switchlight(body, BODY+'_Cap', W, leg, col, caps=(2.6, 2.6))
        if nm == 'GSCNCL':                                   # white-outlined 'GS CNCL' label pill above the button (photo)
            la = Acc(gframe(u_, CHR_Z), body)
            la.add(prism(rr_loop(11.6, 3.9, 3.8, 4), -0.3, 0.6, bev=0.2, nb=1, mats=('M_GS_Label',)*3), True)
            la.add(frame_vfm(0.0, 0.0, 22.4, 7.0, 0.55, 0.62, 'M_FGP_Paint'))          # v5.2: painted label (was the cap-legend material)
            la.add(text_vfm('GS CNCL', 3.0, 0.0, 0.0, 0.64, 'M_FGP_Paint', wmax=17.0))
        ob = realize(BODY, body, W, C_GS)
        ob["detail"] = "%s switch-light (overhead size), BL %+.3f WL %.3f (v4: photo spacing 38.3 mm)" % ('/'.join(leg), u_, z_)
# =================================================================== 6b. under the lip: flood-light housings + spot lamps
# v5.8: moved to build_mainpanel.py section 1c (v3.0 final panel pass) - they sit on the new glareshield soffit there.  Run build_mainpanel
# after this script (as always, 14e -> 14f), which rebuilds GS_UnderLights.
# =================================================================== 7. standby compass  [TMJ-NAV fig 24] [PH 'cockpit main panel', Hainan]
# v5.5 (the author: 'Can you do another pass on the compass? This time with max detail' + TMJ Navigation fig. 24 'Stand-by Compass Location',
# detail A): rebuilt from the TMJ front view (600 dpi render, 0.0518 mm / px - flange 824 px = 42.7 mm, the ball measured on the
# 'cockpit main panel' photo against the solved camera: 43 mm) and the 'cockpit main panel' close-up (black ball, card band, white lubber,
# black lamp housing with a metal ring at the bottom, deviation card right under it):
#   * light grey mounting plate 62.6 x 6.1 mm (x 22.2 deep) with the engraved corrector scale (centre index, ticks every 2.8 mm,
#     '10' under the outer ticks, 'B' left / 'C' right), two slotted fixing-screw heads under its ends (the compass turns on them for
#     coefficient A), black gasket and a grey adapter block up to the sloping header (raycast, the compass itself stays level);
#   * black yoke: neck 29.4 mm wide flaring to 33.6 mm round the bowl, 4.5 mm fillets into the plate, front face leaning back 14.6 deg
#     with the corrector housing (raised outline round the two key apertures and the lobe between them, TMJ: correctors for
#     coefficients B and C) and two slotted corrector keys; its lower edge is the window top (V-dip to the centre, 0.8 mm lip);
#   * bowl: black casing (r 17.2) with the card window (fig 24: top = yoke edge, bottom straight 6.9 mm under the centre, +-75 deg),
#     glass inside the window, matt-black interior, flange ring r 21.3 / 20.5 (fig 24 double line, photo rings) + glass retaining ring;
#   * vertical lubber line on the inside of the bowl (TMJ: 'engraved on the inside of the compass bowl'), white (photo);
#   * card: black conical skirt (r 14.3 top -> 12.6 bottom: the ticks lean outwards at the top in fig 24 and in the photo), white
#     ticks every 5 deg (long every 10), bold N 3 6 E 12 15 S 21 24 W 30 33 (photo: letters for the cardinals), pivot cap;
#   * lamp housing (TMJ: 'illuminated by a non-magnetic lamp through a filter', 5 VDC from the 28 VDC EMERGENCY BUS): tapered black
#     housing under the window, metal hex ring + black bayonet cap at the bottom, side bracket with a screw on the left (fig 24).
# Card = node CKPT_StbyCompass_Card (clip compass_card: 0 -> 360 deg about the vertical axis = WISKEY COMPASS INDICATION DEGREES,
# make_cfg compass_components) - names, frame and clip unchanged.
def ray(tree, o, d):
    h = tree.ray_cast(Vector(o), Vector(d).normalized(), 2.0); return h
RF, RFI = 21.3, 20.5                               # flange outer / step radius (fig 24 double line)
RCO, RCI, RGL = 17.2, 16.3, 16.8                   # casing outer, interior shell, glass
Y_PL0, Y_PL1, PZH = 27.85, 33.9, 11.1              # plate bottom / top above the bowl centre, plate half depth
Y_WB = -6.94                                       # window bottom (fig 24 y 840)
YT_TAB = [(0.0, 4.20), (1.55, 4.40), (3.6, 5.05), (5.7, 5.47), (6.7, 5.80), (8.3, 6.0), (11.9, 6.42), (14.0, 6.47), (40.0, 6.5)]
def interp(tab, x):
    x = abs(x)
    for (x0, y0), (x1, y1) in zip(tab[:-1], tab[1:]):
        if x <= x1: return y0+(y1-y0)*(x-x0)/(x1-x0)
    return tab[-1][1]
CMP_Y = 3.291                                                              # STA of the bowl centre (v5.2)
zl = []
for X_ in (-30.0, -15.0, 0.0, 15.0, 30.0):
    for Z_ in (-PZH+0.5, 0.0, PZH-0.5):
        h_ = ray(LT, (-X_*mm, CMP_Y+Z_*mm, 3.05), (0, 0, 1))
        if h_[0] is not None: zl.append(h_[0].z)
CMP_Z = (min(zl) if zl else 3.236)-(Y_PL1+0.6+0.8)*mm                     # plate + gasket 0.8 mm under the lowest header point
CMP = dict(y=CMP_Y, z=CMP_Z)
Wc = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); Wc.translation = Vector((0.0, CMP_Y, CMP_Z))   # X right, Y up, Z aft
Wv = Wc @ Matrix.Rotation(math.radians(-90), 4, 'X')                    # Z' = up, Y' = forward
cb = MB(); va = Acc(Wv, cb); ca_ = Acc(Wc, cb)
def V3(x, y, z): return (x*mm, y*mm, z*mm)
# ---- bowl casing + interior shell with the card window, rims (one closed hollow solid)
NU = 96; DU = 2*math.pi/NU; JW = 20                                       # window +-20 steps = +-75 deg
def ytop_u(u):
    y = 5.5
    for _ in range(3):
        rho = math.sqrt(max(0.0, RCO**2-y*y)); y = interp(YT_TAB, rho*math.sin(min(abs(u), JW*DU)))
    return y
NA, NB, NC = 9, 6, 11
def shell_rows(R, u, ya):
    pa, pb = math.acos(max(-1, min(1, ya/R))), math.acos(max(-1, min(1, Y_WB/R)))
    return [pa*k/NA for k in range(1, NA+1)]+[pa+(pb-pa)*k/NB for k in range(1, NB+1)]+[pb+(math.pi-pb)*k/NC for k in range(1, NC)]
def sph(R, u, ph): return (R*math.sin(ph)*math.sin(u), R*math.cos(ph), R*math.sin(ph)*math.cos(u))
def shell(R, hole_top_dy):
    V = []; idx = {}; nr = NA+NB+NC-1
    top = len(V); V.append(V3(0, R, 0)); bot = len(V); V.append(V3(0, -R, 0))
    for j in range(NU):
        u = (j-NU//2)*DU
        for k, ph in enumerate(shell_rows(R, u, ytop_u(u)+hole_top_dy)):
            idx[(j, k)] = len(V); V.append(V3(*sph(R, u, ph)))
    F = []; hole = set()
    for j in range(NU):
        j1 = (j+1) % NU; ju = j-NU//2
        F.append((top, idx[(j1, 0)], idx[(j, 0)])); F.append((bot, idx[(j, nr-1)], idx[(j1, nr-1)]))
        for k in range(nr-1):
            if -JW <= ju < JW and NA-1 <= k < NA+NB-1: hole.add((j, k)); continue
            F.append((idx[(j, k)], idx[(j1, k)], idx[(j1, k+1)], idx[(j, k+1)]))
    return V, F, idx
Vo, Fo, Io = shell(RCO, 0.6); Vi, Fi, Ii = shell(RCI, 0.6)
o_ = len(cb.v); ca_.add((Vo, Fo, ['M_CMP_Body']*len(Fo)), True)
oi = len(cb.v); ca_.add((Vi, [tuple(reversed(f)) for f in Fi], ['M_CMP_Interior']*len(Fi)), True)
rim = []                                                                   # window rims: outer edge -> interior edge
k0, k1 = NA-1, NA+NB-1
for ju in range(-JW, JW):
    j, j1 = ju+NU//2, ju+1+NU//2
    for k in (k0, k1):
        a, b = o_+Io[(j, k)], o_+Io[(j1, k)]; c, d = oi+Ii[(j1, k)], oi+Ii[(j, k)]
        rim.append((a, b, c, d) if k == k1 else (b, a, d, c))
for ju, sg in ((-JW, 1), (JW, -1)):
    j = ju+NU//2
    for k in range(k0, k1):
        a, b = o_+Io[(j, k)], o_+Io[(j, k+1)]; c, d = oi+Ii[(j, k+1)], oi+Ii[(j, k)]
        rim.append((a, b, c, d) if sg > 0 else (b, a, d, c))
cb.f += rim; cb.m += ['M_CMP_Body']*len(rim); cb.s += [False]*len(rim)
# ---- glass in the window (between the casing and the interior shell, overlapping the window edges)
GV = []; GF = []; NGR = 12; JG = JW+1
for ju in range(-JG, JG+1):
    u = ju*DU; pa = math.acos((ytop_u(u)+1.4)/RGL); pb = math.acos((Y_WB-0.9)/RGL)
    for k in range(NGR+1): GV.append(V3(*sph(RGL, u, pa+(pb-pa)*k/NGR)))
for c_ in range(2*JG):
    for k in range(NGR):
        a = c_*(NGR+1)+k; b = (c_+1)*(NGR+1)+k; GF.append((a, a+1, b+1, b))
ca_.add((GV, GF, ['M_CMP_Glass']*len(GF)), True)
# ---- vertical lubber (inside the bowl, just behind the glass), fig 24 y 640..830
LV = []; LF = []; RL = 16.55
for k in range(9):
    y = 3.4+(-6.4-3.4)*k/8; z = math.sqrt(RL*RL-y*y-0.02)
    LV += [V3(-0.15, y, z), V3(0.15, y, z)]
for k in range(8): LF.append((2*k, 2*k+1, 2*k+3, 2*k+2))
ca_.add((LV, LF, ['M_CMP_Lubber']*len(LF)))
# ---- flange (fig 24 double ring) + glass retaining ring
ca_.add(ring_loft([(circ(16.6, 96), -3.6), (circ(RF, 96), -3.6), (circ(RF, 96), -2.2), (circ(RFI, 96), -1.9), (circ(RFI, 96), -0.5),
                   (circ(16.6, 96), -0.5)], 'M_CMP_Body'))
ca_.add(ring_loft([(circ(17.0, 96), -0.6), (circ(18.9, 96), -0.6), (circ(18.9, 96), 0.4), (circ(18.3, 96), 1.2), (circ(17.0, 96), 1.2)], 'M_CMP_Body'))
# ---- yoke (neck + arms round the bowl): rounded-rectangle sections, polar sampled on the casing azimuths
KF = (15.6-10.2)/20.8; C2 = (17.5-(15.6+KF*2.8))/2.8**2
def zf_lin(Y): return 10.2+KF*(27.8-Y)
def zf(Y): return zf_lin(Y) if Y >= 7.0 else 15.6+KF*(7.0-Y)+C2*(7.0-Y)**2
def rho_c(Y): return math.sqrt(max(0.0, RCO**2-Y*Y))
def fil(Y, r, y0): return r-math.sqrt(max(0.0, r*r-(Y-y0)**2)) if Y > y0 else 0.0
def sect(Y):
    hw = 14.7+2.1*min(1.0, max(0.0, (24.1-Y)/18.6))**1.3+fil(min(Y, 27.8), 4.5, 23.3)
    hw = max(hw, rho_c(Y)+0.35); f_ = max(zf(Y), rho_c(Y)+0.35)
    b_ = -(max(9.5, rho_c(Y)+0.5)+fil(min(Y, 27.8), 1.5, 26.3))
    rf = 3.0 if Y >= 14 else (3.0+(14-Y)*0.5 if Y >= 7 else 6.5+(7-Y)/2.8*9.5)
    rf = min(rf, hw-0.05, f_-0.05); rb = 0.85*min(hw, -b_)
    return hw, f_, b_, rf, rb
def inside(X, Z, s_):
    hw, f_, b_, rf, rb = s_; X = abs(X)
    if X > hw or Z > f_ or Z < b_: return False
    if Z >= 0 and X > hw-rf and Z > f_-rf: return (X-(hw-rf))**2+(Z-(f_-rf))**2 <= rf*rf
    if Z < 0 and X > hw-rb and Z < b_+rb: return (X-(hw-rb))**2+(Z-(b_+rb))**2 <= rb*rb
    return True
def polar(u, s_):
    sx, cz = math.sin(u), math.cos(u); lo, hi = 0.0, 40.0
    for _ in range(32):
        m_ = 0.5*(lo+hi)
        if inside(m_*sx, m_*cz, s_): lo = m_
        else: hi = m_
    return lo
YROW = [28.3, 27.8, 27.5, 27.1, 26.5, 25.7, 24.7, 23.3]
NYL = 14
yv = []; yi = {}
for j in range(NU):
    u = (j-NU//2)*DU; ye = ytop_u(u)
    ys = YROW+[23.3+(ye-23.3)*(1-(1-k/NYL)**1.25) for k in range(1, NYL+1)]
    for k, Y in enumerate(ys):
        r_ = polar(u, sect(Y)); yi[(j, k)] = len(yv); yv.append(V3(r_*math.sin(u), Y, r_*math.cos(u)))
    rg = math.sqrt(max(0.0, (RGL+0.05)**2-ye*ye)); yi[(j, len(ys))] = len(yv); yv.append(V3(rg*math.sin(u), ye, rg*math.cos(u)))   # lip
nyr = len(YROW)+NYL+1
yf = []
for j in range(NU):
    j1 = (j+1) % NU
    for k in range(nyr-1): yf.append((yi[(j, k)], yi[(j, k+1)], yi[(j1, k+1)], yi[(j1, k)]))
ca_.add((yv, yf, ['M_CMP_Body']*len(yf)), True)
# ---- corrector housing on the neck face (raised outline round the key apertures + lobe, fig 24) and the two corrector keys
nrm = Vector((0.0, KF, 1.0)).normalized(); upv = Vector((0.0, 1.0, -KF)).normalized(); SQ = math.sqrt(1+KF*KF)
Wpl = Wc @ Matrix(((1, 0, 0, 0), (0, upv.y, nrm.y, 0), (0, upv.z, nrm.z, zf_lin(0.0)*mm), (0, 0, 0, 1)))   # plane frame, origin at Y = 0
KEY = (6.6, 13.4); RK = 1.85
def key_arc(sx, a0, a1, n=10):
    return [(sx*(KEY[0]+RK*math.cos(math.radians(a0+(a1-a0)*k/n))), KEY[1]+RK*math.sin(math.radians(a0+(a1-a0)*k/n))) for k in range(n+1)]
LOBE = [(5.75, 10.7), (5.2, 8.6), (2.9, 7.55), (1.45, 7.4)]
KDY = 14.6-KEY[1]; KA0 = math.degrees(math.atan2(KDY, math.sqrt(RK*RK-KDY*KDY)))   # housing bottom edge meets the key circle here
half_r = [(9.45, 27.9), (9.45, 14.6)]+key_arc(1, KA0, -120.0)+LOBE
outline = half_r+[(0.0, 7.3)]+[(-x, y) for x, y in reversed(half_r)]          # clockwise seen from the front
loop2 = [(x, y*SQ) for x, y in reversed(outline)]                                 # CCW, plane coordinates
Acc(Wpl, cb).add(prism(loop2, -0.6, 0.65, bev=0.25, nb=2, mats=('M_CMP_Body',)*3))          # flat: planar n-gon top
for sx in (-1, 1):
    Wk = Wpl @ T(sx*KEY[0], KEY[1]*SQ, 0.0); ka_ = Acc(Wk, cb)
    ka_.add(lathe([(0.5, 1.4), (0.95, 1.4), (1.05, 1.6), (1.05, 1.95), (0.5, 2.0)], 24, mat='M_CMP_Body'), True)   # aperture rim
    ka_.add(lathe([(0.68, 0.0), (0.68, 1.42)], 24, mat='M_OH_Back'))                                                 # aperture
    ka_.add(lathe([(0.5, 0.0), (0.5, 1.0), (1.15, 1.0), (1.25, 0.85), (1.25, 0.0)], 20, mat='M_OH_Chrome'), True)   # key shaft
    Acc(Wk @ Matrix.Rotation(math.radians(sx*35.0), 4, 'Z'), cb).add(box(-0.85, 0.85, -0.15, 0.15, 1.2, 1.28, 'M_OH_Back'))   # slot
# ---- mounting plate, engraved corrector scale, fixing screws, gasket, adapter to the header
va.add(prism(rr_loop(31.3, PZH, 2.0, 3), Y_PL0, Y_PL1, bev=0.4, nb=1, bev0=0.4, mats=('M_CMP_Plate',)*3))
pf = Acc(Wc @ T(0.0, 0.0, PZH+0.03), cb)
pf.add(rect_vfm(-0.1, 0.1, 28.55, 33.25, 0.0, 'M_CMP_Engrave'))                                       # centre index
for x_ in (-5.65, -2.83, 2.83, 5.65): pf.add(rect_vfm(x_-0.1, x_+0.1, 31.6, 33.25, 0.0, 'M_CMP_Engrave'))
for t_, x_ in (('B', -12.9), ('10', -5.8), ('10', 5.8), ('C', 12.9)): pf.add(text_vfm(t_, 1.9, x_, 29.45, 0.0, 'M_CMP_Engrave'))
for sx in (-1, 1):
    va.add(lathe([(Y_PL0-1.3, 0.0), (Y_PL0-1.25, 1.9), (Y_PL0-0.95, 3.2), (Y_PL0-0.45, 3.9), (Y_PL0-0.2, 4.0), (Y_PL0+0.3, 4.0),
                  (Y_PL0+0.3, 0.0)], 28, c=(sx*25.0, 0.0), mat='M_OH_Chrome'), True)
    va.add(box(sx*25.0-0.35, sx*25.0+0.35, -1.85, 1.85, Y_PL0-1.33, Y_PL0-1.12, 'M_OH_Back'))           # screw slot
    va.add(box(sx*25.0-0.35, sx*25.0+0.35, -2.4, 2.4, Y_PL0-1.12, Y_PL0-0.85, 'M_OH_Back'))
va.add(prism(rr_loop(30.8, PZH-0.4, 1.8, 3), Y_PL1-0.1, Y_PL1+0.6, mats=('M_CMP_Body',)*3))
afp = rr_loop(30.4, PZH-0.7, 1.6, 3); n_a = len(afp); AV = []; ad_h = []
for x_, y_ in afp: AV.append(tuple(Wv @ Vector((x_*mm, y_*mm, (Y_PL1+0.5)*mm))))
for k in range(n_a):
    p0 = Vector(AV[k]); h_ = ray(LT, p0, (0, 0, 1)); zt = (h_[0].z if h_[0] is not None else p0.z+0.02)+0.002
    ad_h.append((zt-p0.z)*1000); AV.append((p0.x, p0.y, zt))
AF = [tuple(reversed(range(n_a))), tuple(range(n_a, 2*n_a))]+[(k, (k+1) % n_a, n_a+(k+1) % n_a, n_a+k) for k in range(n_a)]
cb.add(AV, AF, 'M_CkLiner', smooth=False)
# ---- lamp housing (vertical axis 12 mm aft of the bowl centre), hex ring, bayonet cap; side bracket + screw (fig 24)
LC = (0.0, -12.0)                                                           # Wv (x, y'): y' = -Z
va.add(lathe([(-22.45, 0.0), (-22.45, 8.1), (-22.25, 8.2), (-9.0, 5.85), (-8.35, 5.45), (-7.95, 4.4), (-7.75, 2.2), (-7.7, 0.0)], 40, c=LC,
             mat='M_CMP_Body'), True)
va.add(prism(circ(7.3, 6, c=LC), -24.8, -22.3, bev=0.3, nb=1, bev0=0.3, mats=('M_OH_Chrome',)*3))
va.add(lathe([(-26.3, 0.0), (-26.3, 7.4), (-26.0, 8.0), (-24.75, 8.0), (-24.75, 0.0)], 40, c=LC, mat='M_CMP_Body'), True)
va.add(box(-2.2, 2.2, LC[1]-7.2, LC[1]+7.2, -26.5, -25.2, 'M_CMP_Bayonet'))
ca_.add(box(-12.5, -8.1, -20.0, -10.3, 4.5, 11.0, 'M_CMP_Body', r=0.8))
ca_.add(cyl_x(-14.1, -12.3, -18.6, 7.8, 1.0, 14, 'M_OH_Chrome'))
ca_.add(box(-14.16, -14.02, -18.85, -18.35, 6.85, 8.75, 'M_OH_Back'))
ob = cb.build("CKPT_StbyCompass", C_CK, frame=Wc, sharp=40); made.append(ob.name)
for mn, rgh in (('M_CMP_Body', 0.32), ('M_CMP_Interior', 0.95), ('M_CMP_Plate', 0.55), ('M_CMP_CardBlk', 0.7), ('M_CMP_CardInk', 0.6)):
    if bpy.data.materials.get(mn): bpy.data.materials[mn].roughness = rgh
ob["detail"] = ("Standby magnetic compass v5.5 (TMJ Navigation fig. 24 + 'cockpit main panel' photo): grey mounting plate 62.6 x 6.1 mm "
                "with the engraved B / C corrector scale, two slotted fixing screws, adapter to the header; black yoke with the corrector "
                "housing and two slotted corrector keys; black bowl r %.1f mm with the card window, glass, flange r %.1f, white vertical "
                "lubber; lamp housing with hex ring and bayonet cap, side bracket; bowl centre STA %.3f WL %.3f" % (RCO, RF, CMP_Y, CMP_Z))
# ---- card: black conical skirt, white ticks every 5 deg (long every 10), figures every 30 deg; the label of heading H sits at azimuth
# -90 - H in the card frame (X right, Y' forward, Z' up) so it faces the crew when the card has turned by +H about Z' (frame 100 = 360 deg)
cm = MB(); cv = Acc(Wv, cm)
CR_T, CR_B, CZ_T, CZ_B = 14.3, 12.6, 3.0, -6.4
cv.add(lathe([(CZ_B, 0.0), (CZ_B, CR_B-0.3), (CZ_B+0.2, CR_B), (CZ_T, CR_T), (CZ_T+0.25, CR_T-0.3), (CZ_T+0.45, 9.0), (CZ_T+0.9, 4.0),
              (CZ_T+1.3, 1.6), (CZ_T+1.45, 0.0)], 120, mat='M_CMP_CardBlk'), True)
cv.add(lathe([(CZ_T+1.35, 0.0), (CZ_T+1.35, 1.0), (CZ_T+1.9, 0.7), (CZ_T+2.15, 0.0)], 16, mat='M_OH_Chrome'), True)       # pivot cap
LAB = {0: 'N', 30: '3', 60: '6', 90: 'E', 120: '12', 150: '15', 180: 'S', 210: '21', 240: '24', 270: 'W', 300: '30', 330: '33'}
sl = (CR_T-CR_B)/(CZ_T-CZ_B); gz = 1/math.sqrt(1+sl*sl); gr = sl*gz; r0 = CR_B+(0.0-CZ_B)*sl
for d in range(0, 360, 5):
    ph = math.radians(-90.0-d); cp, sp = math.cos(ph), math.sin(ph)
    Mt = Matrix(((-sp, gr*cp, gz*cp, r0*cp*mm), (cp, gr*sp, gz*sp, r0*sp*mm), (0.0, gz, -gr, 0.0), (0, 0, 0, 1)))
    ta = Acc(Wv @ Mt, cm)
    if d % 10 == 0: ta.add(box(-0.19, 0.19, -0.25/gz, 2.6/gz, -0.05, 0.10, 'M_CMP_CardInk'))
    else: ta.add(box(-0.14, 0.14, 1.2/gz, 2.6/gz, -0.05, 0.10, 'M_CMP_CardInk'))
    if d in LAB: ta.add(text_vfm(LAB[d], 3.3, 0.0, -3.95/gz, 0.12, 'M_CMP_CardInk'))
co = cm.build("CKPT_StbyCompass_Card", C_CK, frame=Wv, sharp=40); made.append(co.name)
co.parent = ob; co.matrix_parent_inverse = ob.matrix_world.inverted()
co["msfs_node"] = 1; co["anim_clip"] = 'compass_card'; co["anim_kind"] = 'RZ'; co["anim_keys"] = [0.0, 180.0, 360.0]
co["detail"] = ("Compass card v5.5: black conical skirt r %.1f -> %.1f mm, %.1f mm high, white graduations every 5 deg (long every 10), "
                "N 3 6 E 12 15 S 21 24 W 30 33 every 30 deg, increasing to the left; turns about its vertical axis with the heading "
                "(clip compass_card, frame = heading / 3.6)" % (CR_T, CR_B, CZ_T-CZ_B))
CMPR = {'centre': [round(CMP_Y, 4), round(CMP_Z, 4)], 'adapter_mm': [round(min(ad_h), 1), round(max(ad_h), 1)], 'header_min': round(min(zl), 4) if zl else None}
# =================================================================== 8. post: deviation-card holder + eye-position indicator  [PH]
def post_frame(z):
    h = ray(LT, (0.0, 3.8, z), (0, -1, 0)); n = h[1].normalized()
    if n.y < 0: n = -n
    n = Vector((0.0, n.y, n.z)).normalized(); X = Vector((-1, 0, 0)); Y = n.cross(X).normalized()
    if Y.z < 0: Y = -Y
    M = Matrix(((X.x, Y.x, n.x, 0), (X.y, Y.y, n.y, 0), (X.z, Y.z, n.z, 0), (0, 0, 0, 1))); M.translation = h[0]; return M
pb = MB()
# v5.5: holder right under the compass as in the photo ('cockpit main panel': the lamp housing overlaps the holder's top edge, the
# eye-position indicator just under the holder; v5.2 had them 40 / 90 mm lower) - top edge 4 mm (along the post) above the sight line
# from the design eye past the lamp cap, i.e. just hidden behind the lamp housing
EYE0 = Vector((0.0, KG['EYE'][1], KG['EYE'][2])); Bw = Wc @ Vector((0.0, -26.3*mm, 20.0*mm))
dv_ = (Bw-EYE0).normalized(); hp_ = LT.ray_cast(Bw+dv_*0.003, dv_, 1.0)
z_hide = hp_[0].z if hp_[0] is not None else CMP_Z-0.012
upz = post_frame(z_hide).col[1].z                                          # sine of the post's slope
zc_card = z_hide-(28.0-4.0)*upz*mm
Wcard = post_frame(zc_card); pa = Acc(Wcard, pb)
pa.add(prism(rr_loop(23.0, 28.0, 2.0, 3), -1.0, 5.0, bev=0.6, nb=1, mats=('M_CMP_Body',)*3), True)
pa.add(box(-20.0, 20.0, -24.5, 25.0, 4.6, 5.25, 'M_CMP_DevCard', r=1.0))
pa.add(ring_loft([(rr_loop(23.0, 28.0, 2.0, 3), 5.0), (rr_loop(23.0, 28.0, 2.0, 3), 6.0), (rr_loop(20.5, 25.5, 1.0, 3), 6.0), (rr_loop(20.5, 25.5, 1.0, 3), 5.0)], 'M_CMP_Body'))
# v5.7 (v0.60, the author 2026-10-12 sim test: 'compass card needs to be modeled to have text on it instead of placeholder lines'): a
# compass correction card - title, FOR / STEER table in two halves (N-150, S-330), 'CHECKED WITH RADIOS ON' and DATE lines, dark
# lettering 0.05 mm over the card.  The STEER values are INFERRED (+-1 deg, the photos are not legible) - placeholders for a real card.
_tm = 'M_PL_TxtDark' if 'M_PL_TxtDark' in bpy.data.materials else 'M_CMP_Body'; _zt = 5.30
pa.add(text_vfm('COMPASS CORRECTION', 2.0, 0.0, 20.6, _zt, _tm, wmax=36.0))
_cx = [-8.6, -3.4, 1.8, 7.0, 12.2, 17.4]
_rows = [(13.6, 'FOR', ['N', '30', '60', 'E', '120', '150']), (8.6, 'STEER', ['359', '029', '061', '091', '121', '149']),
         (1.6, 'FOR', ['S', '210', '240', 'W', '300', '330']), (-3.4, 'STEER', ['181', '211', '239', '269', '301', '331'])]
for _y, _lab, _vals in _rows:
    pa.add(text_vfm(_lab, 1.4, -15.8, _y, _zt, _tm, wmax=7.0))
    for _x, _v in zip(_cx, _vals): pa.add(text_vfm(_v, 1.5, _x, _y, _zt, _tm, wmax=4.6))
for _y in (17.6, 11.1, 6.1, 4.1, -0.9, -5.9):                                     # table rules
    pa.add(box(-19.0, 19.5, _y-0.12, _y+0.12, 5.25, _zt, _tm))
pa.add(box(-12.0, -11.76, -5.9, 17.6, 5.25, _zt, _tm))                             # label column rule
pa.add(text_vfm('CHECKED WITH RADIOS ON', 1.3, 0.0, -10.6, _zt, _tm, wmax=36.0))
pa.add(text_vfm('DATE', 1.3, -14.5, -16.4, _zt, _tm)); pa.add(box(-10.5, 18.5, -17.2, -16.96, 5.25, _zt, _tm))
pa.add(text_vfm('SIGN', 1.3, -14.5, -21.4, _zt, _tm)); pa.add(box(-10.5, 18.5, -22.2, -21.96, 5.25, _zt, _tm))
# v5.2 (the author: 'detail on the 3 ball seat position finder under compass card'): eye-position indicator - light grey V plate, two dark blue
# balls at its upper corners and an ivory ball on a stalk at the bottom, set so that from each pilot's design eye (ckpt_geom EYE) the
# ivory ball covers the FAR blue ball (photo: blue / ivory / blue, ivory lower)
Wkb = post_frame(zc_card-49.0*upz*mm); ka = Acc(Wkb, pb)               # v5.5: 49 mm along the post (was 0.048 m in z)
vplate = [(-25.0, 6.0), (-25.0, 1.5), (-7.0, -10.0), (7.0, -10.0), (25.0, 1.5), (25.0, 6.0)]
ka.add(prism(vplate, -1.0, 2.2, bev=0.5, nb=1, mats=('M_EPI_Plate',)*3), True)
for sx in (-1, 1): ka.add(lathe([(1.8, 0), (1.8, 2.6), (2.2, 2.6), (2.4, 0)], 12, c=(sx*21.0, 4.0), mat='M_GP_Screw' if 'M_GP_Screw' in bpy.data.materials else 'M_OH_Chrome'), True)
def sphere_vfm(c, r, mat, n=16):
    return lathe([(c[2]-r*math.cos(math.pi*k/n), r*math.sin(math.pi*k/n)) for k in range(n+1)], 24, c=(c[0], c[1]), mat=mat)
RBALL = 4.6; OB = 14.0                                                    # ball radius, standoff of the blue balls from the plate (mm)
for sx in (-1, 1):
    ka.add(lathe([(2.0, 0), (2.0, 1.4), (OB, 1.4), (OB, 0)], 12, c=(sx*18.5, 2.0), mat='M_OH_Chrome'), True)
    ka.add(sphere_vfm((sx*18.5, 2.0, OB+RBALL-0.5), RBALL, 'M_EPI_Ball'), True)
EYE = Vector(KG['EYE'])
bL = Wkb @ Vector((18.5*mm, 2.0*mm, (OB+RBALL-0.5)*mm)); bR = Wkb @ Vector((-18.5*mm, 2.0*mm, (OB+RBALL-0.5)*mm))
eL = EYE.copy()                                                           # captain (BL +); his line of sight to the FAR (F/O side) ball
if (bL.x > 0) == (eL.x > 0): bfar = bR
else: bfar = bL
tt = eL.x/(eL.x-bfar.x); cW = eL+tt*(bfar-eL)                            # crosses BL 0 here (symmetric for the F/O)
cL = Wkb.inverted() @ cW; cl = (cL.x/mm, cL.y/mm, cL.z/mm)
v_, f_ = tube([Wkb @ Vector((0.0, 1.0*mm, 2.0*mm)), Wkb @ Vector((0.0, (cl[1]*0.45)*mm, (cl[2]*0.55)*mm)), cW], 1.3*mm, n=10, seg=4)
pb.add(v_, f_, 'M_OH_Chrome')
Acc(Matrix.Translation(cW) @ Matrix(Wkb.to_3x3()).to_4x4(), pb).add(sphere_vfm((0.0, 0.0, 0.0), RBALL, 'M_EPI_BallW'), True)
EPI = {'blue_mm': [18.5, 2.0, round(OB+RBALL-0.5, 1)], 'ivory_mm': [round(v, 1) for v in cl], 't': round(tt, 4)}
ob = pb.build("CKPT_PostPlacards", C_CK, frame=Wcard, sharp=40); made.append(ob.name)
ob["detail"] = ("Centre post below the compass (photos Hainan B-3972, 'cockpit mx'): compass deviation-card holder (orange card, black frame "
                "46 x 56 mm) and the eye-position indicator (v5.2: V plate, blue balls %s mm, ivory ball %s mm in the plate frame - lined up "
                "on the design eyes BL +-%.3f STA %.3f WL %.3f); sizes ESTIMATED" % (EPI['blue_mm'], EPI['ivory_mm'], EYE.x, EYE.y, EYE.z))
# =================================================================== 9. glazing seals on the window reveals  [PH]
GT, _ = wtree(bpy.data.objects["GLASS_Cockpit"])
seal_info = {}
CEN = Vector((0.0, 3.70, 2.70))
for rn in ("CKPT_Reveal_Windshield_L", "CKPT_Reveal_Windshield_R", "CKPT_Reveal_SideWin_L", "CKPT_Reveal_SideWin_R"):
    ro = bpy.data.objects.get(rn)
    if ro is None: continue
    me = ro.data; Wr = ro.matrix_world
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bnd = [e for e in bm.edges if e.is_boundary]; seen = set(); loops = []
    for e in bnd:
        if e.index in seen: continue
        loop = []; cur = e; v = e.verts[0]
        while True:
            seen.add(cur.index); loop.append(v.index); v = cur.other_vert(v)
            nxt = [x for x in v.link_edges if x.is_boundary and x.index not in seen]
            if not nxt: break
            cur = nxt[0]
        loops.append(loop)
    if len(loops) != 2: bm.free(); seal_info[rn] = 'loops=%d' % len(loops); continue
    def gdist(L): return sum(GT.find_nearest(Wr @ bm.verts[i].co)[3] for i in L)/len(L)
    inner, outer = sorted(loops, key=gdist)
    oset = set(outer); pair = {}
    for i in inner:
        for e in bm.verts[i].link_edges:
            j = e.other_vert(bm.verts[i]).index
            if j in oset: pair[i] = j
    Vs = []; Fs = []; m = len(inner)
    for k, i in enumerate(inner):
        p = Wr @ bm.verts[i].co; q = Wr @ bm.verts[pair.get(i, i)].co
        hg = GT.ray_cast(q, (p-q).normalized(), (p-q).length+0.02) if (p-q).length > 1e-6 else (None,)
        if hg[0] is not None and (hg[0]-q).length < (p-q).length: p = hg[0]+(q-hg[0]).normalized()*0.0005   # where the reveal leaves the glass
        d = (q-p); L = d.length; d = d/L if L > 1e-6 else Vector((0, 0, 1))
        nrm = Vector((0, 0, 0))
        for f in bm.verts[i].link_faces: nrm += (Wr.to_3x3() @ f.normal)
        nrm = nrm.normalized() if nrm.length > 1e-9 else Vector((0, 0, 1))
        if nrm.dot(CEN-p) < 0: nrm = -nrm
        w = min(0.012, L*0.6)
        a0 = p+nrm*0.0003; a1 = p+d*w+nrm*0.0003; a2 = p+d*w+nrm*0.0013; a3 = p+nrm*0.0013-d*0.0
        Vs += [tuple(a0), tuple(a1), tuple(a2), tuple(a3)]
    for k in range(m):
        a = 4*k; b = 4*((k+1) % m)
        Fs += [(a, b, b+1, a+1), (a+1, b+1, b+2, a+2), (a+2, b+2, b+3, a+3), (a+3, b+3, b, a)]
    bm.free()
    sm = MB(); sm.add(Vs, Fs, 'M_SealRubber', smooth=False)
    so = sm.build("CKPT_Seal_"+rn.replace("CKPT_Reveal_", ""), C_CK, sharp=40); made.append(so.name)
    so["detail"] = "Black glazing seal along the glass edge of %s, 12 mm wide, 1 mm proud of the reveal (photos: dark edge round the glass)" % rn
    seal_info[rn] = len(inner)
vl.update()
# =================================================================== checks
chk = {'glare_faces': dict(face=cnt[0], top=cnt[1], under=cnt[2]), 'seals': seal_info,
       'face_mm': dict(centre=round((g_zt(0)-g_zb(0))*1000, 1), chrono=round((g_zt(0.3556)-g_zb(0.3556))*1000, 1),
                       u45=round(g_h(0.45)*1000, 1), u52=round(g_h(0.52)*1000, 1)),
       'lip_y': {str(u): round(g_lip(u), 4) for u in (0.0, 0.235, 0.30, 0.3556, 0.45, 0.55, 0.565, 0.60, 0.66, 0.697)},
       'ring_u_sym': max(abs(a+b) for a, b in zip(us, reversed(us)))}
OT = {}
for n in made:
    o = bpy.data.objects.get(n)
    if o and o.type == 'MESH' and len(o.data.polygons): OT[n] = wtree(o)[0]
FIX = ["CKPT_Liner", "GLASS_Cockpit", "CKPT_Glareshield", "CKPT_Panel", "CKPT_PanelWing_L", "CKPT_PanelWing_R", "OH_Console", "OH_ENGLT_Panel", "CKPT_SunVisorRails_L", "CKPT_SunVisorRails_R",
       "CKPT_Reveal_Windshield_L", "CKPT_Reveal_Windshield_R", "CKPT_EFBMount_L", "CKPT_EFBMount_R", "CKPT_PanelInstruments", "CKPT_Yoke_L", "CKPT_Yoke_R"]
FTt = {n: wtree(bpy.data.objects[n])[0] for n in FIX if bpy.data.objects.get(n)}
EXPECT = {("GS_FGP", "CKPT_Glareshield"), ("GS_Chrono_L", "CKPT_Glareshield"), ("GS_Chrono_R", "CKPT_Glareshield"), ("CKPT_StbyCompass", "CKPT_Liner"),
          ("CKPT_PostPlacards", "CKPT_Liner")}
X = {}
for n, t in OT.items():
    for m_, tf in FTt.items():
        if n == m_ or (n, m_) in EXPECT or (n.startswith(("GS_MWC", "GS_GSCNCL")) and m_ == "CKPT_Glareshield") or (n.startswith("CKPT_Seal_") and m_.startswith("CKPT_Reveal")):
            continue
        k = len(t.overlap(tf))
        if k: X["%s|%s" % (n, m_)] = k
chk['overlaps'] = X
chk['n_objects'] = len(made); chk['t_s'] = round(time.time()-T0, 1)
_fn = [o for o in bpy.data.objects if o.name.startswith('GS_FGP') and o.get('msfs_node')]                   # v5.4
chk['fgp_nodes'] = len(_fn); chk['fgp_clips'] = len({o.get('anim_clip') for o in _fn if o.get('anim_clip')})
chk['fgp_lit'] = sorted(o.name for o in _fn if o.name.endswith(('_BarLit', '_Lit')))
_ls = bpy.data.scenes.get('_LEG_SCENE')
if _ls: bpy.data.scenes.remove(_ls)
bpy.ops.wm.save_mainfile()
result = {"checks": chk, "fgp_centre": [round(uC, 4), round(zC, 4)], "epi": EPI, "compass": CMPR,
          "post_z": {"hide": round(z_hide, 4), "card": round(zc_card, 4), "upz": round(upz, 3)}}
