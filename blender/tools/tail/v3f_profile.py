# DO328JET v0.70 - dorsal fin v3f top line from the Taos photos (numbers only; the photos are reference material, not in the repo).
# Navy dorsal top edge per image column -> ray from the solved camera (solve_taos_rh.py / solve_taos_lh.py: cabin + tail points + radial
# k1, photos undistorted with cv2.undistort first) -> intersection with the centre plane BL 0 (measure_top.py).  The two cameras agree
# within 1-2 cm; v3f = PCHIP through their mean (3-point smoothed), chamfer z = 0.7750728 y + c fitted to the N192TS silhouette along
# the white LE strip (18.2-19.0).  Writes v3f_profile.json (CH_C, corner, top-line table) -> tail_dorsal_v3.py _TAB_F / CH_C.
import json, numpy as np
from scipy.interpolate import PchipInterpolator
m = 0.7750728
ch = [(18.21, 4.568), (18.33, 4.684), (18.44, 4.742), (18.56, 4.829), (18.79, 5.032), (18.91, 5.119), (19.03, 5.206)]   # N192TS silhouette
c = float(np.mean([z - m*y for y, z in ch]))
y_le0, z_le0 = 18.4684, 4.4575; s_le = (7.187-4.458)/(20.592-18.468)
ky = (c - z_le0 + s_le*y_le0)/(s_le - m); kz = m*ky + c
n = {13.0: 3.884, 13.25: 3.874, 13.53: 3.881, 13.81: 3.888, 14.09: 3.891, 14.38: 3.893, 14.66: 3.928, 14.95: 3.958, 15.23: 3.990, 15.52: 4.021,
     15.80: 4.060, 16.09: 4.080, 16.38: 4.120, 16.67: 4.155, 16.96: 4.213, 17.25: 4.275, 17.54: 4.350, 17.83: 4.425, 18.12: 4.483}   # N192TS RH
e = {12.67: 3.884, 13.02: 3.890, 13.37: 3.893, 13.72: 3.899, 14.07: 3.899, 14.42: 3.908, 14.76: 3.937, 15.11: 3.977, 15.46: 4.014, 15.81: 4.055,
     16.15: 4.092, 16.50: 4.131, 16.84: 4.185, 17.19: 4.251, 17.54: 4.334, 17.88: 4.422}                                            # N192T LH
def ip(t, s): k = sorted(t); return np.interp(s, k, [t[x] for x in k])
S = np.arange(13.0, 17.86, 0.1); mean = np.array([(ip(n, s)+ip(e, s))/2 for s in S])
sm = mean.copy(); sm[1:-1] = (mean[:-2]+2*mean[1:-1]+mean[2:])/4
knots = [(12.05, 3.8525), (12.3, 3.869), (12.5, 3.878), (12.7, 3.883)] + [(round(s, 2), round(float(z), 4)) for s, z in zip(S, sm)]
out = []; zp = -1
for y, z in knots:
    z = max(z, zp+0.0002); out.append((y, z)); zp = z
P = PchipInterpolator([p[0] for p in out], [p[1] for p in out])
tab = [(float(y), round(float(P(y)), 4)) for y in np.round(np.arange(12.05, 17.851, 0.05), 3)]
json.dump({'CH_C': c, 'KINK': [ky, kz], 'tab': tab}, open('v3f_profile.json', 'w'))
print('CH_C %.5f  corner %.4f / %.4f' % (c, ky, kz))
