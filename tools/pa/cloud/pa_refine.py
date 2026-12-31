# Exterior photo-match audit (CLOUD, private): refine a solved photo camera on the airframe's outer silhouette.
# 3D points of the render's object-boundary pixels (pa_render.py r2 _bx.npz) on FUS_ / WING_ / EMP_ / NAC_ parts against the
# background; for each, the orientation-matched photo edge along the boundary normal (signed offset t).  7 parameters: rotation (3),
# lateral camera shift (2), dolly-zoom s (camera distance x e^s with f x e^s: changes perspective only) and zoom z (f x e^z);
# Huber least squares, re-searching the edges after each step.  Writes the refined camera JSON (same format, pp fixed).
#   python3 pa_refine.py <name> <photo> <render dir> <cam json> <out cam json> [--k k1]
import sys, os, json, math, numpy as np, cv2
from scipy.optimize import least_squares
NAME, PHOTO, RD, CAMJ, OUTJ = sys.argv[1:6]
K1 = float(sys.argv[sys.argv.index('--k') + 1]) if '--k' in sys.argv else 0.0
CAM = json.load(open(CAMJ)); IDS = {int(k): v for k, v in json.load(open(os.path.join(RD, 'ids.json'))).items()}
f0 = CAM['f']; pp = np.array(CAM['pp'], float); R0 = np.array(CAM['R']); C0 = np.array(CAM['C'])
ph = cv2.imread(PHOTO, cv2.IMREAD_COLOR); H, W = ph.shape[:2]
if K1:
    u, v = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    x = (u - pp[0]) / f0; y = (v - pp[1]) / f0; d = 1 + K1 * (x * x + y * y)
    ph = cv2.remap(ph, (pp[0] + f0 * x * d).astype(np.float32), (pp[1] + f0 * y * d).astype(np.float32), cv2.INTER_LINEAR)
