# DO328JET - nose landing gear: geometry + kinematics (shared by build_nlg.py and nlg_pose.py)
# Sources (measured, see the project doc "Nose landing gear"):
#   FCOM Landing Gear p3 - NLG assembly side view (scale from the 0.495 m tyre: 586 px/m): trunnion, rake, drag strut
#     pintle / universal joint / leg connection, actuator, downlock strut + springs, steering actuator, torque links,
#     uplock roller, towing + jacking adapters, WOW switch, steering manifold.
#   TMJ Landing Gear Fig. 15 / 16 - true-scale side elevations of the bay (1.80 m long, trunnion 0.40 m ahead of the aft
#     wall = Fr 8, roof outline, rear / front door outlines, hinge positions, split lever, input rod, shear rod,
#     rear-door actuating rod) and the retracted gear (wheel centre 0.93 m ahead / 0.27 m above the trunnion, 98 deg).
#   TMJ Fig. 8/9/14 (front + aft photos: Y-yoke leg, taxi lights, ribbed tyres, steering housing, torque links),
#     Fig. 10 (drag strut, downlock), Fig. 17 (split lever), Fig. 23 (tow fitting), Fig. 25 (between Fr 7/8),
#     Fig. 38/39 (wheel: split hub, 8 tie bolts), Fig. 68 (rack-and-pinion steering actuator).
#   Side-view profile drawing (static wheel STA 3.24-3.26 / WL 0.816, open rear doors STA 2.96-3.77), photos
#     (co-pilot front, head-on, turning, boarding: 2 lamps each side, open rear doors splayed ~10 deg).
# Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL, metres.  Default pose = gear DOWN, static on the ground.
import math
from mathutils import Vector, Matrix
V = Vector

