import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g, nose_geom as NG
from scipy.optimize import least_squares
W, H = 1600, 1067; p = np.array(json.load(open('cam_da2b.json'))['p'])
K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1.]]); D = np.array([p[7], 0, 0, 0.])
def proj(Xp): return cv2.projectPoints(np.asarray(Xp, float), p[:3], p[3:6], K, D)[0].reshape(-1, 2)
def skx(s, w):
    rr = g.nose_ring(min(s, 5.6)); best = None
    for (x0, z0), (x1, z1) in zip(rr[:-1], rr[1:]):
        if (z0-w)*(z1-w) <= 0 and z0 != z1:
            xx = x0+(w-z0)/(z1-z0)*(x1-x0); best = xx if best is None or xx > best else best
    return best if best is not None else 0.0
sk = lambda s, w: (skx(s, w), s, w)
def back(q, s0, w0):
    return least_squares(lambda v: proj([sk(v[0], v[1])])[0]-q, [s0, w0], x_scale=[0.01, 0.01]).x
def dist_on(s, w): return 0
F = {'AOA': ((1021, 438), NG.AOA), 'PITOT_STBY': ((1017.5, 534.5), NG.PITOT_STBY), 'PITOT_MAIN': ((932, 681), NG.PITOT_MAIN), 'TAT': ((686, 376), (0.530, 2.681, None))}
out = {}
for nm, (q, m) in F.items():
    s, w = back(np.array(q, float), m[1], m[2] if m[2] else 2.55)
    mz = m[2] if m[2] is not None else None
    out[nm] = dict(sta=float(s), wl=float(w), bl=float(skx(s, w)))
    if mz is None:   # TAT: model base from ray_down at (BL 0.53, STA 2.681): find WL on the skin at that BL
        zz = np.linspace(2.3, 3.0, 701); xs = np.array([skx(2.681, z) for z in zz]); mz = float(zz[np.argmin(np.abs(xs-0.530))])
    mp = proj([sk(m[1], mz)])[0]
    print('%-11s photo STA %.3f WL %.3f BL %.3f | model STA %.3f WL %.3f | d STA %+4.0f WL %+4.0f mm | model px (%.0f,%.0f) photo %s' % (nm, s, w, skx(s, w), m[1], mz, (s-m[1])*1000, (w-mz)*1000, mp[0], mp[1], q))
# document hatch: fit a circle on the skin to the photo outline
pts = np.array([(1061,395),(1062,410),(1066,420),(1073,428),(1082,432),(1092,427),(1097,415),(1100,400),(1098,388),(1092,380),(1083,372),(1074,370),(1066,375),(1062,385)], float)
th = np.linspace(0, 2*np.pi, 120, endpoint=False)
def circ_px(v):
    s, w, r = v; n = np.array([0, 0, 0.])
    return proj([sk(s+r*np.cos(t), w+r*np.sin(t)) for t in th])
def res(v):
    C = circ_px(v); return np.array([np.min(np.linalg.norm(C-q, axis=1)) for q in pts])
v = least_squares(res, [3.66, 2.64, 0.09], x_scale=[0.01, 0.01, 0.005]).x
print('DOC HATCH photo centre STA %.3f WL %.3f BL %.3f r %.3f (rms %.2f px) | model 3.628 / 2.551 r 0.090' % (v[0], v[1], skx(v[0], v[1]), v[2], np.sqrt((res(v)**2).mean())))
v2 = least_squares(lambda u: res([u[0], u[1], 0.09]), [3.66, 2.64], x_scale=[0.01, 0.01]).x
print('   with r fixed 0.090: STA %.3f WL %.3f (rms %.2f px)' % (v2[0], v2[1], np.sqrt((res([v2[0], v2[1], 0.09])**2).mean())))
out['DOC'] = dict(sta=float(v[0]), wl=float(v[1]), r=float(v[2]), sta_r90=float(v2[0]), wl_r90=float(v2[1]))
json.dump(out, open('da2_feat.json', 'w'), indent=1)
