import json, numpy as np
S = json.load(open('/home/claude/do328/ns/nose_surface.json'))
Y = np.array(S['Y']); TH = np.array(S['TH']); X = np.array(S['X']); Z = np.array(S['Z'])
def grid(side=1, X_=None, Z_=None):
    X_ = X if X_ is None else X_; Z_ = Z if Z_ is None else Z_
    P = np.stack([side*X_, np.repeat(Y[:, None], X_.shape[1], 1), Z_], -1)      # (NI, NK, 3)
    return P
def normals(P):
    dy = np.gradient(P, axis=0); dk = np.gradient(P, axis=1)
    n = np.cross(dk, dy)                                     # orientation fixed below (outward = away from the section centre)
    c = P.copy(); c[..., 0] = 0; c[..., 2] = P[..., 2].mean(1, keepdims=True)
    out = P-c; s = np.sign((n*out).sum(-1, keepdims=True)); n = n*s
    return n/np.linalg.norm(n, axis=-1, keepdims=True)
def silhouette(cam, side=1, X_=None, Z_=None, ymax=5.6):
    """tangent points of the nose surface for a camera: list of (P, n) where n.(P-C) changes sign along each ring"""
    P = grid(side, X_, Z_); N = normals(P); C = cam.p[:3]
    s = ((P-C)*N).sum(-1)
    pts = []
    for i in range(P.shape[0]):
        if Y[i] > ymax: continue
        for k in range(P.shape[1]-1):
            if s[i, k]*s[i, k+1] < 0:
                t = s[i, k]/(s[i, k]-s[i, k+1]); pts.append((P[i, k]*(1-t)+P[i, k+1]*t, N[i, k]*(1-t)+N[i, k+1]*t, i, k+t))
    return pts