# =====================================================================================================
# fuselage lower skin (outer mould line) = FUS_Body sections at their loft stations (build_fus v7), lower branch
# =====================================================================================================
_SKIN = [
    (1.9005, [(0.0000, 1.5428), (0.0224, 1.5432), (0.0446, 1.5444), (0.0666, 1.5465), (0.0884, 1.5493), (0.1098, 1.5529), (0.1309, 1.5572), (0.1516, 1.5622), (0.1718, 1.5680), (0.1915, 1.5744), (0.2108, 1.5815), (0.2294, 1.5893), (0.2475, 1.5976), (0.2649, 1.6065), (0.2816, 1.6160), (0.2977, 1.6259), (0.3130, 1.6364), (0.3276, 1.6473), (0.3414, 1.6586), (0.3545, 1.6704), (0.3668, 1.6825), (0.3782, 1.6949), (0.3888, 1.7076), (0.3986, 1.7206), (0.4076, 1.7338), (0.4157, 1.7473), (0.4230, 1.7609), (0.4294, 1.7747), (0.4350, 1.7885), (0.4398, 1.8025), (0.4437, 1.8165), (0.4468, 1.8305), (0.4491, 1.8445), (0.4506, 1.8585), (0.4512, 1.8725)]),
    (1.9700, [(0.0000, 1.5250), (0.0248, 1.5254), (0.0495, 1.5268), (0.0739, 1.5290), (0.0980, 1.5321), (0.1218, 1.5360), (0.1452, 1.5408), (0.1681, 1.5463), (0.1905, 1.5527), (0.2124, 1.5597), (0.2338, 1.5675), (0.2544, 1.5760), (0.2745, 1.5852), (0.2938, 1.5949), (0.3123, 1.6053), (0.3301, 1.6162), (0.3472, 1.6277), (0.3633, 1.6397), (0.3787, 1.6522), (0.3932, 1.6650), (0.4068, 1.6783), (0.4195, 1.6919), (0.4313, 1.7059), (0.4421, 1.7202), (0.4521, 1.7347), (0.4611, 1.7494), (0.4692, 1.7644), (0.4763, 1.7795), (0.4825, 1.7947), (0.4878, 1.8100), (0.4921, 1.8254), (0.4955, 1.8408), (0.4981, 1.8561), (0.4997, 1.8715), (0.5005, 1.8868)]),
    (2.0400, [(0.0000, 1.5082), (0.0271, 1.5087), (0.0541, 1.5102), (0.0807, 1.5126), (0.1071, 1.5159), (0.1331, 1.5202), (0.1586, 1.5254), (0.1837, 1.5314), (0.2082, 1.5383), (0.2322, 1.5459), (0.2554, 1.5544), (0.2780, 1.5636), (0.2999, 1.5735), (0.3210, 1.5841), (0.3413, 1.5954), (0.3608, 1.6073), (0.3794, 1.6198), (0.3971, 1.6328), (0.4138, 1.6463), (0.4296, 1.6603), (0.4445, 1.6747), (0.4584, 1.6895), (0.4713, 1.7046), (0.4832, 1.7201), (0.4940, 1.7359), (0.5039, 1.7519)]),
    (2.1100, [(0.0000, 1.4925), (0.0293, 1.4930), (0.0584, 1.4946), (0.0872, 1.4972), (0.1157, 1.5008), (0.1437, 1.5054), (0.1713, 1.5109), (0.1984, 1.5174), (0.2249, 1.5248), (0.2507, 1.5330), (0.2759, 1.5421), (0.3003, 1.5520), (0.3239, 1.5627), (0.3467, 1.5742), (0.3686, 1.5863), (0.3896, 1.5991), (0.4097, 1.6125), (0.4288, 1.6265), (0.4469, 1.6410), (0.4640, 1.6560), (0.4800, 1.6716), (0.4950, 1.6875), (0.5090, 1.7038)]),
    (2.1800, [(0.0000, 1.4777), (0.0313, 1.4782), (0.0625, 1.4799), (0.0933, 1.4827), (0.1238, 1.4866), (0.1538, 1.4914), (0.1834, 1.4974), (0.2123, 1.5043), (0.2407, 1.5122), (0.2683, 1.5210), (0.2952, 1.5308), (0.3214, 1.5413), (0.3466, 1.5528), (0.3710, 1.5650), (0.3945, 1.5779), (0.4170, 1.5916), (0.4384, 1.6059), (0.4589, 1.6208), (0.4783, 1.6364), (0.4965, 1.6524), (0.5137, 1.6690)]),
    (2.2500, [(0.0000, 1.4638), (0.0333, 1.4644), (0.0663, 1.4662), (0.0991, 1.4691), (0.1314, 1.4732), (0.1633, 1.4784), (0.1947, 1.4847), (0.2255, 1.4921), (0.2556, 1.5005), (0.2849, 1.5098), (0.3135, 1.5201), (0.3412, 1.5314), (0.3681, 1.5435), (0.3940, 1.5564), (0.4189, 1.5702), (0.4428, 1.5847), (0.4656, 1.5999), (0.4873, 1.6158), (0.5079, 1.6323)]),
    (2.3200, [(0.0000, 1.4508), (0.0351, 1.4515), (0.0700, 1.4533), (0.1045, 1.4565), (0.1387, 1.4608), (0.1723, 1.4663), (0.2054, 1.4729), (0.2379, 1.4807), (0.2696, 1.4895), (0.3006, 1.4994), (0.3307, 1.5103), (0.3600, 1.5222), (0.3883, 1.5350), (0.4156, 1.5486), (0.4419, 1.5631), (0.4671, 1.5784), (0.4912, 1.5945), (0.5141, 1.6112)]),
    (2.3900, [(0.0000, 1.4387), (0.0369, 1.4394), (0.0735, 1.4413), (0.1097, 1.4446), (0.1455, 1.4492), (0.1809, 1.4549), (0.2156, 1.4619), (0.2496, 1.4701), (0.2830, 1.4794), (0.3155, 1.4898), (0.3471, 1.5012), (0.3778, 1.5137), (0.4076, 1.5271), (0.4362, 1.5415), (0.4638, 1.5568), (0.4903, 1.5728), (0.5155, 1.5897)]),
    (2.4600, [(0.0000, 1.4274), (0.0385, 1.4281), (0.0767, 1.4302), (0.1146, 1.4336), (0.1521, 1.4384), (0.1890, 1.4444), (0.2253, 1.4517), (0.2609, 1.4603), (0.2957, 1.4700), (0.3296, 1.4809), (0.3627, 1.4929), (0.3948, 1.5059), (0.4259, 1.5200), (0.4558, 1.5351), (0.4847, 1.5510), (0.5123, 1.5679)]),
    (2.5300, [(0.0000, 1.4169), (0.0401, 1.4176), (0.0799, 1.4198), (0.1193, 1.4233), (0.1583, 1.4283), (0.1967, 1.4346), (0.2345, 1.4422), (0.2715, 1.4512), (0.3077, 1.4613), (0.3431, 1.4727), (0.3775, 1.4852), (0.4109, 1.4988), (0.4432, 1.5135), (0.4744, 1.5292), (0.5044, 1.5459)]),
    (2.6000, [(0.0000, 1.4071), (0.0416, 1.4078), (0.0829, 1.4101), (0.1238, 1.4138), (0.1642, 1.4189), (0.2040, 1.4255), (0.2432, 1.4334), (0.2816, 1.4427), (0.3192, 1.4533), (0.3559, 1.4651), (0.3916, 1.4781), (0.4262, 1.4923), (0.4598, 1.5075), (0.4921, 1.5238), (0.5232, 1.5412)]),
    (2.6700, [(0.0000, 1.3980), (0.0430, 1.3988), (0.0857, 1.4011), (0.1280, 1.4050), (0.1699, 1.4103), (0.2111, 1.4171), (0.2516, 1.4254), (0.2914, 1.4350), (0.3303, 1.4460), (0.3682, 1.4583), (0.4051, 1.4718), (0.4410, 1.4866), (0.4757, 1.5025), (0.5091, 1.5194)]),
    (2.7400, [(0.0000, 1.3895), (0.0444, 1.3904), (0.0885, 1.3928), (0.1321, 1.3968), (0.1753, 1.4025), (0.2178, 1.4096), (0.2596, 1.4182), (0.3007, 1.4283), (0.3408, 1.4398), (0.3800, 1.4526), (0.4181, 1.4668), (0.4551, 1.4822), (0.4909, 1.4988), (0.5254, 1.5166)]),
    (2.8100, [(0.0000, 1.3817), (0.0457, 1.3826), (0.0911, 1.3851), (0.1360, 1.3894), (0.1804, 1.3952), (0.2242, 1.4027), (0.2672, 1.4117), (0.3095, 1.4222), (0.3508, 1.4342), (0.3911, 1.4476), (0.4303, 1.4624), (0.4684, 1.4785), (0.5052, 1.4958)]),
    (2.8800, [(0.0000, 1.3745), (0.0469, 1.3754), (0.0935, 1.3781), (0.1396, 1.3825), (0.1852, 1.3886), (0.2301, 1.3963), (0.2743, 1.4057), (0.3176, 1.4167), (0.3600, 1.4292), (0.4014, 1.4431), (0.4417, 1.4585), (0.4807, 1.4753), (0.5185, 1.4933)]),
    (2.9500, [(0.0000, 1.3678), (0.0480, 1.3688), (0.0957, 1.3715), (0.1430, 1.3761), (0.1897, 1.3824), (0.2357, 1.3905), (0.2810, 1.4003), (0.3253, 1.4117), (0.3688, 1.4246), (0.4112, 1.4392), (0.4524, 1.4552), (0.4924, 1.4726), (0.5312, 1.4914)]),
    (3.0200, [(0.0000, 1.3617), (0.0491, 1.3626), (0.0979, 1.3655), (0.1462, 1.3703), (0.1940, 1.3768), (0.2410, 1.3852), (0.2873, 1.3953), (0.3327, 1.4072), (0.3771, 1.4206), (0.4204, 1.4357), (0.4626, 1.4523), (0.5035, 1.4704)]),
    (3.0900, [(0.0000, 1.3560), (0.0501, 1.3570), (0.0999, 1.3600), (0.1493, 1.3649), (0.1980, 1.3717), (0.2460, 1.3804), (0.2933, 1.3909), (0.3396, 1.4031), (0.3850, 1.4171), (0.4292, 1.4327), (0.4723, 1.4499), (0.5140, 1.4687)]),
    (3.1600, [(0.0000, 1.3508), (0.0511, 1.3518), (0.1018, 1.3549), (0.1521, 1.3600), (0.2018, 1.3671), (0.2507, 1.3760), (0.2989, 1.3869), (0.3461, 1.3996), (0.3923, 1.4140), (0.4374, 1.4302), (0.4813, 1.4480), (0.5239, 1.4674)]),
    (3.2300, [(0.0000, 1.3461), (0.0520, 1.3471), (0.1036, 1.3503), (0.1548, 1.3556), (0.2053, 1.3628), (0.2551, 1.3721), (0.3041, 1.3833), (0.3522, 1.3964), (0.3992, 1.4113), (0.4450, 1.4280), (0.4897, 1.4464), (0.5330, 1.4664)]),
    (3.3000, [(0.0000, 1.3417), (0.0528, 1.3428), (0.1053, 1.3461), (0.1573, 1.3515), (0.2087, 1.3590), (0.2593, 1.3685), (0.3091, 1.3801), (0.3579, 1.3935), (0.4057, 1.4089), (0.4523, 1.4261), (0.4977, 1.4450), (0.5417, 1.4656)]),
    (3.3700, [(0.0000, 1.3377), (0.0537, 1.3389), (0.1069, 1.3422), (0.1597, 1.3478), (0.2119, 1.3555), (0.2633, 1.3653), (0.3138, 1.3771), (0.3634, 1.3909), (0.4119, 1.4067), (0.4592, 1.4243), (0.5053, 1.4437)]),
    (3.4400, [(0.0000, 1.3341), (0.0544, 1.3353), (0.1085, 1.3387), (0.1620, 1.3444), (0.2149, 1.3523), (0.2670, 1.3623), (0.3183, 1.3744), (0.3686, 1.3885), (0.4178, 1.4047), (0.4658, 1.4227), (0.5125, 1.4425)]),
    (3.5100, [(0.0000, 1.3309), (0.0551, 1.3320), (0.1098, 1.3356), (0.1641, 1.3413), (0.2176, 1.3494), (0.2704, 1.3596), (0.3224, 1.3719), (0.3733, 1.3864), (0.4231, 1.4028), (0.4718, 1.4212), (0.5191, 1.4414)]),
    (3.5800, [(0.0000, 1.3279), (0.0557, 1.3291), (0.1111, 1.3327), (0.1659, 1.3386), (0.2201, 1.3467), (0.2735, 1.3571), (0.3260, 1.3697), (0.3775, 1.3844), (0.4279, 1.4011), (0.4771, 1.4198), (0.5250, 1.4404)]),
    (3.6500, [(0.0000, 1.3252), (0.0563, 1.3264), (0.1122, 1.3301), (0.1676, 1.3360), (0.2223, 1.3443), (0.2762, 1.3549), (0.3293, 1.3677), (0.3813, 1.3826), (0.4322, 1.3995), (0.4819, 1.4185), (0.5302, 1.4395)]),
    (3.7200, [(0.0000, 1.3228), (0.0568, 1.3240), (0.1133, 1.3277), (0.1692, 1.3338), (0.2244, 1.3422), (0.2789, 1.3529), (0.3324, 1.3658), (0.3850, 1.3809), (0.4363, 1.3981), (0.4865, 1.4174), (0.5353, 1.4386)]),
    (3.7900, [(0.0000, 1.3206), (0.0573, 1.3219), (0.1143, 1.3256), (0.1707, 1.3317), (0.2264, 1.3402), (0.2814, 1.3511), (0.3354, 1.3642), (0.3884, 1.3795), (0.4402, 1.3969), (0.4908, 1.4164), (0.5400, 1.4379)]),
    (3.8600, [(0.0000, 1.3186), (0.0578, 1.3199), (0.1152, 1.3236), (0.1720, 1.3298), (0.2282, 1.3385), (0.2836, 1.3494), (0.3380, 1.3627), (0.3914, 1.3781), (0.4437, 1.3958), (0.4947, 1.4155), (0.5443, 1.4372)]),
    (3.9300, [(0.0000, 1.3168), (0.0582, 1.3181), (0.1159, 1.3219), (0.1732, 1.3282), (0.2297, 1.3369), (0.2854, 1.3479), (0.3403, 1.3613), (0.3940, 1.3770), (0.4466, 1.3948), (0.4979, 1.4147), (0.5479, 1.4367)]),
]
_SY = [s[0] for s in _SKIN]
def _sec_z(pts, x):
    x = abs(x)
    for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
        if x <= x1:
            t = (x-x0)/(x1-x0) if x1 > x0 else 0.0
            return z0+t*(z1-z0)
    (x0, z0), (x1, z1) = pts[-2], pts[-1]
    return z1+(x-x1)*(z1-z0)/(x1-x0)
