import numpy as np, json, math
P0 = np.array([0.0, 3.167, 2.540]); t8 = math.radians(8.0)
UP = np.array([0.0, -math.sin(t8), math.cos(t8)]); NP = np.array([0.0, math.cos(t8), math.sin(t8)]); EX = np.array([1.0, 0, 0])
def rot(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    R0 = np.array([[-1, 0, 0], [0, 0, -1], [0, -1, 0]], float)
    Ry = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]); Rz = np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ R0
def projc(P, cam, pp):
    """cam = [Cx,Cy,Cz,a,b,c,f,k1,(k2)]"""
    P = np.atleast_2d(P); C = np.asarray(cam[:3]); R = rot(*cam[3:6]); f = cam[6]; k1 = cam[7]; k2 = cam[8] if len(cam) > 8 else 0.0
    q = (P-C) @ R.T; x = q[:, 0]/q[:, 2]; y = q[:, 1]/q[:, 2]; r2 = x*x+y*y; s = 1+k1*r2+k2*r2*r2
    return np.stack([pp[0]+f*x*s, pp[1]+f*y*s], 1)
CA = json.load(open('/tmp/claude-0/uhq/cam.json')); camA = np.array(CA['cam']); ppA = np.array([CA['W']/2, CA['H']/2])
def rect2A(col, row):
    """rect_panel.png pixel -> photo A pixel (rect: col0 = u 0.70, row0 = v 0.22, 2500 px/m, plane d=0)"""
    u = 0.70-col/2500.0; v = 0.22-row/2500.0
    return projc(P0+u*EX+v*UP, camA, ppA)[0]
