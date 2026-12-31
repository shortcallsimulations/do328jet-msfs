import numpy as np, json, math
import sys; sys.path.insert(0, '/home/claude/do328/photosolve/wide')
from camlib import rot
MP = {}; exec(open('/home/claude/do328/mainpanel_geom.py').read(), MP)
t8 = math.radians(8); P0 = np.array([0.0, 3.167, 2.540]); EX = np.array([1.0, 0, 0]); UP = np.array([0, -math.sin(t8), math.cos(t8)]); NP = np.array([0, math.cos(t8), math.sin(t8)])
def pt(u, v, d=0.0): return P0+u*EX+v*UP+d*NP
W, H = 5820, 3825; pp = np.array([W/2, H/2])
X = np.array(json.load(open('/mnt/user-data/uploads/DO328 Jet/Model/scripts/tools/uhq/camA4.json'))['x']); cam = X[:8]
def proj(P, cam=cam):
    P = np.atleast_2d(P); C = cam[:3]; R = rot(*cam[3:6]); f = cam[6]; k1 = cam[7]
    q = (P-C) @ R.T; x = q[:, 0]/q[:, 2]; y = q[:, 1]/q[:, 2]; s = 1+k1*(x*x+y*y)
    return np.stack([pp[0]+f*x*s, pp[1]+f*y*s], 1)