def skin_z(x, y):
    """WL of the outer skin at (BL x, STA y) - same piecewise-linear loft as FUS_Body"""
    if y <= _SY[0]: return _sec_z(_SKIN[0][1], x)
    for k in range(len(_SY)-1):
        if y <= _SY[k+1]:
            t = (y-_SY[k])/(_SY[k+1]-_SY[k])
            return (1-t)*_sec_z(_SKIN[k][1], x)+t*_sec_z(_SKIN[k+1][1], x)
    return _sec_z(_SKIN[-1][1], x)
def skin_n(x, y, h=0.004):
    """outward unit normal of the lower skin (points down / outboard)"""
    dzx = (skin_z(x+h, y)-skin_z(x-h, y))/(2*h); dzy = (skin_z(x, y+h)-skin_z(x, y-h))/(2*h)
    return V((dzx, dzy, -1.0)).normalized()
def skin_pt(x, y, off=0.0):
    """point on the outer skin, moved 'off' along the outward normal (negative = into the fuselage)"""
    return V((x, y, skin_z(x, y)))+skin_n(x, y)*off
SKIN_T = 0.020                         # FUS_Body 'Skin' solidify (inward)

# =====================================================================================================
# bay (TMJ Fig. 15/16 bay outline; head-on photos for the width)
# =====================================================================================================
BAY_Y0, BAY_Y1 = 2.055, 3.785          # opening / bay; aft wall = Fr 8 (STA 3785)
# v9 (2026-10-05): opening now starts just aft of FR1 / the radome joint (TMJ Structures: radome STA 1500-2050/FR1, photos
# ray-cast 2.05-2.07); it was 2.000 (read off LG Fig. 15/16), which put the bay 5 cm into the radome.  The front-door
# hinge axis below keeps its original end points so the door linkage solution is unchanged.
_FD_AX_Y0 = 2.000+0.003
OPEN_HW = 0.300                        # opening half width (door hinge lines ~0.60 m apart in the head-on photos)
WALL_X = 0.335                         # side wall inner face: 35 mm skin sill inside the opening edge
ROOF = [(2.000, 2.140), (2.448, 2.289), (2.900, 2.083), (3.785, 2.096)]   # (STA, WL) roof line, Fig. 15/16
def roof_z(y):
    for (y0, z0), (y1, z1) in zip(ROOF[:-1], ROOF[1:]):
        if y <= y1: return z0+(z1-z0)*(y-y0)/(y1-y0)
    return ROOF[-1][1]
