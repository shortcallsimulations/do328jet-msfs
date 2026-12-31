# PRIVATE: zoom crops of one object's contour in given shots: photo grey; this object's contour points coloured by offset
# (blue = photo edge outside ours / ours too small, red = inside / ours too big, green |t| <= 2 px, magenta none); other contours dim.
import sys, os, json, numpy as np, cv2
OBJ = sys.argv[1]; OUT = sys.argv[2]; SH = sys.argv[3:]
PH = {'fff': 'front front front.jpg', 'gar': 'gear almost retracted.jpg', 'tv2': 'top view 2.jpg', 'ce': 'cowling and engine.webp',
      'wt3': 'wingtip light static wick.png', 'adac': 'In air gear up.jpg', 'bada': 'Side Spoilers.jpg', 'ls': 'Left Side.jpg'}
IDS = {int(k): v['o'] for k, v in json.load(open('r2/ids.json')).items()}
tiles = []
for name in SH:
    cam = json.load(open('cams2/cam_%s.json' % name)); f = cam['f']; pp = cam['pp']; K1 = cam.get('k', [0])[0]
    ph = cv2.imread('/mnt/user-data/uploads/DO328 Jet/Exterior/' + PH[name]); H, W = ph.shape[:2]
    if K1:
        u, v = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); x = (u - pp[0]) / f; y = (v - pp[1]) / f; d = 1 + K1 * (x * x + y * y)
        ph = cv2.remap(ph, (pp[0] + f * x * d).astype(np.float32), (pp[1] + f * y * d).astype(np.float32), cv2.INTER_LINEAR)
    P = np.load('priv2/%s_pts.npz' % name); ys, xs, idv, t = P['ys'], P['xs'], P['idv'], P['t']
    k = [i for i, o in IDS.items() if o == OBJ]
    if not k: continue
    s = idv == k[0]
    if s.sum() < 5: continue
    x0, x1 = np.percentile(xs[s], [1, 99]); y0, y1 = np.percentile(ys[s], [1, 99]); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; hs = max(x1 - x0, y1 - y0, 60) * 0.6
    a0, b0, a1, b1 = int(max(cx - hs, 0)), int(max(cy - hs, 0)), int(min(cx + hs, W)), int(min(cy + hs, H))
    g = cv2.cvtColor(cv2.cvtColor(ph[b0:b1, a0:a1], cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); sc = 600 / max(g.shape[:2])
    g = cv2.resize(g, (int(g.shape[1] * sc), int(g.shape[0] * sc)), interpolation=cv2.INTER_CUBIC)
    # raw photo crop alongside
    raw = g.copy(); ov = (g * 0.85).astype(np.uint8)
    o = (xs >= a0) & (xs < a1) & (ys >= b0) & (ys < b1) & ~s
    for X, Y in zip(xs[o], ys[o]): cv2.circle(ov, (int((X - a0 + 0.5) * sc), int((Y - b0 + 0.5) * sc)), 1, (90, 90, 90), -1)
    for X, Y, T in zip(xs[s], ys[s], t[s]):
        c = (255, 0, 255) if np.isnan(T) else (0, 200, 0) if abs(T) <= 2 else (255, 80, 0) if T > 0 else (0, 0, 255)
        cv2.circle(ov, (int((X - a0 + 0.5) * sc), int((Y - b0 + 0.5) * sc)), 2, c, -1)
    tt = t[s]; tt = tt[~np.isnan(tt)]
    lab = '%s %s med%+.1fpx in%.2f out%.2f' % (name, OBJ, np.median(tt) if len(tt) else 0, (tt < -3).mean() if len(tt) else 0, (tt > 3).mean() if len(tt) else 0)
    T = np.zeros((630, 1200, 3), np.uint8); T[:raw.shape[0], :raw.shape[1]] = raw; T[:ov.shape[0], 600:600 + ov.shape[1]] = ov
    cv2.putText(T, lab, (6, 622), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1); tiles.append(T)
if tiles: cv2.imwrite(OUT, np.vstack(tiles[:4]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print('ok', OUT, len(tiles))
