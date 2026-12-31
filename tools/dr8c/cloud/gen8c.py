# Main door r8c geometry generator (cloud).  TWO pivots: hinge arms (r7's fins) on r7's floor pin A0 (0.735, 1.695), stairs pinned to the
# arms' outer ends at J (open (1.100, 1.653)).  Poses: open = r7 / main (photo), stowed = pano fit (as r8).  Writes r8c_parts.json for
# r8c_build.py.  Re-uses from r8_parts.json (same stowed pose): trimmed side plates, door housing depth, straight folded rails.
#   python3 gen8c.py <out.json>
import sys, json, numpy as np
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
import shapely
from mot8 import OPEN, MFIT, SWING8, ANG7
from mot8c import A0, JO, JS, SW_ARM, M8c, ARM, a_arm, R_ARM
from arm8c import arm_poly, lug_poly, LUGY, YARM, HOLE, top8c
from gen7_ref import prism_xz, cyl, boxm
OUT = sys.argv[1]
P8 = json.load(open('r8_parts.json'))
R = {'tag': 'door r8c 2026-11-29', 'notes': {}, 'A0': A0.tolist(), 'J_open': np.round(JO, 6).tolist(), 'J_stowed': np.round(JS, 6).tolist(),
     'arm_swing_deg': float(np.degrees(SW_ARM)), 'stairs_swing_deg': float(np.degrees(SWING8)), 'arm_r': R_ARM}
R['open_M'] = np.round(OPEN, 7).tolist(); R['stowed_M'] = np.round(M8c(0), 7).tolist()
R['notes']['stowed_vs_fit_mm'] = np.round((M8c(0)[:3, 3] - MFIT[:3, 3]) * 1000, 2).tolist()
# 0. stairs + arm motion (per frame)
R['stairs_frames'] = []
for f in range(101):
    M = M8c(f); R['stairs_frames'].append({'loc': np.round(M[:3, 3], 7).tolist(), 'ry': float(np.arctan2(M[0, 2], M[0, 0]))})
R['arm_origin'] = [float(A0[0]), 5.48, float(A0[1])]
R['arm_frames'] = [float(a_arm(f)) for f in range(101)]
# 1. arm (arm-local = OPEN world - origin): two plates in r7's fin planes
O_ = np.array(R['arm_origin'])
def loc(g): return {'v': np.round(np.asarray(g['v']) - O_, 7).tolist(), 'f': g['f']}
ap = arm_poly()
R['arm_plates'] = [loc(prism_xz(ap, y0, y1)) for (y0, y1) in YARM]
R['notes']['arm'] = {'area_cm2': round(ap.area * 1e4, 1), 'bounds_open': np.round(ap.bounds, 4).tolist(), 'top_edge': [(r, round(float(a), 2)) for r, a in top8c()]}
# 2. stairs lugs (clevis plates either side of each arm) + J pin heads, OPEN world (r8c_build maps them to stairs-local)
lp = lug_poly()
R['lugs'] = [prism_xz(lp, y0, y1) for pair in LUGY for (y0, y1) in pair]
R['jpins'] = []
for (inner, outer), side in zip(((LUGY[0][1], LUGY[0][0]), (LUGY[1][0], LUGY[1][1])), ('fwd', 'aft')):
    # fwd: outer plate at lower y (face y0, normal -y), inner plate face y1 (+y); aft: inner plate face y0 (-y), outer face y1 (+y)
    if side == 'fwd': faces = [(outer[0], -1), (inner[1], +1)]
    else: faces = [(inner[0], -1), (outer[1], +1)]
    for yf, s in faces:
        R['jpins'].append(cyl((JO[0], yf, JO[1]), (0, s, 0), 0.0085, 0.0, 0.0035, 16))
        R['jpins'].append(cyl((JO[0], yf, JO[1]), (0, s, 0), 0.0045, 0.003, 0.0070, 6))