FRAMES = [2.050, 2.271, 2.492, 2.770, 2.965, 3.230, 3.4915, 3.785]       # Nose.png fuselage frames 1-8
DOOR_SPLIT = 3.025                     # front / rear door joint (Fig. 16)
DOOR_GAP = 0.003
DOOR_T = 0.020
FD_Y0, FD_Y1 = BAY_Y0+DOOR_GAP, DOOR_SPLIT-DOOR_GAP/2
RD_Y0, RD_Y1 = DOOR_SPLIT+DOOR_GAP/2, BAY_Y1-DOOR_GAP
HINGE_DX, HINGE_DZ = 0.012, 0.030      # door hinge axes: just outboard of / above the opening edge (inside the sill)
def hinge_pt(y): return V((OPEN_HW+HINGE_DX, y, skin_z(OPEN_HW, y)+HINGE_DZ))
FD_AX = (hinge_pt(FD_Y1), hinge_pt(_FD_AX_Y0))    # (aft point, fwd point): axis direction points forward (v8 axis kept)
RD_AX = (hinge_pt(RD_Y1), hinge_pt(RD_Y0))
FD_HINGES = [2.100, 2.840]             # front door swan-neck hinges (Fig. 15/16)
RD_HINGES = [3.150, 3.650]             # rear door hinges
RD_OPEN_DEG = 100.0                    # rear doors hang open on the ground (photos: ~10 deg splay)
def about_axis(ax, deg):
    """4x4 rotation by deg about the line ax = (p0, p1) (right hand about p0->p1)"""
    p0, p1 = ax; d = (p1-p0).normalized()
    return Matrix.Translation(p0) @ Matrix.Rotation(math.radians(deg), 4, d) @ Matrix.Translation(-p0)

