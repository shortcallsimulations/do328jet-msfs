# DO328JET - CENTRE PEDESTAL v3 (upper pedestal pass, 2026-10-07; v2 = cockpit detail pass 4).  Pipeline step 14h (after build_docdoor.py).
# v4.6 (2026-10-16, the author: 'a very high detail pass on the FMS ... Resize and remodel as necessary'): the CDU section is now build_cdu.py
#   (CD-810 v4 from his bench / real-unit photos: square alpha keys, round numerics with a '.' dot and '-' bar, X Y Z under S T U, corner
#   screws in side notches below the face, wider display 110.8 x 71.5 mm, line keys between rib rods, recessed function-key channel, boxed
#   PREV / NEXT, dead-front annunciators with lit legends, photocells).  Node names / clips unchanged.
# v4.5 (2026-10-13, the author: 'start detailing the center pedestal'; I-AIRX front photo through its solved camera, review/ped_gaps_v061.jpg):
#   quadrant lettering ~2x and bold (QL / QEMB: the photo's IDLE / CUT OFF / MAX CLIMB / GUST LOCK read ~5-6 mm, ours were 2.2-2.6 mm),
#   NWS HIGH and GND SPOILER MAN DEPLOY labels likewise; aft Dzus panels get black slotted Dzus heads (r 3.8 mm) at their edge corners
#   instead of the small corner screws (one pair at mid height on the short ones); TREND / EXCEED and IMT / FDR are LARGE push-buttons
#   (the author: 'Those are push buttons I believe, just large'; r 4.8 -> 5.6 mm, labels TREND above / EXCEED below, IMT/FDR below), the
#   REFUEL QTY toggle bigger (k 0.8 -> 1.15) with the photo's white collar; raised black housings round the AIL / STBY AIL / STBY ELEV
#   trim rockers (ribbed rocker tops, arrow marks), RUD trim knob r 9.5 -> 12.5 mm.
# v4.5b (the author on the v4.5 sheets: 'Go for the lines ... the current chrome looking outlines around the buttons will need to be removed;
#   those are painted lines and the elt switch needs to be modelled'): white PAINTED outline lines on the aft panels as in his close-ups
#   (U-brackets round the AIL / STBY AIL / STBY ELEV trim housings, boxes round the red STBY cages joined by a line through PRESS / TO /
#   RESET, box round RUD OFF and PUSHER OFF, [ ] brackets round the TREND-row and TEST buttons, the divider before the STBY TRIM column,
#   an arc under the RUD trim knob); round push-buttons and lamps on the aft panels lose the chrome bezel (black bezel + a painted white
#   ring); the ELT remote switch is modelled: black bezel 20 x 27 mm with a bevelled rim, red rocker paddle with an inset face rocked to
#   ARM, red indicator lens at its top (close-up photo).  AIL housings 35 mm wide (rockers 27 mm) so the bracket clears the STBY AIL cage.
# v4.4 (2026-10-12, v0.60 sim-test fixes): AV-850A volume knobs sweep 9 -> 3 o'clock (ACP_SWEEP); MIC selector lamp bars get lit twins.
# v4.3 (2026-10-11, v0.53 gear / hydraulics pass): NWS HIGH switch-light live (PED_LIVE: clip ped_nws_high, lit twin <- L:DO328_LT_NWS_HIGH).
# v4.2 (2026-10-11, v0.52 fuel follow-up, the author: 'Go for the pedestal model pass'): the TREND panel REFUEL QTY toggle becomes a sim
# node - spring-loaded centre rest (was drawn thrown 15 deg like the 2-position toggles), clip ped_refuel_qty RX: frame 0 = '-' (lever
# aft, +25 deg), 50 centre, 100 = '+' (forward, -25 deg); '+' / '-' marks left of it (handout crop: '+' above, '-' below); invisible
# click box CKPT_PED_TREND_REFUEL_QTY_Click (M_OH_Click) round the lever.  make_cfg.py ped_live_components, RefuelLogic.ts.
# v3.9 (2026-10-09, the author: 'the audio panels need to be coded and animated as well'): AV-850A controls become sim nodes - MIC keys
# latch in 2 mm (acp_<s>_<key>), receiver / NAV / ADF / DME / MLS / ST / MKR knobs push-pull (carrier <name>_Latch, acp_<s>_<ch>_p) and
# turn (acp_<s>_<ch>_r), MIC/MASK push-pull, SPEAKER / HEADPHONE turn, ID-BOTH-VOICE and MUTE 3-position (make_cfg.py
# acp_components, AudioLogic.ts).  No geometry moved.
# v3.8 (2026-10-09, the author after the route test): GND SPOILER MAN DEPLOY, STBY AIL / STBY ELEV trim and the ELT guard are the
# overhead's red cross-bar cage (gpb); v3.8b: the ELT is a red ON / ARM rocker with NO guard (the author, UHQ cockpit photo).
# v3.7 (cockpit pass, 2026-10-08): the aft-panel GND SPOIL OFF and PUSHER OFF switch-lights, STALL WARN TEST LH / RH buttons and the
# guarded GND SPOILER MAN DEPLOY switch-light become sim nodes (PED_LIVE): push clips ped_<id>, guard clip ped_gsp_man_guard (RX 0 ->
# -80 deg), dead-front 'OFF' / 'MAN DEPLOY' legends with lit twins <node>_Lit (L:DO328_LT_GSP_OFF / _PUSHER_OFF / _GSP_MAN) - make_cfg.py
# ped_live_components, GndSpoilerLogic.ts / SpsLogic.ts.  No geometry moved.
# v3.4 (RMU pass, the author: 'Go ahead and pick up the RMU now'): RM-855 screens get their own gauge materials M_RMU1_Screen / M_RMU2_Screen
# (LH = RMU 1, RH = RMU 2; the CDU keeps M_PedScreen), the 12 line keys + 8 function keys of each RMU become sim nodes with a 1.5 mm push
# clip (rmu<n>_<key>), the concentric TUNE knob outer / inner rotate (rmu<n>_tune_o / _i, RZ, 24 detents per turn) - make_cfg.py
# rmu_components, sys/ts/src/rmu/RmuInstrument.ts.  No geometry moved.
# v3.6 (v0.27, FMS first build): the CDU becomes the FMZ-2000 CD-810 (POM fig. 3-1): screen material M_CDU_Screen (gauge $CDU, 0.55 mm
# over its backing), 4 + 4 line keys level with screen lines 2.25 / 4.25 / 6.25 / 8.25, PERF (was PREF), alpha row S-W shifted right with
# DEL / CLR under E / F, numeric '- /' row, annunciator DGRAD; every key CKPT_PED_CDU_<id> is a sim node with a 1.5 mm push clip cdu_<id>
# (ids LSK_L1..R4, PERF .. DIR, KA..KZ, D0..D9, DOT, DASH, SLASH, DEL, CLR), BRT knob cdu_brt (RZ), annunciator lit twins
# CKPT_PED_CDU_ANN_<name>_Lit (M_OH_LitA) - make_cfg.py cdu_components, sys/ts/src/fms/FmsInstrument.ts.
# v3.5 (v0.24a, the author: 'at my normal view distance the screens are flickering'): the RMU screen quads sat 0.05 mm in front of the
# black backing box (z-fighting from a distance) - now 1.05 mm deep, 0.55 mm in front of it.
# v3 - the author: "rebuild the upper part of the center pedestal ... fine tune the radio panels, the audio panels, and the screen switching
# panels.  The autospoiler test panel and the engine maint selector panel should both be covered by another panel ... push down on it
# and it pops open ... make the whole cover a clickspot".  New sources: photos 'More pedastal.PNG' [C] (face-on) and 'Parking Brake
# Lever and Panel.PNG' [D] (oblique), Honeywell A28-1146-121 fig. 3-1 (RM-855) / 12-1 (AV-850A), handout 3x crops.
#   RMUs 113 x 132 mm, chamfered bezel, real screen window (the v2 screen quads sat INSIDE the solid plates - invisible), fig. 3-1 keys;
#   AV-850A: hooded MIC keys with lamp bars, MICROPHONE / EMER brackets, knobs (ST / MKR / MUTE / MIC-MASK are knobs), Dzus;
#   select panel: bar knobs with position ticks / labels; CDU: real display window; covers CKPT_PED_COVER_L / _R (navy, flush, hinge
#   at the lower edge, clip ped_cover_l / _r RX 0 -> 105 deg, msfs_node = click spot) over 24 mm recesses (boolean) holding the
#   test / ENG MAINT panels.
# the author: "What's next. EICAS or pedestal" -> pedestal ("Go for it").  Data and sources: pedestal_geom.py.
# Replaces the v1 objects CKPT_Pedestal, CKPT_PedestalUnits, CKPT_PowerLever_1/2, CKPT_FlapLever and the pass-2 CKPT_PedestalAft
# (the document pocket CKPT_DocPocket / _Contents stays on the aft face at STA 4.12).
# OBJECTS (collection INT_Cockpit / INT_Pedestal).  Unit frames: X = towards the F/O, Y = up the surface (forward), Z = out of it.
#   CKPT_Pedestal                 body: navy top surface (front face 45 deg | quadrant arc | aft panels) + side walls to the floor
#   CKPT_PedestalTrim             light grey rounded rim along both top edges
#   CKPT_PedestalAft              aft box (NO STEP top) from the aft panels to STA 4.12
#   CKPT_PED_<UNIT>               unit bodies (AUDIO_L/R, CDU, RMU_L/R, SELECT, BLANK_C, TEST_L, ENGM_R, aft panels, FLAPS gate box);
#                                 every key / knob / switch is a child object CKPT_PED_<UNIT>_<ID> with its origin on its pivot and
#                                 custom props control / kind / motion / rest (keys push -Z, knobs rotation_euler.z, toggles .x)
#   CKPT_PED_<UNIT>_Screen        RMU / CDU display quads (UV 0-1, render targets for the gauges later)
#   CKPT_PED_PWR_L/_R, _GUST, _LDGEMG, _PBRAKE, _FLAP   quadrant levers, origin on the lateral pivot axis, rotation_euler.x
#                                 (+ = aft); rest = IDLE / stowed / stowed / released / 0
#   CKPT_PED_Markings             quadrant lettering (TAKE OFF ... CUT OFF, POWER, GUST LOCK, ACTIVATED, MAX / PARK, FLAPS 0 12 20 32)
import bpy, bmesh, math, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
T0 = time.time()
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\legend_lib.py", encoding="utf-8").read())
PG = {}; exec(open(SCR+r"\pedestal_geom.py", encoding="utf-8").read(), PG)
PG.update(globals().get('PG_OVR', {}))
PALETTE.update({
    'M_PedBody': (0.10, 0.16, 0.40, 1), 'M_PedTrim': (0.60, 0.64, 0.70, 1), 'M_PedUnit': (0.09, 0.09, 0.10, 1),
    'M_PedUnitFace': (0.13, 0.135, 0.145, 1), 'M_PedKey': (0.06, 0.06, 0.065, 1), 'M_PedKeyLeg': (0.86, 0.86, 0.84, 1),
    'M_PedScreen': (0.01, 0.012, 0.016, 1), 'M_RMU1_Screen': (0.01, 0.012, 0.016, 1), 'M_RMU2_Screen': (0.01, 0.012, 0.016, 1), 'M_PedSlot': (0.01, 0.01, 0.012, 1), 'M_PedChrome': (0.78, 0.79, 0.81, 1),
    'M_PedLever': (0.05, 0.05, 0.055, 1), 'M_PedYellow': (0.88, 0.72, 0.06, 1), 'M_PedRed': (0.72, 0.05, 0.05, 1),
    'M_PedBoot': (0.02, 0.02, 0.022, 1), 'M_PedPBrake': (0.10, 0.11, 0.125, 1),   # v3.3 parking brake boot / blade
    'M_PedWhite': (0.90, 0.90, 0.88, 1), 'M_PedLabel': (0.90, 0.90, 0.88, 1), 'M_PedLamp': (0.20, 0.45, 0.22, 1),
    'M_PedKnob': (0.06, 0.06, 0.065, 1), 'M_PedKnobLine': (0.92, 0.92, 0.90, 1), 'M_PedGrey': (0.42, 0.44, 0.47, 1),
    'M_PedBlue': (0.25, 0.55, 0.95, 1), 'M_PedScrew': (0.55, 0.56, 0.58, 1), 'M_PedLens': (0.015, 0.015, 0.02, 1),
    'M_PedAmber': (0.55, 0.35, 0.05, 1), 'M_PedGreenLamp': (0.10, 0.45, 0.15, 1), 'M_PedPwrKnob': (0.45, 0.50, 0.58, 1),
    # v3 (upper pedestal pass)
    'M_PedKeyBar': (0.50, 0.51, 0.50, 1), 'M_PedRecess': (0.015, 0.015, 0.018, 1), 'M_PedCoverIn': (0.03, 0.03, 0.035, 1),
    'M_CDU_Screen': (0.01, 0.012, 0.016, 1), 'M_OH_LitA': (1.0, 0.55, 0.05, 1),                       # v3.6 (FMS first build)
    'M_OH_LitW': (1.0, 0.93, 0.80, 1), 'M_OH_LegW': (0.07, 0.07, 0.075, 1), 'M_OH_LegA': (0.10, 0.055, 0.015, 1),   # v3.7 live buttons
    # v4 (v0.40 quadrant pass, TMJ 76 Fig. 2): black power-lever knobs with dark grey rings, green G/A buttons on their outboard ends
    'M_PedKnobRing': (0.20, 0.20, 0.22, 1), 'M_PedToga': (0.06, 0.30, 0.12, 1),
    'M_OH_Click': (1.0, 0.0, 1.0, 0.0),                                    # v4.2: invisible click box (msfs_export: invisible + collision)
    'M_PedDzus': (0.045, 0.045, 0.05, 1),                                  # v4.5: black Dzus heads on the aft panels (I-AIRX photo)
    'M_PedLensW': (0.80, 0.80, 0.77, 1),                                   # v4.5: BACK UP / EMG lamp lenses (white, close-up photo)
    'M_PedRedLens': (0.95, 0.10, 0.07, 1), 'M_PedRedDk': (0.50, 0.035, 0.03, 1),   # v4.5b ELT switch indicator lens / paddle face
})
PALETTE['M_PedPwrKnob'] = (0.035, 0.035, 0.04, 1)                  # v4: black (Fig. 2, UHQ photo; was a light blue-grey)
scn = bpy.context.scene; vl = bpy.context.view_layer
C_CK = bpy.data.collections["INT_Cockpit"]
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name); parent.children.link(c)
    return c
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        for ch in list(o.children): kill(ch.name)
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for n in ["CKPT_Pedestal", "CKPT_PedestalUnits", "CKPT_PowerLever_1", "CKPT_PowerLever_2", "CKPT_FlapLever", "CKPT_PedestalAft",
          "CKPT_PedestalTrim", "CKPT_DocPocket", "CKPT_DocPocketContents"]+[o.name for o in bpy.data.objects if o.name.startswith(("CKPT_PED_", "_PED_RECESS_CUT"))]:
    kill(n)
C_PD = coll("INT_Pedestal", C_CK)
made = []
EX = Vector((1, 0, 0))
# =================================================================== 1. profile  [FIT] (pedestal_geom.py)
# front face (plane) | quadrant hump (arc R about QC) | quadrant lower part (plane, tangent to the arc) | aft panels (plane)
P_ = PG['PROF']; HPX, HX0, Y_TOP = PG['HPX'], PG['HX0'], PG['Y_TOP']
A_F, R_, TH0, AQ, A_A = [math.radians(P_[k]) if k != 'R' else P_[k] for k in ('a_front', 'R', 'th0', 'a_q', 'a_aft')]
Sq = (PG['Y_Q']-Y_TOP)/HPX; Sa = (PG['Y_A']-Y_TOP)/HPX; Se = (PG['Y_END']-Y_TOP)/HPX
TOP = Vector((0.0, P_['top'][0], P_['top'][1]))
dF = Vector((0.0, math.cos(A_F), -math.sin(A_F))); FE = TOP+Sq*dF
QC = FE-R_*Vector((0.0, math.sin(TH0), math.cos(TH0)))
Sarc = Sq+R_*(AQ-TH0); QE = QC+R_*Vector((0.0, math.sin(AQ), math.cos(AQ))); dQ = Vector((0.0, math.cos(AQ), -math.sin(AQ)))
AE = QE+(Sa-Sarc)*dQ; dA = Vector((0.0, math.cos(A_A), -math.sin(A_A)))
def prof(s):
    if s < Sq:
        return TOP+s*dF, dF.copy(), Vector((0.0, math.sin(A_F), math.cos(A_F)))
    if s < Sarc:
        th = TH0+(s-Sq)/R_
        return QC+R_*Vector((0.0, math.sin(th), math.cos(th))), Vector((0.0, math.cos(th), -math.sin(th))), Vector((0.0, math.sin(th), math.cos(th)))
    if s < Sa:
        return QE+(s-Sarc)*dQ, dQ.copy(), Vector((0.0, math.sin(AQ), math.cos(AQ)))
    return AE+(s-Sa)*dA, dA.copy(), Vector((0.0, math.sin(A_A), math.cos(A_A)))
qmap = PG['qmap']
def hs(x, y): return (HX0-x)/HPX, (y-Y_TOP)/HPX
def frame_us(u, s, d=0.0):
    P, Tg, N = prof(s); X = -EX; Y = -Tg; Z = N
    M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = P+u*EX+d*N; return M
def frame_h(x, y, d=0.0):
    u, s = hs(x, y); return frame_us(u, s, d)
