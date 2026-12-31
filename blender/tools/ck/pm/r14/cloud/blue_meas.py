import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam
J = json.load(open('jn_cams_p.json')); S = json.load(open('bp_segs.json'))
cen = np.array([0.3751, 3.394, 3.1353]); N = np.array([-0.5088, 0.5853, -0.6313]); N /= np.linalg.norm(N)
UP = np.array([0, 0.733, 0.680]); UP -= N*(UP@N); UP /= np.linalg.norm(UP)
def hit(cam, u, v, side):
    C, d = cam.ray(u, v); n = N*[1 if side == 'L' else -1, 1, 1]; c0 = cen*[1 if side == 'L' else -1, 1, 1]
    t = ((c0-C)@n)/(d@n); return C+t*d
def h(P, side): Q = P*[1 if side == 'L' else -1, 1, 1]; return (Q-cen)@UP, Q[0]
cam = Cam(J['blue']['p'], J['blue']['W'], J['blue']['H'])
photo = {'L': {130: 52, 160: 58, 200: 63, 250: 70, 300: 76, 350: 81, 400: 85, 450: 91},
         'R': {1080: 58, 1050: 63, 1000: 70, 950: 73, 900: 79, 850: 82}}
model = {}
for xs, s in S['blue'].items():
    gl = next((y for y, nm, l in s if nm == 'GLASS_Cockpit'), None)
    if gl is not None: model[int(xs)] = gl
res = {}
for side in ('L', 'R'):
    mx = sorted(k for k in model if (k < 603) == (side == 'L'))
    for x, yp in photo[side].items():
        ym = float(np.interp(x, mx, [model[k] for k in mx])) if mx[0] <= x <= mx[-1] else None
        hp, blp = h(hit(cam, x, yp, side), side)
        if ym is None: print(side, x, 'photo h %.4f BL %.3f (no model)' % (hp, blp)); continue
        hm, blm = h(hit(cam, x, ym, side), side)
        res.setdefault(side, []).append((blp, (hm-hp)*1000))
        print(side, x, 'yp', yp, 'ym %.1f' % ym, 'BL %.3f' % blp, 'model-photo along glass %+.1f mm' % ((hm-hp)*1000), ' px %.1f' % (yp-ym))
json.dump(res, open('blue_dh.json', 'w'))