# =====================================================================================================
# leg (FCOM p3; Fig. 15 retracted; profile drawing for the static wheel)
# =====================================================================================================
T = V((0.0, 3.383, 1.620))             # trunnion (lateral pivot axis) - 0.40 m ahead of Fr 8, 0.25 m above the keel
RAKE = math.radians(8.5)               # strut axis rake, bottom forward (FCOM p3); the axis passes through T
U_D = V((0.0, -math.sin(RAKE), -math.cos(RAKE)))  # down the strut
N_AFT = V((0.0, math.cos(RAKE), -math.sin(RAKE))) # perpendicular, aft
def sp(s, aft=0.0, x=0.0): return T+U_D*s+N_AFT*aft+V((x, 0.0, 0.0))
S_AXLE = 0.8415                        # static (on the ground): axle STA 3.259 / WL 0.788 - tyre 20 mm deflected on the
                                       #   drawings' ground plane WL 0.56 (the MLG tyres sit on the same plane)
S_AXLE_AIR = 0.937                     # fully extended (FCOM p3 / Fig. 15): 95 mm of stroke used on the ground
AXLE = sp(S_AXLE)
S_CYL_TOP, S_GLAND = -0.100, 0.490     # upper housing (cylinder) top / gland nut
R_CYL, R_PIST = 0.062, 0.046
RETRACT_DEG = 98.0                     # forward; Fig. 15: leg 16 deg above horizontal when stowed
WHEEL_DX = 0.155                       # twin wheel half spacing (head-on photos ~0.31 m)
TYRE_OD, TYRE_W, RIM_D = 0.4953, 0.1715, 0.2032   # 19.5 x 6.75-8
def leg_M(th):
    """leg rigid motion for retraction angle th (deg, 0 = down)"""
    return Matrix.Translation(T) @ Matrix.Rotation(math.radians(-th), 4, 'X') @ Matrix.Translation(-T)
def rel(ds, dw, x=0.0): return T+V((x, ds, dw))

