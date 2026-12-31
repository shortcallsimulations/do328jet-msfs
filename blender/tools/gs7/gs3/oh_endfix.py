# the author's corrected traces at the RH end (2026-10-11 markup): the orange band is the underside of the overhang and runs on to the end
# bracket, tapering; bead bottom = top of the orange band, face top / underside edge = bottom of the orange band; below it a black edge
# strip (lower edge of the glareshield end) down to the light-grey lining.  Re-trace x >= 2250 with those rules.
import numpy as np, json
from PIL import Image
F = np.array(Image.open('gs3/gs_front.jpg').convert('RGB')).astype(float)
d = json.load(open('gs3/overhang_px.json'))
def col(x, y0=520, y1=640):
    c = F[y0:y1, x-2:x+3].mean(1); return y0, c.mean(1), c[:, 0]-c[:, 2]
new = []
for r in d['front']:
    x = r['x']
    if x >= 2250:
        y0, L, RB = col(x)
        t = next(i for i in range(3, len(L)) if L[i] < 200 and L[i-2] > 240)
        org = [i for i in range(t+8, min(len(L), t+60)) if RB[i] > 30]
        if x < 2290 or not org:                                   # navy -> orange transition: band is grey here
            r2 = dict(r); r2['edge'] = None; new.append(r2); continue
        o0 = min(org); o1 = o0
        while o1+1 < len(RB) and (RB[o1+1] > 30 or (o1+2 < len(RB) and RB[o1+2] > 30)): o1 += 1
        lin = next(i for i in range(o1+1, len(L)) if L[i] > 190)
        r2 = dict(x=x, top=y0+t, bb=y0+o0, cr=y0+o1+1, edge=y0+lin-1)
        new.append(r2)
    else:
        new.append(r)
d['front'] = new
json.dump(d, open('gs3/overhang_px.json', 'w'))
for r in new:
    if r['x'] >= 2240: print(r)
