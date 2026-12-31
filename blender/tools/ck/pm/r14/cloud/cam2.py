# UHQ camera with k1,k2 (distortion from the plumb-line fit), pose / f / pp refit to the current camera on the centre region
import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam, axes
from scipy.optimize import least_squares
p0 = np.array([-0.0271762433, 4.30856011, 2.93684135, 3.12009388, -0.241151434, -0.00252402446, 2361.97971, 0.0, 0.0, -0.0661736784])
W, H = 5820, 3825
def proj2(p, k, X):
    C = p[0:3]; F, R, U = axes(*p[3:6]); f = p[6]; d = X-C; z = d@F; xn = (d@R)/z; yn = -(d@U)/z
    r2 = xn*xn+yn*yn; s = 1+k[0]*r2+k[1]*r2*r2
    return np.stack([W/2+p[7]+f*xn*s, H/2+p[8]+f*yn*s], 1)
def ray2(p, k, u, v):
    F, R, U = axes(*p[3:6]); f = p[6]; xd = (u-W/2-p[7])/f; yd = (v-H/2-p[8])/f; xn, yn = xd, yd
    for _ in range(40):
        r2 = xn*xn+yn*yn; s = 1+k[0]*r2+k[1]*r2*r2; xn, yn = xd/s, yd/s
    d = F+xn*R-yn*U; return d/np.linalg.norm(d)
if __name__ == '__main__':
    G = json.load(open('/home/claude/do328/r13/_rc_grid_out.json'))
    U = np.array([[g[0], g[1]] for g in G], float); X = np.array([g[3] for g in G])
    xn = (U[:, 0]-2910)/2362; yn = (U[:, 1]-1912.5)/2362
    cen = (np.abs(xn) < 0.45) & (yn > -0.35)
    out = {}
    for nm, k in (('k1k2', (-0.08364035, 0.00996569)), ('k1only_plumb', (-0.01607852, 0.0)), ('cur', (p0[9], 0.0))):
        def res(q): return (proj2(q, k, X[cen])-U[cen]).ravel()
        r = least_squares(res, p0[:9], x_scale=np.r_[[0.01]*3, [0.01]*3, 10, 5, 5]); p = r.x
        e = proj2(p, k, X)-U; en = np.sqrt((e**2).sum(1))
        print(nm, 'centre rms %.1f' % np.sqrt((en[cen]**2).mean()), 'f %.0f pp %.0f %.0f' % (p[6], p[7], p[8]))
        for rn, rm in (('left x<900', U[:, 0] < 900), ('top y<700', U[:, 1] < 700), ('TL x<1800,y<800', (U[:, 0] < 1800) & (U[:, 1] < 800)), ('TR x>4000,y<800', (U[:, 0] > 4000) & (U[:, 1] < 800))):
            print('   %-16s mean shift %s  rms %.1f max %.1f (n %d)' % (rn, np.round(e[rm].mean(0), 1), np.sqrt((en[rm]**2).mean()), en[rm].max(), rm.sum()))
        out[nm] = dict(p=p.tolist(), k=list(k))
    json.dump(out, open('cam2.json', 'w'), indent=1)
