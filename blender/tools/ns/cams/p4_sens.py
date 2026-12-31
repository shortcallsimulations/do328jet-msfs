import sys; sys.path.insert(0, '/home/claude/do328/ns'); from geo import *; from surf import *; from trace import *
exec(open('/home/claude/do328/ns/cams/p4.py').read().split('W, H =')[0])
W, H = 1920, 1299
x0 = [[12.7, -11.9, 6.26, math.radians(-29.5), math.radians(-7.1), math.radians(-1.2), 3382, 59, 6]]
L = lum('ph/p4_ba_high.jpg')
def dxs(cam):
    pts = silhouette(cam, side=-1); uv = cam.proj(np.array([p[0] for p in pts]))
    sel = sorted([(q, p) for q, p in zip(uv, pts) if 780 < q[1] < 1000 and q[0] < 360], key=lambda t: t[0][1])
    rows = np.arange(860, 1000, 20); xm = np.interp(rows, [s[0][1] for s in sel], [s[0][0] for s in sel])
    tr = trace_rows(L, rows, xm, -1, (-5, 45), 12); return [round(x0_-t[1], 1) for t, x0_ in zip(tr, xm)]
variants = {
  'all, k1 free, pp free': dict(obs=obs),
  'no far points': dict(obs={k: v for k, v in obs.items() if not k.startswith(('HTTIP', 'WTIP', 'MLG', 'NLG', 'INLET'))}),
  'k1=0': dict(obs=obs, use_k1=False),
  'pp fixed 0': dict(obs=obs, fix_pp=True),
  'no NLG': dict(obs={k: v for k, v in obs.items() if not k.startswith('NLG')}),
}
for nm, kw in variants.items():
    o = kw.pop('obs'); c, e = solve(o, W, H, x0, verbose=False, **kw)
    print('%-24s rms %.2f  C %s f %.0f k1 %.3f   dx(860..980) %s' % (nm, np.sqrt((e**2).sum(1).mean()), np.round(c.p[:3], 2), c.p[6], c.p[9], dxs(c)))
