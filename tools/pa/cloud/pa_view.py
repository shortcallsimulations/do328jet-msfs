# PRIVATE review overlays (cloud only): photo (grey) + our contours by class: red = silhouette / occluding contour, cyan = coplanar
# outlines (doors, windows, lights, panels); interior parts and hidden-side boundaries left out.  Crops tile the aircraft's bbox.
#   python3 pa_view.py <name> <photo> <pts dir> <bx dir> <cams dir> <ids.json> <out> [cols rows] [--k k1] [--box x0,y0,x1,y1]
import sys, os, json, numpy as np, cv2
NAME, PHOTO, PD, BD, CD, IDJ, OUT = sys.argv[1:8]
COLS, ROWS = (int(sys.argv[8]), int(sys.argv[9])) if len(sys.argv) > 9 and sys.argv[8].isdigit() else (3, 2)
K1 = float(sys.argv[sys.argv.index('--k') + 1]) if '--k' in sys.argv else 0.0
IDS = {int(k): v['o'] for k, v in json.load(open(IDJ)).items()}
SKIP = ('GSE_', 'BAKE_', 'INT_', 'CKPT_', 'CAB_', 'OH_', 'PED_', 'BAG_', 'LAV_')
cam = json.load(open(os.path.join(CD, 'cam_%s.json' % NAME))); Rm = np.array(cam['R']); C = np.array(cam['C']); f = cam['f']; pp = cam['pp']
ph = cv2.imread(PHOTO); H, W = ph.shape[:2]
if K1:
    u, v = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    x = (u - pp[0]) / f; y = (v - pp[1]) / f; d = 1 + K1 * (x * x + y * y)
    ph = cv2.remap(ph, (pp[0] + f * x * d).astype(np.float32), (pp[1] + f * y * d).astype(np.float32), cv2.INTER_LINEAR)
P = np.load(os.path.join(PD, NAME + '_pts.npz')); ys, xs, idv, oth, nx, ny = (P[k] for k in ('ys', 'xs', 'idv', 'oth', 'nx', 'ny'))
B = np.load(os.path.join(BD, NAME + '_bx.npz')); z = np.full((H, W), np.nan, np.float32); ok = np.isfinite(B['X'][:, 0])
z[B['v'][ok], B['u'][ok]] = (B['X'][ok] - C) @ Rm[2]
zo = z[ys, xs]; zn = np.full(len(ys), np.nan, np.float32)
for st in (1, 2, 3):
    qy = np.clip(np.rint(ys + ny * st).astype(int), 0, H - 1); qx = np.clip(np.rint(xs + nx * st).astype(int), 0, W - 1)
    zz = z[qy, qx]; m = np.isnan(zn) & np.isfinite(zz); zn[m] = zz[m]
jump = np.maximum(0.05, 0.02 * np.nan_to_num(zo, nan=10))
cls = np.zeros(len(ys), np.int8); cls[oth == 0] = 1; part = oth != 0; cls[part & (zn - zo > jump)] = 1; cls[part & (np.abs(zn - zo) <= jump)] = 2
cls[np.array([IDS.get(int(k), '').startswith(SKIP) for k in idv])] = 0
g = cv2.cvtColor(cv2.cvtColor(ph, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
ov = (g * 0.8).astype(np.uint8); s1 = cls == 1; s2 = cls == 2
ov[ys[s2], xs[s2]] = (255, 220, 0); ov[ys[s1], xs[s1]] = (0, 0, 255)
cv2.imwrite(OUT + '_full.jpg', ov, [cv2.IMWRITE_JPEG_QUALITY, 90])
if '--box' in sys.argv: x0, y0, x1, y1 = [int(v) for v in sys.argv[sys.argv.index('--box') + 1].split(',')]
else:
    sel = cls > 0; x0, x1 = int(np.percentile(xs[sel], 0.5)), int(np.percentile(xs[sel], 99.5)); y0, y1 = int(np.percentile(ys[sel], 0.5)), int(np.percentile(ys[sel], 99.5))
TS = int(os.environ.get('TILE', 260)); COLS = max(1, int(np.ceil((x1 - x0) / TS))); ROWS = max(1, int(np.ceil((y1 - y0) / TS)))
tiles = []
for r in range(ROWS):
    for c in range(COLS):
        cx, cy = x0 + (c + 0.5) * (x1 - x0) / COLS, y0 + (r + 0.5) * (y1 - y0) / ROWS; hs = 0.55 * TS
        a0, b0, a1, b1 = int(max(cx - hs, 0)), int(max(cy - hs, 0)), int(min(cx + hs, W)), int(min(cy + hs, H))
        cr = ov[b0:b1, a0:a1]
        if not ((cls > 0) & (xs >= a0) & (xs < a1) & (ys >= b0) & (ys < b1)).any(): continue
        sc = min(400 / cr.shape[1], 400 / cr.shape[0]); cr = cv2.resize(cr, (int(cr.shape[1] * sc), int(cr.shape[0] * sc)), interpolation=cv2.INTER_NEAREST if sc > 1 else cv2.INTER_AREA)
        t = np.zeros((420, 400, 3), np.uint8); t[:cr.shape[0], :cr.shape[1]] = cr
        cv2.putText(t, '%s r%dc%d x%d-%d y%d-%d s%.2f' % (NAME, r, c, a0, a1, b0, b1, sc), (4, 414), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); tiles.append(t)
for p in range(0, len(tiles), 12):
    T = tiles[p:p + 12]; T = T + [np.zeros((420, 400, 3), np.uint8)] * (12 - len(T))
    cv2.imwrite(OUT + '_tiles%d.jpg' % (p // 12), np.vstack([np.hstack(T[r * 4:(r + 1) * 4]) for r in range(3)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
print('ok', NAME, (x0, y0, x1, y1), len(tiles), 'tiles')
