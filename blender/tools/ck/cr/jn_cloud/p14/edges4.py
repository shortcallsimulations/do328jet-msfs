import numpy as np, json
exec(open('p14/edges2.py').read().split("out = {}")[0])
out = json.load(open('p14/landmarks_px.json'))
def line_h(c0, c1, y0, sign, rng=5):
    cols = np.arange(c0, c1); ts = [edge1d(B[:, c], y0, rng, sign)[0] for c in cols]; return robust_line(cols, ts)
def line_v(r0, r1, x0, sign, rng=5):
    rows = np.arange(r0, r1); ts = [edge1d(B[r, :], x0, rng, sign)[0] for r in rows]; return robust_line(rows, ts)
def inter(qh, qv):
    c, d = qh; a, b = qv; y = (c*b+d)/(1-c*a); return [float(a*y+b), float(y)]
for n in ('MFD_L', 'EICAS', 'MFD_R'):
    xl, xr = out[n]['TL'][0], out[n]['TR'][0]
    qbb = line_h(int(xl+0.15*(xr-xl)), int(xr-0.15*(xr-xl)), 788, +1, 6)
    qll = line_v(745, 782, int(round(xl)), -1, 4); qrr = line_v(745, 782, int(round(xr)), +1, 4)
    out[n]['BL'] = inter(qbb[0], qll[0]); out[n]['BR'] = inter(qbb[0], qrr[0]); out[n]['bres'] = [qbb[1], qll[1], qrr[1]]
    print(n, [round(v, 1) for v in out[n]['BL']], [round(v, 1) for v in out[n]['BR']], np.round(out[n]['bres'], 2), 'side x top', round(xl, 1), round(xr, 1))
json.dump(out, open('p14/landmarks_px.json', 'w'), indent=1)
