# DO328JET - GROUND EVACUATION sticker v3: a flat paper rectangle laid on the model's RH glareshield ear, fitted to the front photo.
# Why: v2 cast a photo-space grid onto the ear; the model ear turns away from the photo camera faster than the real one on the outboard
# side, so the cast outline measured 86 mm on the inboard edge and 127 mm on the outboard edge (a real sticker is a rectangle) and the
# lettering was stretched / sheared seen from the seats.
# Here: unknowns = photo pixel position of every node of an NX x NY grid on a W x H mm rectangle (+ W, H).  Surface point of a pixel =
# the ray from the solved front camera onto CKPT_GSEar_R (sampled every 2 px in Blender, _ear_surf_R.json, bilinear in between).
# Least squares: (1) paper does not stretch - every grid edge and diagonal keeps its flat length (strain, %); (2) the sticker's edges sit
# on the outline segmented from the photo (px); (3) a light smoothness term.  Then the photo's text anchors are carried into sticker mm
# and one line pitch is fitted (a printed sticker).  Output: ear_fit_R.json for build_ear_placard.py.
import json, sys, numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import RegularGridInterpolator, LinearNDInterpolator
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]
X0, Y0, ST = S['X0'], S['Y0'], S['ST']; Pg = S['P']
ny_s, nx_s = len(Pg), len(Pg[0])
A = np.full((ny_s, nx_s, 3), np.nan)
for j in range(ny_s):
    for i in range(nx_s):
        if Pg[j][i] is not None: A[j, i] = Pg[j][i]
xs = X0+ST*np.arange(nx_s); ys = Y0+ST*np.arange(ny_s)
INT = [RegularGridInterpolator((ys, xs), A[..., k]*1000.0, bounds_error=False, fill_value=np.nan) for k in range(3)]   # mm
def surf(px):                                     # px (..., 2) [x, y] -> mm (..., 3)
    q = np.stack([px[..., 1], px[..., 0]], -1); return np.stack([I(q) for I in INT], -1)
# ---- photo outline (undistorted front photo; orange segmentation, tex/earfit/README)
TL, TR, BR, BL = np.array([2259.0, 616.0]), np.array([2496.0, 636.0]), np.array([2467.0, 722.0]), np.array([2239.0, 689.0])
BOT = np.array([BL, [2250, 694], [2260, 697], [2300, 702], [2350, 712], [2400, 719], [2440, 723], BR], float)
def d_line(p, a, b):                              # signed distance to the line a-b (px)
    t = (b-a)/np.linalg.norm(b-a); n = np.array([-t[1], t[0]]); return (p-a) @ n
def d_poly(p, Q):                                 # distance to a polyline (px)
    best = None
    for a, b in zip(Q[:-1], Q[1:]):
        t = np.clip(((p-a) @ (b-a))/((b-a) @ (b-a)), 0, 1); d = np.linalg.norm(p-(a+t[..., None]*(b-a)), axis=-1)
        best = d if best is None else np.minimum(best, d)
    return best
NX, NY = int(sys.argv[3]) if len(sys.argv) > 3 else 25, int(sys.argv[4]) if len(sys.argv) > 4 else 13
W_ISO, W_PH, W_SM = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0, 1.0, 0.15
WE = dict(top=1.0, bot=1.0, left=1.0, right=1.0, TL=1.0, TR=1.0, BR=1.0, BL=1.0)      # per-edge photo weights (argv[6] = JSON)
if len(sys.argv) > 6: WE.update(json.loads(sys.argv[6]))
FIX = json.loads(sys.argv[7]) if len(sys.argv) > 7 else {}                            # e.g. {"W": 138, "H": 88} = fixed sticker size
def unpack(z):
    N = z[:-2].reshape(NY, NX, 2); return N, FIX.get('W', z[-2]), FIX.get('H', z[-1])
def resid(z, parts=False):
    N, Wm, Hm = unpack(z); P = surf(N)
    dx, dy = Wm/(NX-1), Hm/(NY-1); dd = np.hypot(dx, dy)
    e = []
    e.append((np.linalg.norm(P[:, 1:]-P[:, :-1], axis=-1)/dx-1).ravel()*100)
    e.append((np.linalg.norm(P[1:, :]-P[:-1, :], axis=-1)/dy-1).ravel()*100)
    e.append((np.linalg.norm(P[1:, 1:]-P[:-1, :-1], axis=-1)/dd-1).ravel()*100)
    e.append((np.linalg.norm(P[1:, :-1]-P[:-1, 1:], axis=-1)/dd-1).ravel()*100)
    iso = np.concatenate(e)*W_ISO
    ph = np.concatenate([d_line(N[0], TL, TR)*WE['top'], d_poly(N[-1], BOT)*WE['bot'], d_line(N[:, 0], TL, BL)*WE['left'],
                         d_line(N[:, -1], TR, BR)*WE['right'], (N[0, 0]-TL)*WE['TL'], (N[0, -1]-TR)*WE['TR'], (N[-1, -1]-BR)*WE['BR'],
                         (N[-1, 0]-BL)*WE['BL']], axis=None)*W_PH
    sm = np.concatenate([(N[:, 2:]-2*N[:, 1:-1]+N[:, :-2]).ravel(), (N[2:]-2*N[1:-1]+N[:-2]).ravel()])*W_SM
    r = np.nan_to_num(np.concatenate([iso, ph, sm]), nan=1e3)
    return (iso, ph, sm) if parts else r
