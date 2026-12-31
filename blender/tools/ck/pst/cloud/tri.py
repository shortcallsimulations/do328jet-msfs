import sys, numpy as np; sys.path.insert(0, '/home/claude/do328/pst'); from rays import *
CAMS = {'uhq': cam_uhq(), 'lg': cam_lg(), 'blue': cam_wf('blue'), 'capt': cam_wf('capt'), 'tmj': cam_tmj()}
def tri(obs):
    """obs: list of (cam, u, v, mirror) -> LH point, per-ray miss distances"""
    A = np.zeros((3, 3)); b = np.zeros(3); R = []
    for cn, u, v, mir in obs:
        o, d = ray(CAMS[cn], u, v)
        if mir: o = o * [-1, 1, 1]; d = d * [-1, 1, 1]
        P = np.eye(3) - np.outer(d, d); A += P; b += P @ o; R.append((cn, o, d))
    X = np.linalg.solve(A, b)
    miss = [(cn, float(np.linalg.norm((np.eye(3) - np.outer(d, d)) @ (X - o)))) for cn, o, d in R]
    return X, miss
