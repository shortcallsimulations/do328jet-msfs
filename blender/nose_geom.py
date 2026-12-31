# DO328JET - NOSE DETAIL DATA (v9, 2026-10-05).  Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL, metres.
# Positions were measured by solving the camera of two near side-on photos against the model (side-window, windshield,
# door-window, cabin-window and NLG-hub landmarks, rms ~5 px ~ 3 cm) and ray-casting each feature onto FUS_Body:
#   LH = ACA N424 (airliners.net, Freight-Dawg)   RH = Great Lakes "Spirit of Midamerica" 328JET (Jarrod Wilkening)
# LH/RH pairs agree to 2-5 cm, so the pairs are made symmetric (mean of both sides).  Cross-checked on the head-on
# photos (front front front / more front), the 3/4 photos (D-BCAS, Delta Connection N423, United N452, Hainan) and the
# 328-100 close-ups (FO side, GPU door).  Identities come from the TMJs:
#   Ice&Rain Fig.25 (pitots 3HG/23HG/33HG, AOA 2WH/12WH, TAT 4FA), Fig.31 (wiper), Fig.39 (ice detector 6WE),
#   Structures 2.2.1 Fig.3 (radome STA 1500-2050/FR1, GFRP, bonded conductive strips, hinges + rotary hooks, opens
#   sideways), Lights Fig.43 (wing inspection lights 4LE/5LE), Navigation Fig.5 (standby static S3),
#   Intro "Designed for quick turns" (document hatch + ground power on the LH nose), Electrical 8 (DC ext. power plug).
# Anything marked EST/INF is an estimate or an inference - see doc/ref.md "Nose details (v9)".

RADOME_Y = 2.050          # FR1 (TMJ Structures): radome STA 1.500-2.050; photos ray-cast 2.05-2.07 on both sides
RADOME_GAP = 0.004        # seal line between radome and FR1 (radome ends 2.048, body starts 2.052)
RADOME_HINGE_INSET = 0.008  # vertical hinge line on the RH side (the author + MPA/SAR open-radome photo): at the outer skin line, 12 mm aft of the joint
RADOME_HINGE_DZ = (-0.10, 0.10)   # EST: two hinges about the widest point (Fig. 3 shows two close together; photo: mid-height)

# lightning-diverter strips: front-view (BL, WL) polylines from the forward end towards the joint (clipped at
# RADOME_Y-0.008).  Upper + mid measured on both side photos, lower from the head-on "more front" photo and Hainan.
STRIP_W = 0.015; STRIP_H = 0.0015; STRIP_BUTTON = 0.011   # width, height proud, end-button radius (EST)
STRIPS = {
    'upper': [(0.100, 1.897), (0.323, 2.292)],      # ~60 deg above horizontal in front view
    'mid':   [(0.106, 1.770), (0.545, 1.836)],      # ~8 deg ("DO NOT PAINT" stencil above it)
    'lower': [(0.092, 1.683), (0.183, 1.541)],      # ~57 deg below horizontal (head-on photo only) - EST
}
HOOK_HOLES = [(0.523, 2.011, 1.950), (0.473, 2.022, 1.721)]   # LH only: 2 rotary-hook push-button releases just ahead of the joint (the author)