# ---- drag strut (FCOM p3 + Fig. 10 + Fig. 14 front photo): upper section = large forged Y-frame between two pintle
#      pins on the bay side walls, converging to the universal joint; lower section to the leg front.  Straight when
#      down; folds upward and stows along the leg (TMJ 2.3.2).
P_DS = rel(-0.533, 0.311)              # pintle axis (STA 2.850, WL 1.931)
C_DS = rel(-0.124, -0.283)             # drag strut connection to the leg (STA 3.259, WL 1.337)
L_DSU = 0.508                          # upper section (FCOM 0.518; 10 mm shorter so it can stow at 98 deg)
L_DSL = (C_DS-P_DS).length-L_DSU       # lower section (~0.213)
K_DS = P_DS+(C_DS-P_DS).normalized()*L_DSU        # universal joint (knee)
PINTLE_X = 0.300                       # pintle pins into the side-wall fittings
# ---- downlock strut (Fig. 10): lower arm on the universal-joint extension, upper arm on the leg; 2 springs
E_DL = K_DS+V((0.0, 0.025, 0.030))     # lower arm pin on the U-joint extension
D_DL = rel(-0.094, 0.007)              # upper arm connection to the leg
L_DL1 = 0.105                          # lower arm
L_DL2 = (E_DL-D_DL).length-L_DL1+0.0005
J_DL = E_DL+(D_DL-E_DL).normalized()*L_DL1+V((0.0, 0.0, 0.0004))  # elbow (just over centre)
# ---- NLG actuator (FCOM p3): cylinder eye on the drag strut upper section near the pintle, rod end on the leg lever
#      above the pivot; extends to retract (TMJ 2.3.2).  Offset to the left (front photo, Fig. 14).
ACT_X = 0.180
# ---- downlock release actuator (Fig. 10 items 8/9): leg lug -> lug on the downlock upper arm (offset to the RH side)
DLR_X = -0.070
Q9_DLR = rel(-0.035, -0.125, DLR_X)
Q8_DLR = J_DL+(D_DL-J_DL)*0.45+V((DLR_X, 0.0, 0.022))
U_DS = (K_DS-P_DS).normalized(); N_DS = V((1.0, 0.0, 0.0)).cross(U_DS).normalized()   # drag-strut frame plane
A1_ACT = P_DS+U_DS*0.135+N_DS*0.045+V((ACT_X, 0.0, 0.0))     # lug on the LH arm of the drag strut upper frame (Fig. 14)
A2_ACT = rel(-0.024, 0.118, ACT_X)
# ---- other leg points
UPLOCK_ROLLER = sp(0.495, aft=-0.100)  # front of the leg body bottom (FCOM p3)
TOW_P = AXLE+V((0.0, -0.105, 0.012))   # towing adapter fork end (ahead of the axle housing)

# =====================================================================================================
# kinematics helpers (2D in the YZ plane for the centre-plane linkages)
# =====================================================================================================
def _circ2(A, B, ra, rb, ref):
    """intersection of circles (centre A radius ra, centre B radius rb) in the plane x = A.x; branch nearest ref"""
    d = B-A; d = V((0.0, d.y, d.z)); D = d.length; a = (ra*ra-rb*rb+D*D)/(2*D); h = math.sqrt(max(ra*ra-a*a, 0.0))
    e = d/D; n = V((0.0, -e.z, e.y)); c1 = A+e*a+n*h; c2 = A+e*a-n*h
    c1.x = A.x; c2.x = A.x
    return c1 if (c1-ref).length <= (c2-ref).length else c2
def _ang_yz(v): return math.atan2(v.z, v.y)
def rotx_about(c, deg):
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Translation(-c)
def _solve1(f, a, b, n=60):
    """root of f in [a, b] by scan + bisection (first sign change)"""
    xs = [a+(b-a)*k/n for k in range(n+1)]; fs = [f(x) for x in xs]
    for k in range(n):
        if fs[k] == 0: return xs[k]
        if fs[k]*fs[k+1] < 0:
            lo, hi, flo = xs[k], xs[k+1], fs[k]
            for _ in range(50):
                mid = 0.5*(lo+hi); fm = f(mid)
                if flo*fm <= 0: hi = mid
                else: lo, flo = mid, fm
            return 0.5*(lo+hi)
    return xs[min(range(n+1), key=lambda k: abs(fs[k]))]

