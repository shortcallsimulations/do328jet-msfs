# DO328JET - WING PASS (v12, 2026-10-06): data.  exec()'d by build_wing2.py.  Frame X = BL (+ LH), Y = STA, Z = WL.
# SOURCES
#   [GR]   "gear retracting.jpg" (1919x1091, head-on from below, both wings).  Along the TE the image x is linear in BL: flap-end
#          step 6.822, In canoe 1.64, tip light 10.488 fit to 1.4 %, the wicks 9.232 / 9.834 read 9.17 / 9.81 (~88 px/m).
#   [BGAL] "gear almost retracted.jpg" (D-BGAL from below RH; camera tools/gar/cam_gar.json, rms 5.4 px on the fuselage).
#   [F14]  TMJ Fuel Fig. 14 inset photo: LE underside with a black door carrying a "PRESSURE FUELING" placard, two screw heads near
#          its aft edge and a bare-metal strip along that edge.
#   [S523] TMJ Structures 5.2.3: "The fourth leading edge part RH (rib 12 - rib 18) has a door at the lower side to gain access to
#          the pressure refueling connection."   TMJ Fuel 5: REFUEL/DEFUEL panel on the RH wing leading edge.
#   [FC]   TMJ Flight Controls 2.3.1.8-10: aileron control horn "attached to the underside of the aileron" (drive bellcrank between
#          R19 and R20, Fig. 5); RH servo tab linked "to the structure of the wing trailing edge at approximately station Y 6880
#          (just outboard of rib 18)"; LH trim/servo tab: actuator in the wing TE, reduction lever in the aileron LE.

# ------------------------------------------------------------------ aileron underside fairings (both wings)
#   [GR] two small fairings hang below the TE just outboard of the flap end on both wings: RH 6.89 / 7.41, LH 6.91 / 7.53;
#   [BGAL] shows the same pair (RH).  Matched to [FC]: tab linkage at Y 6880 and the aileron horn near the R19-R20 bellcrank.
#   Size: [GR] ~0.07-0.09 m wide, ~0.08 m deep (scaled on the canoes); length ~half a canoe ([BGAL]) - ESTIMATED.
#   Split like the canoes: fixed front part on the wing TE lower panel + aft part on the aileron (child, rotates with it).
AIL_FAIRINGS = [("TabLink", 6.90, 0.070, 0.075), ("Horn", 7.47, 0.070, 0.080)]   # (name, BL, max width, max depth)
AIL_FAIR_X = (10.76, 11.13)      # nose / tail STA (ESTIMATED)
AIL_FAIR_SPLIT = 0.03            # fixed part runs this far aft of the hinge STA, aft part starts this far ahead of it
AIL_FAIR_INSET = 0.002           # aft part narrower (no coplanar faces in motion)

# ------------------------------------------------------------------ RH pressure-refuel access door
#   Span: [BGAL] (solved camera) a panel outline in the black LE band of the RH wing only (LH band uniform) at image x 344-365
#   = BL 6.45-6.78, ending at the rib-18 boot joint (6.794; its bright joint strip shows on both wings exactly where the camera
#   puts BL 6.8) - i.e. the outboard end of LE part 4 ([S523]).
#   [RF1]/[RF2] the author's USAF C-146A refuelling photos (2026-10-06), door OPEN with the D-1 nozzle connected:
#     * the door hangs straight down from its FORWARD edge (spanwise hinge along the LE side; its outer face, which IS the dark
#       navy "PRESSURE FUELING" placard - text upright when hanging, ground symbol on the outboard side - faces forward)
#       -> hinge forward edge CONFIRMED, open ~85-90 deg (hanging vertical);
#     * the bare-metal band wrapped round the LE right at the door's outboard end is the rib-18 boot-joint strip (confirms BL);
#     * 2 wing-head quarter-turn fasteners near the FREE (aft) edge, inset ~15 % from each side, ~70 % of the door height
#       from the hinge;
#     * door ~1.1-1.4 : 1 (width : height, foreshortened) and ~0.33-0.41 m wide scaled on the nozzle's red dust cap
#       -> modelled 0.33 wide (BL 6.43-6.76) x ~0.22 m along the surface (2 %-11.2 % chord, the black band) - ESTIMATED;
#     * the refuel adapter is seen just inboard of the hanging door -> adapter in the inboard part of the pocket (INFERRED).
#   The bare strip "along the aft edge" read on the TMJ Fig. 14 inset is not seen on the close photos -> not modelled.
REFUEL_DOOR = dict(bl0=6.43, bl1=6.76, u0=0.020, u1=0.112, gap=0.003, t=0.003, proud=0.0022, open_deg=88.0)
REFUEL_RECESS = dict(depth=0.085, margin=0.004)          # pocket behind the door (ESTIMATED)
REFUEL_FASTENERS = [(0.15, 0.70), (0.83, 0.70)]          # (fraction of the door span from its INBOARD end, fraction from the hinge)
REFUEL_COUPLING = dict(b=0.30, u=0.50, ring_d=0.090, cap_d=0.070, len=0.050)   # pressure refuel adapter facing out of the pocket
#   (TMJ Fuel Fig. 14 inset: adapter on the front spar, coupling facing down; [RF1]/[RF2]: inboard part of the pocket) - INFERRED
