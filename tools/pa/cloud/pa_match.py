# Exterior photo-match audit (CLOUD, private): compare a render of the main from a solved photo camera with the photo.
# For every object boundary pixel of the render (id map), search along the boundary normal for a photo edge with the same
# orientation; signed offset t (px, + = the photo edge lies OUTSIDE our part = our part too small there).  A 2D similarity
# (scale / rotation / shift) fitted on the airframe's outer silhouette takes out the camera-solve residual first.
# Results per grid cell (object, other side) -> json; private overlays (photo + our edges) for review: NEVER leave the cloud.
#   python3 pa_match.py <name> <photo> <render dir> <cam json> <centers json> <out dir> [--k k1]
import sys, os, json, math, numpy as np, cv2
NAME, PHOTO, RD, CAMJ, CENJ, OD = sys.argv[1:7]; os.makedirs(OD, exist_ok=True)
K1 = float(sys.argv[sys.argv.index('--k') + 1]) if '--k' in sys.argv else 0.0
CAM = json.load(open(CAMJ)); IDS = {int(k): v for k, v in json.load(open(os.path.join(RD, 'ids.json'))).items()}
CEN = {k: v['center'] for k, v in json.load(open(CENJ))['objects'].items()}
f = CAM['f']; pp = CAM['pp']; Rm = np.array(CAM['R']); C = np.array(CAM['C'])
ph = cv2.imread(PHOTO, cv2.IMREAD_COLOR)
H, W = ph.shape[:2]
if K1:   # undistort (x_d = x (1 + k1 r2), normalised by f)
    u, v = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    x = (u - pp[0]) / f; y = (v - pp[1]) / f; d = 1 + K1 * (x * x + y * y)
    ph = cv2.remap(ph, (pp[0] + f * x * d).astype(np.float32), (pp[1] + f * y * d).astype(np.float32), cv2.INTER_LINEAR)
