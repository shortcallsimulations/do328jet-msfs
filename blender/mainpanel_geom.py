# DO328JET - main instrument panel + glareshield v4 data (cockpit detail pass 3, 2026-10-07).
# Panel frame (same as ckpt_geom): P0 = EICAS bezel centre on the panel face (BL 0, STA 3.167, WL 2.540), face tilted 8 deg top-forward;
# u = BL (+ = captain / left), v = up the face, d = out of the face (aft).  Metres unless a name ends in _MM.
#
# SCALE (the author chose "LC-60 + standards" over the "7 x 8 in screen" figure, then found a DU-870 listing: 6.5 x 9 x 14 in):
#   every panel / glareshield item was 1/0.8895 too big.  Five independent checks now agree on K = 0.8895:
#     DU-870 front 9.0 in tall (listing) / 228.6 mm  <->  bezel aspect 1.322 measured on the UHQ photo -> 172.9 x 228.6 mm
#     LC-60 bezel 57.4 mm (data sheet) vs FGP width (ratio 6.74 in three photos)      -> FGP 0.387-0.392 m  (K 0.879-0.895)
#     standby ADI / altimeter = 3ATI case (~83 mm)                                    -> 83.8 x 84.1 mm measured
#     main-panel switch-lights FLAPS OVR / COM1 HOT / NWS / TCAS ALRT                 -> 21.0 x 20.4 mm (overhead ones, on the
#                                                                                        independent CB-pitch scale: 21.8 x 20.9)
#   The old "7.0 x 8.0 in" was neither the screen nor the bezel: the screen opening is 155 x 176 mm (6.1 x 6.9 in).
# SOURCES
#   [UHQ]  'ultra high qualiry cockpit.jpg' (N57TT, sn 3205, 5820 x 3825): camera solved on the five DU screens, panel face
#          rectified at 2.5 px/mm (photosolve: rect_panel.png); every panel item below measured on it (edge fits, rms < 0.4 px on
#          the bezels) and converted with 0.8481/2500 m per px (bezel-depth items 0.8315/2500).
#   [CMP]  'cockpit main panel.jpg' (Sony DSC-W380, EXIF f 4.25 mm = 2976 px): camera + DU bezels + FGP + both LC-60 solved
#          together at scale K (photosolve/solveB.py, rms 1.4-3.8 px) -> the glareshield face is 0.202 m aft of the DU bezel
#          fronts (f 2850..3100 px: 0.193..0.212) and the FGP centre 0.237 m above the DU-row centre.
#   [CDH]  Honeywell A28-1146-121 PRIMUS II Integrated Radio System pilot's guide (the author), ch. 13: CD-850 Clearance Delivery
#          Control Display Head, 8.33/25 kHz version (fig. 13-3 / 13-4) - matches the photo (EMRG + SQ buttons, one TUNE knob).
#   [DU]   eBay listing Honeywell DU-870 7014300-901 (the author): 6.5 x 9 x 14 in; Honeywell logo top-left of the bezel.
import math
K = 0.8895
# ------------------------------------------------------------------ DU-870 (bezel units bw = 0.17345 m; local X = image right)
BW = 0.195*K                          # 0.17345 (UHQ edge fit 520.7 px; 1.322 aspect)
BH = BW*1.322                         # 0.2293
DU_U = {'PFD_L': 0.4640, 'MFD_L': 0.2725, 'EICAS': 0.0, 'MFD_R': -0.2725, 'PFD_R': -0.4640}   # [UHQ] 1.574 / 2.665 bw, [CMP] 1.565 / 2.659 bw
DU_PROUD = 0.0015                     # v2.3 (the author: 'all screens and panels should sit flush with the main panel'; photos: DU-870s set
                                      # into the panel, bezel face ~flush) - was 0.022 (ESTIMATED; v1 0.024)
STBY_SINK = 0.0115                    # v2.3: standby cases moved back so the case face is 1.5 mm proud (was 13 mm)
DU_AP = (0.893*BW, 1.025*BW, 0.0745*BW, 0.050*BW)    # screen aperture w, h, centre above the bezel centre, corner r   [UHQ] [CMP]
# v3.0 (final panel pass, 2026-10-09; the author: 'Note the distance between top and bottom of screens, their bezel size'): aperture re-measured
# on the UHQ photo rectified at the bezel plane (4 px/mm, EICAS / MFD L / MFD R) and on 'cockpit main panel.jpg' (EXIF camera, MFD L corners):
# top margin 13.7 / 12.2 mm, bottom margin 41 / 36 mm, width 156 / 156.5 mm -> h 177.8 mm (was 175.9), centre 12.9 mm above the bezel centre
# (was 11.1): the screen sits 2.8 mm higher, the key strip keeps its place.  Was (0.893, 1.014, 0.064, 0.050) x BW.
DU_PFD_PLAIN = ('PFD_L', 'PFD_R')    # v3.0 (the author: 'the PFDs don't have any buttons or knobs like the MFDs and EICAS do'; UHQ rect: plain lower
                                      # bezel on both PFDs): no key strip / keys / tick marks / menu knob (photocell + screw kept - INFERRED)
DU_SCR = (0.150, 0.171)               # lit raster (render target, aspect 8/7) inside the aperture   [UHQ]
DU_SCREEN_RECESS = 0.013; DU_SAG = 0.004; DU_GLASS_GAP = 0.002
DU_BTN_Y_MM = -0.552*BW*1000          # line-select row (mm from the bezel centre)
DU_BTN_X_MM = [-0.341*BW*1000]+[x*BW*1000 for x in (-0.222, -0.111, 0.0, 0.110, 0.220)]   # '<' + 5 keys
DU_BTN_MM = (16.8, 12.4)              # key cap w x h
DU_TICK_Y_MM = -0.465*BW*1000         # lit tick marks above the 5 keys
DU_KNOB_MM = (0.370*BW*1000, -0.5715*BW*1000, 6.6)      # brightness knob x, y, r
DU_CELL_MM = (0.447*BW*1000, -0.452*BW*1000, 2.1)       # photocell
DU_SCREW_MM = (-0.466*BW*1000, -0.5715*BW*1000, 2.0)
DU_STRIP_MM = (-0.405*BW*1000, 0.470*BW*1000, -0.635*BW*1000, -0.442*BW*1000)  # recessed key strip x0 x1 y0 y1
DU_LOGO_MM = (-0.355*BW*1000, 0.618*BW*1000, 2.0)      # 'Honeywell' x, y, cap height
# ------------------------------------------------------------------ panel outline  [UHQ] (centre panel + wings, ONE flat face since v2.5)
PANEL_TOP_V = 0.153                   # v3.0: = the red warning strip's top edge (0.1525); the glareshield soffit (SOFFIT) closes from here up to
                                      # the glareshield lip (v2.6-2.9 0.218 = WL 2.752 under a level glareshield underside; v2-2.5 0.185)
