import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns')
from geo import *; import surf; from bump import *; from scipy.optimize import least_squares
SIL = json.load(open('/home/claude/do328/ns/sil_now.json'))
USE = {'p4': ((830, 990), 360, None), 'p2': ((425, 500), 200, None), 'p6': ((615, 680), 260, None), 'p1': ((420, 465), 200, None)}
SKIP = {('p6', 640), ('p1', 450)}
cams = {k: Cam(*[json.load(open('/home/claude/do328/ns/cams/%s.json' % k))[f] for f in ('p', 'W', 'H')]) for k in USE}
obs = []
for ph, ((y0, y1), umax, umin) in USE.items():
    for r in SIL[ph]:
        if y0 <= r['y'] <= y1 and r['u_photo'] == r['u_photo'] and (ph, r['y']) not in SKIP:
            obs.append((ph, r['y'], r['u_photo'], r['px_per_cm'], umax))
KY = [1.6, 2.0, 2.3, 2.6, 2.9, 3.2, 3.5, 3.8, 4.5]
def model_u(X, Z):
    out = []
    cache = {}
    for ph, y, up, ppc, umax in obs:
        if ph not in cache:
            pts = surf.silhouette(cams[ph], side=-1, X_=X, Z_=Z); uv = cams[ph].proj(np.array([p[0] for p in pts])); cache[ph] = uv
        uv = cache[ph]; sel = uv[(np.abs(uv[:, 1]-y) < 3) & (uv[:, 0] < umax)]
        out.append(sel[:, 0].min() if len(sel) else np.nan)
    return np.array(out)
def unpack(q): return [0.0]+list(q[:7])+[0.0], q[7], q[8]
def res(q):
    A, s, tb = unpack(q); X, Z, _ = apply(KY, A, s=s, thb_deg=tb); X, Z = convexify(X, Z)
    um = model_u(X, Z); up = np.array([o[2] for o in obs]); ppc = np.array([o[3] for o in obs])
    r = (um-up)/ppc                                   # cm
    r = np.where(np.isnan(r), 5.0, r)
    reg = np.diff(np.array(A), 2)*100/0.5*0.3         # smoothness (cm-ish)
    return np.r_[r, reg]
if __name__ == '__main__':
    q0 = np.r_[[0.05, 0.09, 0.098, 0.085, 0.055, 0.024, 0.016], 1.4, 88.0]
    r0 = res(np.r_[[0]*7, 1.0, 95.0]); print('rms now %.2f cm' % np.sqrt(np.mean(r0[:len(obs)]**2)))
    sol = least_squares(res, q0, bounds=([-0.05]*7+[0.4, 70], [0.25]*7+[2.5, 105]), diff_step=0.03, verbose=1, max_nfev=60)
    A, s, tb = unpack(sol.x); r = res(sol.x)[:len(obs)]
    print('A(cm) at', KY, np.round(np.array(A)*100, 1), 's %.2f thb %.1f' % (s, tb), 'rms %.2f cm' % np.sqrt(np.mean(r**2)))
    for o, rr in zip(obs, r): print('  %s y %d  resid %+.1f cm' % (o[0], o[1], rr))
    json.dump(dict(KY=KY, A=list(map(float, A)), s=float(s), thb=float(tb)), open('/home/claude/do328/ns/bump_fit_cvx.json', 'w'))