# =====================================================================================================
# door linkages (TMJ 2.3.4, Fig. 15/16): rear door = direct actuating rod from the leg; front door = split lever
# (bellcrank on the bay side wall, toggle at ~half travel), input rod from the leg, shear rod to the door fitting
# =====================================================================================================
# ---- rear door actuating rod: leg lug R1 -> door fitting R2 (fitting 70 mm tall on the door's inner face)
RR_LEG = rel(-0.020, -0.100, 0.200)
RR_DOOR = skin_pt(0.240, 3.330, -(DOOR_T+0.070))            # door closed
L_RROD = ((leg_M(RETRACT_DEG) @ RR_LEG)-RR_DOOR).length       # closed exactly when the gear is up
# ---- front door split lever (one per side wall; LH listed)
F1_IN = rel(-0.135, -0.068, 0.250)    # input rod on the leg (yoke, near the trunnion; Fig. 16)
SL_X = 0.300                           # split lever plane (on the side wall)
_af = math.atan2(-0.068, -0.135); _am = _af-math.radians(RETRACT_DEG/2)
_b = V((0.0, math.cos(_am), math.sin(_am)))                   # toggle direction (crank / input rod collinear)
_r1 = math.hypot(0.135, 0.068); _d0 = 0.425
_Lyz = math.sqrt(_d0*_d0+_r1*_r1-2*_d0*_r1*math.cos(math.radians(RETRACT_DEG/2)))
L_IN = math.sqrt(_Lyz**2+(SL_X-F1_IN.x)**2)
B1_IN = T+_b*_d0; B1_IN.x = SL_X                             # input crank pin, door closed (Fig. 16: STA 2.990 WL 1.782)
_B1M = T+_b*(_r1+_Lyz); _B1M.x = SL_X                        # input crank pin at the dead point (door fully open)
R_INC = 0.070                                                # input crank radius
_mid = (B1_IN+_B1M)*0.5; _e = (_B1M-B1_IN).normalized(); _n = V((0.0, -_e.z, _e.y))
Q_SL = _mid+_n*math.sqrt(R_INC**2-((_B1M-B1_IN).length/2)**2); Q_SL.x = SL_X   # bellcrank pivot (Fig. 16: STA 2.947 WL 1.729)
PSI_MAX = math.degrees(_ang_yz(_B1M-Q_SL)-_ang_yz(B1_IN-Q_SL))
B2_OUT = rel(-0.602, 0.241, SL_X)                            # output crank pin (Fig. 16: STA 2.781 WL 1.861)
FD_OPEN_MAX = 95.0                                           # front door angle at the dead point
_G_X, _G_Y = 0.270, 2.768                                    # door actuating fitting (Fig. 16)
def _g_err(h):
    G0 = skin_pt(_G_X, _G_Y, -(DOOR_T+h)); L0 = (B2_OUT-G0).length
    return ((rotx_about(Q_SL, PSI_MAX) @ B2_OUT)-(about_axis(FD_AX, FD_OPEN_MAX) @ G0)).length-L0
G_FIT = skin_pt(_G_X, _G_Y, -(DOOR_T+_solve1(_g_err, 0.06, 0.24)))
L_SHEAR = (B2_OUT-G_FIT).length

# =====================================================================================================
# pose solver.  th = retraction angle (deg, 0 = down & locked, RETRACT_DEG = up & locked)
#               comp = shock strut compression (1 = static on the ground, 0 = fully extended in the air)
# returns world-space 4x4 'delta' matrices (posed = delta @ rest) for every moving part, LH side (+X);
# RH parts are the mirror image: delta_R = S @ delta_L @ S, S = diag(-1, 1, 1).
# =====================================================================================================
def aim(a0, b0, a, b):
    """rigid motion taking segment a0->b0 onto a->b (rotation about the axis normal to both directions)"""
    u0 = (b0-a0).normalized(); u1 = (b-a).normalized(); c = max(-1.0, min(1.0, u0.dot(u1)))
    ax = u0.cross(u1)
    if ax.length < 1e-10: R = Matrix.Identity(4)
    else: R = Matrix.Rotation(math.acos(c), 4, ax.normalized())
    return Matrix.Translation(a) @ R @ Matrix.Translation(-a0)
def aim_scale(a0, b0, a, b):
    """as aim() plus a stretch along the segment (springs): returns (matrix, scale factor)"""
    return aim(a0, b0, a, b), (b-a).length/(b0-a0).length
