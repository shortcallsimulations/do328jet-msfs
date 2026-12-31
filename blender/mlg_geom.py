# DO328JET - main landing gear geometry (LH gear, +BL; the RH gear is the mirror image)
# Sources: TMJ Landing Gear Fig. 3-7 (component photos), Fig. 13 (doors), Fig. 19/26 (installation drawings),
#   FCOM Landing Gear p1-2 (assembly + door drawings), photos "landing gear", "landing gaer closer up",
#   "gear almost retracted", "gear retracting".
# Architecture: trailing-arm gear retracting INBOARD (90 deg about a fore-aft pivot axis); twin 25.75x6.75-14 tyres
#   on a common axle at the end of the trailing arm; inverted shock absorber (chrome rod up) between the leg and the
#   trailing arm; folding side strut with spring-loaded over-centre downlock; MLG actuator pulls to retract; the
#   outboard tyre of each leg stays exposed in the fairing bottom when retracted (TMJ 1.1.1).
# Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL, metres.  Default pose = gear DOWN, static (on ground).
import math
from mathutils import Vector, Matrix

V = Vector
# ---- pivot (leg top beam, fore-aft axis) and retraction
PIV = V((1.32, 0.0, 1.565))          # (x, -, z) of the pivot axis (z set so the retracted outboard tyre face is flush
                                     #   with the keel, WL 0.99, with the 0.38 m wheel spacing)
PIV_Y0, PIV_Y1 = 10.06, 11.08        # bearing centres at the bay's forward / aft bulkheads (beam spans the bay)
RETRACT_DEG = 90.0                   # LH gear: +90 deg about +Y (bottom swings inboard and up)
# ---- trailing arm / axle (static, compressed)
T_PIV = V((1.62, 10.33, 0.95))       # trailing-arm swivel (lateral axis) at the bottom of the leg
AXLE = V((1.62, 10.73, 0.85))        # axle centre (between the twin wheels) - static ground position
TA_DROP_AIR = 18.0                   # extra arm rotation (deg, nose-down) from static to fully extended in the air
WHEEL_SP = 0.38                      # twin wheel centre spacing (official front view 0.38; aft photo ~0.36-0.43)
TIRE_OD, TIRE_W, BEAD_D = 0.654, 0.171, 0.3556
# ---- leg body (centre line pivot -> knee -> swivel)
LEG_P0 = V((1.32, 10.36, 1.565))     # leg root on the beam (A-frame apex region)
LEG_P1 = V((1.36, 10.36, 1.38))      # leg drops steeply first (clears the open lower door)
LEG_K = V((1.48, 10.35, 1.22))       # knee
ARM_FWD_Y, ARM_AFT_Y = 10.12, 10.92  # A-frame arms meet the beam here
# ---- attachments
SHOCK_TOP = V((1.58, 10.565, 1.36))  # shock upper eye (lug on the leg's aft face); shock near-vertical (aft photo)
SHOCK_ARM = 0.23                     # shock lower eye: distance from T_PIV along the arm
J_SS = V((1.542, 10.24, 1.10))       # side strut lower end (leg front, jacking adapter)
U_SS = V((0.82, 10.05, 1.50))        # side strut upper hinge, forward lug (hinge axis along Y)
U_SS2 = V((0.82, 10.27, 1.50))       # side strut upper hinge, aft lug (upper brace is an A-frame - photo)
Q_ACT = V((1.32, 10.70, 1.41))       # MLG actuator rod end: lug below the pivot
F_ACT = V((0.95, 10.97, 1.55))       # MLG actuator cylinder anchor (bay structure)
# ---- bay / opening
BAY_Y0, BAY_Y1 = 10.02, 11.12        # opening = bay length (side view, Line drawing / photos)
KEEL_EDGE = None                     # inboard edge of the opening = retracted outboard tyre centre (set below)
ROOF_Z = 1.575                       # flat bay roof (well box intrudes under the cabin floor, WL 1.76)
Z_TOP_EDGE = 1.78                    # opening top edge on the fairing side (near the fairing top line)
Z_SPLIT = 1.46                       # upper / lower door split = common hinge line (clamshell: upper door
                                     #   swings up about it, lower door swings outboard into the 'fender' pose)
DOOR_GAP = 0.004
# ---- doors (TMJ Fig. 13): lower door on a pivoted 'main door bracket' (pivot PD inside the bay, 0.16 m below the
#   leg pivot), middle door (piano hinges to the lower and upper doors), upper door (piano hinge to the fuselage at the
#   top edge of the opening). Closed they form the fairing skin; open: lower door = outboard 'fender', middle door
#   upright, upper door folded up over it.  Arc split from Fig. 13: lower 50 %, middle 34 %, upper 16 %.
DOOR_F_LOWER, DOOR_F_UPPER = 0.50, 0.16
PD = V((PIV.x-0.02, 0.0, PIV.z-0.16))
DOOR_CHORD_DEG = -30.0               # open lower door chord slope (outboard end down), Fig. 13
# ---- retracted outboard tyre (exposed through the lower door notch) - filled in below
def rot_y(deg):
    return Matrix.Rotation(math.radians(deg), 4, 'Y')
def about(axis_pt, M):
    """matrix M applied about a point"""
    return Matrix.Translation(axis_pt) @ M @ Matrix.Translation(-axis_pt)
def piv_pt(y=10.57):
    return V((PIV.x, y, PIV.z))
M_RETRACT = about(piv_pt(), rot_y(RETRACT_DEG))
L_TA = (AXLE-T_PIV).length
def ta_point(d, ang_extra=0.0, up=0.0):
    """point on the trailing arm d metres from the swivel (static pose + ang_extra deg nose-down), plus 'up' offset"""
    a0 = math.atan2(AXLE.z-T_PIV.z, AXLE.y-T_PIV.y)-math.radians(ang_extra)
    nrm = V((0, -math.sin(a0), math.cos(a0)))
    return T_PIV+V((0, d*math.cos(a0), d*math.sin(a0)))+nrm*up
AXLE_AIR = ta_point(L_TA, TA_DROP_AIR)
WHEEL_OUT = AXLE+V((WHEEL_SP/2, 0, 0)); WHEEL_IN = AXLE-V((WHEEL_SP/2, 0, 0))
_wo_air = AXLE_AIR+V((WHEEL_SP/2, 0, 0))
TIRE_RET = M_RETRACT @ _wo_air                   # retracted outboard tyre centre (axle vertical)
NOTCH_C = V((TIRE_RET.x, TIRE_RET.y, 0.0)); NOTCH_R = TIRE_OD/2+0.018
CYL_R = TIRE_OD/2+0.035                          # bay pocket for the retracted tyres
KEEL_EDGE = TIRE_RET.x                           # notch for the exposed tyre is then an exact semicircle
