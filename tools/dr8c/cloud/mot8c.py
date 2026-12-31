# r8c (2026-11-29, the author on the floor-slot sheet: "Yes"): TWO pivots.  The hinge arms (r7's fins) turn about r7's floor pin A0 = HP7
# (0.735, 1.695), the stairs hang on the arms' outer ends at a second pin J.  Poses: OPEN = r7 / main frame 100 (photo-matched, unchanged),
# stowed = MFIT (entrance pano fit, as r8).  J is fixed in the stairs and on a circle about A0, so |J_open - A0| = |J_stowed - A0|: J_open
# lies on the perpendicular bisector of A0 and D^-1 A0 (D = MFIT OPEN^-1, the stairs' open->stowed motion, -112.2 deg).  Picked on that line
# at the middle of the fin leg (x 1.045).  Both angles follow r7's profile (linear in it): arm SW_ARM, stairs SWING8; relative turn at J.
import numpy as np
from mot8 import ANG7, OPEN, MFIT, Ry, T, rot_about, pole, SWING8, SCALE
A0 = np.array([0.735, 1.695])
D = MFIT @ np.linalg.inv(OPEN)
def _xz(M, p): return (M @ np.array([p[0], 0.0, p[1], 1.0]))[[0, 2]]
_B = _xz(np.linalg.inv(D), A0); _mid = (A0 + _B) / 2; _d = _B - A0; _n = np.array([-_d[1], _d[0]]) / np.linalg.norm(_d)
def j_on_line(x):
    t = (x - _mid[0]) / _n[0]; return _mid + t * _n
J_X = 1.100
JO = j_on_line(J_X)                     # J, open pose (world x, z)
JS = _xz(D, JO)                          # J, stowed
def _ang(p): return np.arctan2(p[1] - A0[1], p[0] - A0[0])     # math angle in the x-z plane (CCW, z up)
# Blender R_y(a) turns x toward -z for a > 0, i.e. CW in the (x, z) plot -> R_y angle = -(math angle change)
_dm_ccw = (_ang(JS) - _ang(JO)) % (2 * np.pi)                # CCW sweep from open to stowed (closing = CCW, as r7)
SW_ARM = -_dm_ccw                                              # R_y angle at stowed (negative, like SWING8)
SCALE_A = SW_ARM / (ANG7[0] - ANG7[100])
R_ARM = float(np.linalg.norm(JO - A0))
def a_arm(t):
    f0 = int(np.floor(t)); f1 = min(f0 + 1, 100); w = t - f0
    return (ANG7[f0] * (1 - w) + ANG7[f1] * w - ANG7[100]) * SCALE_A
def a_st(t):
    f0 = int(np.floor(t)); f1 = min(f0 + 1, 100); w = t - f0
    return (ANG7[f0] * (1 - w) + ANG7[f1] * w - ANG7[100]) * SCALE
def ARM(t):
    """arm world transform at (fractional) frame t, relative to its OPEN pose"""
    return rot_about(A0, a_arm(t))
def J_at(t): return _xz(ARM(t), JO)
def M8c(t):
    """stairs matrix_world at (fractional) frame t"""
    j = J_at(t); return T(j[0], j[1]) @ Ry(a_st(t)) @ T(-JO[0], -JO[1]) @ OPEN
if __name__ == '__main__':
    print('J open', np.round(JO, 4), 'J stowed', np.round(JS, 4), 'arm r %.4f' % R_ARM)
    print('arm swing %.2f deg (R_y), stairs swing %.2f deg, relative %.2f deg' % (np.degrees(SW_ARM), np.degrees(SWING8), np.degrees(SW_ARM - SWING8)))
    print('|J_s - A0| - |J_o - A0| = %.2e' % (np.linalg.norm(JS - A0) - R_ARM))
    print('M8c(100) vs OPEN %.2e' % np.abs(M8c(100) - OPEN).max(), ' M8c(0) vs MFIT %.2e' % np.abs(M8c(0) - MFIT).max())
    print('J path z min %.4f' % min(J_at(t)[1] for t in np.arange(0, 100.01, 0.5)))
