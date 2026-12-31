import numpy as np, json, math
def load(tag, W, H):
    src = open('cam_bada.py').read().split('best = None')[0]
    g = {}; exec(src, g); p = np.array(json.load(open('cam_%s.json' % tag)))
    def ray(u, v):
        C = p[0:3]; F, Rr, U = g['R_from'](p[3:6]); f = p[6]; cx, cy = W/2+p[7], H/2+p[8]
        d = F+(u-cx)/f*Rr-(v-cy)/f*U; return C, d/np.linalg.norm(d)
    def onx(u, v, x0=0.0):
        C, d = ray(u, v); t = (x0-C[0])/d[0]; return C+t*d
    def proj(X):
        C = p[0:3]; F, Rr, U = g['R_from'](p[3:6]); f = p[6]; cx, cy = W/2+p[7], H/2+p[8]
        d = np.asarray(X)-C; z = d@F; return np.array([cx+f*(d@Rr)/z, cy-f*(d@U)/z])
    return onx, proj, ray
