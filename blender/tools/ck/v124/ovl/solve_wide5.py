import sys
exec(open('obs.py').read())
K1 = float(sys.argv[1]); TAG = sys.argv[2]
def res0(q):
    par = np.r_[q[0], K1, 0.0, q[1:]]; r = []
    for nm, X, (x, y), w in OBS:
        p = proj(par, X)[0]; r += [w * (p[0] - x), w * (p[1] - y)]
    return np.array(r)
best = None
for f0 in (900, 1200, 1500):
    C0 = np.array((0, 4.2, 3.1)); tgt = np.array([0, 3.15, 2.75]); fwd = (tgt - C0) / np.linalg.norm(tgt - C0)
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); down = np.cross(fwd, right); R0 = np.array([right, down, fwd])
    s = least_squares(res0, np.r_[f0, Rot.from_matrix(R0).as_rotvec(), C0], loss='soft_l1', f_scale=2.0)
    if best is None or s.cost < best.cost: best = s
par = np.r_[best.x[0], K1, 0.0, best.x[1:]]; e = [np.hypot(*(proj(par, X)[0] - np.array(px))) for nm, X, px, w in OBS]
R = Rot.from_rotvec(par[3:6]).as_matrix()
print('k1 %.3f: f %.1f C %s fwd %s err median %.1f max %.1f' % (K1, par[0], par[6:9].round(4), R[2].round(3), np.median(e), max(e)))
json.dump({'par': list(map(float, par)), 'W': W, 'H': H}, open('cam_wide_%s.json' % TAG, 'w'))