PANEL_BOT_V = -0.1316                 # [UHQ] row 935 (0.017 below the DU bezels)
PANEL_SHOULDER = [(0.497, PANEL_TOP_V), (0.502, 0.146), (0.5745, 0.120)]    # v3.0: top edge = the light-grey fairing's lower edge from its tip
                                      # just outboard of the slip indicator (photo tip u 0.502 v 0.144, 'cockpit main panel.jpg' EXIF camera) down to
                                      # the crease (was (0.485, 0.218), (0.535, 0.130), (0.5745, 0.1145))
PANEL_CREASE_U = 0.5745               # vertical panel joint just outboard of the PFDs  [UHQ wing rect col 745]
PANEL_DEPTH = 0.150
# v2.5 (the author, 2026-10-07: "on either side of the PFD we have the panel angle inwards. Every picture I can see in our reference photos
# makes it look like it's one flat panel"; "the ultra high quality cockpit is probably the best photo we have"): the wings are in the
# centre-panel plane.  Check on the UHQ photo rectified onto the FLAT panel plane (photosolve rect_wingL/R.png, 0.8481 m per old m):
# the wing bottom edge is one straight line with the centre panel's (v -0.131 out to |BL| 0.89 - a 30 deg wing would droop ~50 mm
# there) and the placards / handle recess come out as true rectangles.  v2 had them 30 deg aft (an assumption from ckpt_geom
# PANEL_WING 40 deg).  Outer edge: 10 mm off the lining at the face, or the photo's wing/lining junction where that is further
# inboard (from v ~ -0.07 up: a straight line in s/v up to the top edge near the crease), with a lining-colour fairing behind it.
WING = dict(angle=0.0, s_max=0.40, top_v0=0.120, top_slope=-0.222, bot_v=PANEL_BOT_V, depth=0.050, clear=-0.003,  # outer end 3 mm into the lining (v0.60; was 10 mm short)
            arc=(0.222, -1.60), fair_deg=35.0,
            arc_pts=[(0.110, 0.193), (0.070, 0.200), (0.035, 0.228), (0.000, 0.258), (-0.050, 0.293), (-0.080, 0.310), (-0.140, 0.338)])
# v3.0 (final panel pass, the author: 'especially the part that meets the side wall I would like to redo'): wing outline re-measured on two
# rectifications of the panel plane - 'cockpit main panel.jpg' (navy cockpit, EXIF camera) and the UHQ photo (camA4): top edge = the
# light-grey fairing's lower edge, v = 0.120 - 0.222 s (photo points (0.795, 0.070), (0.57, 0.12); was 0.1145 - 0.229 s); outer edge = a
# concave arc (arc_pts (v, s), mean of the two photos, +-0.02 in s), nearly vertical at the top (s 0.20 at v 0.07 - the v2.5 straight
# line had s 0.10 there, so the wing's upper outboard corner was 0.1 m short and the fairing / wedge filled it) and sweeping outboard
# to the lining at the bottom.  'arc' (v2.5 straight fit) kept for reference.
# wing furniture, (s = |BL| - 0.5745 along the wing, v), sizes mm.  v2.5: re-measured on the flat rectification, mean of L and R
# (L / R agree to 2 mm in s, 4-6 mm in v); v2 values (30-deg plane correction) in brackets
WING_ITEMS = [
    ('SPEED_LIM', 'placard', 0.0235, 0.0040, 68.0, 125.5),     # v0.69c (the author's LH photo 2026-10-14, plate as a 68 x 125.5 rectangle in the
                                                               # homography fit): 3 mm outboard, 4 mm up; was (0.0203, 0.0000)     # photo plate 68 x 125.5 (0.0355, 0.0085, 59 x 121); lettering = SPEED_LIM_OUTLINE
                                                               # v0.57b (the author: 'move the placard closer to the screen'): front photo, both
                                                               # sides - inboard edge 12-13 px (~10 mm) off the DU bezel (model had 38-40 px),
                                                               # centre 5 mm lower; was (0.0385, 0.0049)
    # v3.6 (the author: 'We can remove the mystery placard above the cabin pressure one now'): LOAD_FACT (0.1150, 0.0028, 71.5 x 70.5) deleted
    # v3.6 (texture plan, item B; the author 2026-10-11): both re-measured on the FRONT photo (navy aircraft, solved camera, corners cast onto
    # CKPT_PanelWing_L): the cabin-pressure plate sits right outboard of the speed placard (was 23 mm further out, 77.5 x 43), and
    # RADIO CALL is directly under it (the old spot, out by the lining, was the UHQ aircraft's layout)
    ('CABIN_DP', 'placard_dark', 0.0988, -0.0551, 71.0, 39.0), # v0.69c (the author's photo: inboard edge s 0.0633, top / bottom v -0.037 / -0.073);
                                                               # was (0.0915, -0.0560); v3.5: (0.1150, -0.0598, 77.5 x 43.0)
    ('RADIO_CALL', 'placard_outline', 0.0980, -0.0929, 69.5, 25.5),   # v0.69c (photo: inboard edge s 0.0632); was (0.0898, -0.0912);
                                                                      # v3.5: placard_dark (0.2150, -0.0330, 47.5 x 23.0)
    # v3.6: front photo (eyeball's brass ring cast onto the wing): 19.5 mm further inboard, 6 mm higher - it sat on the moved RADIO CALL
    ('VENT', 'vent', 0.0300, -0.0842, 28.0, 28.0),             # v0.69c (the author's photo: bezel ring 36 mm, centre (0.0300, -0.0842)); was (0.0332, -0.0780, 22)             # v2.5-3.5: (0.0527, -0.0840)             # v2.3: eyeball air vent (Hainan B-3972 photo; v2 'red lens')  (0.0490, -0.0735)
    # v3.7 (v0.60, the author 2026-10-12 sim test: 'we can remove the box cut out to the left of the radio call placard'): the recessed
    # handle ('HANDLE', 'recess', 0.2085, -0.0845, 106.5 x 44.5; function never identified) is gone - the wing face is plain there
    # v0.70 (the author 2026-10-14: 'yes you can put the recessed box back', both sides): his LH phone photo, box at s 0.158-0.249,
    # v -0.110 .. -0.068 (solved camera, cast onto the wing plane)
    ('HANDLE', 'recess', 0.2035, -0.0890, 91.0, 42.0),
    ]
