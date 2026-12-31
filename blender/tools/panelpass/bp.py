import numpy as np, json, math
from ucam import P0, EX, UP, NP
cb = json.load(open('/mnt/user-data/uploads/DO328 Jet/Model/scripts/tools/uhq/camB_half.json'))
R = np.array(cb['R']); C = np.array(cb['C']); f = cb['f']*2; pp = np.array(cb['pp'])*2
def ray(px):
    q = np.array([(px[0]-pp[0])/f, (px[1]-pp[1])/f, 1.0]); d = R.T @ q; return d/np.linalg.norm(d)
def on_plane(px, P, N):
    d = ray(px); t = (P-C) @ N/(d @ N); return C+t*d
def panel(px, dd=0.0):
    p = on_plane(px, P0+dd*NP, NP); r = p-P0; return p, (r @ EX, r @ UP)
# glareshield face plane: through (y 3.270, z 2.752) leaning back: y = 3.270 - 0.269 (z - 2.752)
GN = np.array([0, 1.0, 0.269]); GN /= np.linalg.norm(GN); GP = np.array([0, 3.270, 2.752])
def gface(px): return on_plane(px, GP, GN)
def proj(X):
    q = R @ (np.asarray(X)-C); return pp+f*q[:2]/q[2]
