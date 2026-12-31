import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam
exec(open('blue_meas.py').read().split("cam = Cam")[0])
cam = Cam(J['p14']['p'], J['p14']['W'], J['p14']['H'])
photo = {'L': {5: 98, 40: 99, 80: 100, 120: 101, 160: 103, 200: 104, 240: 106, 280: 108, 320: 110, 400: 113},
         'R': {1100: 115, 1140: 114, 1180: 111, 1220: 110, 1260: 110, 1300: 109, 1340: 107, 1380: 106, 1420: 105, 1460: 105, 1490: 105}}
model = {}
for xs, s in S['p14'].items():
    gl = next((y for y, nm, l in s if nm == 'GLASS_Cockpit'), None)
    if gl is not None: model[int(xs)] = gl
res = {}
for side in ('L', 'R'):
    mx = sorted(k for k in model if (k < 750) == (side == 'L'))
    for x, yp in photo[side].items():
        ym = float(np.interp(x, mx, [model[k] for k in mx]))
        hp, blp = h(hit(cam, x, yp, side), side); hm, blm = h(hit(cam, x, ym, side), side)
        res.setdefault(side, []).append((blp, (hm-hp)*1000))
        print(side, x, 'yp', yp, 'ym %.1f' % ym, 'BL %.3f' % blp, 'model-photo %+.1f mm' % ((hm-hp)*1000), ' px %.1f' % (yp-ym))
json.dump(res, open('p14_dh.json', 'w'))