# v2.5: side-console forward ends (the consoles of build_cockpit2.py start at STA 3.320, where the 30-deg wing came down; with the flat
# wing they now run forward to the panel - UHQ) + an AIRFLOW unit under each wing (box with a black label 'AIRFLOW', vertical lever
# slot with a light tab, 'FEET' under it, big black knob outboard - both sides in the photo).  y0 = front face STA (panel face at
# WL 2.400 = STA 3.1867); box h / depth ESTIMATED (h as the v2 LH unit: the photo box looks ~0.12 m tall = console top lower than
# WL 2.40 at the front - console height not changed here)
CONSOLE_FWD = dict(y0=3.1885, overlap=0.005, box_h=0.045, box_d=0.055, box_r=3.0, knob_r=11.0, knob_len=20.0, slot=(6.0, 24.0))     # v2.5-2.9 (unit box: superseded)
# v3.0 (final panel pass, the author: 'Right now the hand mic and vent control are in their own separate box when they should be under the panel'):
# the AIRFLOW slider and the hand-mic bay sit in one panel-colour face right under each wing - the forward face of the side console
# ('cockpit main panel.jpg' EXIF camera: face 35 mm aft of the wing face (top ledge 23 px), from just under the wing's bottom edge WL 2.41
# down to the console top WL 2.28-2.29; the console top 'NO STORAGE AREA' placard triangulated on the navy, tan and blue photos at
# BL 0.80-0.82 / STA 3.37-3.39 / WL 2.289 -> the side consoles are 0.11 m lower than modelled (top WL 2.290, was 2.400 - cockpit2_geom).
# Layout from the tan close-up (the author's photo, face ~130 x 115 mm): AIRFLOW pill 26 x 7 mm 26 mm from the inboard edge, 28 mm below the top;
# vertical slot 12 x 36 mm with chrome rails, light lever tab at the top ('FEET' below); mic bay = rounded opening 48 x 80 mm, 45 mm from
# the outboard edge (the Spokesman photo: tombstone-shaped dark opening, the coiled mic cord comes out of it).  Sizes ESTIMATED +-5 mm.
# v3.1 (the author: 'should pretty much be flush with the panel'): the face is in the panel plane under the wing (1.5 mm seam) - y_face (v3.0:
# 35 mm aft of the wing face, a ledge + a box side) no longer used.
WING_LOWER = dict(y_face=3.215, z_top=2.404, ledge_r=2.0, label=(20.0, 28.0, 26.0, 7.0), slot=(20.0, 68.0, 6.5, 36.0), tab=(28.0, 6.0, 18.0),
                  bay=(42.0, 71.0, 34.0, 34.0, 16.8, 55.0), feet_dy=-25.0, bay_lip=5.0,
                  x_in=0.688)   # v0.61 (the author: 'where the airflow lever is should match the width of the side wall. and extend all the way
                                # back'): flush with the footwell wall / console inner face BL 0.688 (build_pedals FW_X, build_lhside
                                # CONSOLE_XI); v0.60b 0.703 = 15 mm outboard of the wall (a ledge); v0.60 0.760; was the console x_in 0.820
CONSOLE_XI = 0.688              # v0.61: side-console inner face from the AIRFLOW face back to the console's aft end (build_lhside) - the
                                # NO STORAGE AREA placard keeps its 28 mm from that edge
# v3.7 (2026-10-11, the author: 'The hole should be much smaller'; airplane-pictures blue cockpit (V. Nesenyuk) + alamy + TMJ Furnishing p25: the
# mic stows head-out in a small ROUND hole - its rim shows as an ellipse only because the face is seen obliquely - centred ~0.45 of the
# face width from the outboard edge and ~0.6 of its height down; the AIRFLOW label / slot sit ~16-20 mm from the inboard edge, 26 before):
# bay 40 x 60 mm rounded rectangle -> round dia 34 mm (r 16.8: rr_loop keeps 0.4 mm flats), centre 42 mm from the outboard edge, 71 mm
# down; label + slot x 26 -> 20 mm; bay_lip = light bore lip (mm) before the dark pocket (the photo's light rim) - ESTIMATED
# v3.6 (the author: 'make the hole that the mic would go into a little bit smaller', with his tan close-up: the mic in its bay reads ~55 x 52 mm,
# its top ~31 mm under the face top): bay 44 x 80 mm (centre 63 mm down) -> 40 x 60 mm (the 38 mm mic head still fits), centre 58 mm down (top 28 mm down), r 15 -> 13
# (label: centre x from the inboard edge, y below the top, w, h; slot: x, y-centre below the top, w, h; tab w, h, proud; bay: centre x from the
#  outboard edge, centre y below the top, w, h, corner r, depth)
# v3.0: glareshield soffit (the author: 'the underside of the glareshield has a panel over it. That lines up pretty much exactly with the top of the
# annunciation panel'; navy photo: the soffit's rear edge meets the panel right at the red warning strip's top, 'cockpit main panel.jpg'
# rows 1040 (face bottom) .. 1118 (RWP top); blue photo: dark band 740..757 straight onto the RWP).  Ruled surface from the panel top edge
# (v 0.153) up to the glareshield face's lower edge (lip STA 3.270 / WL 2.752 - the v5.3 glareshield position, so the soffit rises 26 deg
# toward the lip; the photo's glareshield, 0.13 m further aft, gives ~15 deg), |u| <= u_end, where the light-grey fairing (build_wsframe)
# takes over.  Glareshield face colour.  The under-lip flood housings / spot lamps (GS_UnderLights) are rebuilt on it.
SOFFIT = dict(v_front=PANEL_TOP_V, u_end=0.502, nu=48, u_end_v7=0.617)   # u_end_v7: v0.57, out to the glareshield hook (no wsframe wedge)
# ------------------------------------------------------------------ centre-panel items  (u, v, w_mm, h_mm)  [UHQ]
STBY_ADI = (0.1391, 0.0750, 83.8, 84.1)
STBY_ALT = (0.1391, -0.0148, 85.1, 84.8)
FUEL_PLACARD = (0.1376, -0.0962, 81.4, 21.0)
SWL = {   # switch-lights: (u, v, legend upper, legend lower, colours, label text, label (u, v, w_mm, h_mm))
    'FLAPS_OVR': (0.1583, 0.1416, 'FLAPS', 'OVRD', ('A', 'W'), 'FLAPS OVR', (0.1593, 0.1236, 25.8, 8.1)),
    'COM1_HOT': (-0.1579, 0.1416, 'COM 1', 'HOT', ('A', 'W'), 'COM1 HOT', (-0.1582, 0.1233, 25.8, 8.1)),
    'TCAS_ALRT_L': (0.2791, 0.1324, 'TCAS', 'ALRT', ('A', 'A'), 'TCAS ALRT', (0.2791, 0.1494, 23.7, 7.5)),
    'TCAS_ALRT_R': (-0.2824, 0.1324, 'TCAS', 'ALRT', ('A', 'A'), 'TCAS ALRT', (-0.2824, 0.1494, 23.7, 7.5)),
    'NWS': (-0.1145, 0.0269, 'NWS', 'OFF', ('W', 'W'), 'NWS', (-0.1138, 0.0130, 22.1, 7.5)),   # v0.53: F-LG p8 'NWS' white, 'OFF' white
}
SWL_BLANKS = [(-0.1396, 0.0276), (-0.1620, 0.0276)]      # blank switch-light covers right of NWS
RWP = dict(u=0.0, v=0.1389, w=244.3, h=27.1, proud=3.0,    # v2.3 flush (was 24 mm)
           cells=[0.1030, 0.0772, 0.0511, 0.0253, -0.0008, -0.0266, -0.0524, -0.0782, -0.1039],
           cell_w=22.6, cell_h=17.0, screws=[(0.0924, -9.0), (-0.0890, -9.0)])     # red warning lights strip under the glareshield