u = np.linspace(0, 1, NX)[None, :, None]; v = np.linspace(0, 1, NY)[:, None, None]
N0 = (1-u)*(1-v)*TL+u*(1-v)*TR+u*v*BR+(1-u)*v*BL
P0 = surf(N0); W0 = np.linalg.norm(P0[0, -1]-P0[0, 0]); H0 = np.linalg.norm(P0[-1, 0]-P0[0, 0])
z0 = np.concatenate([N0.ravel(), [140.0, 95.0]])
sol = least_squares(resid, z0, x_scale='jac', max_nfev=400)
N, Wm, Hm = unpack(sol.x); iso, ph, sm = resid(sol.x, True); P = surf(N)
rep = dict(W_mm=round(Wm, 1), H_mm=round(Hm, 1), strain_rms_pct=round(float(np.sqrt(np.mean((iso/W_ISO)**2))), 2),
           strain_max_pct=round(float(np.max(np.abs(iso/W_ISO))), 2), photo_rms_px=round(float(np.sqrt(np.mean(ph**2))), 2),
           photo_max_px=round(float(np.max(np.abs(ph))), 2), cost=round(float(sol.cost), 1), nfev=sol.nfev,
           cast_v2_edges_mm=dict(left=round(float(np.linalg.norm(np.diff(surf(np.linspace(TL, BL, 40)), axis=0), axis=-1).sum()), 1),
                                 right=round(float(np.linalg.norm(np.diff(surf(np.linspace(TR, BR, 40)), axis=0), axis=-1).sum()), 1)))
# ---- photo text anchors -> sticker mm (Delaunay of the fitted node pixels)
s_mm = np.linspace(0, Wm, NX)[None, :].repeat(NY, 0); d_mm = np.linspace(0, Hm, NY)[:, None].repeat(NX, 1)
NP = N.reshape(-1, 2); SD = np.stack([s_mm.ravel(), d_mm.ravel()], -1)
def inv(p):
    p = np.asarray(p, float).reshape(-1, 2); out = []
    for q in p:
        k = np.argsort(np.linalg.norm(NP-q, axis=1))[:8]; M = np.c_[NP[k], np.ones(8)]
        coef, *_ = np.linalg.lstsq(M, SD[k], rcond=None); out.append(np.r_[q, 1.0] @ coef)
    return np.array(out)
A_TITLE = [(2343.0, 630.0), (2289.0, 625.6), (2396.0, 633.0)]
A_NUM = [(2261.0, 639.6), (2258.0, 646.4), (2256.0, 653.0), (2253.0, 659.6), (2251.6, 664.6), (2249.0, 671.0), (2247.0, 676.6)]
A_ITEM = (2270.0, 642.0)
A_VAL = [(2356.0, 648.4), (2346.0, 654.4), (2344.0, 661.0), (2342.0, 668.0), (2339.0, 675.4), (2337.0, 682.0), (2333.0, 688.0),
         (2331.0, 695.0), (2332.0, 703.0), (2336.0, 708.0)]
sd = lambda p: inv(np.array([p], float))[0]
T = [sd(p) for p in A_TITLE]; NUM = np.array([sd(p) for p in A_NUM]); VAL = np.array([sd(p) for p in A_VAL]); IT = sd(A_ITEM)
# numbers: the cap centre is ~1.0 px BELOW the anchor row in the photo read?  no - same rows as the values (k = 0..6): one fit
k = np.concatenate([np.arange(7), np.arange(10)]); dv = np.concatenate([NUM[:, 1], VAL[:, 1]])
pitch, d0 = np.polyfit(k, dv, 1); res_line = dv-(d0+pitch*k)
lay = dict(title_s=float(T[0][0]), title_d=float(T[0][1]), title_w=float(T[2][0]-T[1][0]), pitch=float(pitch),
           s_num=float(NUM[:, 0].mean()), s_item=float(IT[0]), s_val=float(VAL[1:8, 0].mean()), line_d=[float(d0+pitch*i) for i in range(10)])
rep.update(edge_px=dict(top=round(float(np.abs(d_line(N[0], TL, TR)).max()), 1), bottom=round(float(d_poly(N[-1], BOT).max()), 1),
                       left=round(float(np.abs(d_line(N[:, 0], TL, BL)).max()), 1), right=round(float(np.abs(d_line(N[:, -1], TR, BR)).max()), 1),
                       corners=[round(float(np.linalg.norm(N[a, b]-c)), 1) for (a, b), c in (((0, 0), TL), ((0, -1), TR), ((-1, -1), BR), ((-1, 0), BL))]))
rep.update(line_pitch_mm=round(pitch, 2), line_resid_max_mm=round(float(np.abs(res_line).max()), 2),
           num_s_spread_mm=round(float(NUM[:, 0].std()), 2), val_s_spread_mm=round(float(VAL[1:8, 0].std()), 2))
json.dump(dict(NX=NX, NY=NY, W=Wm, H=Hm, nodes_px=N.reshape(-1, 2).round(3).tolist(), layout=lay, report=rep), open(OUT, 'w'), indent=1)
print(json.dumps(rep, indent=1)); print(json.dumps({k_: (round(v_, 2) if isinstance(v_, float) else [round(x, 2) for x in v_]) for k_, v_ in lay.items()}))