# probes / sensors (base point on the skin)
PITOT_MAIN = (0.946, 3.154, 1.871)      # LH 3HG (+X) and RH 23HG (-X)   v0.66: was (0.935, 3.186, 1.833) - see below
PITOT_STBY = (1.081, 3.357, 2.242)      # LH only, 33HG (above/aft of 3HG)   v0.66: was (1.085, 3.401, 2.185)
PITOT_DIM = dict(plate=(0.085, 0.045), strut=0.085, chord=(0.034, 0.024), t=0.010, tube_d=0.016, tube_fwd=0.130, tube_aft=0.020)  # EST from photos
AOA = (1.065, 3.408, 2.498)             # 2WH (+X) / 12WH (-X)          v0.66: was (1.070, 3.450, 2.475)
AOA_DIM = dict(plate_r=0.032, hub_r=0.012, hub_h=0.010, span=0.075, root_c=0.045, tip_c=0.022, sweep=0.035, t=0.004)    # EST
TAT = (0.438, 2.802, None)              # 4FA, LH only, on the upper nose just below the LH windshield sill   v0.66: was (0.530, 2.681)
# v0.66 (2026-10-14, the author: 'You can go for it'): probes re-measured on the DenverAir close 3/4 photo (camera solved on the windshield
#   outline + side-window corners, 1.6 px rms) and the stripped-fuselage side photo (camera solved without the windows): base centres
#   averaged - AOA 3.395/2.514 + 3.421/2.482, standby pitot 3.346/2.257 + 3.367/2.227, main pitot 3.143/1.883 + 3.164/1.858 (the two
#   photos agree on the layout relative to the AOA vane within 0.5 cm); TAT from the 3/4 photo only (BL 0.438, STA 2.802, WL 2.654):
#   the post stands ~0.37 m ahead of the sill, not 0.6 m (D-BCAS / SUN-AIR / Cirrus photos: just under the windshield).  RH = mirror.
#   NB the real pitot bases are round plates with a black ring (DenverAir) - our plates are rounded rectangles (shape EST).
TAT_DIM = dict(plate_r=0.030, h=0.055, chord=0.032, t=0.012, head_d=0.026, head_fwd=0.058, head_aft=0.026)                # EST
ICE_DET = (-0.600, 2.372, 1.668)        # 6WE, RH only, just aft of the radome joint (Fig.39); photos show it under a red cover
ICE_DIM = dict(plate_r=0.026, h=0.035, chord=0.028, t=0.010, rod_d=0.0065, rod_l=0.025)                                 # EST
WING_INSP = (1.200, 4.709, 2.508)       # 4LE (+X) / 5LE (-X): lens in a flush frame  [measured L (1.2,4.703,2.497) R (1.2,4.715,2.519)]
WING_INSP_DIM = dict(frame=(0.125, 0.105), lens_r=0.037, lens_h=0.010)
STATIC_S3_L = (1.177, 6.102, 2.262)     # small flush port aft of the L1 door (Navigation Fig.5 standby static S3 position) - ID INF
PORT_R_LOW = (-1.032, 4.789, 1.888)     # RH only: round flush port (dark disc, light ring) - function not identified
PORT_DIM = dict(s3_r=0.016, low_r=0.034)

# wipers (Ice&Rain Fig.31; head-on photo: hub BL ~0.48, blade parked along the glass sill from ~0.48 to the outer corner)
WIPER_HUB = (0.480, 2.890)              # (BL, STA) of the splined-shaft hub on the nose skin, ~0.12 m below the glass sill
WIPER_BLADE_BL = (0.480, 0.770)         # blade from the arm bend to near the outer glass corner (~0.40 m)
WIPER_CLIP_BL = 0.630                   # arm tip / blade clip
WIPER_DIM = dict(hub_r=0.018, hub_h=0.030, boss_r=0.030, arm_w=0.016, arm_t=0.008, arm_off=0.030,
                 blade_up=0.030, blade_w=0.014, blade_h=0.014)

# doors
DOC_HATCH = dict(c=(1.092, 3.665, 2.630), r=0.090, gap=0.003)       # LH below the side window; opens INWARD (photos: black hole)
# v0.66: centre 3.627 / 2.552 -> 3.665 / 2.630 (build_docdoor2.py v0.66 header: five photos + two solved cameras)
# v0.59f (2026-10-11): centre STA 3.719 / WL 2.572 -> 3.627 / 2.552 from ref/Left Side.jpg through its solved camera (tools/side/cam_ls,
# 3.7 px rms) - the author: 'Hatch at STA 3.63'.  build_docdoor2.py rebuilds CUTN_DocHatch / FUS_DocHatch there (plate origin = bottom hinge).
DOC_NICHE = dict(w=0.26, h=0.30, d=0.12)   # arched niche behind it (TMJ Furnishing p25 photo) - size EST
EXT_PWR = dict(c=(1.045, 4.034, 1.886), w=0.320, h=0.160, r=0.022, gap=0.003)  # LH, below the "ACA" titles; hinged on the
                                                                     # BOTTOM edge, hangs open downward (GPU door / D-BCAS photos)
# cockpit window retainers + screws (TMJ Windows; photos): strip from 2 to 32 mm outside the glass edge, 0.6 mm proud,
# screw row at 18 mm, pitch 40 mm, head r 3.5 mm
RETAINER = dict(band=(0.002, 0.032), proud=0.0006, screw_off=0.018, pitch=0.040, screw_r=0.0035, screw_h=0.0010)