# v2.8 (cockpit pass, 2026-10-08): RWP legends per TMJ 31 Fig. 42 (15 warnings + 1 spare), cells left (u > 0) -> right.  Each entry:
# ('full', key, text) = full-height end cell, or (upper, lower) with (key, text) / None (spare).  key = CasTable 'RWP_<key>'.
RWP_LEG = [('full', 'LH_ENG_FIRE', 'LH ENG|FIRE'),
           (('L_OIL_PRS', 'L OIL PRS'), ('BAT_1_OVHT', 'BAT 1 OVHT')),
           (('OXYGEN', 'OXYGEN'), ('APU_FIRE', 'APU FIRE')),
           (('CAB_ALT', 'CAB ALT'), ('GAL_FIRE', 'GAL FIRE')),
           (('T_O_CONF', 'T/O CONF'), None),
           (('PFD', 'PFD'), ('LAV_FIRE', 'LAV FIRE')),
           (('DOORS', 'DOORS'), ('CARG_FIRE', 'CARG FIRE')),
           (('R_OIL_PRS', 'R OIL PRS'), ('BAT_2_OVHT', 'BAT 2 OVHT')),
           ('full', 'RH_ENG_FIRE', 'RH ENG|FIRE')]
# v2.8: live switch-lights on the main panel: id -> (clip, lamp L:var).  FLAPS OVR = GPWS flap override (QRH 'FLAPS OVRR button'),
# latching; both legend halves light while selected (INFERRED).  Traffic + weather build (2026-10-09): TCAS ALRT L / R live - momentary push,
# both legends lit while the TCAS has a TA or RA (TMJ 34 13.5.5.1: 'two amber annunciator lamps ... one for each crew member'; a push pops
# the TCAS display up on that side's MFD).
SWL_LIVE = {'FLAPS_OVR': ('mp_flaps_ovr', 'L:DO328_LT_FLAPS_OVR'),
            'TCAS_ALRT_L': ('mp_tcas_alrt_l', 'L:DO328_LT_TCAS_ALRT'), 'TCAS_ALRT_R': ('mp_tcas_alrt_r', 'L:DO328_LT_TCAS_ALRT'),
            # v0.53 (gear / hydraulics pass): NWS - out = ON (NWS legend lit whenever powered), pushed in = OFF (OFF lit); third entry =
            # the lower legend's own lamp (F-LG p8; NwsLogic.ts)
            'NWS': ('mp_nws', 'L:DO328_LT_NWS', 'L:DO328_LT_NWS_OFF')}
CDH = dict(u=-0.1392, v=0.0814, w=61.1, h=68.2, proud=1.5)   # v2.3 flush (was 7 mm)   # CD-850 face from the photo; internal layout from [CDH] fig. 13-4
CDH_FIG = dict(unit=(527, 928, 457, 893), disp=(545, 912, 476, 670), lcd=(562, 895, 494, 658), row_y=714, btn=(63, 48),
               xfer=616, emrg=731, navaud=841, sq=(731, 781), screws=[(552, 712), (903, 712)], screw_r=9, knob=(841, 801, 55, 37),
               tune=(727, 850), logo=(881, 878))
GEAR = dict(plate=(-0.1391, -0.0513, 59.4, 110.9), greens=[(-0.1185, -0.0083, 17.0, 17.6), (-0.1382, 0.0008, 19.0, 20.4), (-0.1586, -0.0083, 17.0, 17.6)],
            slot=(-0.1385, -0.0501, 10.9, 49.2), pivot_d=-0.050, lever_len=0.095, knob_r=26.3, knob_w=22.1, dn_deg=-21.0, up_deg=21.0,
            dnlckrel=(-0.1185, -0.0799, 6.8), test=(-0.1586, -0.0976, 4.4),
            labels=[('LDG GEAR', -0.1385, -0.0230, 3.2), ('UP', -0.1215, -0.0466, 2.6), ('DN', -0.1560, -0.0466, 2.6),
                    ('DN LCK', -0.1185, -0.0618, 2.2), ('REL', -0.1185, -0.0668, 2.2), ('TEST', -0.1600, -0.0807, 2.2)],
            screws=[(-0.1183, -0.0257), (-0.1600, -0.0257), (-0.1183, -0.0959), (-0.1600, -0.1035)])