def theta_of_y(y, C=None):
    """lever angle (rad, 0 = straight up, + = aft) from the pivot C (default the quadrant axis QC) to the surface at fitted row y"""
    C = C or QC; P = prof((y-Y_TOP)/HPX)[0]; return math.atan2(P.y-C.y, P.z-C.z)
def pivot_frame(u, C=None):
    """geometry frame of an upright lever on the pivot axis: X = towards the F/O, Y = radial (up), Z = aft"""
    M = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); M.translation = (C or QC)+u*EX; return M
def obj_frame(u, C=None):
    """object frame of a lever: Rz(180) at the pivot (X = towards the F/O, Y = forward, Z = up) so that rotation_euler = (theta, 0, pi)
       turns the upright lever by theta about the lateral axis, + = aft"""
    M = Matrix.Rotation(math.pi, 4, 'Z'); M.translation = (C or QC)+u*EX; return M
# =================================================================== 2. body, rim, aft box
ss = sorted(set([k*0.004 for k in range(int(Se/0.004)+1)]+[Sq-1e-5, Sq+1e-5, Sarc, Sa-1e-5, Sa+1e-5, Se]))
rings = []
for s in ss:
    P, Tg, N = prof(s); hw = PG['half_width'](Y_TOP+s*HPX)
    rings.append([(hw, P.y, P.z), (-hw, P.y, P.z), (-hw, P.y, PG['FLOOR']), (hw, P.y, PG['FLOOR'])])
V = [v for r in rings for v in r]; F = []; n = 4
for i in range(len(rings)-1):
    for k in range(n): F.append((i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k))