R['notes']['lug'] = {'area_cm2': round(lp.area * 1e4, 1), 'bounds_open': np.round(lp.bounds, 4).tolist(), 'hole': list(HOLE), 'planes': LUGY}
# 3. re-used from r8 (stowed pose identical): side plates, housing, straight rails
R['sideplates'] = P8['sideplates']; R['item'] = P8['item']; R['rails_straight'] = P8['rails_straight']
# 4. gas strut: same wall bracket U, stud on the aft ARM now (turns with the arm), body 0.35 / rod 0.37 (r7 0.34 / 0.36)
U = np.array([0.960, 5.790, 2.300]); A3 = np.array([0.920, 5.730, 1.780, 1.0]); LB = 0.35; LR = 0.37
frames = []; Ls = []
for f in range(101):
    A = (ARM(f) @ A3)[:3]
    d = A - U; L = np.linalg.norm(d); z = -d / L
    x = np.cross([0, 1.0, 0], z); x /= np.linalg.norm(x); y = np.cross(z, x)
    frames.append({'A': np.round(A, 6).tolist(), 'R': np.round(np.c_[x, y, z], 7).tolist()}); Ls.append(L)
R['strut'] = {'U': U.tolist(), 'LB': LB, 'LR': LR, 'frames': frames, 'stud_open': A3[:3].tolist(),
              'body': [cyl((0, 0, 0), (0, 0, -1), 0.0085, 0.0, 0.030, 12, (1, 0, 0)), cyl((0, 0, 0), (0, 0, -1), 0.0125, 0.025, LB, 20, (1, 0, 0)),
                       cyl((0, 0, 0), (0, 1, 0), 0.0075, -0.0075, 0.0075, 12, (1, 0, 0))],
              'rod': [cyl((0, 0, 0), (0, 0, 1), 0.0085, 0.0, 0.032, 12, (1, 0, 0)), cyl((0, 0, 0), (0, 0, 1), 0.0060, 0.028, LR, 12, (1, 0, 0)),
                      cyl((0, 0, 0), (0, 1, 0), 0.0075, -0.0075, 0.0075, 12, (1, 0, 0))]}
R['notes']['strut'] = {'L_min': round(min(Ls), 4), 'L_max': round(max(Ls), 4), 'rod_overlap_min': round(LR - (max(Ls) - LB), 4),
                       'rod_exposed_min': round(min(Ls) - LB, 4), 'rod_end_from_bracket_min': round(min(Ls) - LR, 4)}
# 5. entry floor plate (CAB_EntryFloor): the 1.707 entry floor from the cockpit partition to the bulkhead line, sill to the RH step,
#    minus the FA seat unit and the cockpit-door sill, with holes where the arms go through the floor.  1.5 mm thick; aluminium edge
#    strip across the aisle trough at its aft edge (carpet starts there, as the pano's threshold strip).
Z0 = 1.707; ZT = 1.7085
reg = unary_union([box(-0.327, 4.9875, -0.02, 5.365),         # RH pocket in front of the cockpit door
                   box(-0.02, 4.9875, 0.025, 5.365),           # over the RH track groove (bridged)
                   box(0.025, 4.9875, 0.79, 5.993)])           # aisle trough + LH entry to the cabin door sill (x 0.79) / bulkhead line
reg = reg.difference(box(0.193, 4.98, 0.534, 5.137))          # FA seat unit
reg = reg.difference(box(-0.33, 4.95, 0.196, 5.036))          # cockpit-door sill
SLOTX = (0.692, 0.777); SLOTY = [(5.234, 5.263), (5.697, 5.725)]
holes = unary_union([box(SLOTX[0], ya, SLOTX[1], yb) for ya, yb in SLOTY])
plate = shapely.set_precision(reg.difference(holes), 1e-6)
def prism_xy(pg, z0, z1):
    from gen7_ref import tri_poly
    pts, tris, rings = tri_poly(pg); n = len(pts)
    V = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    F = [[a, c, b] for a, b, c in tris] + [[a + n, b + n, c + n] for a, b, c in tris]
    for s, m in rings:
        for i in range(m):
            a = s + i; b = s + (i + 1) % m; F.append([a, b, b + n, a + n])
    return {'v': np.round(V, 6).tolist(), 'f': F}
R['entry_plate'] = prism_xy(plate, Z0, ZT)
R['entry_strip'] = boxm((0.2775, 5.9805, 1.7085), 0.2525, 0.0125, 0.0015)       # x 0.025-0.530, y 5.968-5.993, z 1.707-1.710
R['notes']['entry'] = {'area_m2': round(plate.area, 3), 'bounds': np.round(plate.bounds, 4).tolist(), 'holes': [list(SLOTX), SLOTY], 'z': [Z0, ZT],
                       'valid': plate.is_valid, 'type': plate.geom_type}
json.dump(R, open(OUT, 'w'))
print(json.dumps(R['notes'], indent=1))
