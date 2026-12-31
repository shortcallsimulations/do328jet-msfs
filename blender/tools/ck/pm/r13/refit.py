import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam
from scipy.optimize import least_squares
G = json.load(open('_rc_grid_out.json'))
U = np.array([[g[0], g[1]] for g in G], float); X = np.array([g[3] for g in G]); N = [g[2] for g in G]
p0 = np.array([-0.0271762433, 4.30856011, 2.93684135, 3.12009388, -0.241151434, -0.00252402446, 2361.97971, 0.0, 0.0, -0.0661736784])
cam0 = Cam(p0, 5820, 3825)
print('old cam reproj rms (sanity)', np.sqrt(((cam0.proj(X)-U)**2).sum(1).mean()).round(2))
xn = (U[:, 0]-2910)/2362; yn = (U[:, 1]-1912.5)/2362
def fit(mask, k1fixed=None):
    def res(q):
        p = p0.copy(); p[:9] = q[:9]
        p[9] = q[9] if k1fixed is None else k1fixed
        return (Cam(p, 5820, 3825).proj(X[mask])-U[mask]).ravel()
    q0 = p0.copy(); q0[9] = 0 if k1fixed is not None else p0[9]
    r = least_squares(res, q0, x_scale=np.r_[[0.01]*3, [0.01]*3, 10, 5, 5, 0.01])
    p = p0.copy(); p[:9] = r.x[:9]; p[9] = r.x[9] if k1fixed is None else k1fixed
    return p
regions = {'centre': (np.abs(xn) < 0.45) & (yn > -0.35), 'all': np.ones(len(U), bool)}
for nm, m in regions.items():
    for k in (0.0,):
        p = fit(m, k); c = Cam(p, 5820, 3825); e = np.sqrt(((c.proj(X)-U)**2).sum(1))
        print('fit on', nm, 'k1', k, 'n', m.sum(), 'p', np.round(p[:3], 4), np.round(p[3:6], 4), 'f', round(p[6], 1), 'pp', np.round(p[7:9], 1))
        for rn, rm in (('centre', regions['centre']), ('left x<900', U[:, 0] < 900), ('right x>4900', U[:, 0] > 4900), ('top y<700', U[:, 1] < 700), ('bottom y>3300', U[:, 1] > 3300)):
            print('   %-14s rms %.1f px  max %.1f  (n %d)' % (rn, np.sqrt((e[rm]**2).mean()), e[rm].max(), rm.sum()))