F.append((3, 2, 1, 0)); m = len(rings)-1; F.append((m*n, m*n+1, m*n+2, m*n+3))
mb = MB(); mb.add(V, F, 'M_PedBody', smooth=False)
# v0.63 (the author: 'I'm assuming on the real plane the pedestal continues under the dash and that's where the nose gear goes'): the lower
# body carries on forward under the main panel to the forward bulkhead (STA 2.12) over the nose-gear bay - same width as the pedestal's
# front face, top just under the panel's lower edge (world WL 2.49 = panel frame 2.375, registered +0.115 like the body), closing the
# open space that used to run under the panel from one footwell to the other.  INFERRED.
# v0.65 (the author, route test 2026-10-13: 'weird box from external view ... disappears when zooning out', 'its at every angle'): from STA 2.12
# the box's top corners (BL +-0.225, WL 2.49 final) stood up to ~40 mm OUT of the nose skin ahead of the windshield (the blue-grey
# 'box' on the radome top; the interior model is drawn from outside only up close).  Forward end moved to STA 2.45, where the corners
# are >= 40 mm inside the skin (ray check against FUS_Body / FUS_Radome; nothing of it is visible from the seats).
Y_FWD, Z_EXT = 2.450, 2.375; hw0 = PG['half_width'](Y_TOP); ye = TOP.y+0.004
mb.add([(hw0, Y_FWD, PG['FLOOR']), (-hw0, Y_FWD, PG['FLOOR']), (-hw0, ye, PG['FLOOR']), (hw0, ye, PG['FLOOR']),
        (hw0, Y_FWD, Z_EXT), (-hw0, Y_FWD, Z_EXT), (-hw0, ye, Z_EXT), (hw0, ye, Z_EXT)],
       [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'M_PedBody', smooth=False)
ob = mb.build("CKPT_Pedestal", C_PD, sharp=30); made.append(ob.name)
ob["detail"] = ("Centre pedestal v2: handout outline (half-width 0.225 -> 0.152) on the photo-fitted profile (both photo cameras, rows + rim "
                "widths, rms 3.5 px): front face %.1f deg from the panel bottom (STA %.3f WL %.3f) to (%.3f, %.3f); quadrant hump arc R %.3f about "
                "(STA %.3f, WL %.3f) to (%.3f, %.3f), then %.1f deg to (%.3f, %.3f); aft panels %.1f deg to (%.3f, %.3f)" % (P_['a_front'], TOP.y, TOP.z,
                FE.y, FE.z, R_, QC.y, QC.z, QE.y, QE.z, P_['a_q'], AE.y, AE.z, P_['a_aft'], prof(Se)[0].y, prof(Se)[0].z))
# light grey rounded rim along both top edges (photos)
mb = MB()
for sg in (1, -1):
    pts = []
    for s in ss[::2]+[Se]:
        P, Tg, N = prof(s); hw = PG['half_width'](Y_TOP+s*HPX)
        pts.append(P+Vector((sg*(hw+PG['RIM_OUT']-PG['TRIM_R']), 0, 0))-N*(PG['TRIM_R']*0.35))
    v_, f_ = tube(pts, PG['TRIM_R'], 10, smooth=False); mb.add(v_, f_, 'M_PedTrim', smooth=True)
# light grey lip across the aft edge of the quadrant cover (photos: a bright line between the quadrant and the aft panels)
PL, TL_, NL = prof(Sa-0.002); hwL = PG['half_width'](PG['Y_A'])-0.004
v_, f_ = tube([PL+Vector((hwL, 0, 0))+NL*0.002, PL+Vector((-hwL, 0, 0))+NL*0.002], 0.0035, 10, smooth=False); mb.add(v_, f_, 'M_PedTrim', smooth=True)
PE, TE, NE = prof(Se); hwE = PG['half_width'](PG['Y_END'])
# v4.5b (the author 2026-10-13: 'The area behind the pedestal that says no step in the sim doesn't exist on the real plane. The pedestal ends
# shortly after the last panel'): the NO STEP aft box (CKPT_PedestalAft, from the 'cockpit mx' photo) and the old document pocket with its
# manuals / flashlight are gone.  The body ends with its vertical aft face at the end of the aft panels (his sim-centre photo): light grey
# rounded rim across the aft top edge, light grey face plate, and an open pocket with rounded-top cheeks on the face - pocket from the
# photo, sizes ESTIMATED.  Rim + face plate are part of CKPT_PedestalTrim (stretched by _register like the body); the pocket is airframe
# (INT_Cockpit, world coordinates: register DZ 0.115, aft floor level WL 2.000 from floor_raise.py v0.63).
REG_DZ, FL_W = 0.115, 2.000                                  # v0.63: the AFT floor level (floor_raise.py FL_A; was 2.115)
_ra = PG['TRIM_R']; _xa = hwE+PG['RIM_OUT']-_ra; _ca = PE-NE*(_ra*0.35)-TE*(_ra*0.45)
v_, f_ = tube([_ca+Vector((_xa, 0, 0)), _ca+Vector((-_xa, 0, 0))], _ra, 10, smooth=False); mb.add(v_, f_, 'M_PedTrim', smooth=True)
_y0, _y1, _x0, _z0, _z1 = PE.y-0.0005, PE.y+0.0025, hwE-0.001, PG['FLOOR'], PE.z-0.004
mb.add([(_x0, _y0, _z0), (-_x0, _y0, _z0), (-_x0, _y1, _z0), (_x0, _y1, _z0), (_x0, _y0, _z1), (-_x0, _y0, _z1), (-_x0, _y1, _z1), (_x0, _y1, _z1)],
       [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'M_PedTrim', smooth=False)
ob = mb.build("CKPT_PedestalTrim", C_PD, sharp=60); made.append(ob.name)
ob["detail"] = ("Light grey rounded rim along both top edges of the pedestal (outer edge fitted on both photos) + lip at the quadrant's aft edge; "
                "v4.5b rim across the aft top edge and light grey aft face plate (the pedestal ends at the aft panels, the author's photo)")
_zt = PE.z+REG_DZ; XO, TK, DP = 0.107, 0.004, 0.038; ya, yb = PE.y+0.003, PE.y+0.003+DP
zb, zc, zf = FL_W+0.004, _zt-0.022, FL_W+0.040; rr_ = DP/2
mb = MB()
for sx in (1, -1):                                                   # cheeks: plates with a rounded top (the photo's U outlines)
    prof_ = [(ya, zb), (yb, zb)]+[(ya+rr_+rr_*math.cos(math.pi*k/10), zc-rr_+rr_*math.sin(math.pi*k/10)) for k in range(11)]
    n_ = len(prof_); xa_, xb_ = sx*XO, sx*(XO-TK)
    V = [(xa_, y_, z_) for y_, z_ in prof_]+[(xb_, y_, z_) for y_, z_ in prof_]
    F = [tuple(range(n_)), tuple(range(2*n_-1, n_-1, -1))]+[(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)]
    mb.add(V, F, 'M_PedTrim', smooth=False)
for (x0_, x1_, y0_, y1_, z0_, z1_) in ((-XO+TK, XO-TK, yb-0.003, yb, zb, zf),            # front plate (low)
                                       (-XO, XO, ya, yb, zb-0.003, zb)):                   # bottom
    mb.add([(x0_, y0_, z0_), (x1_, y0_, z0_), (x1_, y1_, z0_), (x0_, y1_, z0_), (x0_, y0_, z1_), (x1_, y0_, z1_), (x1_, y1_, z1_), (x0_, y1_, z1_)],
           [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'M_PedTrim', smooth=False)
ob = mb.build("CKPT_DocPocket", C_CK, sharp=30)
ob["detail"] = ("v4.5b open pocket on the pedestal's aft face (the author's sim-centre photo, 2026-10-13): light grey, rounded-top cheeks, low front "
                "plate, %.0f mm wide x %.0f deep, top WL %.3f - sizes ESTIMATED; empty (the photo shows no contents)" % (2000*XO, 1000*DP, zc))
# =================================================================== 3. parts machinery
class Part:
    def __init__(s, name, W, parent, props): s.name, s.W, s.parent, s.props = name, W, parent, props; s.acc = Acc(W); s.rot = None
PARTS = []
def part(name, W, parent=None, **props):
    p = Part(name, W, parent, props); PARTS.append(p); return p
def realize(body_name, body_mb, body_W, detail=None):
    global PARTS
    ob = body_mb.build(body_name, C_PD, frame=body_W, sharp=40); made.append(ob.name)
    if detail: ob["detail"] = detail
    objs = {body_name: (ob, body_W)}
    for p in [p for p in PARTS if p.props.get('_body') == body_name]:
        if not p.acc.mb.f: continue
        o = p.acc.mb.build(p.name, C_PD, frame=p.W, sharp=40)
        par, PW = objs.get(p.parent or body_name, (ob, body_W))
        o.parent = par; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = PW.inverted() @ p.W
        if p.rot is not None: o.rotation_mode = 'XYZ'; o.rotation_euler = p.rot
        for k, v in p.props.items():
            if not k.startswith('_'): o[k] = v
        objs[p.name] = (o, p.W); made.append(o.name)
    PARTS = [p for p in PARTS if p.props.get('_body') != body_name]
    for so, bn in SCREENS:
        if bn == body_name: mw = so.matrix_world.copy(); so.parent = ob; so.matrix_parent_inverse = Matrix.Identity(4); so.matrix_basis = ob.matrix_world.inverted() @ mw
    return ob
def text(acc, t, cap, x, y, z, mat='M_PedLabel', wmax=None, emb=0.0):
    if t: acc.add(text_vfm(t, cap, x, y, z, mat, wmax=wmax, emb=emb))
QL, QEMB = float(globals().get('PED_QL', 2.0)), 0.02          # v4.5: quadrant lettering scale + bold (photo ~5-6 mm caps)
BODY = None
# ---- control makers (local mm, frame W at the control centre on the unit face, Z out)
def key(name, W, w, h, leg=None, cap=1.6, z0=0.0, mat='M_PedKey', legmat='M_PedKeyLeg', bez=True, ctl=None, rnd=1.2):
    st = Acc(W, BODY_MB)
    if bez: st.add(ring_loft([(rr_loop(w/2+0.9, h/2+0.9, rnd+0.6, 3), z0-0.3), (rr_loop(w/2+0.9, h/2+0.9, rnd+0.6, 3), z0+0.4),
                               (rr_loop(w/2+0.25, h/2+0.25, rnd+0.2, 3), z0+0.4), (rr_loop(w/2+0.25, h/2+0.25, rnd+0.2, 3), z0-0.3)], 'M_PedUnit'))
    p = part(name, W, None, _body=BODY, control=ctl or name.replace('CKPT_PED_', ''), kind='pb', motion='push: location.z -1.5 mm', rest='out (0)')
    p.acc.add(prism(rr_loop(w/2, h/2, rnd, 3), z0-1.5, z0+3.0, bev=0.45, nb=2, mats=(mat,)*3), True)
    if leg:
        lines = leg.split('\n'); n = len(lines)
        for i, ln in enumerate(lines): text(p.acc, ln, cap, 0.0, (n-1)*cap*0.75-i*cap*1.5, z0+3.05, legmat, wmax=w-1.6)
    return p
def knob(name, W, r, h=12.0, ptr=True, ctl=None, fl=24):
    p = part(name, W, None, _body=BODY, control=ctl or name.replace('CKPT_PED_', ''), kind='knob', motion='rotation_euler.z (+ = CCW seen from the crew)', rest='0')
    p.acc.add(lathe([(0, 0), (0, r+1.2), (1.0, r+1.2), (1.5, r+0.6), (1.5, 0)], 32, mat='M_PedKnob'), True)
    p.acc.add(prism(fluted(r, fl, 0.07, fl*4), 1.2, h, bev=min(1.0, r*0.15), nb=2, draft=0.95, mats=('M_PedKnob',)*3), True)
    if ptr: p.acc.add(box(-0.45, 0.45, 0.15*r, 0.85*r, h-0.1, h+0.12, 'M_PedKnobLine'))
    return p
def knob_ptr(name, W, r, ctl=None):
    """pointer (bar) knob of the select panel"""
    p = part(name, W, None, _body=BODY, control=ctl or name.replace('CKPT_PED_', ''), kind='knob', motion='rotation_euler.z, detents', rest='NORM (0)')
    p.acc.add(lathe([(0, 0), (0, r), (1.6, r), (2.2, 0.9*r), (2.2, 0)], 32, mat='M_PedKnob'), True)
    lp = resample(hull(circ(0.38*r, 40, (0, -0.30*r))+circ(0.14*r, 20, (0, 0.95*r))), 44)
    p.acc.add(prism(lp, 2.0, 14.0, bev=1.0, nb=2, draft=0.95, mats=('M_PedKnob',)*3), True)
    p.acc.add(box(-0.5, 0.5, -0.1*r, 0.8*r, 13.9, 14.12, 'M_PedKnobLine'))
    return p
def tog(name, W, ctl=None, k=0.8, rest=15.0):
    st = Acc(W, BODY_MB)
    st.add(lathe([(0, 0), (0, 5.0*k), (1.2*k, 5.0*k), (1.6*k, 4.4*k), (1.6*k, 0)], 24, mat='M_PedChrome'), True)
    st.add(lathe([(1.5*k, 0), (1.5*k, 3.2*k), (4.0*k, 3.2*k), (4.0*k, 0)], 20, mat='M_PedChrome'), True)
    p = part(name, W @ T(0, 0, 4.0*k), None, _body=BODY, control=ctl or name.replace('CKPT_PED_', ''), kind='tog', motion='rotation_euler.x, throw +-25 deg', rest='0')
    p.acc.add(lathe([(-1.0, 0), (-1.0, 1.4*k), (12.0*k, 1.1*k), (12.0*k, 0)], 14, mat='M_PedChrome'), True)
    p.acc.add(lathe([(11.0*k, 0), (11.0*k, 1.6*k), (13.0*k, 1.6*k), (14.0*k, 0)], 14, mat='M_PedChrome'), True)
    p.rot = (math.radians(rest), 0, 0)                                   # v4.2: rest (deg about X, + = tip aft); 0 = centre
    return p
def annulus(acc, x, y, r0, r1, z, mat='M_PedLabel', n=40):
    """flat painted ring on a face (local mm)"""
    V = [((x+r*math.cos(2*math.pi*k/n))*mm, (y+r*math.sin(2*math.pi*k/n))*mm, z*mm) for r in (r0, r1) for k in range(n)]
    acc.add((V, [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)], [mat]*n))
def pb_round(name, W, r=5.0, ctl=None, cap_mat='M_PedKey', bezel='chrome'):
    st = Acc(W, BODY_MB)
    if bezel == 'chrome':
        st.add(lathe([(0, 0), (0, r+2.6), (1.4, r+2.6), (2.2, r+1.8), (2.2, r+0.6), (1.0, r+0.6), (1.0, 0)], 32, mat='M_PedChrome'), True)
    else:                                                               # v4.5b: black bezel + painted white ring (the author: painted lines)
        st.add(lathe([(0, 0), (0, r+1.9), (1.2, r+1.9), (2.0, r+1.3), (2.0, r+0.6), (1.0, r+0.6), (1.0, 0)], 32, mat='M_PedUnit'), True)
        if bezel == 'paint': annulus(st, 0.0, 0.0, r+2.7, r+3.3, 0.03)       # 'dark': no ring (TREND / IMT FDR, the author's close-up)
    p = part(name, W, None, _body=BODY, control=ctl or name.replace('CKPT_PED_', ''), kind='pb', motion='push: location.z -1.5 mm', rest='out (0)')
    p.acc.add(lathe([(-1.0, 0), (-1.0, r), (2.6, r), (3.4, r*0.8), (3.6, 0)], 28, mat=cap_mat), True)
    return p
def gpb(name, W, ctl=None, w=17.0, h=17.0, leg=('STBY', ''), under='key'):
    """guarded control under a red CROSS-BAR CAGE guard hinged at its top (forward-of-crew) edge (rotation_euler.x, opens -80 deg).
    v3.8 (the author: 'the ground spoiler manual deploy and trim switches should have the same cover as the cab dump and pax oxygen button';
    'the red button on the stall test panel is actually an ELT switch'): the solid red lid is replaced by the overhead's cross-bar cage
    (build_overhead.py k_grd 'cross': frame with an inner lip, cross bars, hinge pin, two lift tabs, red hinge cheeks either side);
    under='tog' puts a small toggle under a deeper cage (ELT remote switch - INFERRED layout)."""
    n = 3
    if under == 'tog':
        p = tog(name, W, ctl=ctl, k=0.5); top = 4.0*0.5+14.0*0.5+1.0               # toggle tip + 1 mm
    else:
        p = key(name, W, w, h, leg='\n'.join(t for t in leg if t), cap=2.6, mat='M_PedKey', ctl=ctl); top = 3.2
    hx, hy = w/2+2.2, h/2+2.2                                                      # cage half-size (2.2 mm round the cap)
    HY, HZ = hy-1.2, top+1.4                                                       # hinge: 1.2 mm in from the top edge, 1.4 mm above the cap / tip
    zb = top-HZ                                                                    # skirt bottom (hinge coords) just above the cap / tip
    if under == 'tog': zb = 0.6-HZ                                                 # deep skirt down to the plate for the toggle
    st = Acc(W, BODY_MB)                                                           # static red hinge cheeks + pins (fixed to the panel)
    for sx in (-1, 1):
        st.add(box(min(sx*(hx-0.4), sx*(hx-3.0)), max(sx*(hx-0.4), sx*(hx-3.0)), HY-1.6, HY+1.4, 0.0, HZ, 'M_PedRed'))
        st.add(cyl_x(sx*(hx-3.0), sx*(hx-0.4), HY, HZ, 1.1, 10, 'M_PedRed'))
    g = part(name+'_Guard', W @ T(0, HY, HZ), None, _body=BODY, control=(ctl or name.replace('CKPT_PED_', ''))+'_GUARD', kind='guard',
             motion='rotation_euler.x: closed 0, open -80 deg (hinge at the top edge)', rest='closed (0)')
    oy = -HY
    lp = lambda a_, b_, r: [(x, y+oy) for x, y in rr_loop(a_, b_, r, n)]
    g.acc.add(ring_loft([(lp(hx, hy, 1.4), zb), (lp(hx, hy, 1.4), 1.6), (lp(hx-0.5, hy-0.5, 0.9), 2.1),
                         (lp(hx-2.4, hy-2.4, 0.8), 2.1), (lp(hx-2.4, hy-2.4, 0.8), 0.7), (lp(hx-1.2, hy-1.2, 1.0), 0.7),
                         (lp(hx-1.2, hy-1.2, 1.0), zb)], 'M_PedRed'), True)
    g.acc.add(box(-0.8, 0.8, oy-hy+1.8, oy+hy-1.8, 0.7, 2.0, 'M_PedRed'))         # cross bars
    g.acc.add(box(-hx+1.8, hx-1.8, oy-0.8, oy+0.8, 0.7, 2.0, 'M_PedRed'))
    g.acc.add(cyl_x(-(hx-3.2), hx-3.2, 0.0, 0.0, 1.0, 10, 'M_PedRed'))           # hinge barrel
    for sx in (-1, 1):                                                             # two lift tabs on the lower (crew) edge
        g.acc.add(box(min(sx*0.6, sx*0.42*hx), max(sx*0.6, sx*0.42*hx), oy-hy-2.4, oy-hy+1.0, 1.1, 2.1, 'M_PedRed', r=0.4))
    return p
# v3.7 (cockpit pass): live push buttons -> export node + 1.5 mm push clip; switch-lights get a dead-front legend (M_OH_Leg<c>) and a
# lit twin <node>_Lit 0.1 mm above it (M_OH_Lit<c>, make_cfg ped_live_components shows it from the lamp L:var)
PED_LIVE = {
    'CKPT_PED_TREND_GND_SPOIL_OFF': dict(clip='ped_gsp_off', leg='OFF', col='W', lamp='L:DO328_LT_GSP_OFF', boxed=True),
    'CKPT_PED_ELT_PUSHER_OFF': dict(clip='ped_pusher_off', leg='OFF', col='W', lamp='L:DO328_LT_PUSHER_OFF', boxed=True),
    'CKPT_PED_ELT_TEST_LH_STALL': dict(clip='ped_stall_test_l'),
    'CKPT_PED_ELT_TEST_WARN_RH': dict(clip='ped_stall_test_r'),
    'CKPT_PED_GNDSPOIL_MAN': dict(clip='ped_gsp_man', leg='MAN\nDEPLOY', col='A', lamp='L:DO328_LT_GSP_MAN', cap=2.4),
    # v4.1 (v0.41 trim pass, TMJ 27 Fig. 20 / 5.2-5.4): RUD (OFF) switch-light 24CC, guarded RESET STBY AIL / RESET STBY ELEV switch-lights
    'CKPT_PED_TRIM_RUD_OFF': dict(clip='ped_trim_rud_off', leg='OFF', col='W', lamp='L:DO328_LT_RUD_OFF', boxed=True),
    'CKPT_PED_TRIM_STBY_AIL': dict(clip='ped_trim_stby_ail', leg='STBY\nAIL', col='W', lamp='L:DO328_LT_STBY_AIL', cap=2.6),
    'CKPT_PED_TRIM_STBY_ELEV': dict(clip='ped_trim_stby_elev', leg='STBY\nELEV', col='W', lamp='L:DO328_LT_STBY_ELEV', cap=2.6),
    # v4.3 (v0.53 gear / hydraulics pass): NWS HIGH switch-light, latching, lamp lit while HIGH (F-LG p8; legend 'ON' and colour INFERRED)
    'CKPT_PED_NWS_HIGH': dict(clip='ped_nws_high', leg='ON', col='W', lamp='L:DO328_LT_NWS_HIGH'),
}
def live_btn(p, W, z0=3.05):
    sp = PED_LIVE[p.name]
    p.props.update(msfs_node=1, anim_clip=sp['clip'], anim_kind='LZ', anim_keys=[0.0, -0.00075, -0.0015])
    if not sp.get('leg'): return p
    lines = sp['leg'].split('\n'); n = len(lines); cap = sp.get('cap', 2.6)
    lt = part(p.name+'_Lit', W, p.name, _body=BODY, control=p.props.get('control'), part='lamp', lamp=sp['lamp'], colour=sp['col'], msfs_node=1,
              motion='rides with the button; visible while %s = 1' % sp['lamp'], rest='-')
    for i, ln in enumerate(lines):
        yy = (n-1)*cap*0.75-i*cap*1.5
        text(p.acc, ln, cap, 0.0, yy, z0, 'M_OH_Leg'+sp['col'], wmax=13.4)
        text(lt.acc, ln, cap, 0.0, yy, z0+0.1, 'M_OH_Lit'+sp['col'], wmax=13.4)
    if sp.get('boxed'):                                                             # handout: 'OFF' in a box outline
        bw_ = text_w(lines[0], cap)+2.6
        p.acc.add(frame_vfm(0.0, 0.0, bw_, cap+2.2, 0.42, z0, 'M_OH_Leg'+sp['col'])); lt.acc.add(frame_vfm(0.0, 0.0, bw_, cap+2.2, 0.42, z0+0.1, 'M_OH_Lit'+sp['col']))
    return p
def elt_switch(name, W):
    """v4.5b (the author's RH close-up): ELT remote switch - black bezel with a bevelled rim, red rocker paddle (inset face) rocked to ARM
    (lower half in), red indicator lens on the bezel above it.  Static (no ELT logic)."""
    st = Acc(W, BODY_MB)
    out_ = rr_loop(10.0, 13.5, 1.8, 3); in_ = rr_loop(7.4, 10.9, 1.0, 3)
    O = ray_loop(out_, (0.0, 0.0), 64); Ob = ray_loop(offset(out_, -0.9), (0.0, 0.0), 64); I = ray_loop(in_, (0.0, 0.0), 64)
    st.add(ring_loft([(O, 0.0), (O, 4.0), (Ob, 4.9), (I, 4.9), (I, 0.8)], 'M_PedKey'))
    st.add(prism(in_, 0.2, 0.8, mats=('M_PedRecess',)*3), True)
    st.add(lathe([(4.6, 0), (4.6, 1.5), (5.3, 1.35), (5.8, 0.8), (6.0, 0)], 16, c=(0.0, 12.2), mat='M_PedRedLens'), True)
    p = part(name, W @ T(0, 0, 0.8), None, _body=BODY, control='ELT', kind='rocker', motion='rotation_euler.x: ARM -7 / ON +7 deg', rest='ARM')
    p.acc.add(prism(rr_loop(6.9, 10.4, 1.3, 3), 0.0, 4.7, bev=0.9, nb=2, mats=('M_PedRed',)*3), True)
    p.acc.add(prism(rr_loop(5.2, 8.2, 1.0, 3), 4.5, 4.95, bev=0.25, nb=1, mats=('M_PedRedDk',)*3), True)
    p.rot = (math.radians(-7), 0, 0)
    return p
def trim_housing(acc, hx, hy, H=11.0, wall=3.2, floor=3.6, tabs='y'):
    """v4.5 (the author's aft-pedestal close-up): raised black trim-switch housing - rounded rim H mm tall with a bevelled top, the rockers
    sitting in its pocket (floor at 'floor' mm), a screw on a tab at the top and bottom centre"""
    out_ = rr_loop(hx, hy, 4.0, 4); in_ = rr_loop(hx-wall, hy-wall, 2.2, 4)
    O = ray_loop(out_, (0.0, 0.0), 64); I = ray_loop(in_, (0.0, 0.0), 64); Ob = ray_loop(offset(out_, -1.2), (0.0, 0.0), 64)
    acc.add(ring_loft([(O, 0.0), (O, H-1.2), (Ob, H), (I, H), (I, floor)], 'M_PedUnit'))
    acc.add(prism(in_, floor-0.6, floor, mats=('M_PedRecess',)*3), True)
    if tabs:                                                                # 'y': ears top / bottom (STBY ELEV), 'x': left / right (AIL)
        for sg in (-1, 1):
            if tabs == 'y': tab = [(x, y+sg*(hy+1.6)) for x, y in rr_loop(5.2, 3.0, 2.8, 3)]; cc = (0.0, sg*(hy+1.8))
            else: tab = [(x+sg*(hx+1.6), y) for x, y in rr_loop(3.0, 5.2, 2.8, 3)]; cc = (sg*(hx+1.8), 0.0)
            acc.add(prism(tab, 0.0, H-2.6, bev=0.6, nb=1, mats=('M_PedUnit',)*3), True)
            acc.add(lathe([(H-2.8, 0), (H-2.8, 2.1), (H-2.1, 1.9), (H-1.9, 0)], 14, c=cc, mat='M_PedScrew'), True)
def rocker2(name, W, ctl=None, split=True):
    """split trim rocker (two halves, each rotation_euler.x +-15 deg) in a black housing"""
    st = Acc(W, BODY_MB); trim_housing(st, 22.0, 23.0)                        # v4.5: 44 x 46 mm housing (was a 34 x 28 x 4 mm plate)
    out = []
    for i, dx in enumerate((-7.0, 7.0) if split else (0.0,)):
        p = part('%s_%s' % (name, 'LR'[i] if split else 'C'), W @ T(dx, 0, 3.6), None, _body=BODY, control=(ctl or name.replace('CKPT_PED_', ''))+('_'+'LR'[i] if split else ''),
                 kind='rocker', motion='rotation_euler.x: +-15 deg (spring centred)', rest='0')
        p.acc.add(prism(rr_loop(6.4 if split else 13.0, 13.0, 2.0, 3), 0.0, 6.4, bev=1.2, nb=2, mats=('M_PedKey',)*3), True)
        for k_ in range(7):                                                       # v4.5: ribbed tops (photo)
            yy = -9.0+3.0*k_; p.acc.add(box(-4.8, 4.8, yy-0.45, yy+0.45, 6.25, 6.75, 'M_PedKey'))
        for yy, sg_ in ((10.6, 1), (-10.6, -1)):                                    # small white arrow marks (photo)
            p.acc.add(([((-1.2)*mm, (yy-sg_*1.0)*mm, 6.42*mm), ((1.2)*mm, (yy-sg_*1.0)*mm, 6.42*mm), (0.0, (yy+sg_*1.0)*mm, 6.42*mm)], [(0, 1, 2) if sg_ > 0 else (0, 2, 1)], ['M_PedLabel']))
        out.append(p)
    return out
def rocker_ail(name, W, clip, ctl=None):
    """v4.1 (handout trim panel crop, TMJ 27 Fig. 20): double aileron trim rocker - two halves STACKED (upper / lower), each rocking left /
    right (rotation_euler.y, LH -12 / RH +12 deg, spring centred; both halves in one clip, as the sim moves them together).  Housing
    38 x 31 mm, halves 30 x 11.5 mm with two grip dots (handout) - ESTIMATED from the handout."""
    st = Acc(W, BODY_MB); trim_housing(st, 17.5, 17.5, H=9.5, tabs='x')       # v4.5: raised housing, ears left / right (photo; was a 38 x 31 x 4 mm plate)
    out = []
    for i, dy in enumerate((6.2, -6.2)):
        p = part('%s_%s' % (name, 'UD'[i]), W @ T(0, dy, 3.6), None, _body=BODY, control=(ctl or name.replace('CKPT_PED_', '')), kind='rocker',
                 motion='rotation_euler.y: LH -12 / RH +12 deg (spring centred)', rest='0',
                 msfs_node=1, anim_clip=clip, anim_kind='RY', anim_keys=[-12.0, 0.0, 12.0])
        p.acc.add(prism(rr_loop(13.5, 5.5, 1.8, 3), -1.0, 5.0, bev=1.0, nb=2, mats=('M_PedKey',)*3), True)   # v4.5b 30 -> 27 mm
        for xx in (-2.6, 2.6): p.acc.add(lathe([(4.9, 0), (4.9, 1.1), (5.12, 0.9), (5.12, 0)], 12, c=(xx, 0.0), mat='M_PedGrey'), True)
        out.append(p)
    return out
def knob_star(name, W, r=9.5, h=13.0, n=5, ctl=None):
    """v4.1: RUD trim selector - five-lobed black knob with a white pointer (handout), spring centred L / R (rotation_euler.z +-30 deg)"""
    p = part(name, W, None, _body=BODY, control=ctl or name.replace('CKPT_PED_', ''), kind='knob', motion='rotation_euler.z: L +30 / R -30 deg (spring centred)', rest='0')
    p.acc.add(lathe([(0, 0), (0, 0.8*r), (1.0, 0.8*r), (1.5, 0.6*r), (1.5, 0)], 32, mat='M_PedKnob'), True)
    lp = [(r*(0.80+0.20*math.cos(n*(2*math.pi*k/(n*16)-math.pi/2)))*math.cos(2*math.pi*k/(n*16)),
           r*(0.80+0.20*math.cos(n*(2*math.pi*k/(n*16)-math.pi/2)))*math.sin(2*math.pi*k/(n*16))) for k in range(n*16)]
    p.acc.add(prism(lp, 1.0, h, bev=1.0, nb=2, draft=0.92, mats=('M_PedKnob',)*3), True)
    p.acc.add(box(-0.5, 0.5, 0.15*r, 0.9*r, h-0.1, h+0.12, 'M_PedKnobLine'))
    return p
def lamp(name, W, mat='M_PedLens', bezel_mat='M_PedChrome'):
    st = Acc(W, BODY_MB)
    st.add(lathe([(0, 0), (0, 5.2), (1.6, 5.2), (2.2, 4.6), (2.2, 3.4), (1.4, 3.4), (1.4, 0)], 24, mat=bezel_mat), True)
    p = part(name, W, None, _body=BODY, control=name.replace('CKPT_PED_', ''), kind='lamp', part='lens', motion='-', rest='-')
    p.acc.add(lathe([(1.2, 0), (1.2, 3.3), (2.4, 3.0), (3.0, 0)], 20, mat=mat), True)
    return p
def screws(acc, hx, hy, z=0.0, inset=4.5, r=2.2):
    for sx in (-1, 1):
        for sy in (-1, 1):
            acc.add(lathe([(z-0.2, 0), (z-0.2, r), (z+0.5, r*0.85), (z+0.7, 0)], 12, c=(sx*(hx-inset), sy*(hy-inset)), mat='M_PedScrew'), True)
def unit_plate(name, rect, mat='M_PedUnit', screw=True, rnd=2.0):
    """unit body on the front face / aft panels: returns (W, acc, hx, hy) with W at the rect centre on the surface"""
    global BODY, BODY_MB
    x0, x1, y0, y1 = rect[:4]; proud = rect[4] if len(rect) > 4 else 0.004
    W = frame_h((x0+x1)/2, (y0+y1)/2); hx = (x1-x0)/HPX*500; hy = (y1-y0)/HPX*500
    BODY = 'CKPT_PED_'+name; BODY_MB = MB(); acc = Acc(W, BODY_MB)
    acc.add(prism(rr_loop(hx-0.3, hy-0.3, rnd, 3), -3.0, proud*1000, bev=0.6, nb=2, mats=(mat,)*3), True)
    if screw: screws(acc, hx, hy, proud*1000)
    return W, acc, hx, hy, proud*1000
def hl(rect, dx, dy):                                    # handout offset in a unit rect -> local mm (X right, Y up)
    x0, x1, y0, y1 = rect[:4]
    return ((x0+dx)-(x0+x1)/2)/HPX*1000, ((y0+y1)/2-(y0+dy))/HPX*1000
def screen(name, W, w, h, z, smat='M_PedScreen'):
    """display quad (render target, UV 0-1) as its own object (v3.4: smat = its gauge material)"""
    me = bpy.data.meshes.new(name); hw_, hh_ = w/2*mm, h/2*mm
    me.from_pydata([(-hw_, -hh_, z*mm), (hw_, -hh_, z*mm), (hw_, hh_, z*mm), (-hw_, hh_, z*mm)], [], [(0, 1, 2, 3)]); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for li, uv in zip(me.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))): uvl.data[li].uv = uv
    me.materials.append(mat(smat))
    o = bpy.data.objects.new(name, me); C_PD.objects.link(o); o.matrix_world = W; made.append(o.name); SCREENS.append((o, BODY)); return o
