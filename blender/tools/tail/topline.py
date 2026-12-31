import numpy as np, cv2, json, sys
def cam(fn):
    d = json.load(open(fn)); p = np.array(d['p']); W, H = d['W'], d['H']
    R, _ = cv2.Rodrigues(p[:3]); t = p[3:6]; f = p[6]
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    return R, t, K, W, H, p
def ray_bl0(R, t, K, u, v, bl=0.0):
    C = -R.T @ t; d = R.T @ np.linalg.inv(K) @ np.array([u, v, 1.0])
    s = (bl - C[0]) / d[0]; P = C + s*d; return P  # (BL, STA, WL)
def proj(R, t, K, P):
    x = K @ (R @ np.asarray(P, float) + t); return x[:2]/x[2]
def mask(img, kind):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    if kind == 'bada':   # ADAC yellow
        m = cv2.inRange(hsv, (18, 90, 110), (38, 255, 255))
    else:                # Welcome orange-yellow
        m = cv2.inRange(hsv, (8, 90, 110), (32, 255, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return m
if __name__ == '__main__':
    out = {}
    for name, img_fn, cam_fn in [('bada', 'bada.jpg', 'cam_bada.json'), ('ljr', 'ljr.jpg', 'cam_ljr.json')]:
        R, t, K, W, H, p = cam(cam_fn); img = cv2.imread(img_fn); m = mask(img, name)
        C = -R.T @ t
        print(name, 'camera BL %.2f STA %.2f WL %.2f  f %.0f' % (C[0], C[1], C[2], p[6]))
        rows = []
        for sta in np.arange(11.0, 19.01, 0.1):
            # column of the photo where BL=0 plane at this STA, WL ~4.3 projects
            u0, v0 = proj(R, t, K, (0, sta, 4.3)); u = int(round(u0))
            # search upward-limited window: from WL 6.0 down to WL 3.3 along that column
            va = int(proj(R, t, K, (0, sta, 6.0))[1]); vb = int(proj(R, t, K, (0, sta, 3.3))[1])
            col = m[max(va, 0):vb, u] > 0
            # first run of >= 4 consecutive mask pixels
            idx = None
            for i in range(len(col) - 4):
                if col[i:i+4].all(): idx = i; break
            if idx is None: continue
            v = max(va, 0) + idx
            # subpixel: use the column's colour gradient ignored; take v - 0.5
            P = ray_bl0(R, t, K, u, v - 0.5)
            rows.append((round(float(sta), 2), u, v, round(float(P[1]), 3), round(float(P[2]), 3)))
        out[name] = rows
        for r in rows: print('  STA %.2f  px (%d,%d)  -> STA %.3f WL %.3f' % r)
    json.dump(out, open('topline_photo.json', 'w'))
