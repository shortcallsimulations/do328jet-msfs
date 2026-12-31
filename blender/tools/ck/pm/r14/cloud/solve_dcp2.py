import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import axes
from scipy.optimize import least_squares
exec(open('solve_dcp.py').read().split("def run")[0])
W, H = 2576, 1717
def proj(p, X):
    C = p[0:3]; F, R, U = axes(*p[3:6]); f = p[6]; d = np.atleast_2d(X)-C; z = d@F; xn = (d@R)/z; yn = -(d@U)/z
    r2 = xn*xn+yn*yn; s = 1+p[9]*r2+p[10]*r2*r2
    return np.stack([W/2+p[7]+f*xn*s, H/2+p[8]+f*yn*s], 1)
PTS = [o for o in OBS if not o[0].startswith('CHR')]
UVp = np.array([o[1] for o in PTS], float); Xp = np.array([o[2] for o in PTS], float); wp = np.array([1.0 if not o[0].startswith(('OH', 'COMP')) else 0.7 for o in PTS])
B = json.load(open('bnd_dcp.json')); PB = json.load(open('photo_bot.json'))
pb = {int(k): v for k, v in PB.items() if v is not None and ((250 <= int(k) <= 1030) or (1390 <= int(k) <= 1740))}
pbx = np.array(sorted(pb)); pby = np.array([pb[k] for k in pbx])
Xb = np.array([b[3] for b in B['bot'] if b[3] and (250 <= b[0] <= 1050 or 1400 <= b[0] <= 1750)])
postL = np.array([[460, 1221], [560, 1238], [660, 1252], [688, 1255]], float); postR = np.array([[460, 1335], [560, 1330], [660, 1327], [688, 1328]], float)
XpL = np.array([b[3] for b in B['postL'] if b[3]]); XpR = np.array([b[3] for b in B['postR'] if b[3]])
def bot_res(p):
    uv = proj(p, Xb); r = []
    for u, v in uv:
        # nearest valid photo segment
        if (250 <= u <= 1030) or (1390 <= u <= 1740):
            m = (pbx >= (250 if u < 1200 else 1390)) & (pbx <= (1030 if u < 1200 else 1740))
            r.append(v - np.interp(u, pbx[m], pby[m]))
        else: r.append(0.0)
    return np.array(r)
def post_res(p):
    a = proj(p, XpL); b = proj(p, XpR)
    return np.r_[a[:, 0]-np.interp(a[:, 1], postL[:, 0], postL[:, 1]), b[:, 0]-np.interp(b[:, 1], postR[:, 0], postR[:, 1])]
def res(q, use_k2):
    p = np.r_[q[:10], q[10] if use_k2 else 0.0]
    return np.r_[((proj(p, Xp)-UVp)*wp[:, None]).ravel(), bot_res(p)*0.7, post_res(p)*0.7, q[7]/300, q[8]/300]
def solve(use_k2, starts):
    best = None
    for q0 in starts:
        q = np.r_[q0, 0.0] if use_k2 else np.asarray(q0)
        try: r = least_squares(res, q, args=(use_k2,), x_scale='jac', max_nfev=4000)
        except Exception as e: continue
        if best is None or r.cost < best.cost: best = r
    return best
if __name__ == '__main__':
    starts = []
    for y0 in (4.0, 4.2, 4.4, 4.7):
        for z0 in (2.95, 3.1, 3.25):
            for f0 in (900, 1150, 1400):
                for k in (-0.15, -0.05, 0.05):
                    starts.append(np.r_[0.0, y0, z0, np.pi, -0.3, 0.0, f0, 0, 100, k])
    for k2 in (False, True):
        r = solve(k2, starts); q = r.x; p = np.r_[q[:10], q[10] if k2 else 0.0]
        e = proj(p, Xp)-UVp; eb = bot_res(p); ep = post_res(p)
        print('k2' if k2 else 'k1', 'C', np.round(p[:3], 3), 'ypr', np.round(np.degrees(p[3:6]), 2), 'f %.0f pp %.0f %.0f k %.4f %.4f' % (p[6], p[7], p[8], p[9], p[10]))
        print('   pts rms %.1f  bot rms %.1f  post rms %.1f' % (np.sqrt((e**2).sum(1).mean()), np.sqrt((eb**2).mean()), np.sqrt((ep**2).mean())))
        print('   worst pts', sorted([(round(float(np.hypot(*ee)), 1), o[0]) for o, ee in zip(PTS, e)])[-6:])
        print('   bot', np.round(eb, 1).tolist()); print('   post', np.round(ep, 1).tolist())
        json.dump({'p': p.tolist(), 'W': W, 'H': H}, open('cam_dcp_%s.json' % ('k2' if k2 else 'k1'), 'w'))