# ------------------------------------------------------------------ glareshield v4  [CMP] solve at scale K
# face height: 97.6 mm at the centre (UHQ 96.8), 85 mm at the chronometers (UHQ ~80), 48 mm at the ends (v3 54 x K); ends stay on the side lining
# v5.3 / panel v2.6 (the author, 2026-10-07: "I think another issue may be the gap in between the glareshield and the panel, and also the
# thickness of the black part on top of the dash" + "Similar to this sim [X-Plane 12 328] the pilot should be able to see everything
# under the glareshield"): with the v4 numbers (FGP face 0.202 m aft of the DU bezels, lip WL 2.7295) the lip hid the panel above
# v 0.03 from the design eye (BL 0.50 / STA 3.94 / WL 3.08) and above v 0.106 from the X-Plane-like default camera - the tops of all
# five DUs, the red warning strip and FLAPS OVR / COM1 HOT were invisible from the seat.  Real photos from head height behind the
# pilots ('cockpit pilot 2.jpg', the author's in-flight Instagram frame) show the DU tops AND the switch-light row under the lip, so the
# v4 depth / height pair cannot both be right.  The two photo solves disagree too: 'panel.jpg' (v3) gave a 0.12 m overhang, the
# EXIF solve of 'cockpit main panel.jpg' (v4) 0.20 m - the latter hinges on the FGP / LC-60 sizes and the lens; 'full cockpit and
# yoke shape.jpg' fits the v4 FGP only for a 2000 px lens with the camera 0.82 m above the floor (seats then do not fit).
#   v5.3: lip STA 3.400 -> 3.270 (overhang over the panel-top row 0.125 m, = v3's 0.12), face bottom WL 2.7295 -> 2.752, FGP 8 mm
#   above it (centre 2.777 -> 2.7935), face top 12 mm above the FGP (2.8268 -> 2.8388), black padded coaming 49 -> 13 mm tall (brow
#   overhang 19.6 -> 6 mm).  Sight line design eye -> lip clears v 0.153 (whole RWP / switch-light row); default camera clears v 0.18.
# v5.7 (glareshield pass, the author 2026-10-09: 'the F/O side should match the captain side; the dash itself should have no bends in it; the
# chronometers should sit flush with the panel'; UHQ photo: one flat face plate across - straight bottom edge, straight top edge that
# tapers down to a point beyond each chronometer, LC-60s set into the face): no plan crease (sweep_fwd 0 - was 8 deg outboard of
# |BL| 0.222), no top-edge kink (zt_slope no longer used) and no bottom droop (zb_drop 0); the face is one plane at the lip STA out to
# the tips; face height full to |BL| taper_u0 (17 mm outboard of the chronometer), then a smoothstep taper to nothing at tip_u (the
# last BL where the plane stays 12 mm aft of the windshield bottom: STA 3.259 there); outboard of it the black coaming follows the
# windshield, blended into the face line over +-lip_k (C1, no corner).  Old keys kept for reference.
# v6.0 (2026-10-11, the author: 'nail the glareshield geometry' + three new photos; choice 'match the photos, lower the eye'): back to the
# photo position.  FGP front face triangulated from the straight-on photo (gs_front, camera solved on the 5 DU bezels + CDU, 2.6 px) and
# the UHQ photo (camA4): centre STA 3.373 / WL 2.777 (front alone 3.380 / 2.774, UHQ alone 3.371 / 2.780) = 0.107 m aft and 18 mm lower
# than v5.3-5.8 (= GLARE_V4: fgp_wl 2.777, zb 2.7295).  Face (gs_front, scaled on the FGP): top 52 px above the FGP top, bottom 19 px
# below its bottom -> WL 2.843 / 2.7285 (114.5 mm, was 87); straight bottom edge out to the tip at |BL| 0.609; top edge flat to |BL|
# 0.256, then straight down to 44.5 mm of face at the tip (v5.8: to a point at 0.565).  Lean 15 deg kept (the two photos do not fix it).
# The default eye goes down to keep the DUs in view (msfs/positions.py eye).
GLARE = dict(lip_sta=3.3787, zt_c=2.843, zb_c=2.7285, fgp_wl=2.7753, fgp_face_sta=3.373,
             flat_u=0.2224, sweep_fwd=0.0, lean_k=0.269, zt_slope=0.1546, zb_u0=0.2224, zb_drop=0.0,
             face_u=0.600, tip_len=0.050, half_span=0.697, rim_up=0.013, rim_fwd=0.016, brow=0.006,
             taper_u0=0.256, tip_u=0.609, h_tip=0.0445, lip_k=0.010, taper_lin=True, taper_b=0.030)