sg = max(1.0, W / 1600.0)
lab = cv2.cvtColor(cv2.GaussianBlur(ph, (0, 0), sg), cv2.COLOR_BGR2LAB).astype(np.float32)
GX = np.zeros((H, W), np.float32); GY = np.zeros((H, W), np.float32); MG = np.zeros((H, W), np.float32)
for ch in range(3):
    gx = cv2.Sobel(lab[..., ch], cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(lab[..., ch], cv2.CV_32F, 0, 1, ksize=3)
    m = np.hypot(gx, gy); sel = m > MG; GX[sel] = gx[sel]; GY[sel] = gy[sel]; MG[sel] = m[sel]
THR = max(12.0, float(np.percentile(MG, 80)))
def bil(img, xs, ys):
    xs = np.clip(xs, 0, W - 1.001); ys = np.clip(ys, 0, H - 1.001); x0 = xs.astype(np.int32); y0 = ys.astype(np.int32); fx = xs - x0; fy = ys - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
def search(us, vs, nx, ny, tmax):
    TS = np.arange(-tmax, tmax + 0.01, 0.5)
    X = us[:, None] + TS[None, :] * nx[:, None]; Y = vs[:, None] + TS[None, :] * ny[:, None]
    gx = bil(GX, X, Y); gy = bil(GY, X, Y); m = bil(MG, X, Y)
    cs = np.abs(gx * nx[:, None] + gy * ny[:, None]) / (m + 1e-6)
    sc = np.where((cs > 0.85) & (m > THR), m * cs * cs / (1 + np.abs(TS)[None, :] / 8.0), 0)
    j = sc.argmax(1); t = TS[j]; t[sc.max(1) <= 0] = np.nan; return t
# ---- boundary points: airframe parts against the background
idr = cv2.imread(os.path.join(RD, NAME + '_id.png'), cv2.IMREAD_UNCHANGED)
b, g, r, a = [idr[..., i].astype(np.int32) for i in range(4)]
ID = (np.rint(r / 17).astype(np.int32) << 8) | (np.rint(g / 17).astype(np.int32) << 4) | np.rint(b / 17).astype(np.int32); ID[a < 128] = 0
BX = np.load(os.path.join(RD, NAME + '_bx.npz')); us, vs, iv, X = BX['u'], BX['v'], BX['id'], BX['X']
pad = np.pad(ID, 1, mode='edge'); bg = np.zeros(ID.shape, bool)
for nb in (pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]): bg |= (nb == 0)
AIRF = ('FUS_', 'WING_', 'EMP_', 'NAC_')
air = np.array([IDS.get(int(k), {}).get('o', '').startswith(AIRF) for k in iv])
sel = air & bg[vs, us] & np.isfinite(X[:, 0])
mk = cv2.GaussianBlur((ID > 0).astype(np.float32), (0, 0), 2.0)
gx = cv2.Sobel(mk, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(mk, cv2.CV_32F, 0, 1, ksize=3)
nx = -gx[vs, us]; ny = -gy[vs, us]; nn = np.hypot(nx, ny) + 1e-9; nx /= nn; ny /= nn
ix = np.nonzero(sel)[0]
rng = np.random.default_rng(1); ix = ix if len(ix) <= 8000 else rng.choice(ix, 8000, replace=False)
P3 = X[ix].astype(np.float64); N2 = np.c_[nx[ix], ny[ix]]
def rotm(w):
    th = np.linalg.norm(w)
    if th < 1e-12: return np.eye(3)
    k = w / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K
def cam_of(p, Rb, Cb, fb, Db):
    Rn = rotm(p[0:3]) @ Rb; Cn = Cb + Rb[0] * p[3] * Db / fb * 100 + Rb[1] * p[4] * Db / fb * 100   # lateral in ~100 px units at depth D
    s = p[5]; Cn = Cn - Rb[2] * (Db * (math.exp(s) - 1.0)); fn = fb * math.exp(s) * math.exp(p[6]); return Rn, Cn, fn
def proj(Rn, Cn, fn, P):
    Xc = (P - Cn) @ Rn.T; return pp[None, :] + fn * Xc[:, :2] / Xc[:, 2:3]
Rb, Cb, fb = R0.copy(), C0.copy(), float(f0); LOG = []
TM = max(14.0, 0.015 * W)
for it in range(15):
    Db = float(np.median((P3 - Cb) @ Rb[2]))
    q0 = proj(Rb, Cb, fb, P3); t = search(q0[:, 0], q0[:, 1], N2[:, 0], N2[:, 1], TM); ok = ~np.isnan(t)
    if ok.sum() < 100: LOG.append({'it': it, 'err': 'few matches', 'n': int(ok.sum())}); break
    P, Nn, T0, Q0 = P3[ok], N2[ok], t[ok], q0[ok]
    def res(p):
        Rn, Cn, fn = cam_of(p, Rb, Cb, fb, Db); q = proj(Rn, Cn, fn, P); return ((q - Q0) * Nn).sum(1) - T0
    sol = least_squares(res, np.zeros(7), loss='huber', f_scale=2.0, x_scale=[1e-3, 1e-3, 1e-3, 0.05, 0.05, 0.05, 1e-3], max_nfev=200)
    r0 = res(np.zeros(7)); r1 = sol.fun
    LOG.append({'it': it, 'n': int(ok.sum()), 'D': round(Db, 2), 'med_abs_t_before': round(float(np.median(np.abs(r0))), 2),
                'med_abs_res_after': round(float(np.median(np.abs(r1))), 2), 'p': [round(float(x), 5) for x in sol.x]})
    Rb, Cb, fb = cam_of(sol.x, Rb, Cb, fb, Db)
    if np.all(np.abs(sol.x[[0, 1, 2, 6]]) < 2e-5) and np.all(np.abs(sol.x[3:5]) < 2e-3) and abs(sol.x[5]) < 2e-3: break
# final check
q = proj(Rb, Cb, fb, P3); t = search(q[:, 0], q[:, 1], N2[:, 0], N2[:, 1], TM)
OUT = {'R': Rb.tolist(), 'C': Cb.tolist(), 'f': fb, 'pp': pp.tolist(), 'W': W, 'H': H, 'k': [K1, 0],
       'refined_from': os.path.basename(CAMJ), 'log': LOG, 'final_med_abs_t': round(float(np.nanmedian(np.abs(t))), 2),
       'final_matched': round(float((~np.isnan(t)).mean()), 3), 'n_pts': int(len(P3)),
       'moved_C_m': round(float(np.linalg.norm(Cb - C0)), 3), 'f_ratio': round(fb / f0, 4),
       'rot_deg': round(float(math.degrees(math.acos(max(-1, min(1, (np.trace(Rb @ R0.T) - 1) / 2))))), 3)}
json.dump(OUT, open(OUTJ, 'w'), indent=0)
print(NAME, 'n', len(P3), 'it', len(LOG), 'med|t| start', LOG[0].get('med_abs_t_before') if LOG else None, 'final', OUT['final_med_abs_t'], 'matched', OUT['final_matched'],
      'dC', OUT['moved_C_m'], 'f x', OUT['f_ratio'], 'rot', OUT['rot_deg'])
