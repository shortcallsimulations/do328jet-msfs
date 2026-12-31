import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/ns')
import fitbump as FB, herm as H
from scipy.optimize import least_squares
KY = [1.6, 2.0, 2.3, 2.6, 2.9, 3.2, 3.5, 3.8, 4.5]
def res(q):
    DL = [0.0]+list(q)+[0.0]; X, Z = H.build(KY, DL)
    um = FB.model_u(X, Z); up = np.array([o[2] for o in FB.obs]); ppc = np.array([o[3] for o in FB.obs])
    r = np.where(np.isnan((um-up)/ppc), 5.0, (um-up)/ppc)
    reg = np.diff(np.array(DL), 2)*10
    return np.r_[r, reg]
if __name__ == '__main__':
    q0 = np.array([0.2, 0.5, 0.6, 0.5, 0.3, 0.15, 0.05])
    sol = least_squares(res, q0, bounds=([-0.3]*7, [2.0]*7), diff_step=0.05, max_nfev=40, verbose=1)
    DL = [0.0]+list(sol.x)+[0.0]; r = res(sol.x)[:len(FB.obs)]
    print('dlam', np.round(DL, 3), 'rms %.2f cm' % np.sqrt(np.mean(r**2)))
    for o, rr in zip(FB.obs, r): print('  %s y %d  resid %+.1f cm' % (o[0], o[1], rr))
    json.dump(dict(KY=KY, DL=list(map(float, DL))), open('/home/claude/do328/ns/herm_fit.json', 'w'))
