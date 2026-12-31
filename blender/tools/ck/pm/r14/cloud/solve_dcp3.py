import sys, json, numpy as np
sys.argv = ['x']
exec(open('solve_dcp2.py').read().split("if __name__")[0])
K1 = -0.0642
def res3(q, wb, wpost):
    p = np.r_[q[:9], K1, 0.0]
    return np.r_[((proj(p, Xp)-UVp)*wp[:, None]).ravel(), bot_res(p)*wb, post_res(p)*wpost, q[7]/300, q[8]/300]
def go(wb, wpost, label):
    best = None
    for y0 in (4.0, 4.2, 4.4, 4.7):
        for z0 in (2.95, 3.1, 3.25):
            for f0 in (1000, 1250, 1500):
                q0 = np.r_[0.0, y0, z0, np.pi, -0.25, 0.0, f0, 0, 100]
                try: r = least_squares(res3, q0, args=(wb, wpost), x_scale='jac', max_nfev=4000)
                except Exception: continue
                if best is None or r.cost < best.cost: best = r
    q = best.x; p = np.r_[q[:9], K1, 0.0]; e = proj(p, Xp)-UVp; eb = bot_res(p); ep = post_res(p)
    print(label, 'C', np.round(p[:3], 3), 'ypr', np.round(np.degrees(p[3:6]), 2), 'f %.0f pp %.0f %.0f' % (p[6], p[7], p[8]),
          '| pts rms %.1f bot rms %.1f post rms %.1f' % (np.sqrt((e**2).sum(1).mean()), np.sqrt((eb**2).mean()), np.sqrt((ep**2).mean())))
    print('   worst', sorted([(round(float(np.hypot(*ee)), 1), o[0]) for o, ee in zip(PTS, e)])[-5:])
    return p
pA = go(0.0, 0.0, 'pts only')
pB = go(0.7, 0.0, 'pts+bot ')
pC = go(0.7, 0.7, 'pts+bot+post')
json.dump({'A': pA.tolist(), 'B': pB.tolist(), 'C': pC.tolist(), 'W': W, 'H': H}, open('cam_dcp_k1fix.json', 'w'))
