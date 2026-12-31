import cv2, json, numpy as np
def cam(fn):
    d = json.load(open(fn)); p = d['p']; R, _ = cv2.Rodrigues(np.array(p[:3])); t = np.array(p[3:6]); f = p[6]; W, H = d['W'], d['H']
    C = -R.T @ t
    def ray(u, v):
        dc = np.array([(u-W/2)/f, (v-H/2)/f, 1.0]); dw = R.T @ dc; return C, dw/np.linalg.norm(dw)
    def proj(P):
        q = R @ np.array(P) + t; return np.array([f*q[0]/q[2]+W/2, f*q[1]/q[2]+H/2])
    return C, ray, proj
def edge_top(img, x, y0, y1, thr):
    col = img[y0:y1, x].astype(float).mean(1) if img.ndim == 3 else img[y0:y1, x].astype(float)
    # first row (from top) where brightness drops below thr; sub-pixel by linear interp
    for i in range(1, len(col)):
        if col[i] < thr <= col[i-1]:
            return y0+i-1+(col[i-1]-thr)/(col[i-1]-col[i])
    return None
def at_plane(ray, u, v, x0=0.0):
    o, w = ray(u, v); s = (x0-o[0])/w[0]; P = o+s*w; return P