SCREENS = []
CUTTERS = []                                                    # v3.1: boolean cutters for the pedestal body (unit holes, cover recesses)
# =================================================================== 4. front face units  [CH-3] [RM855] [C] [D]  - v3 upper pedestal pass
U = PG['UNITS']
def ray_loop(poly, c, n):
    """convex loop resampled by angle about c: the k-th point is where the ray at 2 pi k / n meets the polygon (point-by-point
       correspondence between two loops sampled about the same centre - ring_loft between a plate outline and its window)"""
    out = []
    for k in range(n):
        t = 2*math.pi*k/n; d = (math.cos(t), math.sin(t)); best = None
        for i in range(len(poly)):
            (x0, y0), (x1, y1) = poly[i], poly[(i+1) % len(poly)]
            x0 -= c[0]; y0 -= c[1]; x1 -= c[0]; y1 -= c[1]; ex, ey = x1-x0, y1-y0; den = d[0]*(-ey)-d[1]*(-ex)
            if abs(den) < 1e-12: continue
            r = (x0*(-ey)-y0*(-ex))/den; w = (d[0]*y0-d[1]*x0)/den
            if r > 0 and -1e-9 <= w <= 1+1e-9 and (best is None or r < best): best = r
        out.append((c[0]+best*d[0], c[1]+best*d[1]))
    return out
def cham_loop(hx, hy, ct, cb):
    """rectangle with chamfered corners (ct at the top, cb at the bottom), CCW"""
    return [(hx, -hy+cb), (hx, hy-ct), (hx-ct, hy), (-hx+ct, hy), (-hx, hy-ct), (-hx, -hy+cb), (-hx+cb, -hy), (hx-cb, -hy)]
def windowed_plate(acc, outer, hole, c, z_top, rec, mat_out, mat_in, n=96, bev=0.8, zb=-3.0):
    """unit plate with a display window: outer outline + window (both convex, local mm), top at z_top, window recessed by rec
       (inner wall), open at the bottom of the window (the screen quad and a black backing close it); sides down to zb"""
    O = ray_loop(outer, c, n); Ob = ray_loop(offset(outer, -bev), c, n); H = ray_loop(hole, c, n)
    acc.add(ring_loft([(O, zb), (O, z_top-bev), (Ob, z_top), (H, z_top), (H, z_top-rec)], mat_out))
    # (ring_loft closes the tube from the window bottom back to the outer bottom: hidden inside the pedestal face)
def dzus(acc, x, y, z, r=3.4, mat='M_PedScrew'):
    acc.add(lathe([(z-0.2, 0), (z-0.2, r), (z+0.9, r*0.9), (z+1.4, r*0.55), (z+1.5, 0)], 20, c=(x, y), mat=mat), True)
    a = math.radians(-35); ca, sa = math.cos(a), math.sin(a)
    sl = [(-0.85*r, -0.32), (0.85*r, -0.32), (0.85*r, 0.32), (-0.85*r, 0.32)]
    acc.add(([((x+px*ca-py*sa)*mm, (y+px*sa+py*ca)*mm, (z+1.52)*mm) for px, py in sl], [(0, 1, 2, 3)], ['M_PedSlot']))
def wline(acc, x0, y0, x1, y1, z, w=0.5, mat='M_PedLabel'):
    """painted line on a face (local mm)"""
    dx, dy = x1-x0, y1-y0; L = math.hypot(dx, dy) or 1.0; nx, ny = -dy/L*w/2, dx/L*w/2
    acc.add(([((x0+nx)*mm, (y0+ny)*mm, z*mm), ((x1+nx)*mm, (y1+ny)*mm, z*mm), ((x1-nx)*mm, (y1-ny)*mm, z*mm), ((x0-nx)*mm, (y0-ny)*mm, z*mm)],
             [(0, 3, 2, 1)], [mat]))
# v4.4 (v0.60, the author 2026-10-12 sim test: 'leftmost should be full quiet, 180 degrees to the right should be max volume'; A28-1146-121
# ch. 12: single channel controls go from minimum fully ccw to maximum fully cw): pointer at 9 o'clock at level 0, 12 o'clock at
# 50, 3 o'clock at 100 (was 12 o'clock -> 270 deg cw).  The dual channel DME / MLS knobs stay centred (minimum) +-135 deg.
ACP_SWEEP = [90.0, 0.0, -90.0]
AUD_PUSH = 0.0025                                                    # v3.9: latched knobs sit 2.5 mm in (ESTIMATED)
def knob_aud(name, W, r, h=8.0, ctl=None, big=False, latch=None, rot=None):
    """AV-850A knob: black skirted knob, white pointer (triangle on the small ones, line on SPEAKER / HEADPHONE) - fig. 12-1.
       v3.9 (v0.36, the author: 'the audio panels need to be coded and animated'): latch = push-pull clip (LZ, frame 100 = pushed in /
       latched, AUD_PUSH), rot = (clip, keys) rotation (RZ, degrees, + = CCW seen from the crew).  A knob with both is a carrier part
       <name>_Latch (skirt, push clip) with the knob <name> as its child (rotation clip) - one channel per node."""
    c = ctl or name.replace('CKPT_PED_', '')
    LZ = dict(msfs_node=1, anim_clip=latch, anim_kind='LZ', anim_keys=[0.0, -AUD_PUSH/2, -AUD_PUSH]) if latch else {}
    RZ = dict(msfs_node=1, anim_clip=rot[0], anim_kind='RZ', anim_keys=list(rot[1])) if rot else {}
    if latch and rot:
        pc = part(name+'_Latch', W, None, _body=BODY, control=c, kind='knob latch', motion='push-pull: location.z (latched in)', rest='out (0)', **LZ)
        pc.acc.add(lathe([(0, 0), (0, r+1.0), (1.2, r+1.0), (1.8, r+0.3), (1.8, 0)], 32, mat='M_PedKnob'), True)
        p = part(name, W, name+'_Latch', _body=BODY, control=c, kind='knob', motion='rotation_euler.z (+ = CCW seen from the crew)', rest='0', **RZ)
    else:
        p = part(name, W, None, _body=BODY, control=c, kind='knob', motion='rotation_euler.z (+ = CCW seen from the crew)', rest='0', **LZ, **RZ)
        p.acc.add(lathe([(0, 0), (0, r+1.0), (1.2, r+1.0), (1.8, r+0.3), (1.8, 0)], 32, mat='M_PedKnob'), True)
    p.acc.add(prism(fluted(r, 30 if big else 20, 0.05, 120 if big else 80), 1.6, h, bev=min(1.2, r*0.2), nb=3, draft=0.92, mats=('M_PedKnob',)*3), True)
    if big: p.acc.add(box(-0.5, 0.5, 0.20*r, 0.80*r, h-0.05, h+0.10, 'M_PedKnobLine'))
    else: p.acc.add(([(0.0, 0.78*r*mm*0.92, (h+0.08)*mm), (-0.32*r*mm, 0.05*r*mm, (h+0.08)*mm), (0.32*r*mm, 0.05*r*mm, (h+0.08)*mm)], [(0, 1, 2)], ['M_PedKnobLine']))
    return p
# ------------------------------------------------------------------ AV-850A audio panels (handout 3x crop + pilot's guide fig. 12-1)
for side in ('L', 'R'):
    nm = 'AUDIO_'+side; r = U[nm]; W, acc, hx, hy, pz = unit_plate(nm, r, screw=False)
    for dx, dy in PG['AUDIO_SCREWS']: x, y = hl(r, dx, dy); dzus(acc, x, y, pz)
    B = PG['AUDIO_BRACKET']; zl = pz+0.05
    (xa, yb), (xb, yt) = hl(r, B['mic'][0], B['y']), hl(r, B['mic'][1], B['tick'])
    tw = text_w('MICROPHONE', 2.1)+3.0; xm = (xa+xb)/2
    wline(acc, xa, yb, xm-tw/2, yb, zl, 0.9); wline(acc, xm+tw/2, yb, xb, yb, zl, 0.9)
    wline(acc, xa, yb+0.45, xa, yt, zl, 0.9); wline(acc, xb, yb+0.45, xb, yt, zl, 0.9)
    text(acc, 'MICROPHONE', 2.1, xm, yb, zl)
    (ea, _), (eb, _) = hl(r, B['emer'][0], B['y']), hl(r, B['emer'][1], B['y']); twe = text_w('EMER', 2.1)+2.4; em = (ea+eb)/2
    wline(acc, ea, yb, em-twe/2, yb, zl, 0.9); wline(acc, em+twe/2, yb, eb, yb, zl, 0.9)
    wline(acc, ea, yb+0.45, ea, yt, zl, 0.9); wline(acc, eb, yb+0.45, eb, yt, zl, 0.9); text(acc, 'EMER', 2.1, em, yb, zl)
    for dx, dy, t in PG['AUDIO_PB']:                                      # latching MIC selectors: hooded frame, key with a lamp bar
        x, y = hl(r, dx, dy); Wk = W @ T(x, y, pz)
        Acc(Wk, BODY_MB).add(prism(rr_loop(6.0, 5.0, 1.6, 3), -0.3, 1.2, bev=0.4, nb=1, mats=('M_PedGrey',)*3), True)
        Acc(Wk, BODY_MB).add(box(-6.0, 6.0, 3.6, 5.0, 1.0, 3.2, 'M_PedGrey', r=0.6))            # hood over the key top (handout)
        k_ = key('CKPT_PED_%s_%s' % (nm, t), Wk, 9.2, 7.6, None, z0=1.2, bez=False, ctl='%s_%s' % (nm, t))
        k_.props.update(msfs_node=1, anim_clip='acp_%s_%s' % (side.lower(), t.lower()), anim_kind='LZ', anim_keys=[0.0, -0.001, -0.002])   # v3.9 latched in 2 mm
        k_.acc.add(box(-3.2, 3.2, 1.7, 2.6, 4.2, 4.3, 'M_PedAmber' if t == 'EMER' else 'M_PedKeyBar', r=0.4))
        # v4.4 (v0.60, the author 2026-10-12 sim test: 'microphone selector lights need to light up'; A28-1146-121 ch. 12: 'the microphone
        # switches are annunciated with a bar at the top of the switch that lights to indicate what has been selected'): lit twin of the
        # bar 0.1 mm above it, riding with the key - make_cfg acp_components shows it while selected and the panel is powered (EMER: amber
        # while EMER is on); lamp colour of the MIC bars INFERRED (white)
        lt_ = part(k_.name+'_Lit', Wk, k_.name, _body=BODY, control='%s_%s' % (nm, t), part='lamp', colour='A' if t == 'EMER' else 'W',
                   lamp='L:DO328_ACP_%s_%s' % (side, 'EMER' if t == 'EMER' else 'MIC'), msfs_node=1,
                   motion='rides with the key; lit while selected and the panel is powered (make_cfg acp_components)', rest='-')
        lt_.acc.add(box(-3.2, 3.2, 1.7, 2.6, 4.31, 4.41, 'M_OH_LitA' if t == 'EMER' else 'M_OH_LitW', r=0.4))
        xl, yl = hl(r, dx, PG['AUDIO_PB_LBL']); text(acc, t, 2.0, xl, yl, zl)
    sl = side.lower()
    for (dx, dy), ch in zip(PG['AUDIO_VOL1'], ('VHF1', 'VHF2', 'AUX', 'HF', 'INT')):           # v3.9: receiver on (out) / off (in) + volume
        x, y = hl(r, dx, dy); knob_aud('CKPT_PED_%s_RX%d' % (nm, int(dx)), W @ T(x, y, pz), 4.4, ctl='%s_RX_%s' % (nm, ch),
                                       latch='acp_%s_rx_%s_p' % (sl, ch.lower()), rot=('acp_%s_rx_%s_r' % (sl, ch.lower()), ACP_SWEEP))
    x, y = hl(r, *PG['AUDIO_MICMASK']); knob_aud('CKPT_PED_%s_MICMASK' % nm, W @ T(x, y, pz), 4.4, latch='acp_%s_micmask' % sl)   # in = MIC, out = MASK
    text(acc, 'MIC', 1.3, x-7.0, y+5.0, zl); text(acc, 'MASK', 1.3, x+7.5, y+5.0, zl)
    for dx, dy, t in PG['AUDIO_VOL2']:
        x, y = hl(r, dx, dy)
        if t == 'BOTH':                                               # ID / BOTH / VOICE selector: 3 positions (frame 0 / 50 / 100)
            knob_aud('CKPT_PED_%s_%s' % (nm, t), W @ T(x, y, pz), 4.4, rot=('acp_%s_idv' % sl, [45.0, 0.0, -45.0]))
        else:                                                         # NAV / ADF on-off + volume; DME / MLS two channels about the centre
            keys = [135.0, 0.0, -135.0] if t in ('DME', 'MLS') else ACP_SWEEP
            knob_aud('CKPT_PED_%s_%s' % (nm, t), W @ T(x, y, pz), 4.4, latch='acp_%s_%s_p' % (sl, t.lower()), rot=('acp_%s_%s_r' % (sl, t.lower()), keys))
        xl, yl = hl(r, dx, PG['AUDIO_VOL2_LBL']); text(acc, t, 2.0, xl, yl, zl)
    xv, yv = hl(r, 333.0, 100.0); text(acc, 'VOICE', 1.8, xv, yv, zl)
    for dx, dy, t in PG['AUDIO_BIG']:
        x, y = hl(r, dx, dy); knob_aud('CKPT_PED_%s_%s' % (nm, t), W @ T(x, y, pz), 5.8, 10.0, big=True, rot=('acp_%s_%s' % (sl, t.lower()), ACP_SWEEP))
        xl, yl = hl(r, dx, PG['AUDIO_BIG_LBL']); text(acc, t, 2.2, xl, yl, zl)
    for dx, dy, t, ly in PG['AUDIO_SMALL']:
        x, y = hl(r, dx, dy)
        if t == 'MUTE':                                               # LO SENS (ccw) / MUTE / HI SENS (cw)
            knob_aud('CKPT_PED_%s_%s' % (nm, t), W @ T(x, y, pz), 4.4, rot=('acp_%s_mute' % sl, [45.0, 0.0, -45.0]))
        else:                                                         # ST (latched = speaker off) / MKR (latched = minimum level) + level
            knob_aud('CKPT_PED_%s_%s' % (nm, t), W @ T(x, y, pz), 4.4, latch='acp_%s_%s_p' % (sl, t.lower()), rot=('acp_%s_%s_r' % (sl, t.lower()), ACP_SWEEP))
        xl, yl = hl(r, dx, ly); text(acc, t, 2.0, xl, yl, zl)
    (ma, mb_), (mc, md) = hl(r, 140.0, 132.0), hl(r, 228.0, 145.0)                   # MKR - MUTE bracket, broken by the labels
    xk = hl(r, 156.3, 0)[0]; xu = hl(r, 197.0, 0)[0]; wk = text_w('MKR', 2.0)/2+1.2; wu = text_w('MUTE', 2.0)/2+1.2
    for a_, b_ in ((ma, xk-wk), (xk+wk, xu-wu), (xu+wu, mc)): wline(acc, a_, mb_, b_, mb_, zl, 0.9)
    wline(acc, ma, mb_+0.45, ma, md, zl, 0.9); wline(acc, mc, mb_+0.45, mc, md, zl, 0.9)
    xh_, yh_ = hl(r, 30.0, 128.0); text(acc, 'Honeywell', 1.5, xh_, yh_, zl, 'M_PedGrey')
    realize('CKPT_PED_'+nm, BODY_MB, W, detail="Honeywell AV-850A audio control panel (%s) v3: hooded latching MIC selectors with lamp bars (VHF1 "
            "VHF2 AUX HF INT PA, EMER), MICROPHONE / EMER brackets, receiver knobs, MIC/MASK, NAV1 NAV2 ADF1 ADF2 DME MLS BOTH/VOICE, SPEAKER / ST / "
            "MKR / MUTE / HEADPHONE knobs, 4 Dzus fasteners - handout 3x crop + pilot's guide fig. 12-1" % ('captain' if side == 'L' else 'F/O'))
