import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns')
import bump as BP
from scipy.ndimage import gaussian_filter
Y, TH, X0, Z0, ZCr = BP.Y, BP.TH, BP.X0, BP.Z0, BP.ZCr
R0 = np.hypot(X0, Z0-ZCr[:, None])
GM = BP.glazing_mask()
def protect_mask():
    """nodes that must not move: glazing (windshield + land) and the side-window band (theta < theta_a(side window))"""
    M = GM.copy(); ka = BP.theta_a()
    for i in range(len(Y)):
        M[i, TH <= ka[i]+math.radians(0.5)] = True
    return M
PM = protect_mask()
def smooth_field(R1, s_th_deg=5.0, s_y=0.06, iters=3):
    dr = R1-R0; dr[PM] = 0
    dy = np.median(np.diff(Y)); dth = np.median(np.diff(TH))
    for _ in range(iters):
        dr = gaussian_filter(dr, sigma=(s_y/dy, math.radians(s_th_deg)/dth), mode='nearest'); dr[PM] = 0
    dr = np.maximum(dr, 0); dr[:, 0] = 0; dr[:, -1] = 0
    return R0+dr
def to_xz(R):
    X = R*np.sin(TH)[None, :]; Z = ZCr[:, None]+R*np.cos(TH)[None, :]; X[:, 0] = 0; X[:, -1] = 0; return X, Z
