import numpy as np, json
from PIL import Image, ImageDraw
exec(open('p14/edges2.py').read().split("out = {}")[0])   # edge1d, robust_line, B, im0
out = json.load(open('p14/bezel_tops.json'))
dr = ImageDraw.Draw(im0)
def line_h(c0, c1, y0, sign, rng=5):
    cols = np.arange(c0, c1); ts = [edge1d(B[:, c], y0, rng, sign)[0] for c in cols]; return robust_line(cols, ts)
def line_v(r0, r1, x0, sign, rng=5):
    rows = np.arange(r0, r1); ts = [edge1d(B[r, :], x0, rng, sign)[0] for r in rows]; return robust_line(rows, ts)
def inter(qh, qv):
    c, d = qh; a, b = qv; y = (c*b+d)/(1-c*a); return [float(a*y+b), float(y)]
# FGP: top y~428, bottom ~507, left ~524, right ~971
qt = line_h(560, 940, 428, -1); qb = line_h(560, 940, 507, +1); ql = line_v(440, 495, 524, -1); qr = line_v(440, 495, 971, +1)
out['FGP'] = {'TL': inter(qt[0], ql[0]), 'TR': inter(qt[0], qr[0]), 'BL': inter(qb[0], ql[0]), 'BR': inter(qb[0], qr[0]), 'res': [qt[1], qb[1], ql[1], qr[1]]}
print('FGP', {k: [round(v, 1) for v in out['FGP'][k]] for k in ('TL', 'TR', 'BL', 'BR')}, np.round(out['FGP']['res'], 2))
# bezel bottoms (MFD_L, EICAS, MFD_R): bottom edge ~ y 790?
for n in ('MFD_L', 'EICAS', 'MFD_R'):
    xl, xr = out[n]['TL'][0], out[n]['TR'][0]
    # find bottom: scan the middle column downward from 760 to 820 for the dark->bright step
    c = int((xl+xr)/2); prof = B[:, c]; g = prof[762:822]-prof[760:820]; yb = 761+int(np.argmax(g))
    qbb = line_h(int(xl+0.1*(xr-xl)), int(xr-0.1*(xr-xl)), yb, +1, 4)
    qll = line_v(yb-40, yb-4, int(round(xl)), -1, 4); qrr = line_v(yb-40, yb-4, int(round(xr)), +1, 4)
    out[n]['BL'] = inter(qbb[0], qll[0]); out[n]['BR'] = inter(qbb[0], qrr[0]); out[n]['bres'] = [qbb[1], qll[1], qrr[1]]
    print(n, 'yb', yb, [round(v, 1) for v in out[n]['BL']], [round(v, 1) for v in out[n]['BR']], np.round(out[n]['bres'], 2))
out['CHRONO_L'] = {'C': [404.5, 471.5]}; out['CHRONO_R'] = {'C': [1093.5, 472.0]}
for n, d in out.items():
    for k, P in d.items():
        if k in ('TL', 'TR', 'BL', 'BR', 'C'): dr.ellipse([P[0]-3, P[1]-3, P[0]+3, P[1]+3], outline=(255, 0, 0), width=1)
json.dump(out, open('p14/landmarks_px.json', 'w'), indent=1)
im0.crop((200, 410, 1310, 820)).save('p14/chk_lm.png')
