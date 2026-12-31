# DO328JET - GROUND EVACUATION sticker v3b: the sticker as a flat sheet.  A plane is fitted to the model ear (CKPT_GSEar_R) where the
# photo shows the sticker; the sticker is a W x H rectangle in that plane, pressed onto the ear along the plane normal (a height field -
# no stretch where the ear is flat, 1/cos(tilt) where it rolls off).  The rectangle (centre, angle, W, H) is fitted so that the pressed
# sticker, seen through the solved front camera, lands on the sticker outline segmented from the photo.  Five unknowns -> robust.
# Then the photo text anchors are carried into sticker mm (camera ray -> ear -> plane -> rectangle) and one line pitch is fitted.
import json, sys, numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import RegularGridInterpolator, LinearNDInterpolator
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]
X0, Y0, ST = S['X0'], S['Y0'], S['ST']; Pg = S['P']; cam = S['cam']
Rc = np.array(cam['R']); Cc = np.array(cam['C']); f = cam['f']; Wp, Hp = cam['W'], cam['H']
ny_s, nx_s = len(Pg), len(Pg[0]); A = np.full((ny_s, nx_s, 3), np.nan)
for j in range(ny_s):
    for i in range(nx_s):
        if Pg[j][i] is not None: A[j, i] = Pg[j][i]
xs = X0+ST*np.arange(nx_s); ys = Y0+ST*np.arange(ny_s)
INT = [RegularGridInterpolator((ys, xs), A[..., k], bounds_error=False, fill_value=np.nan) for k in range(3)]
def cast(px): q = np.stack([px[..., 1], px[..., 0]], -1); return np.stack([I(q) for I in INT], -1)       # px -> world (m)
def proj(P): q = (Rc @ (P-Cc).T).T; return np.c_[Wp/2+f*q[:, 0]/q[:, 2], Hp/2+f*q[:, 1]/q[:, 2]]
TL, TR, BR, BL = np.array([2259.0, 616.0]), np.array([2496.0, 636.0]), np.array([2467.0, 722.0]), np.array([2239.0, 689.0])
BOT = np.array([BL, [2250, 694], [2260, 697], [2300, 702], [2350, 712], [2400, 719], [2440, 723], BR], float)
# ---- plane through the ear under the inner 80 % of the photo outline (the rolled lip at the outboard bottom is left out of the fit)
uu, vv = np.meshgrid(np.linspace(0.05, 0.95, 30), np.linspace(0.05, 0.80, 16))
quad = lambda u, v: ((1-u)*(1-v))[..., None]*TL+(u*(1-v))[..., None]*TR+(u*v)[..., None]*BR+((1-u)*v)[..., None]*BL
Ps = cast(quad(uu, vv).reshape(-1, 2)); Ps = Ps[~np.isnan(Ps).any(1)]
O = Ps.mean(0); _, sv, Vt = np.linalg.svd(Ps-O); n0 = Vt[2]
if n0 @ (Cc-O) < 0: n0 = -n0                                     # towards the camera (the visible side)
e1 = (TR_w := cast(TR[None])[0])-cast(TL[None])[0]; e1 -= (e1 @ n0)*n0; e1 /= np.linalg.norm(e1); e2 = np.cross(n0, e1)
if e2 @ (cast(BL[None])[0]-cast(TL[None])[0]) < 0: e2 = -e2     # e2 = down the sticker
# height field h(a, b) of the ear over the plane, from every sampled surface point
Pall = A.reshape(-1, 3); Pall = Pall[~np.isnan(Pall).any(1)]
ab = np.c_[(Pall-O) @ e1, (Pall-O) @ e2]; hh = (Pall-O) @ n0
keep = (np.abs(ab[:, 0]) < 0.12) & (np.abs(ab[:, 1]) < 0.10)
HF = LinearNDInterpolator(ab[keep], hh[keep])
def press(a, b):                                                 # plane coords (m) -> point on the ear
    h = HF(np.c_[a, b]); return O+np.outer(a, e1)+np.outer(b, e2)+np.outer(h, n0)
def rect(z, s, d):                                               # sticker mm (s right, d down from top-left) -> plane (m)
    ca, sa = np.cos(z[2]), np.sin(z[2]); x = (s-z[3]/2)/1000; y = (d-z[4]/2)/1000
    return z[0]+ca*x-sa*y, z[1]+sa*x+ca*y
def d_line(p, a, b): t = (b-a)/np.linalg.norm(b-a); return (p-a) @ np.array([-t[1], t[0]])
def d_poly(p, Q):
    best = None
    for a, b in zip(Q[:-1], Q[1:]):
        t = np.clip(((p-a) @ (b-a))/((b-a) @ (b-a)), 0, 1); dd = np.linalg.norm(p-(a+t[..., None]*(b-a)), axis=-1)
        best = dd if best is None else np.minimum(best, dd)
    return best
WE = dict(top=1.0, bot=1.0, left=1.0, right=1.0, corner=0.5); WE.update(json.loads(sys.argv[3]) if len(sys.argv) > 3 else {})
K = 24
def edges(z):
    t = np.linspace(0, 1, K); W_, H_ = z[3], z[4]
    E = {'top': (t*W_, 0*t), 'bot': (t*W_, 0*t+H_), 'left': (0*t, t*H_), 'right': (0*t+W_, t*H_)}
    return {k: proj(press(*rect(z, s, d))) for k, (s, d) in E.items()}
