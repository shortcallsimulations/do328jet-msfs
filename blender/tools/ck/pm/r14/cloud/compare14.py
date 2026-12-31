import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam
C14 = json.load(open('check14.json')); E0 = json.load(open('edges_main.json')); S0 = json.load(open('bp_segs.json'))
cen = np.array([0.3751, 3.394, 3.1353]); N = np.array([-0.5088, 0.5853, -0.6313]); N /= np.linalg.norm(N)
UP = np.array([0, 0.733, 0.680]); UP -= N*(UP@N); UP /= np.linalg.norm(UP)
def hh(P, side): Q = np.array(P)*[1 if side == 'L' else -1, 1, 1]; return (Q-cen)@UP, Q[0]
def uhq_curve(E):
    out = {}
    for k, (yp, ym, occ, gp, gm) in E['top'].items():
        x = int(k); side = 'L' if x < 2900 else 'R'
        if gp and gm:
            hp, bl = hh(gp, side); hm, _ = hh(gm, side); out.setdefault(side, []).append((bl, (hm-hp)*1000))
    return {s: sorted(v) for s, v in out.items()}
a = uhq_curve(E0); b = uhq_curve(C14['uhq'])
print('UHQ model-photo along glass (mm), before -> after')
for bl in (0.36, 0.40, 0.45, 0.50, 0.55, 0.60):
    r = []
    for s in ('L', 'R'):
        A = np.array(a[s]); B = np.array(b[s]); r.append('%s %+5.1f -> %+5.1f' % (s, np.interp(bl, A[:, 0], A[:, 1]), np.interp(bl, B[:, 0], B[:, 1])))
    print('  BL %.2f  ' % bl + '   '.join(r))
J = json.load(open('jn_cams_p.json'))
def hit(cam, u, v, side):
    C, d = cam.ray(u, v); n = N*[1 if side == 'L' else -1, 1, 1]; c0 = cen*[1 if side == 'L' else -1, 1, 1]
    t = ((c0-C)@n)/(d@n); return C+t*d
photo = {'blue': {'L': {130: 52, 160: 58, 200: 63, 250: 70, 300: 76, 350: 81, 400: 85, 450: 91}, 'R': {1080: 58, 1050: 63, 1000: 70, 950: 73, 900: 79, 850: 82}},
         'p14': {'L': {5: 98, 40: 99, 80: 100, 120: 101, 160: 103, 200: 104, 240: 106, 280: 108, 320: 110, 400: 113},
                 'R': {1100: 115, 1140: 114, 1180: 111, 1220: 110, 1260: 110, 1300: 109, 1340: 107, 1380: 106, 1420: 105, 1460: 105, 1490: 105}}}
for cn in ('blue', 'p14'):
    cam = Cam(J[cn]['p'], J[cn]['W'], J[cn]['H']); mid = J[cn]['W']/2
    print(cn, 'model-photo (mm), before -> after')
    for side in ('L', 'R'):
        for x, yp in sorted(photo[cn][side].items()):
            vals = []
            for S in (S0[cn], C14['segs'][cn]):
                mod = {int(k): next((y for y, nm, l in v if nm == 'GLASS_Cockpit'), None) for k, v in S.items()}
                mx = sorted(k for k in mod if mod[k] is not None and (k < mid) == (side == 'L'))
                ym = float(np.interp(x, mx, [mod[k] for k in mx]))
                hp, bl = hh(hit(cam, x, yp, side), side); hm, _ = hh(hit(cam, x, ym, side), side); vals.append((hm-hp)*1000)
            print('   %s x %4d BL %.3f  %+5.1f -> %+5.1f' % (side, x, bl, vals[0], vals[1]))
# dcp (px, k1-fixed camera 'C'); photo glass top & rail lower edge
ph = {60: (340, 266), 200: (346, 280), 400: (357, 303), 600: (369, 327), 2000: (362, 309), 2200: (350, 285), 2400: (344, 267), 2520: (336, 258)}
S1 = C14['segs']['dcp']
print('dcp (px): glass top photo / model after (diff), band photo / model')
for x, (gy, ry) in ph.items():
    s = S1[str(x)]; gl = next((y for y, nm, l in s if nm == 'GLASS_Cockpit'), None); ri = [i for i, (y, nm, l) in enumerate(s) if nm and 'VisorRail' in nm]
    rl = s[ri[-1]+1][0] if ri else None
    print('   x %4d glass %d / %s (%+d)  band %d / %s' % (x, gy, gl, (gy-gl) if gl else 0, gy-ry, (gl-rl) if (gl and rl) else '-'))
