exec(open('solve_wide3.py').read().split('best = None')[0])
OBS = [o for o in OBS if not o[0].startswith(('$CDU', '$RMU'))]     # pedestal left out (photo = a 328-100: turboprop pedestal / overhead)
def res(par):
    r = []
    for nm, X, (x, y), w in OBS:
        p = proj(par, X)[0]; r += [w * (p[0] - x), w * (p[1] - y)]
    return np.r_[r, 20 * par[1], 20 * par[2]]
best = None
for f0 in (700, 1000, 1300, 1600):
    for C0 in ((0, 3.8, 3.0), (0, 4.1, 3.15), (0, 4.4, 3.3)):
        C0 = np.array(C0); tgt = np.array([0, 3.15, 2.75]); fwd = (tgt - C0) / np.linalg.norm(tgt - C0)
        right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); down = np.cross(fwd, right); R0 = np.array([right, down, fwd])
        s = least_squares(res, np.r_[f0, 0, 0, Rot.from_matrix(R0).as_rotvec(), C0], loss='soft_l1', f_scale=2.0)
        if best is None or s.cost < best.cost: best = s
par = best.x; e = []
for nm, X, (x, y), w in OBS:
    p = proj(par, X)[0]; e.append(np.hypot(p[0] - x, p[1] - y)); print('%-14s d (%5.1f %5.1f)' % (nm, p[0] - x, p[1] - y))
R = Rot.from_rotvec(par[3:6]).as_matrix()
print('BEST f %.1f k1 %.4f k2 %.4f C %s fwd %s  err median %.1f max %.1f' % (par[0], par[1], par[2], par[6:9].round(4), R[2].round(3), np.median(e), max(e)))
# pedestal check with this camera (not in the fit)
for nm, X, (x, y), w in [o for o in __import__('builtins').__dict__.get('_ALL', [])]: pass
json.dump({'par': list(map(float, par)), 'W': W, 'H': H, 'model': 'exp123 interior (v1.23)', 'points': 'DU tops, standby, FGP knobs'}, open('cam_wide_v123.json', 'w'))