# ------------------------------------------------------------------ RM-855 radio management units (pilot's guide fig. 3-1, photos C / D)
F3 = PG['RMU_FIG']
for side in ('L', 'R'):
    nm = 'RMU_'+side; r = U[nm]; x0, x1, y0, y1, prd = r
    W = frame_h((x0+x1)/2, (y0+y1)/2); bw = (x1-x0)/HPX*1000; bh = (y1-y0)/HPX*1000; pz = prd*1000
    BODY = 'CKPT_PED_'+nm; BODY_MB = MB(); acc = Acc(W, BODY_MB)
    fx = lambda f: (f-0.5)*bw; fy = lambda f: (0.5-f)*bh                            # fig fractions -> local mm
    outer = cham_loop(bw/2-0.3, bh/2-0.3, F3['ch_top']*bw, F3['ch_bot']*bw)
    mx0, mx1, my0, my1 = F3['mask']; hole = rr_loop((mx1-mx0)*bw/2, (my1-my0)*bh/2, 4.0, 4); hc = (fx((mx0+mx1)/2), fy((my0+my1)/2))
    hole = [(x+hc[0], y+hc[1]) for x, y in hole]
    windowed_plate(acc, outer, hole, hc, pz, 1.6, 'M_PedUnit', 'M_PedUnit')     # v3.2: no hole (the hole walls showed as a dark rim)
    dx0, dx1, dy0, dy1 = F3['disp']; sw, sh = (dx1-dx0)*bw, (dy1-dy0)*bh; sc = (fx((dx0+dx1)/2), fy((dy0+dy1)/2))
    Acc(W @ T(hc[0], hc[1], 0), BODY_MB).add(box(-(mx1-mx0)*bw/2-0.5, (mx1-mx0)*bw/2+0.5, -(my1-my0)*bh/2-0.5, (my1-my0)*bh/2+0.5, pz-1.75, pz-1.6, 'M_PedScreen'))
    rn = 1 if side == 'L' else 2                                                    # v3.4: RMU 1 = LH, RMU 2 = RH
    screen('CKPT_PED_%s_Screen' % nm, W @ T(sc[0], sc[1], 0), sw, sh, pz-1.05, smat='M_RMU%d_Screen' % rn)   # v3.5: was pz-1.55 (0.05 mm over the backing)
    def _node(pp, cid):                                                             # v3.4: push-key node + clip
        pp.props.update(msfs_node=1, anim_clip='rmu%d_%s' % (rn, cid.lower()), anim_kind='LZ', anim_keys=[0.0, -0.00075, -0.0015]); return pp
    for i, fxk in enumerate(F3['lk_x']):                                           # line keys: 3 pairs per side, top pair = swap
        for j, fyk in enumerate(F3['lk_y']):
            x, y = fx(fxk), fy(fyk); Wk = W @ T(x, y, pz)
            Acc(Wk, BODY_MB).add(prism(rr_loop(F3['lk'][0]/2+0.8, F3['lk'][1]/2+0.8, 1.2, 3), -0.3, 0.6, bev=0.3, nb=1, mats=('M_PedUnitFace',)*3), True)
            k_ = _node(key('CKPT_PED_%s_LSK_%s%d' % (nm, 'LR'[i], j+1), Wk, F3['lk'][0], F3['lk'][1], None, z0=0.6, bez=False, ctl='%s_LSK_%s%d' % (nm, 'LR'[i], j+1)),
                       'lsk_%s%d' % ('LR'[i], j+1))
            zt = 0.6+3.05
            if j == 0:                                                              # swap arrow (fig. 3-1)
                sg = 1 if i == 0 else -1
                k_.acc.add(box(-2.6, 2.6, -0.25, 0.25, zt, zt+0.05, 'M_PedKeyLeg'))
                k_.acc.add(([(sg*2.6*mm, 0.0, (zt+0.05)*mm), (sg*1.2*mm, 1.0*mm, (zt+0.05)*mm), (sg*1.2*mm, -1.0*mm, (zt+0.05)*mm)], [(0, 1, 2) if sg > 0 else (0, 2, 1)], ['M_PedKeyLeg']))
            else: k_.acc.add(box(-2.4, 2.4, -0.25, 0.25, zt, zt+0.05, 'M_PedKeyLeg'))
    for j, fyk in enumerate(F3['bk_y']):                                           # SQ DIM 1/2 STO / ID PGE TST DME
        for i, fxk in enumerate(F3['bk_x']):
            t = F3['bk_t'][j][i]; x, y = fx(fxk), fy(fyk); Wk = W @ T(x, y, pz)
            Acc(Wk, BODY_MB).add(prism(rr_loop(F3['bk'][0]/2+0.8, F3['bk'][1]/2+0.8, 1.2, 3), -0.3, 0.6, bev=0.3, nb=1, mats=('M_PedUnitFace',)*3), True)
            _node(key('CKPT_PED_%s_%s' % (nm, t.replace('/', '')), Wk, F3['bk'][0], F3['bk'][1], t, cap=2.0, z0=0.6, bez=False, ctl='%s_%s' % (nm, t.replace('/', ''))),
                  t.replace('/', ''))
    tx, ty, Ro, Ri = F3['tune']; x, y = fx(tx), fy(ty)                             # concentric TUNE knob
    Acc(W @ T(x, y, pz), BODY_MB).add(lathe([(-0.3, 0), (-0.3, Ro+1.6), (0.8, Ro+1.6), (1.0, Ro+1.0), (1.0, 0)], 48, mat='M_PedUnitFace'), True)
    ko = part('CKPT_PED_%s_TUNE_O' % nm, W @ T(x, y, pz+1.0), None, _body=BODY, control=nm+'_TUNE', kind='knob', motion='rotation_euler.z (MHz)', rest='0',
              msfs_node=1, anim_clip='rmu%d_tune_o' % rn, anim_kind='RZ', anim_keys=[0.0, 180.0, 360.0])
    ko.acc.add(ring_loft([(fluted(Ro, 36, 0.06, 144), 0.0), (fluted(Ro, 36, 0.06, 144), 7.0), (circ(Ro-0.8, 144), 7.8), (circ(Ri+0.6, 144), 7.8), (circ(Ri+0.6, 144), 0.0)], 'M_PedKnob'))
    ki = part('CKPT_PED_%s_TUNE_I' % nm, W @ T(x, y, pz+1.0), 'CKPT_PED_%s_TUNE_O' % nm, _body=BODY, control=nm+'_TUNE', kind='knob', motion='rotation_euler.z (kHz)', rest='0',
              msfs_node=1, anim_clip='rmu%d_tune_i' % rn, anim_kind='RZ', anim_keys=[0.0, 180.0, 360.0])
    ki.acc.add(prism(fluted(Ri, 24, 0.08, 96), 6.0, 13.5, bev=0.9, nb=2, mats=('M_PedKnob',)*3), True)
    x, y = fx(F3['tune_lbl'][0]), fy(F3['tune_lbl'][1]); text(acc, 'TUNE', 2.0, x, y, pz+0.05)
    x, y = fx(F3['cell'][0]), fy(F3['cell'][1])                                    # photocell (fig. 3-1: small green lens in a dark ring)
    Acc(W @ T(x, y, pz), BODY_MB).add(lathe([(-0.2, 0), (-0.2, 3.4), (0.7, 3.4), (0.9, 2.8), (0.9, 0)], 24, mat='M_PedUnitFace'), True)
    Acc(W @ T(x, y, pz), BODY_MB).add(lathe([(0.8, 0), (0.8, 2.5), (1.3, 2.2), (1.5, 0)], 20, mat='M_PedGreenLamp'), True)
    x, y = fx(F3['logo'][0]), fy(F3['logo'][1]); text(acc, 'Honeywell', 1.9, x, y, pz+0.05)
    realize('CKPT_PED_'+nm, BODY_MB, W, detail="Honeywell RM-855 radio management unit (%s) v3: %.0f x %.0f mm chamfered bezel (4.5 in wide, photo C), "
            "recessed black screen window with the display quad %s_Screen (render target, visible now - v2 had it inside the plate), "
            "3 + 3 pairs of line keys (top pair = swap arrows), SQ DIM 1/2 STO / ID PGE TST DME, concentric TUNE knob, photocell, "
            "Honeywell logo - pilot's guide fig. 3-1" % (side, bw, bh, nm))
# ------------------------------------------------------------------ FMS CDU - v4.6 (2026-10-16): build_cdu.py
# the author: 'a very high detail pass on the FMS' (square alpha keys, round numerics with a real '.' and '-', screws in their recesses, sizes
# from his CDU photos; 'It'll still be flush with all of the other panels and the hole for the screws will go below it').  The v3.6 section
# (windowed_plate + key()) is replaced by build_cdu.cdu_build - same node names / clips / props, display 110.8 x 71.5 mm (raster 620 x 400).
r = U['CDU']; x0, x1, y0, y1, prd = r; W = frame_h((x0+x1)/2, (y0+y1)/2); hx = (x1-x0)/HPX*500; hy = (y1-y0)/HPX*500
exec(open(SCR+r"\build_cdu.py", encoding="utf-8").read())
cdu_build(W, C_PD, made, hx=hx, hy=hy)
# ------------------------------------------------------------------ display / source reversion panel ('screen switching', handout 3x crop + photos C / D)
def knob_bar(name, W, ctl=None):
    """bar knob: round skirt + raised blade (photo D: tall black blades), white pointer line on the NORM end"""
    p = part(name, W, None, _body=BODY, control=ctl or name.replace('CKPT_PED_', ''), kind='knob', motion='rotation_euler.z, detents -45 / 0 (NORM) / +45 deg', rest='NORM (0)')
    p.acc.add(lathe([(0, 0), (0, 7.6), (1.6, 7.6), (2.6, 7.0), (4.2, 6.6), (4.6, 0)], 40, mat='M_PedKnob'), True)
    blade = resample(hull(circ(2.6, 24, (0, 4.8))+circ(2.6, 24, (0, -4.8))), 48)      # blade within the skirt (labels stay clear)
    p.acc.add(prism(blade, 4.0, 14.0, bev=1.2, nb=3, draft=0.94, mats=('M_PedKnob',)*3), True)
    p.acc.add(box(-0.45, 0.45, 0.5, 6.4, 13.96, 14.06, 'M_PedKnobLine'))
    return p
r = U['SELECT']; W, acc, hx, hy, pz = unit_plate('SELECT', r, screw=False); zl = pz+0.05
for xs, ys in PG['SELECT_SCREWS']: x, y = hl(r, xs-r[0], ys-r[2]); dzus(acc, x, y, pz, 4.0)
for xh, yh, t, tl, tr in PG['SELECT_KNOBS']:
    x, y = hl(r, xh-r[0], yh-r[2]); kb_ = knob_bar('CKPT_PED_SELECT_%s' % t.replace('/', ''), W @ T(x, y, pz))
    kb_.props.update(msfs_node=1, anim_clip='ped_rev_%s' % t.replace('/', '').lower(), anim_kind='RZ', anim_keys=[45.0, 0.0, -45.0])   # v4.1: left / NORM / right
    for a in (-45.0, 0.0, 45.0):                                                  # position ticks
        ca, sa = math.sin(math.radians(a)), math.cos(math.radians(a))
        wline(acc, x+ca*8.6, y+sa*8.6, x+ca*11.0, y+sa*11.0, zl, 0.9)
    text(acc, 'NORM', 1.9, x, y+12.6, zl)
    text(acc, tl, 1.9, x-10.4-0.5*text_w(tl, 1.9), y+9.0, zl); text(acc, tr, 1.9, x+10.4+0.5*text_w(tr, 1.9), y+9.0, zl)
    text(acc, t, 2.3, x, y-10.2, zl)
realize('CKPT_PED_SELECT', BODY_MB, W, detail="Display / source reversion panel v3: MFD1 (PFD1 / NORM / EICAS), SG (1 / 2), MFD2 (EICAS / PFD2), "
        "ATT/HDG (1 / 2), DAU (1B / 2B), ADC (1 / 2) bar knobs (photo D), NORM up, position ticks at +-45 deg, Dzus fasteners - handout 3x crop")
r = U['BLANK_C']; W, acc, hx, hy, pz = unit_plate('BLANK_C', r, screw=False)
for dxs in (20.0, 330.0): x, y = hl(r, dxs, 26.0); dzus(acc, x, y, pz, 4.0)
realize('CKPT_PED_BLANK_C', BODY_MB, W, detail="Blank Dzus panel below the select panel")
# ------------------------------------------------------------------ test panel (LH) / ENG MAINT panel (RH) in recesses under push-to-open covers
CV = PG['COVER']; INS = CV['inset_mm']/1000*HPX
def cover_poly(side):
    """cover outline (handout px): inner edge at the select panel, outer edge CV inset along the tapered pedestal side"""
    sg = -1 if side == 'L' else 1; xi = CV['x_in'][0 if side == 'L' else 1]
    xo = lambda y: HX0+sg*(PG['half_width'](y)*HPX-INS)
    P = [(xo(CV['y1']), CV['y1']), (xi, CV['y1']), (xi, CV['y0']), (xo(CV['y0']), CV['y0'])]
    return P if side == 'L' else [P[1], P[0], P[3], P[2]]
def to_local(P, xc, yc): return [((x-xc)/HPX*1000, (yc-y)/HPX*1000) for x, y in P]
for side, nm, items, det in (('L', 'TEST_L', PG['TEST_L'], "Test panel: AUTO SPOIL TEST, TRIM TEST, ENG VIB TEST LH / RH, MADC 1 / 2 SEC DISABLE"),
                             ('R', 'ENGM_R', PG['ENGM_R'], "Engine maintenance panel: ENG MAINT SEL LH / RH, ENG SYNC MST SEL, ACTR GO, TEST TAB LOCK")):
    P = cover_poly(side); xc = sum(p[0] for p in P)/4; yc = (CV['y0']+CV['y1'])/2
    Wf = frame_h(xc, yc); loopC = to_local(P, xc, yc)
    # recess cutter (applied to CKPT_Pedestal below): the cover outline + gap, depth CV['depth']
    cm = MB(); Acc(Wf, cm).add(prism(offset(loopC, CV['gap']), -CV['depth'], 8.0, mats=('M_PedRecess',)*3), True); CUTTERS.append(cm)
    # panel on the recess floor
    BODY = 'CKPT_PED_'+nm; BODY_MB = MB(); Wp = Wf @ T(0, 0, -CV['depth']); acc = Acc(Wp, BODY_MB); pz = 2.5
    acc.add(prism(offset(loopC, CV['gap']-0.6), 0.0, pz, bev=0.4, nb=1, mats=('M_PedUnit',)*3), True)
    xs_ = [p[0] for p in loopC]; ys_ = [p[1] for p in loopC]
    for sx, sy in offset(loopC, -5.0):
        acc.add(lathe([(pz-0.2, 0), (pz-0.2, 2.0), (pz+0.5, 1.7), (pz+0.7, 0)], 12, c=(sx, sy), mat='M_PedScrew'), True)
    zl = pz+0.05
    for kind, xh, yh, t in items:
        x, y = (xh-xc)/HPX*1000, (yc-yh)/HPX*1000; nmc = 'CKPT_PED_%s_%s' % (nm, t.replace(' ', '_').replace('/', ''))
        if kind == 'pbr': pb_round(nmc, Wp @ T(x, y, pz), 4.2)
        elif kind == 'tog': tog(nmc, Wp @ T(x, y, pz), k=0.6)
        else: key(nmc, Wp @ T(x, y, pz), 11.0, 11.0, 'ACTR\nGO', cap=2.2)
    for t, xh, yh in PG[nm+'_LBL']: text(acc, t, 1.6, (xh-xc)/HPX*1000, (yc-yh)/HPX*1000, zl, wmax=26.0)
    # the cover: navy lid flush with the face; v3.1: hinge on its UPPER edge (local X, under the RMU), swings up and out (-RX) to CV['open_deg']
    yt = max(ys_); Wh = Wf @ T(0, yt, -CV['thick']/2)
    lid = [(x, y-yt) for x, y in loopC]
    cvp = part('CKPT_PED_COVER_%s' % side, Wh, None, _body=BODY, control='PED_COVER_'+side, kind='cover', part='cover',
               legend='push-to-open cover over the %s' % ('test panel' if side == 'L' else 'ENG MAINT panel'),
               motion='rotation_euler.x: closed 0, open -%.0f deg (hinge at the upper edge towards the RMU)' % CV['open_deg'], rest='closed (0)',
               msfs_node=1, anim_clip='ped_cover_%s' % side.lower(), anim_kind='RX', anim_keys=[0.0, -CV['open_deg']/2, -CV['open_deg']])
    cvp.acc.add(prism(lid, -CV['thick']/2, CV['thick']/2, bev=0.6, nb=2, mats=('M_PedBody', 'M_PedCoverIn', 'M_PedBody')), True)
    cvp.acc.add(box(-1.0, 1.0, -0.5, 0.0, -CV['thick']/2-0.6, -CV['thick']/2, 'M_PedCoverIn'))          # (marks the hinge side underneath)
    realize(BODY, BODY_MB, Wp, detail=det+" - v3: on the floor of a %.0f mm recess under the push-to-open cover CKPT_PED_COVER_%s "
            "(photos C / D: plain navy covers under the RMUs; colour handout layout)" % (CV['depth'], side))