def resid(z):
    E = edges(z)
    r = [d_line(E['top'], TL, TR)*WE['top'], d_poly(E['bot'], BOT)*WE['bot'], d_line(E['left'], TL, BL)*WE['left'],
         d_line(E['right'], TR, BR)*WE['right'],
         np.r_[E['top'][0]-TL, E['top'][-1]-TR, E['bot'][-1]-BR, E['bot'][0]-BL]*WE['corner']]
    return np.nan_to_num(np.concatenate([np.ravel(x) for x in r]), nan=200.0)
pc = lambda px: ((cast(np.array([px]))[0]-O) @ e1, (cast(np.array([px]))[0]-O) @ e2)
c0 = np.mean([pc(p) for p in (TL, TR, BR, BL)], 0)
z0 = np.r_[c0, 0.0, 138.0, 88.0]
sol = least_squares(resid, z0, x_scale=[0.01, 0.01, 0.05, 5, 5])
z = sol.x; E = edges(z)
# stretch of the pressed sticker (surface mm per sticker mm) on a 40 x 24 grid
s_, d_ = np.meshgrid(np.linspace(0, z[3], 41), np.linspace(0, z[4], 25)); P3 = press(*rect(z, s_.ravel(), d_.ravel())).reshape(25, 41, 3)
su = np.linalg.norm(np.diff(P3, axis=1), axis=-1)/(z[3]/40/1000); sd = np.linalg.norm(np.diff(P3, axis=0), axis=-1)/(z[4]/24/1000)
# text anchors -> sticker mm
def to_sd(px):
    a, b = pc(px); ca, sa = np.cos(z[2]), np.sin(z[2]); x, y = a-z[0], b-z[1]
    return np.array([(ca*x+sa*y)*1000+z[3]/2, (-sa*x+ca*y)*1000+z[4]/2])
A_TITLE = [(2343.0, 630.0), (2289.0, 625.6), (2396.0, 633.0)]
A_NUM = [(2261.0, 639.6), (2258.0, 646.4), (2256.0, 653.0), (2253.0, 659.6), (2251.6, 664.6), (2249.0, 671.0), (2247.0, 676.6)]
A_ITEM = (2270.0, 642.0)
A_VAL = [(2356.0, 648.4), (2346.0, 654.4), (2344.0, 661.0), (2342.0, 668.0), (2339.0, 675.4), (2337.0, 682.0), (2333.0, 688.0),
         (2331.0, 695.0), (2332.0, 703.0), (2336.0, 708.0)]
T = [to_sd(p) for p in A_TITLE]; NUM = np.array([to_sd(p) for p in A_NUM]); VAL = np.array([to_sd(p) for p in A_VAL]); IT = to_sd(A_ITEM)
k = np.r_[np.arange(7), np.arange(10)]; dv = np.r_[NUM[:, 1], VAL[:, 1]]; pitch, d0 = np.polyfit(k, dv, 1)
lay = dict(title_s=float(T[0][0]), title_d=float(T[0][1]), title_w=float(T[2][0]-T[1][0]), pitch=float(pitch),
           s_num=float(NUM[:, 0].mean()), s_item=float(IT[0]), s_val=float(VAL[1:8, 0].mean()), line_d=[float(d0+pitch*i) for i in range(10)])
rep = dict(W_mm=round(z[3], 1), H_mm=round(z[4], 1), angle_deg=round(float(np.degrees(z[2])), 2),
           plane_rms_mm=round(float(sv[2]/np.sqrt(len(Ps))*1000), 2),
           edge_px=dict(top=round(float(np.abs(d_line(E['top'], TL, TR)).max()), 1), bottom=round(float(np.nanmax(d_poly(E['bot'], BOT))), 1),
                        left=round(float(np.abs(d_line(E['left'], TL, BL)).max()), 1), right=round(float(np.abs(d_line(E['right'], TR, BR)).max()), 1),
                        corners=[round(float(np.linalg.norm(a-b)), 1) for a, b in ((E['top'][0], TL), (E['top'][-1], TR), (E['bot'][-1], BR), (E['bot'][0], BL))]),
           stretch_pct=dict(u_max=round(float((np.nanmax(su)-1)*100), 1), v_max=round(float((np.nanmax(sd)-1)*100), 1),
                            u_mean=round(float((np.nanmean(su)-1)*100), 1), v_mean=round(float((np.nanmean(sd)-1)*100), 1)),
           line_pitch_mm=round(float(pitch), 2), line_resid_max_mm=round(float(np.abs(dv-(d0+pitch*k)).max()), 2),
           num_s_spread_mm=round(float(NUM[:, 0].std()), 2), val_s_spread_mm=round(float(VAL[1:8, 0].std()), 2), n_nan=int(np.isnan(P3).any(-1).sum()))
json.dump(dict(O=O.tolist(), e1=e1.tolist(), e2=e2.tolist(), n=n0.tolist(), z=z.tolist(), W=float(z[3]), H=float(z[4]), layout=lay, report=rep,
               outline_px={k_: v_.round(1).tolist() for k_, v_ in E.items()}), open(OUT, 'w'), indent=1)
print(json.dumps(rep, indent=1)); print({k_: (round(v_, 2) if isinstance(v_, float) else [round(x, 2) for x in v_]) for k_, v_ in lay.items()})