# v7 (2026-10-11, the author: 'Try calculating the depth of the highlighted overhang'; his corrected lines: 'They should pretty much be
# perfectly straight'; the 'ear' outline under each end).  PANEL FRAME (the photo frame; _register.py adds +reg_dz in WL afterwards).
# Measured on the straight-on + UHQ photos (photosolve/gs3/overhang*.py, oh_lines.py, overhang3d): face top / underside 15 mm above the
# FGP top (2.827, both photos), level underside ~80 mm deep (60-120) to a 13 mm black rubber bead (lip top 2.840-2.843), the top lines
# flat to |BL| 0.22 then straight down 0.21 m/m; lip plan STA 3.45 -> 3.52 at the lip end |BL| 0.678 (triangulated, both photos);
# face end at |BL| 0.62 (black trim, on the face plane); grey 'ear' lining under each end (the author's red outline): trim from the tip on
# the panel top (BL 0.50) up to the face plane and out to the hook; bottom edge on the panel plane (his line), then down to the model's
# wing-fairing top outboard of BL 0.79 so no gap opens.
# v7.1 ear (2026-10-11, the author on the RH-end comparison: 'This can use another pass'): the v7 ear was ruled by ARC LENGTH between the trim /
# lip and a bottom line that dropped onto the fairing top (twisted folds, a flap hanging under the post) and its bottom row lay on the
# panel plane (z-fighting at the tip).  Measured instead (photosolve/ear/seam.py): the ear's lower edge is a dark SEAM line visible in
# BOTH photos from the tip to beyond the post - epipolar matches at 27-56 deg, WL fit rms 0.9 mm: WL = ear_seam_wl (quadratic in |BL|),
# STA 3.226 to |BL| 0.75 then aft 0.453 m/m (+-14 mm).  Inboard of ~0.75 a light horizontal LEDGE runs from it forward to the panel
# wing's top edge (the bright strip in both photos, ending where the wing top turns down); outboard the same row is a SKIRT down to the
# wing / fairing top.  Ear rows ruled per BL (no twist); outboard of the lip end (ear_post_u) the top row runs on at the ear's slope and
# tucks ear_tuck behind the lining.  v7.1b: the strip is a vertical lip under the seam (6 -> 16 mm tall, ear_flange; it reads 8-25 px in
# the straight-on photo, a level ledge would be edge-on) ending at ear_strip_u, with a level ledge behind it to the wing top; and the
# airframe lining under each ear is cut away (liner_earcut.py) - the generic lining sat on the cabin side of the measured ear and in
# front of the panel wing, so the photo cameras saw lining where the photos show the ear, the strip and the navy wing face.  v7.1c:
# outboard of the strip the row under the seam is a vertical wall straight down into the lining (ear_wall_tuck below it).
# v7.2 (ear_v72): the triangulated seam put the ear's outboard half 1-8 cm OUTSIDE the airframe lining and up to 2.5 cm outside the
# fuselage skin (the UHQ photo is another aircraft; depth along the straight-on camera's rays is the weak axis).  The seam now lies on the
# straight-on photo's rays (so that photo matches exactly) where they meet the airframe lining, ear_cabin m on the cabin side
# (ear_seam_pts, panel frame; it projects 5-18 px below the UHQ seam trace, inside the two photos' known 4-6 px disagreement inboard).
# The ear rows are kept ear_cabin on the cabin side of the lining, the lining stays whole (only the faces in front of the panel wing go),
# outboard of the lip end the top runs to ear_top_y on the lining; the strip under the seam is ear_flange tall to its end (ear_strip_u,
# the photo's 'tab'), then a 5 mm lip (ear_wall_out) so the seam still reads as a line.
GLARE['v7'] = dict(reg_dz=0.115, zt_c=2.827, zt_k=0.21, zt_u0=0.22, zb_u1=0.45, zb_end=2.723, face_end_u=0.665,   # v7.5: was 0.62 (face end hook)
                   lipy_c=3.45, lipy_end=3.52, lip_end_u=0.678, post_u=0.715, bead_r=0.0065,
                   ear_top=[(0.4890, 3.1879, 2.6708), (0.4997, 3.2665, 2.6933), (0.5150, 3.3300, 2.7120), (0.5300, 3.3700, 2.7215), (0.5450, 3.3764, 2.7221), (0.5700, 3.3765, 2.7214), (0.5950, 3.3767, 2.7208), (0.6200, 3.3769, 2.7202), (0.6450, 3.3770, 2.7195), (0.6650, 3.3772, 2.7190), (0.6730, 3.3920, 2.7230), (0.6820, 3.4200, 2.7260), (0.6920, 3.4520, 2.7265), (0.7050, 3.4850, 2.7225), (0.7400, 3.5050, 2.7160)],   # v7.5: the lining's top / bead along the glareshield bottom (the author); end turn over 4 cm
                   ear_bot=[(0.503, 3.160, 2.667), (0.562, 3.156, 2.657), (0.702, 3.159, 2.633), (0.790, 3.172, 2.609), (0.850, 3.183, 2.552),
                            (0.900, 3.190, 2.480)],
                   ear_trim_n=6,
                   ear_v=71, ear_tip=(0.4890, 3.1879, 2.6708), ear_seam_sta=(3.226, 0.75, 0.453), ear_seam_wl=(-0.19455, 0.08825, 2.66850),
                   ear_seam_u0=0.553, ear_u_out=0.89, ear_post_u=0.745, ear_slope_deg=24.0, ear_clear=None, ear_tuck=0.012, ear_rows=6,
                   ear_strip_u=0.77, ear_flange=(0.006, 0.016), ear_wall_tuck=0.03,
                   ear_v72=True, ear_cabin=0.005, ear_top_y=3.50, ear_wall_out=0.005,
                   # v7.5 (v0.69c, the author 2026-10-14: 'take another look at how the upper side panel meets the underside of the glareshield' + his
                   # phone photo of the LH end; camera solved on the PFD aperture / bezel / slip indicator / SPEED LIMITATIONS plate / glareshield
                   # lip, rms 2 px; photo lines cast onto the ear surface): the lining stops at a higher seam (ear_seam2_pts) with a light lip bar
                   # below it only between ear_bar_u; the blue panel shows under the tongue inboard; the black bead runs from the tongue tip beside
                   # the slip indicator smoothly to the rounded glareshield end (ear_trim_pts, no hook); glareshield colour down to the bead.
                   ear_v75=True, ear_groove=0.0018, ear_bar_u=(0.58, 0.73), ear_ledge_u=0.66, ear_v75_umax=0.765,
                   ear_seam2_pts=[(0.4989, 3.2569, 2.6905), (0.5217, 3.2514, 2.6765), (0.5461, 3.2585, 2.6712), (0.5867, 3.2787, 2.6696),
                                  (0.6075, 3.2849, 2.6671), (0.6382, 3.3025, 2.6635), (0.6669, 3.3223, 2.6608), (0.6932, 3.3450, 2.6587),
                                  (0.7182, 3.3642, 2.6564), (0.7423, 3.3809, 2.6541), (0.7678, 3.3896, 2.6510)],
                   ear_trim_pts=[(0.4997, 3.2665, 2.6933), (0.5150, 3.3300, 2.7120), (0.5300, 3.3700, 2.7215), (0.5450, 3.3764, 2.7221), (0.5700, 3.3765, 2.7214), (0.5950, 3.3767, 2.7208), (0.6200, 3.3769, 2.7202), (0.6450, 3.3770, 2.7195), (0.6650, 3.3772, 2.7190), (0.6730, 3.3920, 2.7230), (0.6820, 3.4200, 2.7260)],
                   ear_seam_pts=[(0.4890, 3.1879, 2.6708),
                                 (0.5095, 3.1951, 2.6638),
                                 (0.5282, 3.2057, 2.6606),
                                 (0.5465, 3.2166, 2.6581),
                                 (0.5645, 3.2271, 2.6554),
                                 (0.5825, 3.2370, 2.6527),
                                 (0.6006, 3.2460, 2.6498),
                                 (0.6185, 3.2550, 2.6468),
                                 (0.6362, 3.2637, 2.6437),
                                 (0.6537, 3.2722, 2.6406),
                                 (0.6711, 3.2805, 2.6373),
                                 (0.6883, 3.2887, 2.6339),
                                 (0.7053, 3.2967, 2.6305),
                                 (0.7219, 3.3052, 2.6270),
                                 (0.7381, 3.3138, 2.6234),
                                 (0.7539, 3.3226, 2.6197),
                                 (0.7692, 3.3318, 2.6160),
                                 (0.7840, 3.3413, 2.6123),
                                 (0.7982, 3.3512, 2.6085),
                                 (0.8118, 3.3616, 2.6047),
                                 (0.8250, 3.3721, 2.6009),
                                 (0.8373, 3.3833, 2.5971),
                                 (0.8494, 3.3945, 2.5933),
                                 (0.8607, 3.4062, 2.5894),
                                 (0.8715, 3.4180, 2.5856),
                                 (0.8822, 3.4295, 2.5817),
                                 (0.8920, 3.4417, 2.5778)])