# recesses: boolean difference of the cutters from the pedestal body (exact solver; the recess walls / floor take the cutter material)
body = bpy.data.objects['CKPT_Pedestal']
for i, cm in enumerate(CUTTERS):
    co = cm.build('_PED_RECESS_CUT_%d' % i, C_PD, sharp=30)
    md = body.modifiers.new('recess%d' % i, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = co; md.solver = 'EXACT'
    try: md.material_mode = 'TRANSFER'
    except Exception: pass
vl.update()
dg = bpy.context.evaluated_depsgraph_get(); me_new = bpy.data.meshes.new_from_object(body.evaluated_get(dg))
old_me = body.data; body.modifiers.clear(); body.data = me_new
if old_me.users == 0: bpy.data.meshes.remove(old_me)
me_new.name = 'CKPT_Pedestal'
for i in range(len(CUTTERS)): kill('_PED_RECESS_CUT_%d' % i)
body['detail'] = body.get('detail', '')+(" | v3: two %.0f mm recesses under the push-to-open covers (test panel LH, ENG MAINT panel RH), boolean "
                                          "difference, black walls / floor | v3.1: holes for the flush RMUs and CDU" % CV['depth'])
# =================================================================== 5. quadrant  [CH-3] [UHQ] [FIT]
# handout rows on the hump are mapped to the photo-fitted rows with qmap (LH column / RH column)
BODY = 'CKPT_PED_Markings'; BODY_MB = MB()
def arc_strip(u, y0, y1, w, d, mat, n=20):
    for k in range(n):
        ya, yb = y0+(y1-y0)*k/n, y0+(y1-y0)*(k+1)/n
        A, B = frame_h(HX0-u*HPX, ya, d), frame_h(HX0-u*HPX, yb, d)
        pa, pb = A.translation, B.translation; xa = (A.to_3x3() @ Vector((1, 0, 0)))*w/2
        BODY_MB.add([tuple(pa-xa), tuple(pa+xa), tuple(pb+xa), tuple(pb-xa)], [(0, 1, 2, 3)], mat)
def mk(x, y, d=0.0006): return Acc(frame_h(x, y, d), BODY_MB)
SURR = MB()
def surround(x, y0, y1, hw=10.0, h=2.4, g=1.5, n=40):
    """black rubber slot seal swept along the surface: two lips meeting at a narrow slit (dark), crowned ~2.4 mm, edges feathered onto
    the surface.  v0.65 (the author, route test 2026-10-13: 'throttle detents are floating above pedastal'): was a U-channel of two 5 mm
    rounded rails over an 8 mm open slot, which read as two rods standing on the hump; I-AIRX close-up ('Throttle and brake handle
    detail.jpg', reference only): one flat black rubber strip per slot with a centre slit that opens round the lever."""
    sec = [(-hw, -1.5), (hw, -1.5), (hw, 0.15), (hw-0.8, 0.9), (hw-2.5, h-0.7), (g+2.5, h), (g+0.8, h-0.3), (g, h-1.2), (g, 0.3), (-g, 0.3),
           (-g, h-1.2), (-g-0.8, h-0.3), (-g-2.5, h), (-hw+2.5, h-0.7), (-hw+0.8, 0.9), (-hw, 0.15)]
    slot_seg = 8                                                                # (g, 0.3) -> (-g, 0.3) = the slit floor
    V = []; F = []; M = []; m = len(sec)
    for k in range(n+1):
        Wq = frame_h(x, y0+(y1-y0)*k/n); V += [tuple(Wq @ Vector((sx*mm, 0.0, sz*mm))) for sx, sz in sec]
    for k in range(n):
        for j in range(m):
            F.append((k*m+j, k*m+(j+1) % m, (k+1)*m+(j+1) % m, (k+1)*m+j)); M.append('M_PedSlot' if j == slot_seg else 'M_PedLever')
    F += [tuple(reversed(range(m))), tuple(range(n*m, (n+1)*m))]; M += ['M_PedLever', 'M_PedLever']
    SURR.add(V, F, M, smooth=False)
Y_TO, Y_CO = qmap(PG['PWR_MARK'][0][1]), qmap(PG['PWR_MARK'][-1][1])
for nm, xs, xk in PG['PWR']:                                                   # power lever slots + POWER lettering
    surround(xs, *PG['SLOTS']['PWR'])
    for i, ch in enumerate('POWER'): text(mk(692.0 if xs < 700 else 760.0, qmap(1062.0+i*50.0)), ch, 3.4, 0.0, 0.0, 0.0)
u_g = (HX0-PG['GUST']['x'])/HPX; surround(PG['GUST']['x'], *PG['SLOTS']['GUST'], hw=8.0, g=1.4)
surround(PG['LDG_EMG']['x'], *PG['SLOTS']['LDG'], hw=9.0, g=1.4)
for t, yh in PG['PWR_MARK']:
    for xh, side in ((PG['PWR_MARK_X'][0], 1), (PG['PWR_MARK_X'][1], -1)):
        A = mk(xh, qmap(yh)); lines = t.split(' '); n_ = len(lines)
        for i, ln in enumerate(lines): text(A, ln, 2.6*QL, -side*1.0, -(i*3.8*QL)-3.6*QL, 0.0, emb=QEMB)   # v4.5 QL
        A.add(box(side*5.0-4.0, side*5.0+4.0, 0.6, 1.8, 0.0, 0.05, 'M_PedBlue' if t != 'CUT OFF' else 'M_PedRed'))
for xh in (620.0, 820.0):                                                      # red / white IDLE..CUT OFF barber poles
    y0_, y1_ = qmap(1330.0), qmap(1380.0)
    for k in range(4):
        A = mk(xh, y0_+(y1_-y0_)*(k+0.5)/4); A.add(box(-1.6, 1.6, -(y1_-y0_)/HPX*125, (y1_-y0_)/HPX*125, 0.0, 0.05, 'M_PedRed' if k % 2 == 0 else 'M_PedWhite'))
A = mk(PG['GUST']['x'], qmap(PG['GUST']['y_on'])+12.0); text(A, 'ON', 2.4*QL, 0.0, 2.0*QL, 0.0, emb=QEMB); text(A, 'GUST LOCK', 2.4*QL, 0.0, -2.0*QL, 0.0, wmax=36.0, emb=QEMB)
A = mk(*PG['ACTIVATED']); text(A, 'ACTIVATED', 2.4*1.6, 0.0, -1.5*1.6, 0.0, emb=QEMB); A.add(box(-14.0, -10.0, 2.0, 3.0, 0.0, 0.05, 'M_PedWhite'))
for t, yh in (('MAX', PG['PBRAKE']['y_max']), ('PARK', PG['PBRAKE']['y_park'])):
    for xh, sx in ((1090.0, 1), (1170.0, -1)):
        A = mk(xh-sx*6.0, qmap(yh, 'R')); text(A, t, 2.4*1.6, 0.0, 0.0, 0.0, emb=QEMB); A.add(box(sx*7.0-2.0, sx*7.0+2.0, -0.5, 0.5, 0.0, 0.05, 'M_PedWhite'))
yw0, yw1 = qmap(1090.0, 'R'), qmap(1170.0, 'R')                                 # red / white wedge (parking brake MAX)
for k in range(5):
    A = mk(1112.0, yw0+(yw1-yw0)*(k+0.5)/5); w = 1.5+0.9*k
    A.add(box(-w, w, -(yw1-yw0)/HPX*100, (yw1-yw0)/HPX*100, 0.0, 0.05, 'M_PedRed' if k % 2 == 0 else 'M_PedWhite'))
arc_strip((HX0-PG['PBRAKE']['x'])/HPX, qmap(PG['PBRAKE']['y_rel'], 'R')-10.0, qmap(PG['PBRAKE']['y_park'], 'R')+12.0, 0.014, 0.0004, 'M_PedSlot')   # v4: from OFF
for i, ch in enumerate('PARKING BRAKE'):                                       # vertical lettering beside the handle slot
    if ch != ' ': text(mk(1194.0, qmap(945.0+i*16.5, 'R')), ch, 3.4, 0.0, 0.0, 0.0)
ob = SURR.build('CKPT_PED_SlotSurrounds', C_PD, frame=frame_us(0.0, Sq), sharp=40); made.append(ob.name)
ob["detail"] = ("Black rubber slot seals of the power lever, gust lock and LDG EMG slots, curving over the hump (the dark 'arms' along the "
                "slots in both photos; ends measured on photo B): ~2.4 mm crown, feathered edges, centre slit (v0.65; was raised rails)")
realize('CKPT_PED_Markings', BODY_MB, frame_us(0.0, Sq), detail="Quadrant lettering and slot strips (colour handout, rows fitted on the photos): POWER "
        "slots with TAKE OFF / MAX CLIMB / MAX CRUISE / IDLE / CUT OFF, barber poles, ON GUST LOCK, ACTIVATED, MAX / PARK wedge, PARKING BRAKE")
# ---- levers (object origin on the lateral pivot axis, rotation_euler = (theta, 0, pi); theta + = aft)
# v4 (v0.40 quadrant pass, the author: 'detail and animate the center pedestal next? Including the actual TOGA switches on the throttle, fine
# tune the shape and range of the parking brake handle etc'): every quadrant lever is an export node with its own clip - msfs_export 2f
# anim_kind 'RXP': anim_pts = [frame, delta deg about the pivot axis (+ = aft), lift m along the lever axis, ...] relative to the built
# pose; behaviours in make_cfg.py quad_components().  Sources: TMJ 76 Fig. 2 (centre pedestal photo: black knobs, green G/A button on
# the outboard end of the RH knob, GUST / LOCK T-bar, red LDG EMG handle, blue FLAPS gate), TMJ 76 Fig. 3 (control box: the park brake
# lever on the same box, hooked grip), FCOM AFCS ('A go around button located at the outer rear side of each thrust lever knob'),
# FCOM landing gear (park brake: forward = off, rearwards to the stop = brakes fully on, PULL and lift over the detent = PARK).
def lever_obj(name, u, th_rest, build_fn, detail, ctl, positions, C=None):
    mb_ = MB(); build_fn(Acc(pivot_frame(u, C), mb_), u)
    ob = mb_.build(name, C_PD, frame=obj_frame(u, C), sharp=40); made.append(ob.name)
    ob.rotation_mode = 'XYZ'; ob.rotation_euler = (th_rest, 0.0, math.pi)
    ob["detail"] = detail; ob["control"] = ctl; ob["kind"] = 'lever'; ob["motion"] = 'rotation_euler.x about the lateral pivot axis (+ = aft)'
    ob["positions"] = positions; ob["rest"] = '%.1f deg' % math.degrees(th_rest); return ob
def lever_clip(ob, clip, pts, th_rest):
    """v4: export clip from absolute lever angles, pts = [(frame, theta rad, lift mm)]"""
    flat = []
    for f, th, lift in pts: flat += [float(f), round(math.degrees(th-th_rest), 4), lift/1000.0]
    ob['msfs_node'] = 1; ob['anim_clip'] = clip; ob['anim_kind'] = 'RXP'; ob['anim_pts'] = flat
    ob['clip_keys'] = ' / '.join('f%g %.1f deg%s' % (f, math.degrees(th), (' lift %.0f mm' % lift) if lift else '') for f, th, lift in pts)
    CLIPS_V4[clip] = [(f, math.degrees(th), lift) for f, th, lift in pts]
CLIPS_V4 = {}
def child_obj(name, parent, u, W, build, props, C=None):
    """v4: separate node riding on a lever (built in the lever's upright pose; local = lever frame^-1 @ W)"""
    mb_ = MB(); build(Acc(W, mb_))
    o = mb_.build(name, C_PD, frame=W, sharp=40); made.append(o.name)
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = obj_frame(u, C).inverted() @ W
    for k, v in props.items(): o[k] = v
    return o
RM = R_*1000
def radial(acc):
    """loft / prism helper: maps the loft axis (local Z) onto the radial lever axis (pivot-frame Y); loft Y -> forward"""
    return Acc(acc.W @ Matrix.Rotation(math.radians(-90), 4, 'X'), acc.mb)
LV = PG['LEVER']; KNOB_R = LV['knob_d']/2; KNOB_L = LV['knob_l']; KNOB_RAD = RM+LV['knob_h']*1000
OFS = math.radians(LV['mark_offset'])
# G/A button: on the outboard end face of each knob, towards its rear (FCOM 'outer rear side'; Fig. 2: lower aft part of the RH knob's end
# face, dark green).  Offsets in the end-face plane (radial dy, aft dz) and size ESTIMATED from Fig. 2.
TOGA = dict(dy=-1.5, dz=9.0, r=4.6, bezel=6.0, h=2.2, push=1.5)
def toga_frame(W, dxk, side):
    """button frame on the knob end face: Z = outward along the knob axis, X = aft, origin on the end face (W = pivot frame)"""
    sx = -1.0 if side == 'L' else 1.0
    R_b = Matrix(((0.0, 0.0, sx, 0.0), (0.0, -sx, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    return W @ T(dxk+sx*KNOB_L/2, KNOB_RAD+TOGA['dy'], TOGA['dz']) @ R_b
def pwr_build(acc, u, dxk=0.0, side='L'):
    radial(acc).add(loft([(rr_loop(3.2, 4.0, 1.2, 3), RM-30.0), (rr_loop(3.2, 4.0, 1.2, 3), RM+9.0)], True, True, ('M_PedLever',)*3))     # in the slot
    radial(acc).add(loft([(rr_loop(6.0, 5.0, 2.0, 3), RM+8.0), (rr_loop(6.0, 5.0, 2.0, 3), KNOB_RAD-KNOB_R+3.0)], True, True, ('M_PedLever',)*3))
    if abs(dxk) > 4.0:                                                                                   # RH: knob boss reaching inboard
        Acc(acc.W @ T(dxk/2, KNOB_RAD-KNOB_R+1.0, 0), acc.mb).add(box(-abs(dxk)/2-6.0, abs(dxk)/2+6.0, -4.0, 4.0, -5.0, 5.0, 'M_PedLever', r=1.5))
    Wk = T(dxk, KNOB_RAD, 0) @ Matrix.Rotation(math.radians(90), 4, 'Y')
    Acc(acc.W @ Wk, acc.mb).add(lathe([(-KNOB_L/2, 0.0), (-KNOB_L/2, KNOB_R-2.5), (-KNOB_L/2+2.0, KNOB_R), (KNOB_L/2-2.0, KNOB_R), (KNOB_L/2, KNOB_R-2.5),
                                        (KNOB_L/2, 0.0)], 40, mat='M_PedPwrKnob'), True)
    for sx in (-1, 1):                                                                                   # v4: thin dark grey rings near the knob ends (Fig. 2)
        Acc(acc.W @ T(dxk+sx*(KNOB_L/2-5.0), KNOB_RAD, 0) @ Matrix.Rotation(math.radians(90), 4, 'Y'), acc.mb).add(
            lathe([(-0.5, 0.0), (-0.5, KNOB_R+0.2), (0.5, KNOB_R+0.2), (0.5, 0.0)], 40, mat='M_PedKnobRing'), True)
    Acc(toga_frame(acc.W, dxk, side), acc.mb).add(lathe([(-0.6, 0.0), (-0.6, TOGA['bezel']), (0.5, TOGA['bezel']), (0.7, TOGA['bezel']-0.4),
                                                        (0.7, TOGA['r']+0.35), (0.0, TOGA['r']+0.35), (0.0, 0.0)], 32, mat='M_PedKnobRing'), True)   # bezel ring
def toga_cap(acc):
    acc.add(lathe([(-0.8, 0.0), (-0.8, TOGA['r']), (TOGA['h']-0.6, TOGA['r']), (TOGA['h'], TOGA['r']-0.6), (TOGA['h']+0.1, 0.0)], 32, mat='M_PedToga'), True)
marks = {t: theta_of_y(qmap(y))+OFS for t, y in PG['PWR_MARK']}
pos_txt = 'TAKE OFF / MAX CLIMB / MAX CRUISE / IDLE / CUT OFF = %s deg' % ' / '.join('%.1f' % math.degrees(marks[t]) for t, y in PG['PWR_MARK'])
# clip frame = TLA / 70 deg x 100 (TMJ 76 Fig. 5 / 6: CUT OFF 0, IDLE 8 (N1 schedule; the guide figure 11), MAX CRUISE 44, MAX CLIMB 52,
# TAKE OFF 70); behaviour: CUT OFF while the sim mixture is lean, else (8 + 0.62 x L:DO328_TLA_n) / 70 x 100 (FadecLogic lever %)
TLA_DEG = {'CUT OFF': 0.0, 'IDLE': 8.0, 'MAX CRUISE': 44.0, 'MAX CLIMB': 52.0, 'TAKE OFF': 70.0}
PWR_OBJ = {}
for nm, xs, xk in PG['PWR']:
    sd = nm[-1]; u_ = (HX0-xs)/HPX; dk = (xk-xs)/HPX*1000
    ob = lever_obj('CKPT_PED_'+nm, u_, marks['IDLE'], lambda acc, u, d_=dk, s_=sd: pwr_build(acc, u, d_, s_),
                   "Power lever %s (PW306B): radial blade from the quadrant axis, black cylindrical knob %.0f x %.0f mm with its centre %.0f mm "
                   "above the hump (handout / both photos; the RH knob sits inboard of its blade), two dark grey rings, green G/A button on the "
                   "outboard end (child node); rest IDLE; %s" % (sd, KNOB_L, LV['knob_d'], LV['knob_h']*1000, pos_txt), nm, pos_txt)
    lever_clip(ob, 'ped_pwr_'+sd.lower(), sorted([(TLA_DEG[t]/70.0*100.0, marks[t], 0.0) for t in TLA_DEG]), marks['IDLE'])
    Wt = toga_frame(pivot_frame(u_), dk, sd)
    child_obj('CKPT_PED_%s_TOGA' % nm, ob, u_, Wt @ T(0, 0, 0.7), toga_cap,
              dict(msfs_node=1, anim_clip='ped_toga_'+sd.lower(), anim_kind='LZ', anim_keys=[0.0, -TOGA['push']/2000.0, -TOGA['push']/1000.0],
                   control='TOGA_'+sd, kind='pb', detail="G/A (go-around) button on the outboard rear of the %s power-lever knob (FCOM AFCS; TMJ 76 "
                   "Fig. 2: small dark green button) - %.1f mm cap, push %.1f mm; size / colour ESTIMATED" % (sd, 2*TOGA['r'], TOGA['push'])))
    PWR_OBJ[sd] = ob
# gust lock (v4, Fig. 2): flat black T-bar across both power-lever slots with GUST / LOCK lettering and three yellow bars on its top
GH = RM+LV['gust_h']*1000; GB = 85.0; GD, GT = 7.0, 5.0      # v4: 85 mm (Fig. 2 zoom ~77, photo B ~100; handout 90)                                         # half depth (fore-aft), half height
def gust_build(acc, u):
    radial(acc).add(loft([(rr_loop(2.5, 3.5, 1.0, 3), RM-25.0), (rr_loop(2.5, 3.5, 1.0, 3), GH-GT+0.5)], True, True, ('M_PedLever',)*3))
    acc.add(box(-7.0, 7.0, GH-11.0, GH-GT+0.5, -5.5, 5.5, 'M_PedLever', r=2.0))                           # hub under the bar
    Acc(acc.W @ T(0, GH, 0) @ Matrix.Rotation(math.radians(90), 4, 'Y'), acc.mb).add(box(-GD, GD, -GT, GT, -GB/2, GB/2, 'M_PedLever', r=2.5))
    Wt = acc.W @ T(0, GH+GT+0.06, 0) @ Matrix.Rotation(math.radians(-90), 4, 'X')                          # top face: X right, Y forward
    for t, xo in (('GUST', -GB/2+15.0), ('LOCK', GB/2-15.0)): text(Acc(Wt, acc.mb), t, 3.6, xo, 0.0, 0.0, wmax=22.0)
    for k in (-1, 0, 1):                                                                                 # three slanted yellow bars
        x0 = k*4.2
        Acc(Wt, acc.mb).add(([((x0+dx)*mm, dy*mm, 0.0) for dx, dy in ((-2.2, -4.5), (-0.4, -4.5), (2.2, 4.5), (0.4, 4.5))], [(0, 1, 2, 3)], ['M_PedYellow']))
th_g0 = theta_of_y(qmap(PG['GUST']['y_stow']))
th_g1 = marks['IDLE']-math.atan2(GD+5.0+1.5, GH)          # ON: the bar's aft face 1.5 mm ahead of the power-lever blades at IDLE (holds them there)
ob = lever_obj('CKPT_PED_GUST', u_g, th_g0, gust_build, "Gust lock lever in the centre slot between the power levers: flat black T-bar "
               "(%.0f x %.0f x %.0f mm, TMJ 76 Fig. 2) with GUST / LOCK lettering and three yellow bars on top; rest = stowed forward (OFF), ON = "
               "pulled aft until the bar sits just ahead of the power-lever blades at IDLE (holds them there; FadecLogic keeps the levers at "
               "IDLE while L:DO328_GUST_LOCK = 1) - travel INFERRED" % (GB, 2*GD, 2*GT), 'GUST_LOCK',
               'OFF %.1f / ON %.1f deg' % (math.degrees(th_g0), math.degrees(th_g1)))
lever_clip(ob, 'ped_gust', [(0, th_g0, 0.0), (100, th_g1, 0.0)], th_g0)
# parking brake (v4): black stem out of a short rubber boot, metal collar, dark grey grip rising ~120 mm with a slight forward hook (TMJ 76
# Fig. 2 / 3, photos A / B / C, flickr side view), five yellow diagonal stripes on the lower aft face.  Grip fitted on photos A (UHQ) and B
# (trainer) with both solved cameras (5 points triangulated, < 9 mm miss): both show the lever at OFF - grip foot ~18 mm over the hump at
# the top of the ACTIVATED wedge; the long dark 'stem' below it in the photos is the slot down to PARK.  v3.3's grip was ~20 % too wide
# and hooked ~30 mm too far forward.  Range (FCOM LG): OFF = forward end of the slot (top of the red / white ACTIVATED wedge), rearwards to
# the stop at MAX (brakes fully on), lift ~6 mm over the detent into PARK.
PB_CTRL = [(0, 20, 0), (0, 48, -2), (0, 76, -6), (1.5, 100, -12), (4.5, 118, -20), (8.5, 131, -29), (12, 138, -37)]   # mm, X outboard, Y over RM, Z aft
# (the upper third bends ~12 mm outboard - both photos show the top ~12 mm right of a planar grip)
PB_SEC = [(10.2, 6.0), (11.0, 6.5), (11.4, 7.0), (11.5, 7.5), (11.0, 7.5), (10.0, 7.0), (7.6, 5.0)]                 # half width, half thickness
PB_LIFT = 6.0
def sweep_rr(acc, ctrl, secs, mat, seg=6, rc=4.0):
    """rounded-rectangle section swept along a path in the lever's Y-Z plane (acc frame, mm): width along X, thickness along X x T"""
    P = catmull([Vector(p) for p in ctrl], seg); m = len(P); S = []
    for i in range(len(ctrl)-1):
        for k in range(seg): t = k/seg; S.append(tuple(secs[i][j]*(1-t)+secs[i+1][j]*t for j in range(2)))
    S.append(tuple(secs[-1])); V = []; n = None
    for i, p in enumerate(P):
        T_ = (P[min(i+1, m-1)]-P[max(i-1, 0)]).normalized(); D_ = Vector((1, 0, 0)).cross(T_).normalized(); X_ = T_.cross(D_).normalized()
        L = rr_loop(S[i][0], S[i][1], min(rc, S[i][1]-0.5), 3); n = len(L)                      # v4: width axis kept normal to the path
        V += [tuple((p+x*X_+y*D_)*mm) for x, y in L]
    F = [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(m-1) for k in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((m-1)*n, m*n))]
    acc.add((V, F, [mat]*len(F)), True)
    Ls = [0.0]
    for i in range(1, m): Ls.append(Ls[-1]+(P[i]-P[i-1]).length)
    def at(L):                                                       # point, depth axis, section at arc length L
        L = max(0.0, min(Ls[-1], L)); i = max(1, next((k for k in range(1, m) if Ls[k] >= L), m-1)); t = (L-Ls[i-1])/max(1e-9, Ls[i]-Ls[i-1])
        p = P[i-1].lerp(P[i], t); T_ = (P[i]-P[i-1]).normalized(); D_ = Vector((1, 0, 0)).cross(T_).normalized()
        return p, D_, tuple(S[i-1][j]*(1-t)+S[i][j]*t for j in range(2))
    return at
def pbrake_build(acc, u):
    radial(acc).add(loft([(rr_loop(5.0, 4.0, 1.5, 3), RM-20.0), (rr_loop(5.0, 4.0, 1.5, 3), RM+21.0)], True, True, ('M_PedLever',)*3))   # stem
    rings = []                                                                                           # rubber boot in the slot
    for k in range(4):
        w_ = 8.5 if k % 2 else 7.2; rings.append((rr_loop(w_, w_*0.75, 3.0, 3), RM-2.0+k*3.0))
    rings.append((rr_loop(6.0, 4.8, 2.2, 3), RM+12.0))
    radial(acc).add(loft(rings, True, True, ('M_PedBoot',)*3))
    radial(acc).add(loft([(rr_loop(7.6, 5.4, 2.4, 3), RM+16.0), (rr_loop(9.0, 6.2, 2.6, 3), RM+20.5)], True, True, ('M_PedChrome',)*3))   # collar
    at = sweep_rr(acc, [(x, RM+y, z) for x, y, z in PB_CTRL], PB_SEC, 'M_PedPBrake')
    for k in range(5):                                                                                   # yellow diagonal stripes, aft face
        L0 = 10.0+k*8.2; Vs = []                                                                         # v4: lower ~30 %, '\\' slant (photos A / B)
        for x in (-1, 1):
            for dl in (-2.2, 2.2):
                p_, D_, (hw_, th_) = at(L0-0.22*x*11.0+dl); xx = x*(hw_-1.5)
                Vs.append(tuple((p_+xx*Vector((1, 0, 0))+(th_+0.3)*D_)*mm))
        acc.add(([Vs[0], Vs[2], Vs[3], Vs[1]], [(0, 1, 2, 3)], ['M_PedYellow']), True)
u_pb = (HX0-PG['PBRAKE']['x'])/HPX
th_off = theta_of_y(qmap(PG['PBRAKE']['y_rel'], 'R')); th_max = theta_of_y(qmap(PG['PBRAKE']['y_max'], 'R')); th_park = theta_of_y(qmap(PG['PBRAKE']['y_park'], 'R'))
ob = lever_obj('CKPT_PED_PBRAKE', u_pb, th_off, pbrake_build, "Parking brake handle v4: black stem out of a short rubber boot, metal collar, "
               "dark grey grip (20 x 12 -> 23 x 15 mm) rising ~120 mm with a slight forward hook and ~12 mm outboard bend at the top, five yellow diagonal stripes on the "
               "lower aft face - grip fitted on photos A (UHQ) and B (trainer), both solved cameras, which show it at OFF (grip foot at the top "
               "of the ACTIVATED wedge, the dark slot below it to PARK); OFF forward, pull aft to MAX (stop), lift %.0f mm over the detent into "
               "PARK - section sizes ESTIMATED" % PB_LIFT,
               'PARKING_BRAKE', 'OFF %.1f / MAX %.1f / PARK %.1f deg' % (math.degrees(th_off), math.degrees(th_max), math.degrees(th_park)))
lever_clip(ob, 'ped_pbrake', [(0, th_off, 0.0), (72, th_max, 0.0), (82, th_max+math.radians(0.4), PB_LIFT), (94, th_park, PB_LIFT),
                              (100, th_park, 0.0)], th_off)
# flap lever: own pivot 110 mm under the middle of the FLAPS gate (the gate is on the plane below the hump)
fpos = PG['FLAPS']['pos']; ymid = (fpos[0][1]+fpos[-1][1])/2
Pm, Tm, Nm = prof((ymid-Y_TOP)/HPX); FC = Pm-Nm*0.110; FR = 110.0
def flap_build(acc, u):
    radial(acc).add(loft([(rr_loop(3.0, 4.0, 1.2, 3), FR-30.0), (rr_loop(3.0, 4.0, 1.2, 3), FR+26.0)], True, True, ('M_PedLever',)*3))
    acc.add(box(-23.0, 23.0, FR+24.0, FR+38.0, -9.0, 9.0, 'M_PedWhite', r=3.0))
    acc.add(box(-23.3, 23.3, FR+31.0, FR+32.5, -9.3, 9.3, 'M_PedGrey'))
u_f = (HX0-PG['FLAPS']['x'])/HPX
th_f = [theta_of_y(y, FC) for t, y in fpos]
ob = lever_obj('CKPT_PED_FLAP', u_f, th_f[0], flap_build, "Flap lever with a white handle in the FLAPS gate (0 / 12 / 20 / 32); "
               "pivot 110 mm under the gate - pivot INFERRED; rest 0", 'FLAPS', ' / '.join('%s %.1f' % (t, math.degrees(a)) for (t, y), a in zip(fpos, th_f))+' deg', C=FC)
lever_clip(ob, 'ped_flap', [(100.0*k/3, a, 0.0) for k, a in enumerate(th_f)], th_f[0])
# LDG EMG handle: lever on the quadrant axis in its own short slot; flat T-grip lying on the hump top, pulled aft to extend the gear
# v4 (TMJ 76 Fig. 2, zoomed): black grip (was grey) with red LDG EMG lettering on top and red diagonal stripes on its aft face
bx0, bx1, by0, by1 = PG['LDG_EMG']['box']; bw = (bx1-bx0)/HPX*1000; bh = (by1-by0)/HPX*1000
def ldg_build(acc, u):
    radial(acc).add(loft([(rr_loop(3.0, 3.0, 1.0, 3), RM-25.0), (rr_loop(3.0, 3.0, 1.0, 3), RM+12.0)], True, True, ('M_PedLever',)*3))
    acc.add(box(-bw/2, bw/2, RM+9.0, RM+19.0, -bh/2, bh/2, 'M_PedLever', r=3.0))
    Wt = acc.W @ T(0, RM+19.06, 0) @ Matrix.Rotation(math.radians(-90), 4, 'X')
    text(Acc(Wt, acc.mb), 'LDG  EMG', 5.5, 0.0, -2.0, 0.0, 'M_PedRed', wmax=bw-12.0)
    for k in range(9):                                                                                   # red '////' stripes, aft face
        x0 = -bw/2+5.0+k*(bw-14.0)/8
        acc.add(([((x0+dx)*mm, (RM+dy)*mm, (bh/2+0.08)*mm) for dx, dy in ((0.0, 10.5), (3.0, 10.5), (6.0, 17.5), (3.0, 17.5))], [(0, 1, 2, 3)], ['M_PedRed']))
th_e = theta_of_y(qmap(1000.0, 'R')); th_e1 = theta_of_y(qmap(1140.0, 'R'))
ob = lever_obj('CKPT_PED_LDGEMG', (HX0-PG['LDG_EMG']['x'])/HPX, th_e, ldg_build, "Landing gear emergency extension handle (LDG EMG): black T-grip "
               "with red LDG EMG lettering on top and red diagonal stripes on its aft face (TMJ 76 Fig. 2) lying on the hump top in its own slot, "
               "pulled aft to extend - grip size from the handout, travel ESTIMATED", 'LDG_EMG', 'stowed %.1f / pulled %.1f deg' % (math.degrees(th_e), math.degrees(th_e1)))
lever_clip(ob, 'ped_ldgemg', [(0, th_e, 0.0), (100, th_e1, 0.0)], th_e)
# NWS HIGH, GND SPOILER MAN DEPLOY, FLAPS gate box (bodies on the quadrant)
BODY = 'CKPT_PED_NWS'; BODY_MB = MB(); W = frame_h(*PG['NWS_HIGH'])
live_btn(key('CKPT_PED_NWS_HIGH', W, 15.0, 15.0, None, ctl='NWS_HIGH'), W)                   # v4.3: live
text(Acc(W, BODY_MB), 'NWS', 4.2, 0.0, 17.6, 0.05, emb=QEMB); text(Acc(W, BODY_MB), 'HIGH', 4.2, 0.0, 12.0, 0.05, emb=QEMB)   # v4.5 (was 2.4)
realize('CKPT_PED_NWS', BODY_MB, W, detail="NWS HIGH switch-light (nose-wheel steering high gain)")
BODY = 'CKPT_PED_GNDSPOIL'; BODY_MB = MB(); W = frame_h(*PG['GND_SPOIL'])
live_btn(gpb('CKPT_PED_GNDSPOIL_MAN', W, ctl='GND_SPOILER_MAN_DEPLOY', w=17.0, h=17.0, leg=('', '')), W)
for _p in PARTS:                                                                                 # v3.7: guard clip
    if _p.name == 'CKPT_PED_GNDSPOIL_MAN_Guard': _p.props.update(msfs_node=1, anim_clip='ped_gsp_man_guard', anim_kind='RX', anim_keys=[0.0, -40.0, -80.0])
text(Acc(W, BODY_MB), 'GND SPOILER', 4.0, 0.0, 24.6, 0.05, emb=QEMB); text(Acc(W, BODY_MB), 'MAN DEPLOY', 4.0, 0.0, 19.2, 0.05, emb=QEMB)   # v4.5 (was 2.2)
realize('CKPT_PED_GNDSPOIL', BODY_MB, W, detail="GND SPOILER MAN DEPLOY guarded switch-light (red guard)")
fr = PG['FLAPS']['rect']; BODY = 'CKPT_PED_FLAPS'; BODY_MB = MB()
seg = 14; ys_ = [fr[2]+(fr[3]-fr[2])*k/seg for k in range(seg+1)]; CH = 0.022; CW = 0.009
for xe, sgn in ((fr[0], 1), (fr[1], -1)):                                       # two raised side cheeks inside the gate rect
    V = []; F = []
    for k, yh in enumerate(ys_):
        Wq = frame_h(xe, yh); p0 = Wq.translation; X_ = Wq.to_3x3() @ Vector((1, 0, 0)); Z_ = Wq.to_3x3() @ Vector((0, 0, 1))
        V += [tuple(p0-Z_*0.003), tuple(p0+Z_*CH), tuple(p0+Z_*CH+X_*CW*sgn), tuple(p0-Z_*0.003+X_*CW*sgn)]
    for k in range(seg):
        a, b = 4*k, 4*(k+1); F += [(a, a+1, b+1, b), (a+1, a+2, b+2, b+1), (a+2, a+3, b+3, b+2), (a+3, a, b, b+3)]
    F += [(0, 1, 2, 3), (4*seg+3, 4*seg+2, 4*seg+1, 4*seg)]
    BODY_MB.add(V, F, 'M_PedBody', smooth=False)                                # v4: pedestal blue (TMJ 76 Fig. 2; was black)
for yh, dy, ht in ((fr[2], 4.0, CH*1000), (fr[3], -4.0, 7.0)):                     # end bars (v4: the aft one low - Fig. 2: flat aft end; flap 32 clearance)
    Wq = frame_h((fr[0]+fr[1])/2, yh); Acc(Wq, BODY_MB).add(box(-(fr[1]-fr[0])/HPX*500, (fr[1]-fr[0])/HPX*500, dy-4.0, dy+4.0, -3.0, ht, 'M_PedBody'))
arc_strip(u_f, fpos[0][1]-12.0, fpos[-1][1]+12.0, 0.010, 0.0006, 'M_PedSlot', n=12)
for t, yh in fpos:
    for xo in (-29.0, 29.0):
        Wq = frame_h(PG['FLAPS']['x']+xo/1000*HPX, yh, CH+0.0003); text(Acc(Wq, BODY_MB), t, 3.2, 0.0, 0.0, 0.0)
text(Acc(frame_h(PG['FLAPS']['x'], fr[2]+20.0, 0.0008), BODY_MB), 'FLAPS', 3.2, 0.0, 0.0, 0.0)
text(Acc(frame_h(PG['FLAPS']['x'], fr[3]-14.0, 0.0008), BODY_MB), 'FLAPS', 3.2, 0.0, 0.0, 0.0)
realize('CKPT_PED_FLAPS', BODY_MB, frame_h(PG['FLAPS']['x'], (fr[2]+fr[3])/2), detail="FLAPS gate: raised side cheeks with 0 / 12 / 20 / 32 marks on their tops, end bars, slot")
# =================================================================== 6. aft panels  [CH-3]
def pline(acc, x0, y0, x1, y1, z, w=0.6): wline(acc, x0, y0, x1, y1, z+0.03, w=w)                  # v4.5b painted line
def pbox(acc, cx, cy, ax, ay, z):
    for (a, b), (c, d) in (((-ax, -ay), (ax, -ay)), ((ax, -ay), (ax, ay)), ((ax, ay), (-ax, ay)), ((-ax, ay), (-ax, -ay))):
        pline(acc, cx+a, cy+b, cx+c, cy+d, z)
def pbrk(acc, cx0, cx1, cy, ay, z, ret=2.8):                       # '[' at cx0, ']' at cx1
    for x_, sg in ((cx0, 1), (cx1, -1)):
        pline(acc, x_, cy-ay, x_, cy+ay, z); pline(acc, x_, cy+ay, x_+sg*ret, cy+ay, z); pline(acc, x_, cy-ay, x_+sg*ret, cy-ay, z)
def pu(acc, cx, cy, ax, ybot, ytop, z, gap=0.0):                  # U bracket: sides from ytop down to ybot, bottom (optional centre gap)
    pline(acc, cx-ax, ytop, cx-ax, ybot, z); pline(acc, cx+ax, ytop, cx+ax, ybot, z)
    if gap: pline(acc, cx-ax, ybot, cx-gap, ybot, z); pline(acc, cx+gap, ybot, cx+ax, ybot, z)
    else: pline(acc, cx-ax, ybot, cx+ax, ybot, z)
for nm, x0, x1, y0, y1 in PG['AFT_PANELS']:
    CP = {}                                                                           # v4.5b: control centres (local mm) for the paint
    W, acc, hx, hy, pz = unit_plate(nm, (x0, x1, y0+1, y1-1, 0.0015), mat='M_PedUnit', screw=False)     # v3.1 flush (was 3 mm)
    # v4.5 (I-AIRX photo + the author's aft-pedestal close-ups): black slotted Dzus heads (~8 mm) on the left / right edges - one pair at mid
    # height on the short panels (< 45 mm: TREND, TEST, blanks), at the top and bottom corners on the tall ones (TRIM, ELT, BLANK_R4)
    ys_dz = (0.0,) if hy*2 < 45.0 else (hy-6.0, -hy+6.0)
    for sx_ in (-1, 1):
        for yy_ in ys_dz: dzus(acc, sx_*(hx-6.0), yy_, pz, 4.0, mat='M_PedDzus')
    for kind, xh, yh, t in PG['AFT_CTL']:
        if not (x0 <= xh <= x1 and y0 <= yh <= y1): continue
        x, y = hl((x0, x1, y0+1, y1-1), xh-x0, yh-y0-1); nmc = 'CKPT_PED_%s_%s' % (nm, t.replace(' ', '_').replace('/', ''))
        Wc = W @ T(x, y, pz); CP[t] = (x, y)
        if kind == 'pbs' and nmc in PED_LIVE: live_btn(key(nmc, Wc, 15.0, 15.0, None), Wc)                 # v3.7
        elif kind == 'pbs': key(nmc, Wc, 15.0, 15.0, '\n'.join(t.split(' ')[-1:]) if t not in ('TEST A', 'TEST B') else 'TEST', cap=2.6)
        elif kind == 'pbr' and nmc in PED_LIVE: live_btn(pb_round(nmc, Wc, 4.8, bezel='paint'), Wc)          # v3.7; v4.5b painted ring
        elif kind == 'pbr': pb_round(nmc, Wc, 5.6 if nm == 'TREND' else 4.8, bezel='dark' if nm == 'TREND' else 'paint')      # v4.5: TREND / IMT FDR large (the author)
        elif kind == 'gpb' and nmc in PED_LIVE:                                   # v4.1: RESET STBY AIL / ELEV switch-lights + guard clips
            live_btn(gpb(nmc, Wc, w=17.0, h=17.0, leg=('', '')), Wc)
            for _p in PARTS:
                if _p.name == nmc+'_Guard': _p.props.update(msfs_node=1, anim_clip=PED_LIVE[nmc]['clip']+'_guard', anim_kind='RX', anim_keys=[0.0, -40.0, -80.0])
        elif kind == 'gpb': gpb(nmc, Wc, w=17.0, h=17.0)
        elif kind == 'knobt':                                                       # v4.1: RUD trim selector (clip ped_trim_rud)
            knob_star(nmc, Wc, r=12.5, h=14.0).props.update(msfs_node=1, anim_clip='ped_trim_rud', anim_kind='RZ', anim_keys=[30.0, 0.0, -30.0])   # v4.5 r 9.5 -> 12.5 (photo)
            text(acc, 'LH', 1.9, x-12.5, y+15.5, pz+0.05); text(acc, 'RH', 1.9, x+12.5, y+15.5, pz+0.05)
        elif kind == 'rock2': rocker_ail(nmc, Wc, {'AIL TRIM': 'ped_trim_ail', 'STBY AIL TRIM': 'ped_trim_sail'}[t])
        elif kind == 'rock4':                                                       # v4.1: STBY ELEV split rocker, DN forward / UP aft
            for _p in rocker2(nmc, Wc): _p.props.update(msfs_node=1, anim_clip='ped_trim_selev', anim_kind='RX', anim_keys=[-12.0, 0.0, 12.0])
            text(acc, 'DN', 1.9, x+19.0, y-27.0, pz+0.05); text(acc, 'UP', 1.9, x+19.0, y-31.2, pz+0.05)   # v4.5: below-right of the housing
        elif kind == 'tog' and nmc == 'CKPT_PED_TREND_REFUEL_QTY':               # v4.2: live momentary +/- toggle, centre rest
            tq = tog(nmc, Wc, k=1.15, rest=0.0)                                     # v4.5: bigger (the author), white collar (photo)
            Acc(Wc, BODY_MB).add(lathe([(0.0, 4.7*1.15), (0.0, 7.4), (0.9, 7.4), (1.3, 6.9), (1.3, 4.7*1.15)], 32, mat='M_PedLabel'), True)
            tq.props.update(msfs_node=1, anim_clip='ped_refuel_qty', anim_kind='RX', anim_keys=[25.0, 0.0, -25.0],
                            motion='rotation_euler.x: frame 0 = - (aft +25 deg), 50 centre, 100 = + (forward -25 deg)', rest='centre (spring-loaded)')
            part(nmc+'_Click', Wc, None, _body=BODY, control='REFUEL_QTY', part='click spot', msfs_node=1).acc.add(
                box(-8.0, 8.0, -12.0, 12.0, -0.3, 21.0, 'M_OH_Click'))                 # v4.5 bigger toggle
            for hx_, hy_, sg_ in ((667.5, 1845.5, '+'), (667.5, 1871.5, '-')):    # handout crop: '+' above (forward), '-' below
                mx_, my_ = hl((x0, x1, y0+1, y1-1), hx_-x0, hy_-y0-1)
                acc.add(box(mx_-1.5, mx_+1.5, my_-0.3, my_+0.3, pz+0.02, pz+0.06, 'M_PedLabel'))
                if sg_ == '+': acc.add(box(mx_-0.3, mx_+0.3, my_-1.5, my_+1.5, pz+0.02, pz+0.06, 'M_PedLabel'))
        elif kind == 'tog': tog(nmc, Wc, k=0.8)
        elif kind == 'gtog':                                                      # v3.8b: ELT remote switch - red rocker, NO guard
            elt_switch(nmc, Wc)                                                       # v4.5b modelled (the author's close-up)
            text(acc, 'ON', 1.8, x-15.0, y+4.5, pz+0.05); text(acc, 'ARM', 1.8, x-15.5, y-4.5, pz+0.05)
        elif kind == 'lamp': lamp(nmc, Wc, 'M_PedLensW', bezel_mat='M_PedUnit')   # v4.5: white lenses, v4.5b no chrome (the author's close-up)
        lbl = {'AIL TRIM': 'LH  AIL  RH', 'STBY AIL TRIM': 'LH  AIL  RH', 'STBY ELEV TRIM': 'ELEV', 'RUD TRIM': 'RUD'}.get(t, t)
        ly = {'rock2': 21.5, 'rock4': -28.5, 'knobt': -17.5, 'gtog': -17.5}.get(kind, 11.5); lx = -4.0 if kind == 'rock4' else 0.0   # v4.5 bigger housings / knob; ELT below
        # v3.7 (handout crop): ELT test row labelled under the buttons (BAT, T/O CONF, LH STALL, WARN RH over a 'TEST' bracket), lamp
        # labels to the right of the lamps, PUSHER above its OFF button, GND SPOIL above its OFF button
        if nm == 'ELT' and kind == 'pbr': lbl = t[5:]; ly = -9.1
        if kind == 'lamp': lx = 6.6+text_w(lbl, 2.0)/2; ly = 0.0
        lbl = {'PUSHER OFF': 'PUSHER', 'GND SPOIL OFF': 'GND SPOIL', 'RUD OFF': '', 'STBY AIL': '', 'STBY ELEV': ''}.get(t, lbl)   # v4.1: legends on the buttons
        if t == 'TREND EXCEED': lbl = 'TREND'; ly = 12.0; text(acc, 'EXCEED', 2.0, x, y-12.0, pz+0.05)   # v4.5 (photo): TREND above,
        if t == 'IMT FDR': lbl = ''; text(acc, 'IMT/FDR', 2.0, x, y-12.0, pz+0.05)                       # EXCEED / IMT/FDR below
        text(acc, lbl, 2.0, x+lx, y+ly, pz+0.05, wmax=30.0)
    if nm == 'TRIM':
        for i_, ch in enumerate('TRIM'): text(acc, ch, 2.6, -hx+4.2, 6.0-i_*4.6, pz+0.05)                  # v4.1: vertical, as the handout (v4.5b 3 mm lower)
        # v4.5b painted lines (the author's close-up)
        ax_, ay_ = CP['AIL TRIM']; sx_, sy_ = CP['STBY AIL TRIM']; ex_, ey_ = CP['STBY ELEV TRIM']
        ca_, cb_ = CP['STBY AIL'], CP['STBY ELEV']; kx_, ky_ = CP['RUD TRIM']; rx_, ry_ = CP['RUD OFF']
        pu(acc, ax_, ay_, 23.0, ay_-19.0, ay_+15.0, pz); pu(acc, sx_, sy_, 23.0, sy_-19.0, sy_+15.0, pz)
        pu(acc, ex_, ey_, 26.0, ey_-24.5, ey_+21.0, pz, gap=8.5)
        pbox(acc, ca_[0], ca_[1], 11.0, 11.0, pz); pbox(acc, cb_[0], cb_[1], 11.0, 11.0, pz)
        xm_ = (ca_[0]+cb_[0])/2; ym_ = (ca_[1]-11.0+cb_[1]+11.0)/2
        for i_, w_ in enumerate(('PRESS', 'TO', 'RESET')): text(acc, w_, 1.8, xm_, ym_+2.7-i_*2.7, pz+0.05)
        pline(acc, ca_[0], ca_[1]-11.0, xm_, ym_+4.4, pz); pline(acc, xm_, ym_-4.4, cb_[0], cb_[1]+11.0, pz)
        pbox(acc, rx_, ry_, 10.5, 10.5, pz)
        xd_ = (ca_[0]+11.0+sx_-23.0)/2; pline(acc, xd_, hy-3.0, xd_, -hy+3.0, pz)        # divider before the STBY TRIM column
        n_ = 14; pts_ = [(kx_+15.5*math.cos(math.radians(205.0+130.0*k_/n_)), ky_+15.5*math.sin(math.radians(205.0+130.0*k_/n_))) for k_ in range(n_+1)]
        for (a_, b_), (c_, d_) in zip(pts_[:-1], pts_[1:]): pline(acc, a_, b_, c_, d_, pz)     # arc under the RUD trim knob
        for i_, ch in enumerate('STBY TRIM'):
            if ch != ' ': text(acc, ch, 2.4, hx-5.2, 19.0-i_*4.3, pz+0.05)
    if nm == 'TREND' and 'GND SPOIL OFF' in CP and 'UNLIMIT' in CP:                   # v4.5b [ ] round the two square buttons
        pbrk(acc, CP['GND SPOIL OFF'][0]-10.5, CP['UNLIMIT'][0]+10.5, CP['UNLIMIT'][1], 10.0, pz)
    if nm == 'TESTAB':
        for t_ in ('TEST A', 'TEST B'):
            if t_ in CP: pbrk(acc, CP[t_][0]-10.5, CP[t_][0]+10.5, CP[t_][1], 10.0, pz)
    if nm == 'ELT' and 'PUSHER OFF' in CP: pbox(acc, CP['PUSHER OFF'][0], CP['PUSHER OFF'][1], 10.5, 10.5, pz)
    if nm == 'ELT':                                                                  # v3.7: 'TEST' bracket under the test row (handout)
        tx_, ty_ = hl((x0, x1, y0+1, y1-1), 1098-x0, 1886-y0-1); text(acc, 'TEST', 2.2, tx_, ty_, pz+0.05)
        for bx0_, bx1_ in ((1012, 1074), (1120, 1180)):
            ax_, ay_ = hl((x0, x1, y0+1, y1-1), bx0_-x0, 1886-y0-1); bx_, _ = hl((x0, x1, y0+1, y1-1), bx1_-x0, 1886-y0-1)
            acc.add(box(min(ax_, bx_), max(ax_, bx_), ay_-0.45, ay_+0.45, pz+0.02, pz+0.06, 'M_PedLabel'))
    realize('CKPT_PED_'+nm, BODY_MB, W, detail="Aft pedestal Dzus panel %s (colour handout layout)" % nm)
_ls = bpy.data.scenes.get('_LEG_SCENE')
if _ls: bpy.data.scenes.remove(_ls)
vl.update()
# =================================================================== checks
def wtree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
TOPS = [n for n in made if bpy.data.objects.get(n) and bpy.data.objects[n].parent is None and bpy.data.objects[n].type == 'MESH']
FIX = ["CKPT_Seat_L", "CKPT_Seat_R", "CKPT_Column_L", "CKPT_Column_R", "CKPT_Yoke_L", "CKPT_Yoke_R", "CKPT_Panel", "CKPT_DU_EICAS_Bezel",
       "CKPT_GearPanel", "CKPT_PanelInstruments", "CKPT_DocPocket", "CKPT_SeatTracks_L", "CKPT_SeatTracks_R"]
OT = {n: wtree(bpy.data.objects[n]) for n in TOPS}
FT = {n: wtree(bpy.data.objects[n]) for n in FIX if bpy.data.objects.get(n)}
X = {}
for a, t in OT.items():
    for b, tf in FT.items():
        k = len(t.overlap(tf))
        if k: X[a+"|"+b] = k
bpy.ops.wm.save_mainfile()
result = {"overlaps": X, "n_objects": len(made), "profile": {"top": [round(TOP.y, 3), round(TOP.z, 3)], "front_end": [round(FE.y, 3), round(FE.z, 3)],
          "QC": [round(QC.y, 3), round(QC.z, 3)], "arc_end": [round(AE.y, 3), round(AE.z, 3)], "aft_end": [round(prof(Se)[0].y, 3), round(prof(Se)[0].z, 3)]},
          "t": round(time.time()-T0, 1)}
_rn = [o for o in bpy.data.objects if o.name.startswith('CKPT_PED_RMU_') and o.get('msfs_node')]          # v3.4
result["rmu_nodes"] = len(_rn); result["rmu_clips"] = len({o.get('anim_clip') for o in _rn})
result["rmu_screens"] = {n: [m.name for m in bpy.data.objects[n].data.materials] for n in ('CKPT_PED_RMU_L_Screen', 'CKPT_PED_RMU_R_Screen') if bpy.data.objects.get(n)}
_cn = [o for o in bpy.data.objects if o.name.startswith('CKPT_PED_CDU_') and o.get('msfs_node')]           # v3.6
_ln = [o.name for o in bpy.data.objects if o.name in PED_LIVE or (o.name.endswith(("_Lit", "_Guard")) and o.name[:-4] in PED_LIVE) or o.name == "CKPT_PED_GNDSPOIL_MAN_Guard"]
result["live_nodes"] = sorted(n for n in _ln if bpy.data.objects[n].get("msfs_node"))                       # v3.7
_rq = bpy.data.objects.get('CKPT_PED_TREND_REFUEL_QTY'); _rc = bpy.data.objects.get('CKPT_PED_TREND_REFUEL_QTY_Click')   # v4.2
if _rq:
    _M0 = _rq.matrix_world.copy(); _tip = lambda a: tuple(round(v, 4) for v in (_M0 @ Matrix.Rotation(math.radians(a), 4, 'X') @ Vector((0, 0, 0.0112))))
    result['refuel_qty'] = dict(node=bool(_rq.get('msfs_node')), clip=_rq.get('anim_clip'), keys=list(_rq.get('anim_keys')), parent=_rq.parent.name if _rq.parent else None,
        tip_minus=_tip(25.0), tip_mid=_tip(0.0), tip_plus=_tip(-25.0), click=bool(_rc and _rc.get('msfs_node')), click_mats=[m.name for m in _rc.data.materials] if _rc else None,
        click_dims=[round(v, 4) for v in _rc.dimensions] if _rc else None)
_an = [o for o in bpy.data.objects if o.name.startswith('CKPT_PED_AUDIO_') and o.get('msfs_node')]         # v3.9
result["acp_nodes"] = len(_an); result["acp_clips"] = sorted({o.get('anim_clip') for o in _an if o.get('anim_clip')})
result["cdu_nodes"] = len(_cn); result["cdu_clips"] = sorted({o.get('anim_clip') for o in _cn if o.get('anim_clip')})
result["cdu_lit"] = sorted(o.name for o in _cn if o.name.endswith('_Lit'))
result["cdu_screen"] = [m.name for m in bpy.data.objects['CKPT_PED_CDU_Screen'].data.materials] if bpy.data.objects.get('CKPT_PED_CDU_Screen') else None