idr = cv2.imread(os.path.join(RD, NAME + '_id.png'), cv2.IMREAD_UNCHANGED)
assert idr.shape[:2] == (H, W), (idr.shape, ph.shape)
b, g, r, a = [idr[..., i].astype(np.int32) for i in range(4)]
ID0 = ((np.rint(r / 17).astype(np.int32) << 8) | (np.rint(g / 17).astype(np.int32) << 4) | np.rint(b / 17).astype(np.int32))
ID0[a < 128] = 0
# ---- photo gradients
sg = max(1.0, W / 1600.0)
gray = cv2.GaussianBlur(cv2.cvtColor(ph, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), sg)
# colour edges too (yellow / blue liveries vs sky): max gradient over L, a, b
lab = cv2.cvtColor(cv2.GaussianBlur(ph, (0, 0), sg), cv2.COLOR_BGR2LAB).astype(np.float32)
GX = np.zeros((H, W), np.float32); GY = np.zeros((H, W), np.float32); MG = np.zeros((H, W), np.float32)
for ch in range(3):
    gx = cv2.Sobel(lab[..., ch], cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(lab[..., ch], cv2.CV_32F, 0, 1, ksize=3)
    m = np.hypot(gx, gy); sel = m > MG; GX[sel] = gx[sel]; GY[sel] = gy[sel]; MG[sel] = m[sel]
THR = max(12.0, float(np.percentile(MG, 80)))
def bil(img, xs, ys):
    xs = np.clip(xs, 0, W - 1.001); ys = np.clip(ys, 0, H - 1.001); x0 = xs.astype(np.int32); y0 = ys.astype(np.int32); fx = xs - x0; fy = ys - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
TMAX = max(12.0, 0.012 * W); TS = np.arange(-TMAX, TMAX + 0.01, 0.5)
def boundaries(ID):
    """boundary pixels of every id: (y, x, id, other id, nx, ny) with the normal pointing out of the id's region"""
    out = []
    pad = np.pad(ID, 1, mode='edge')
    nb = [pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]]
    edge = np.zeros(ID.shape, bool); other = np.zeros(ID.shape, np.int32)
    for n in nb:
        d = (n != ID) & (ID > 0); other[d & ~edge] = n[d & ~edge]; edge |= d
    ys, xs = np.nonzero(edge); keep = ((ys + xs) % 2 == 0); ys, xs = ys[keep], xs[keep]
    idv = ID[ys, xs]; oth = other[ys, xs]
    # normal: gradient of the smoothed own-region mask, per id (only ids present on the boundary)
    nx = np.zeros(len(ys), np.float32); ny = np.zeros(len(ys), np.float32)
    for k in np.unique(idv):
        s = idv == k; y0, y1 = max(ys[s].min() - 6, 0), min(ys[s].max() + 7, ID.shape[0]); x0, x1 = max(xs[s].min() - 6, 0), min(xs[s].max() + 7, ID.shape[1])
        mk = cv2.GaussianBlur((ID[y0:y1, x0:x1] == k).astype(np.float32), (0, 0), 2.0)
        gx = cv2.Sobel(mk, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(mk, cv2.CV_32F, 0, 1, ksize=3)
        nx[s] = -gx[ys[s] - y0, xs[s] - x0]; ny[s] = -gy[ys[s] - y0, xs[s] - x0]
    nn = np.hypot(nx, ny) + 1e-9; return ys, xs, idv, oth, nx / nn, ny / nn
def search(ys, xs, nx, ny):
    """signed offset of the best orientation-matched photo edge along the normal (nan = none)"""
    X = xs[:, None] + TS[None, :] * nx[:, None]; Y = ys[:, None] + TS[None, :] * ny[:, None]
    gx = bil(GX, X, Y); gy = bil(GY, X, Y); m = bil(MG, X, Y)
    cs = np.abs(gx * nx[:, None] + gy * ny[:, None]) / (m + 1e-6)
    sc = np.where((cs > 0.85) & (m > THR), m * cs * cs / (1 + np.abs(TS)[None, :] / 8.0), 0)
    j = sc.argmax(1); t = TS[j].astype(np.float32); t[sc.max(1) <= 0] = np.nan; return t, m[np.arange(len(j)), j]
AIRF = ('FUS_', 'WING_', 'EMP_', 'NAC_')
def oname(k): return IDS.get(int(k), {}).get('o', '?') if k else 'BG'
# ---- 2D similarity on the airframe outer silhouette (against the background)
A = np.eye(2); tvec = np.zeros(2); c0 = np.array([W / 2, H / 2]); ID = ID0.copy(); sim_log = []
for it in range(0 if os.environ.get('NOSIM') else 4):
    ys, xs, idv, oth, nx, ny = boundaries(ID)
    sel = (oth == 0) & np.array([oname(k).startswith(AIRF) for k in idv])
    if sel.sum() < 200: break
    t, _ = search(ys[sel], xs[sel], nx[sel], ny[sel]); ok = ~np.isnan(t)
    px = xs[sel][ok] - c0[0]; py = ys[sel][ok] - c0[1]; n1 = nx[sel][ok]; n2 = ny[sel][ok]; tt = t[ok]
    M = np.c_[n1 * px + n2 * py, -n1 * py + n2 * px, n1, n2]; w = np.ones(len(tt))
    for _ in range(6):   # Huber IRLS
        p = np.linalg.lstsq(M * w[:, None], tt * w, rcond=None)[0]; res = M @ p - tt; s = 1.4826 * np.median(np.abs(res)) + 1e-6
        w = np.sqrt(np.minimum(1.0, 1.5 * s / (np.abs(res) + 1e-9)))
    da, db, dx, dy = p; S = np.array([[1 + da, -db], [db, 1 + da]])
    A = S @ A; tvec = S @ (tvec) + np.array([dx, dy]) + (np.eye(2) - S) @ np.zeros(2)
    sim_log.append({'it': it, 'n': int(ok.sum()), 'med_abs_t': round(float(np.median(np.abs(tt))), 2), 'step': [round(float(v), 4) for v in p]})
    # warp the ORIGINAL id map with the total similarity about the image centre
    Mt = np.c_[A, c0 + tvec - A @ c0]
    ID = cv2.warpAffine(ID0.astype(np.float32), Mt, (W, H), flags=cv2.INTER_NEAREST, borderValue=0).astype(np.int32)
    if abs(da) < 2e-4 and abs(db) < 2e-4 and abs(dx) < 0.2 and abs(dy) < 0.2: break
scale = float(math.hypot(A[0, 0], A[1, 0])); rot = float(math.degrees(math.atan2(A[1, 0], A[0, 0])))
# ---- final boundary offsets
ys, xs, idv, oth, nx, ny = boundaries(ID); t, mag = search(ys, xs, nx, ny)
def mmpp(k):
    c = CEN.get(oname(k)); z = float(Rm[2] @ (np.array(c) - C)) if c else float(np.linalg.norm(C)); return max(z, 0.05) / (f * scale) * 1000.0
G = max(24, int(W / 60)); cells = {}
for i in range(len(ys)):
    key = (int(idv[i]), int(oth[i]) if oth[i] == 0 else -1, int(ys[i] // G), int(xs[i] // G))
    cells.setdefault(key, []).append(i)
rows = []
for (k, o, cy, cx), ix in cells.items():
    ix = np.array(ix); tt = t[ix]; ok = ~np.isnan(tt)
    if len(ix) < 8: continue
    mt = float(np.median(tt[ok])) if ok.sum() >= 4 else float('nan'); mp = mmpp(k)
    rows.append({'obj': oname(k), 'vs': 'BG' if o == 0 else 'part', 'cell': [cx, cy], 'xy': [int(np.median(xs[ix])), int(np.median(ys[ix]))], 'n': len(ix),
                 'matched': round(float(ok.mean()), 2), 't_px': round(mt, 2), 'iqr': round(float(np.subtract(*np.percentile(tt[ok], [75, 25]))), 2) if ok.sum() >= 4 else None,
                 'mm_per_px': round(mp, 2), 't_mm': round(mt * mp, 1) if not math.isnan(mt) else None,
                 'n_dir': [round(float(np.mean(nx[ix])), 2), round(float(np.mean(ny[ix])), 2)]})
REP = {'name': NAME, 'W': W, 'H': H, 'k1': K1, 'sim': {'scale': round(scale, 5), 'rot_deg': round(rot, 3), 'shift_px': [round(float(v), 2) for v in (A @ c0 + (c0 + tvec - A @ c0) - c0)], 'log': sim_log},
       'thr': round(THR, 1), 'tmax': TMAX, 'grid': G, 'n_boundary': int(len(ys)), 'matched_frac': round(float((~np.isnan(t)).mean()), 3),
       'abs_t_med_bg': round(float(np.nanmedian(np.abs(t[oth == 0]))), 2), 'cells': rows}
json.dump(REP, open(os.path.join(OD, NAME + '_match.json'), 'w'), indent=0)
np.savez_compressed(os.path.join(OD, NAME + '_pts.npz'), ys=ys, xs=xs, idv=idv, oth=oth, nx=nx, ny=ny, t=t, A=A, tvec=tvec)
cv2.imwrite(os.path.join(OD, NAME + '_idw.png'), ID.astype(np.uint16))
# ---- private overlay: photo (dimmed grey) + our boundaries coloured by |t| (green <= 2 px, yellow <= 5, red > 5, magenta = no edge)
ov = (cv2.cvtColor(cv2.cvtColor(ph, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR) * 0.55).astype(np.uint8)
col = np.zeros((len(ys), 3), np.uint8); at = np.abs(t)
col[:] = (255, 0, 255); col[at <= 2] = (0, 220, 0); col[(at > 2) & (at <= 5)] = (0, 220, 255); col[at > 5] = (0, 0, 255)
ov[ys, xs] = col
cv2.imwrite(os.path.join(OD, NAME + '_PRIV_ov.jpg'), ov, [cv2.IMWRITE_JPEG_QUALITY, 85])
print(NAME, 'sim', REP['sim']['scale'], REP['sim']['rot_deg'], REP['sim']['shift_px'], 'matched', REP['matched_frac'], 'med|t| bg', REP['abs_t_med_bg'])