# v7.6 (v0.70, 2026-10-14; the author's wide photo between the seats dadcd695 + his LH phone photo 4c4b28ea, solved cameras; geometry in gs76.py,
# built by glare_v76.py, the lining pressed by _shelf70.py): the navy face ends in a rounded tongue at |BL| tip_u on its top line (wide
# photo, back-projected on the face plane; the phone photo says ~0.69, its camera disagrees with the wide one by ~2 cm at the edge); the lip
# swings forward from sweep_u0 and outboard of the tongue the black bead runs along the windshield foot to the pillar (end_u), lying on
# the glass (hug_dy / hug_dz from the glass's lowest edge = 37 mm up the glass + r + 1.5 mm off it; two-view triangulation BL 0.69-0.75:
# 25 / 28.5 mm, i.e. on the glass line within its depth error); ONE light-grey shelf per end from the panel-wing top
# (cap bar = the photo's pale strip, riser) up to the face bottom / bead underside, between the trim diagonal (diag: panel top at
# |BL| diag[0] -> face bottom at diag[1]; the soffit ends on it) and the line wing corner -> bead end.  The photo shelf / wing corner lie
# up to 7 cm OUTSIDE our nose skin outboard of BL ~0.62, so the shelf keeps skin_clr under the skin's inner surface (ESTIMATED shape
# there).  lip = light rolled lining edge under / behind the bead outboard of the tongue (photo: light band under the bead; it also
# covers the window reveal / lining border there), (dSTA, dWL) from the bead centre.  glass = windshield foot fit (STA0, dSTA/dBL, BL0, WL0, dWL/dBL) from GLASS_Cockpit's lowest edge.
GLARE['v7']['v76'] = True
GLARE['v76'] = dict(tip_u=0.612, tip_a=0.020, end_u=0.810, sweep_u0=0.45, hug_u=0.689, hug_dy=0.033, hug_dz=0.020, tip_dy=0.015,
                    bz_blend=(0.58, 0.65), glass=(3.1714, 0.9190, 0.4961, 2.8328, 0.0313), k_dy=0.002, k_dz=0.014, k_blend=0.012,
                    lip=[(-0.004, -0.020), (0.012, -0.020), (0.015, -0.005)], lip_ramp=0.008,
                    diag=(0.497, 0.545), skin_clr=0.008, riser=(0.016, 0.014), cap_corner=(0.014, 0.004),
                    cap=[(-0.004, -0.003), (-0.004, 0.003), (-0.001, 0.005), (0.011, 0.005), (0.014, 0.004), (0.014, -0.003)],
                    liner_clr=0.004, trim_r=0.0035, ear_nq=72, ear_nt=12)
GLARE_V58 = dict(lip_sta=3.270, zt_c=2.8388, zb_c=2.752, fgp_wl=2.7935, taper_u0=0.300, tip_u=0.565, h_tip=0.0)   # v5.3-5.8, for reference
# v5.8 (2026-10-10, the author: 'There shouldn't be any curve on the top of the dash above the glareshield'): the face's top edge runs STRAIGHT
# down from just outboard of the chronometer (taper_u0 0.300, rounded over +-taper_b) to the tip (v5.7: flat to 0.355, then a smoothstep
# S-curve) - the UHQ photo's top edge is a straight line outboard of the LC-60.  The deck brow / coaming follow it.
GLARE_V56 = dict(sweep_fwd=8.0, zt_slope=0.1546, zb_drop=0.0089, face_u=0.600, tip_len=0.050)    # v5.3-v5.6 shape, for reference
GLARE_V4 = dict(lip_sta=3.400, zt_c=2.8268, zb_c=2.7295, fgp_wl=2.777, rim_up=0.049, rim_fwd=0.031, brow=0.0196)    # for reference

# v2.4 (the author: 'for the speed placard it's actually not a placard, it looks like it's lasered into the panel - check the Colour Handout
# main panel for the exact version'): white lettering + rounded outline straight on the panel wing.  Words from the handout's vector
# text (page 2, pdftotext -bbox): (text, x0, x1, y centre, cap height) in mm about the outline centre, scale 1.908 mm/pt (handout
# 1295 px/m x K); outline 61.4 x 113.7 mm, corner r 6.9, line 0.45 mm.  Subscripts (MO, A, FE, LE, LO) are the smaller entries.
SPEED_LIM_OUTLINE = (61.4, 113.7, 6.9, 0.45)
# v0.57b (the author: 'enlarge / bold it slightly'): the front photo's outline is 83-84 x 152-153 px where the model's was 76-77 x 144-146 px
# (same camera) - x 1.09 (the UHQ plate measure 68 x 125.5 mm is x 1.10); outline line 0.45 -> 0.70 mm, lettering emboldened (text curve
# offset 0.02 font units on Arial Bold)
SPEED_LIM_K = 1.09; SPEED_LIM_LINE = 0.70; SPEED_LIM_BOLD = 0.02
# v3.6 (item B): front photo, 0.78 mm per photo px at the wing.  CABIN_DP = dark slate plate, white rounded border at its edge, white
# lettering in five lines (text, cap, centre y, fitted width; mm from the plate centre).  RADIO_CALL = no plate: white rounded outline and
# RADIO CALL on the panel, white registration label (w, h, centre x, y); the registration is a decal quad (REG_DECAL w, h) on the label,
# painted by the sim from the livery's atc_id (panel.cfg [VPainting01] texture DO328_Registration_Int, location interior)
PLACARD_LINE = 0.9; CABIN_DP_R = 4.5; RADIO_CALL_R = 6.0
CABIN_DP_TEXT = [('MAX. CABIN', 3.4, 12.9, 33.5), ('DIFFERENTIAL', 3.4, 6.6, 39.8), ('PRESSURE', 3.4, -0.2, 30.4),
                 ('FOR LANDING', 3.4, -6.4, 39.3), ('0.4 PSIG (28 MBAR REL.)', 2.3, -14.0, 55.4)]
