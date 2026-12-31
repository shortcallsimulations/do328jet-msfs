# DO328JET glareshield overhang measurement (2026-10-11), the author's request: depth of the overhang between the black lip and the
# face above the FGP (yellow band on the straight-on photo).  Three edges are traced in both photos (straight-on gs_front + UHQ seat
# photo) along the RH half of the span, where the epipolar lines cross the lip at a useful angle (on the LH half they run almost
# parallel to it):
#   top    - upper silhouette of the black rubber bead (front photo only - against the bright windshield)
#   bb     - lower edge of the bead = aft edge of the overhang's underside
#   crease - the dark line where the shaded underside meets the lit face (= top of the face, the overhang root)
# Each edge is triangulated by intersecting the front ray with the UHQ edge curve (epipolar match).
import numpy as np, json
from PIL import Image
F = np.array(Image.open('gs3/gs_front.jpg').convert('RGB')).astype(float)
U = np.array(Image.open('uhq2/uhq_undist_half.jpg').convert('RGB')).astype(float)

def prof(I, x, y0, y1, hw):
    c = I[y0:y1, x-hw:x+hw+1].mean(1); return c.mean(1), c[:, 2]-c[:, 0]
def first(cond, start=0):
    for i in range(start, len(cond)):
        if cond[i]: return i
    return None

def front_col(x):
    y0 = 380; L, BR = prof(F, x, y0, 640, 4)
    t = first([L[i] < 180 and L[i] < 0.75*L[max(0, i-3)] for i in range(len(L))], 3)
    if t is None: return None
    # face: sustained bright (centre, overexposed) or blue (outboard)
    face = first([all((BR[j] > 35 or L[j] > 225) for j in range(i, i+5)) for i in range(len(L)-5)], t+22)
    if face is None: return None
    cr = t+22+int(np.argmin(L[t+22:face+1]))         # dark crease line just above the face
    # bead bottom: the last strong luminance step (|dL| > 30 over 2 px) between the bead and the crease
    st = [i for i in range(t+8, cr-4) if abs(L[i+1]-L[i-1]) > 30]
    bb = (max(st)+1) if st else t+16
    return dict(x=x, top=y0+t, bb=y0+bb, cr=y0+cr)

def uhq_col(x):
    y0 = 520; L, BR = prof(U, x, y0, 760, 3); RB = -BR
    # the bead: first dark-bluish run below the windshield (R-B < -10)
    b0 = first([RB[i] < -10 and RB[i+1] < -10 for i in range(len(L)-1)], 0)
    if b0 is None: return None
    # crease: a thin dark line (10 below the row 3 above, 25 below the row 3 below) followed by >= 12 rows of the lit face
    cr = first([L[i] < L[i-3]-10 and L[i+3] > L[i]+25 and all(L[j] > L[i]+25 for j in range(i+3, i+15))
                for i in range(len(L)-16)], b0+14)
    if cr is None: return None
    # bead bottom: the strongest rise in luminance between the bead and the crease
    w = list(range(b0+14, cr-3))
    if not w: return None
    g = [L[i+1]-L[i-1] for i in w]
    bb = w[int(np.argmax(g))]+1
    return dict(x=x, b0=y0+b0, bb=y0+bb, cr=y0+cr)

if __name__ == '__main__':
    fr = [r for r in (front_col(x) for x in range(1290, 2460, 10)) if r]
    uq = [r for r in (uhq_col(x) for x in range(1440, 2560, 2)) if r]
    json.dump(dict(front=fr, uhq=uq), open('gs3/overhang_px.json', 'w'))
    print(len(fr), len(uq))
    for r in fr[::6]: print(r)
    for r in uq[::30]: print(r)

# ---------------------------------------------------------------- triangulation
CF = json.load(open('gs3/cam_front.json')); CF = dict(R=np.array(CF['R']), C=np.array(CF['C']), f=CF['f'], k1=CF['k1'], pp=np.array([1288, 966.0]))
CU = dict(R=np.array([[-0.9997786838896742, -0.02089439897765603, -0.002450985759531319], [-0.0026105060525449834, 0.2388192100324606, -0.9710605388839674],
                      [0.020875068813791364, -0.9708392292294508, -0.23882090044882057]]),
          C=np.array([-0.02717624334510012, 4.308560106165025, 2.773841352854455]), f=1180.99, k1=0.0, pp=np.array([1455, 956.25]))
def ray(c, px):
    d = np.array(px, float)-c['pp']; u = d.copy()
    for _ in range(5): u = d/(1+c['k1']*(u@u))
    w = c['R'].T@np.array([u[0]/c['f'], u[1]/c['f'], 1.0]); return c['C'], w/np.linalg.norm(w)
def proj(c, P):
    q = c['R']@(np.asarray(P)-c['C']); u = c['f']*q[:2]/q[2]; return c['pp']+u*(1+c['k1']*(u@u))
def medf(a, k=5):
    a = np.asarray(a, float); return np.array([np.median(a[max(0, i-k):i+k+1]) for i in range(len(a))])
def tri(px, ux, uy):
    a, u = ray(CF, px); ss = np.arange(0.6, 1.8, 0.0005); best = None; prev = None
    for s in ss:
        q = proj(CU, a+s*u)
        if q[0] < ux[0] or q[0] > ux[-1]: prev = None; continue
        d = q[1]-np.interp(q[0], ux, uy)
        if prev is not None and np.sign(d) != np.sign(prev[1]):
            s0 = prev[0]+(s-prev[0])*prev[1]/(prev[1]-d); P = a+s0*u
            # crossing angle between the epipolar line and the UHQ curve (deg) - small = ill-conditioned
            q0 = proj(CU, a+(s0-0.05)*u); q1 = proj(CU, a+(s0+0.05)*u); e = (q1-q0)/np.linalg.norm(q1-q0)
            xi = proj(CU, P)[0]; t = np.array([1.0, (np.interp(xi+5, ux, uy)-np.interp(xi-5, ux, uy))/10]); t /= np.linalg.norm(t)
            ang = np.degrees(np.arccos(min(1, abs(e@t))))
            if best is None or abs(s0-1.0) < abs(best[1]-1.0): best = (P, s0, ang, xi)
        prev = (s, d)
    return best
def triangulate():
    d = json.load(open('gs3/overhang_px.json'))
    fr = d['front']; uq = d['uhq']
    ux = np.array([r['x'] for r in uq], float)
    fx = np.array([r['x'] for r in fr], float)
    out = []
    for kf, ku in (('top', 'b0'), ('bb', 'bb'), ('cr', 'cr')):
        uy = medf([r[ku] for r in uq], 4); fy = medf([r[kf] for r in fr], 2)
        for x, y in zip(fx, fy):
            b = tri((x, y), ux, uy)
            if b is None: continue
            P, s, ang, xi = b
            out.append(dict(edge=kf, x=int(x), y=float(y), ux=round(float(xi), 1), BL=round(float(P[0]), 4), STA=round(float(P[1]), 4), WL=round(float(P[2]), 4), ang=round(float(ang), 1)))
    json.dump(out, open('gs3/overhang3d.json', 'w'), indent=0)
    return out
