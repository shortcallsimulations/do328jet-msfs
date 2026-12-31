# DO328JET - FUSELAGE DETAIL PASS 2: data (2026-10-06).  exec()'d by build_fus2.py.  Frame X = BL (+ LH), Y = STA, Z = WL.
# SOURCES
#   [BADA] "Side Spoilers.jpg" (D-BADA, LH) camera tools/side/cam_bada.json (rms 3.5 px); picks ray-cast onto the evaluated skins
#          (tools/fus2/rays1.json, rays2.json).  [LS] "Left Side.jpg" (OE-LJR) camera tools/side/cam_ls.json (rms 2.6 px).
#   [S-F7] TMJ Structures Fig. 7 Fairings + text: front top fairing FR9-FR23 (6 sections), aft top fairing FR24-FR45 (7),
#          MLG fairing = sheet-metal bulge with composite access covers and removable fwd and aft transition fairings.
#   [AC21] TMJ Air Conditioning Fig. 21: each ECS pack (in the forward upper fuselage fairing) is cooled by ram air from a
#          "NACA flush air inlet".  Photos "front iso.jpg" (Hainan, LH), "pilot hole.jpg" (ACA, LH), "co pilot front.jpg" (RH):
#          a dark flush inlet on the side of the top fairing just ahead of the wing root.
#   Frame stations: Nose.png FR9 4.150 ... FR15 6.411, SRM FR16 6.806, FR19 7.991, FR23 9.535.
# Everything mirrored to the RH side without a RH measurement is marked INFERRED.

# ------------------------------------------------------------------ MLG / belly fairing joints (rings round the bulge)
# name: (STA, top WL on the side where the joint meets the fuselage, side of the joint that carries the fastener row)
FAIR_RINGS = {'J1': (7.880, 1.805, +1),    # front edge of the fwd transition fairing [BADA 7.895 top -> 7.853 under the belly]
              'J2': (8.255, 1.827, -1),    # fwd transition fairing / main bulge [BADA 8.246-8.263]
              'J_AFT': (13.400, 1.861, +1),  # main bulge / aft transition fairing [BADA rays 13.41 / 13.40]
              'END': (13.775, 1.849, -1)}  # aft end of the transition fairing on the fuselage [BADA 13.775 / 13.778]
RING_FAST_PITCH = 0.040; RING_FAST_OFF = 0.012
# composite access covers on the bulge (LH measured [BADA], RH mirrored - INFERRED); 'L'/'R' view (STA, WL)
FAIR_PANELS = {'P1': dict(kind='rrect', c=(9.2005, 1.531), w=0.289, h=0.421, r=0.030),   # 9.056-9.345 x 1.32-1.742
               'P2': dict(kind='rrect', c=(9.7750, 1.5875), w=0.450, h=0.565, r=0.030)}  # 9.55-10.00 x 1.305-1.870
#   the MPD lists battery/equipment bays in the forward MLG fairings (131-BL / 132-BR: "battery, landing light, external power
#   plug") - which cover is which is not documented
PANEL_FAST = dict(inset=0.014, pitch=0.040)

# ------------------------------------------------------------------ front top fairing (FR9-FR23)
TOP_RINGS = {'FR9': 4.150, 'FR13': 5.468, 'FR16': 6.806, 'FR19': 7.991}
#   FR13 / FR16 measured on [LS] at 5.42 / 6.77, FR19 on [BADA] at 7.99 -> frame stations used; FR9 = [S-F7] front end.
#   The S4/S5 and S5/S6 joints (between FR19 and the wing) and the two inset panels of [S-F7] are not resolved in any photo -
#   NOT modelled.
TOP_RING_ZMIN = 3.495
TOP_EDGE = dict(wl=3.505, y0=4.150, y1=8.300, pitch=0.035, off=0.012)
#   longitudinal joint with fastener row along the fairing's lower edge: [LS] WL 3.502-3.504, [BADA] 3.53 (4.5-6.6)

# ------------------------------------------------------------------ ECS ram-air inlets (NACA flush, both sides)
ECS_INLET = dict(tip=(8.054, 3.761), throat=8.200, half_w=0.045, depth=0.035, lip=0.010)
#   [BADA] dark inlet: tip (8.054, 3.761), throat 8.19 between WL 3.728-3.804 on the LH top-fairing side (just aft of the FR19
#   joint); RH mirrored ([co pilot front] shows the RH one).  Depth and the NACA planform ordinates are ESTIMATED.
NACA_ORD = [0.083, 0.158, 0.236, 0.312, 0.388, 0.466, 0.614, 0.766, 0.916, 0.988, 1.000]   # half-width / max, x/L = 0 .. 1