RADIO_CALL_TEXT = (0.0, 3.2, 3.4, 34.3)          # x, y, cap, fitted width
REG_LABEL = (36.0, 12.4, 0.0, -5.45)
REG_DECAL = (34.0, 10.0)
# v3.6 (the author: LBS / KG option for European operators): the FUEL placard's second line is a pair of nodes, INDICATION IN LBS / IN KG,
# one shown by L:DO328_UNITS_KG (CKPT_FuelUnits_LBS / _KG)
FUEL_UNITS = {'LBS': 'INDICATION IN LBS', 'KG': 'INDICATION IN KG'}
SPEED_LIM_TEXT = [
    ('SPEED', -10.72, 7.12, 50.76, 3.40),
    ('LIMITATIONS', -17.59, 15.45, 45.51, 3.40),
    ('MAX.', -23.46, -13.82, 39.62, 2.55),
    ('OPERATING', -12.72, 10.51, 39.62, 2.55),
    ('SPEED', 11.61, 24.98, 39.62, 2.55),
    ('<', -23.46, -21.73, 35.72, 1.91),
    ('FL', -20.50, -17.05, 35.72, 1.91),
    ('080', -16.23, -11.29, 35.72, 1.91),
    ('V', -4.06, -2.09, 35.71, 1.91),
    ('270', 4.42, 9.35, 35.70, 1.91),
    ('KIAS', 10.18, 16.92, 35.70, 1.91),
    ('MO', -2.09, 1.62, 35.51, 1.49),
    ('>', -23.46, -21.73, 32.44, 1.91),
    ('FL', -20.50, -17.05, 32.44, 1.91),
    ('100', -16.23, -11.29, 32.44, 1.91),
    ('V', -4.06, -2.09, 32.42, 1.91),
    ('300', 4.27, 9.21, 32.42, 1.91),
    ('KIAS', 10.03, 16.77, 32.42, 1.91),
    ('MO', -2.09, 1.62, 32.23, 1.49),
    ('M', -4.06, -1.60, 29.14, 1.91),
    ('.66', 5.13, 9.24, 29.14, 1.91),
    ('Ma', 10.06, 14.17, 29.14, 1.91),
    ('MO', -1.60, 2.11, 28.95, 1.49),
    ('MANEUVERING', -23.46, 5.90, 24.35, 2.55),
    ('SPEED', 7.00, 20.37, 24.35, 2.55),
    ('V', -23.46, -21.27, 20.22, 2.12),
    ('190', -15.01, -10.08, 20.12, 1.91),
    ('KIAS', -9.26, -2.51, 20.12, 1.91),
    ('A', -21.27, -19.95, 19.84, 1.27),
    ('MAX.', -23.46, -13.82, 15.33, 2.55),
    ('FLAP', -12.72, -2.86, 15.33, 2.55),
    ('EXTENDED', -23.46, -1.98, 11.39, 2.55),
    ('SPEED', -0.89, 12.48, 11.39, 2.55),
    ('TAKE', -23.22, -15.49, 7.41, 1.91),
    ('OFF', -14.66, -8.75, 7.41, 1.91),
    ('V', -4.06, -2.09, 4.21, 1.91),
    ('200', 2.08, 7.02, 4.21, 1.91),
    ('KIAS', 7.84, 14.58, 4.21, 1.91),
    ('FLAPS', -23.22, -13.84, 4.13, 1.91),
    ('12°', -13.02, -8.74, 4.13, 1.91),
    ('FE', -2.09, 0.43, 3.93, 1.27),
    ('APPROACH/LANDING', -23.22, 7.37, 0.20, 1.91),
    ('FLAPS', -23.22, -13.84, -3.08, 1.91),
    ('20°', -13.02, -8.74, -3.08, 1.91),
    ('180', 2.08, 7.02, -3.17, 1.91),
    ('KIAS', 7.84, 14.58, -3.17, 1.91),
    ('V', -4.06, -2.09, -3.17, 1.91),
    ('FE', -2.09, 0.43, -3.46, 1.27),
    ('FLAPS', -23.22, -13.84, -6.36, 1.91),
    ('32°', -13.02, -8.74, -6.36, 1.91),
    ('V', -4.06, -2.09, -6.45, 1.91),
    ('160', 2.08, 7.02, -6.45, 1.91),
    ('KIAS', 7.84, 14.58, -6.45, 1.91),
    ('FE', -2.09, 0.43, -6.74, 1.27),
    ('MAX.', -23.46, -13.82, -11.08, 2.55),
    ('ALT', -12.72, -5.49, -11.08, 2.55),
    ('WITH', -4.39, 5.69, -11.08, 2.55),
    ('FLAP', -23.46, -13.60, -15.02, 2.55),
    ('EXTENDED', -12.50, 8.98, -15.02, 2.55),
    ('FL', -23.22, -19.76, -19.32, 1.91),
    ('180', -18.94, -14.00, -19.32, 1.91),
    ('MAX.', -23.46, -13.82, -24.37, 2.55),
    ('LDG', -12.72, -4.61, -24.37, 2.55),
    ('GEAR', -3.52, 7.66, -24.37, 2.55),
    ('OPERATING', -23.46, -0.23, -28.30, 2.55),
    ('SPEED', 0.87, 14.24, -28.30, 2.55),
    ('V', -23.46, -21.27, -32.59, 2.12),
    ('V', -16.61, -14.63, -32.69, 1.91),
    ('200', -6.79, -1.85, -32.69, 1.91),
    ('KIAS', -1.03, 5.72, -32.69, 1.91),
    ('LE', -21.27, -18.86, -32.98, 1.27),
    ('=', -18.31, -17.15, -32.98, 1.27),
    ('LO', -14.63, -12.00, -32.98, 1.27),
    ('MAX.', -27.92, -15.06, -38.17, 3.40),
    ('MANEUVERING', -12.14, 27.03, -38.17, 3.40),
    ('LOAD', -23.83, -9.51, -43.42, 3.40),
    ('FACTORS', -6.58, 18.56, -43.42, 3.40),
    ('FLAPS', -23.55, -14.17, -48.27, 1.91),
    ('UP', -12.53, -8.42, -48.27, 1.91),
    ('2.7', 0.19, 4.30, -48.27, 1.91),
    ('g', 5.13, 6.77, -48.27, 1.91),
    ('FLAPS', -23.55, -14.17, -51.55, 1.91),
    ('DOWN', -12.53, -3.16, -51.55, 1.91),
    ('2.0', 0.13, 4.25, -51.55, 1.91),
    ('g', 5.07, 6.71, -51.55, 1.91),
    ('001D113A1011200', -19.15, -4.98, -56.13, 1.06),
]