_STATE = {}
def solve_pose(th, comp=1.0, steer=0.0):
    th = max(0.0, min(RETRACT_DEG, th))
    M = leg_M(th); out = {'leg': M}
    Rs = Matrix.Translation(T) @ Matrix.Rotation(math.radians(-steer), 4, U_D) @ Matrix.Translation(-T)   # + = nose wheel left
    out['collar'] = M @ Rs
    ds = (1.0-comp)*(S_AXLE_AIR-S_AXLE)                        # piston extension below the static position
    out['piston'] = M @ Rs @ Matrix.Translation(U_D*ds)
    # torque links (scissor between the collar lug and the axle-housing lug, knee aft)
    TU = sp(0.515, aft=0.072); TL0 = AXLE+(-U_D)*0.082+N_AFT*0.054; TL = TL0+U_D*ds
    TK0 = _circ2(TU, TL0, 0.184, 0.184, TU+N_AFT*0.3); TK = _circ2(TU, TL, 0.184, 0.184, TU+N_AFT*0.3)
    out['tl_upper'] = M @ Rs @ rotx_about(TU, math.degrees(_ang_yz(TK-TU)-_ang_yz(TK0-TU)))
    out['tl_lower'] = M @ Rs @ (Matrix.Translation(TL) @ Matrix.Rotation(_ang_yz(TK-TL)-_ang_yz(TK0-TL0), 4, 'X') @ Matrix.Translation(-TL0))
    # drag strut
    C = M @ C_DS
    K = _circ2(P_DS, C, L_DSU, L_DSL, _STATE.get('K', K_DS+V((0.0, -0.01, 0.02))))
    if th < 1e-6: K = K_DS.copy()
    _STATE['K'] = K
    phu = math.degrees(_ang_yz(K-P_DS)-_ang_yz(K_DS-P_DS))
    out['ds_upper'] = rotx_about(P_DS, phu)
    out['ds_lower'] = Matrix.Translation(K) @ Matrix.Rotation(_ang_yz(C-K)-_ang_yz(C_DS-K_DS), 4, 'X') @ Matrix.Translation(-K_DS)
    # downlock strut
    E = out['ds_lower'] @ E_DL; D = M @ D_DL
    J = _circ2(E, D, L_DL1, L_DL2, _STATE.get('J', J_DL+V((0.0, -0.01, 0.03))))
    if th < 1e-6: J = J_DL.copy()
    _STATE['J'] = J
    out['dl_lower'] = Matrix.Translation(E) @ Matrix.Rotation(_ang_yz(J-E)-_ang_yz(J_DL-E_DL), 4, 'X') @ Matrix.Translation(-E_DL)
    out['dl_upper'] = Matrix.Translation(D) @ Matrix.Rotation(_ang_yz(J-D)-_ang_yz(J_DL-D_DL), 4, 'X') @ Matrix.Translation(-D_DL)
    # actuator (cylinder rides on the drag strut upper section, rod on the leg lever)
    a1 = out['ds_upper'] @ A1_ACT; a2 = M @ A2_ACT
    out['act_cyl'] = aim(A1_ACT, A2_ACT, a1, a2); out['act_rod'] = aim(A2_ACT, A1_ACT, a2, a1)
    out['act_len'] = (a2-a1).length
    # downlock springs: upper-arm lug -> leg lug at the drag strut connection
    out['spring'] = aim_scale(SPR_A0, SPR_B0, out['dl_upper'] @ SPR_A0, M @ SPR_B0)
    q9 = M @ Q9_DLR; q8 = out['dl_upper'] @ Q8_DLR
    out['dlr_cyl'] = aim(Q9_DLR, Q8_DLR, q9, q8); out['dlr_rod'] = aim(Q8_DLR, Q9_DLR, q8, q9)
    # rear door
    r1 = M @ RR_LEG
    if th >= RETRACT_DEG-1e-6: phr = 0.0
    else:
        f = lambda p: (r1-(about_axis(RD_AX, p) @ RR_DOOR)).length-L_RROD
        phr = _solve1(f, -2.0, 120.0, n=61)
    out['rd_deg'] = phr
    out['rear_door'] = about_axis(RD_AX, phr)
    out['rd_rod'] = aim(RR_LEG, RR_OPEN, r1, out['rear_door'] @ RR_DOOR)
    # front door: input rod -> bellcrank -> shear rod -> door
    F = M @ F1_IN; Lp = math.sqrt(max(L_IN**2-(SL_X-F.x)**2, 1e-9))
    B1 = _circ2(Q_SL, V((SL_X, F.y, F.z)), R_INC, Lp, _STATE.get('B1', B1_IN))
    if th < 1e-6 or th >= RETRACT_DEG-1e-6: B1 = B1_IN.copy()
    _STATE['B1'] = B1
    psi = math.degrees(_ang_yz(B1-Q_SL)-_ang_yz(B1_IN-Q_SL)); psi = (psi+180.0) % 360.0-180.0
    out['bellcrank'] = rotx_about(Q_SL, psi); out['psi'] = psi
    out['in_rod'] = aim(F1_IN, B1_IN, F, B1)
    b2 = out['bellcrank'] @ B2_OUT
    if abs(psi) < 1e-6: phf = 0.0
    else:
        g = lambda p: (b2-(about_axis(FD_AX, p) @ G_FIT)).length-L_SHEAR
        phf = _solve1(g, 0.0, 130.0, n=65)
    out['fd_deg'] = phf
    out['front_door'] = about_axis(FD_AX, phf)
    out['shear_rod'] = aim(B2_OUT, G_FIT, b2, out['front_door'] @ G_FIT)
    return out
def reset_state(): _STATE.clear()
def solve_marched(th, comp=1.0, steer=0.0, step=2.0):
    """solve_pose marching from 0 so every folding linkage stays on its branch"""
    reset_state(); n = max(1, int(abs(th)/step)+1); o = None
    for k in range(0, n+1): o = solve_pose(th*k/n, comp, steer)
    return o
SMIR = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
def mirror_M(Mx): return SMIR @ Mx @ SMIR
RD_OPEN_DEG = None
SPR_A0 = J_DL+V((0.0, 0.010, -0.022)); SPR_B0 = C_DS+V((0.0, 0.030, 0.018))   # downlock spring end pins (springs at BL +/-0.088)
RR_OPEN = RR_DOOR
reset_state(); RD_OPEN_DEG = solve_pose(0.0)['rd_deg']; reset_state()
RR_OPEN = about_axis(RD_AX, RD_OPEN_DEG) @ RR_DOOR           # rear-door fitting with the door open (gear down)
