import numpy as np, sys, json
sys.path.insert(0, 'ear'); from cams import *; from epi import epi_match
from PIL import Image
def trace(img, xs, yguess, win=6):
    A = np.array(Image.open(img).convert('RGB')).astype(float); out = []
    for x, yg in zip(xs, yguess):
        y0 = int(yg)-win; c = A[y0:y0+2*win+1, x-2:x+3].mean(1).mean(1)
        j = int(np.argmin(c)); out.append((x, y0+j))          # darkest row = the seam line
    return out
# rough guides (read off the gridded zooms / edge lists)
fx = list(range(1940, 2561, 20)); fg = np.interp(fx, [1925, 2030, 2110, 2170, 2270, 2350, 2450, 2560], [702, 719, 729, 739, 757, 773, 793, 816])
ux = list(range(2000, 2506, 10)); ug = np.interp(ux, [2000, 2060, 2100, 2140, 2180, 2220, 2260, 2330, 2430, 2505], [782, 790, 798, 805, 812, 820, 828, 841, 863, 880])
F = trace(IMG['F'], fx, fg); U = trace(IMG['U'], ux, ug)
from numpy.polynomial import polynomial as Pn
U2 = np.array(U, float)
# smooth the UHQ trace a little (median of 3)
U2[:, 1] = [np.median(U2[max(0, i-1):i+2, 1]) for i in range(len(U2))]
res = []
for p in F:
    b = epi_match(p, U2)
    if b: P, ang = b; res.append(dict(px=p, BL=round(-P[0], 4), STA=round(P[1], 4), WL=round(P[2], 4), ang=round(ang, 1)))
for r in res: print(r)
json.dump(dict(front=F, uhq=[tuple(map(float, q)) for q in U2], pts=res), open('ear/seam.json', 'w'), indent=0)
