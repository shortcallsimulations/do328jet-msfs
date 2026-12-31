import sys, json, numpy as np
sys.path.insert(0, 'jn'); from cams import PHOTO, CAMS, proj, ray
from PIL import Image
PL = json.load(open('jn/pw_plane.json')); c0 = np.array(PL['c']); n0 = np.array(PL['n'])
def on_plane(k, u, v, c=c0, n=n0):
    C, d = ray(k, u, v); t = (c-C)@n/(d@n); return C+t*d
def navy(px, mode):
    R, G, B = px[..., 0], px[..., 1], px[..., 2]
    if mode == 'navy': return (B > R+25) & (B > G+8) & (R < 120)
    if mode == 'navy2': return (B > R+6) & (px.mean(-1) < 125)
def trace(k, mode, side=1, xs3=np.arange(0.57, 0.86, 0.01), up=0.06, down=0.09, run=3):
    im = np.asarray(Image.open(PHOTO[k]).convert('RGB')).astype(float); H, W = im.shape[:2]
    out = []
    for x in xs3:
        # 3D start/end points on the panel-wing plane above/below the current model top edge estimate (linear from (0.56,2.814) to (0.89,2.578))
        z = 2.814+(x-0.56)*(2.578-2.814)/(0.89-0.56)
        Ps = np.array([side*x, 0, z+up]); Pe = np.array([side*x, 0, z-down])
        for P in (Ps, Pe): P[1] = c0[1]-(n0[2]*(P[2]-c0[2])+n0[0]*(P[0]-c0[0]))/n0[1]
        a, b = proj(k, np.array([Ps, Pe]))
        L = int(np.hypot(*(b-a))); 
        if L < 5: continue
        uu = np.linspace(a[0], b[0], L); vv = np.linspace(a[1], b[1], L)
        ok = (uu >= 0) & (uu < W-1) & (vv >= 0) & (vv < H-1)
        if ok.sum() < L*0.9: continue
        px = im[vv.astype(int), uu.astype(int)]; m = navy(px, mode)
        hit = None
        for i in range(L-run):
            if m[i:i+run].all(): hit = i; break
        if hit is None: continue
        P = on_plane(k, uu[hit], vv[hit]); out.append((float(x), float(uu[hit]), float(vv[hit]), P.tolist()))
    return out
if __name__ == '__main__':
    res = {}
    for k, mode in (('gsf', 'navy'), ('blue', 'navy'), ('lg', 'navy2'), ('p14', 'navy'), ('uhq', 'navy2')):
        r = trace(k, mode); res[k] = r
        print(k, ' '.join('%.2f:%.3f' % (x, P[2]) for x, u, v, P in r))
    json.dump(res, open('jn/pwedge.json', 'w'))
