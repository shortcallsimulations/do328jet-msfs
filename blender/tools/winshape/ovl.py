import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328')
import cockpit_geom as g
W, H = 1600, 1106
def proj(X, p):
    rv, tv, f = np.array(p[:3]), np.array(p[3:6]), p[6]
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.]])
    pr, _ = cv2.projectPoints(np.asarray(X, float), rv, tv, K, None); return pr.reshape(-1, 2)
def dens(P, n=8):
    out = []
    for a, b in zip(P, P[1:]+P[:1]):
        for t in np.linspace(0, 1, n, endpoint=False): out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out
SW3 = [(g.skin_x(s, w), s, w) for s, w in dens(list(g.SW), 6)]
WS3 = [g.ws_pt(x, z) for x, z in dens(list(g.WS), 20)]
WSR = [(-x, y, z) for x, y, z in WS3]
def draw(cam, out, crop=(180, 330, 700, 560), sc=3):
    p = json.load(open(cam))['p']
    im = cv2.imread('/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/09faeb0e-image.jpg')
    x0, y0, x1, y1 = crop
    c = cv2.resize(im[y0:y1, x0:x1], None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
    for P, col in ((SW3, (0, 0, 255)), (WS3, (255, 0, 255)), (WSR, (255, 128, 0))):
        q = proj(P, p); q = ((q-[x0, y0])*sc).astype(int)
        cv2.polylines(c, [q.reshape(-1, 1, 2)], True, col, 1, cv2.LINE_AA)
    # doc hatch circle
    th = np.linspace(0, 2*np.pi, 40); D = [(g.skin_x(3.6279+0.09*np.cos(t), 2.5512+0.09*np.sin(t)), 3.6279+0.09*np.cos(t), 2.5512+0.09*np.sin(t)) for t in th]
    q = ((proj(D, p)-[x0, y0])*sc).astype(int); cv2.polylines(c, [q.reshape(-1, 1, 2)], True, (0, 200, 0), 1, cv2.LINE_AA)
    cv2.imwrite(out, c)
for m in 'AB': draw('cam_side_%s.json' % m, 'ov_%s.png' % m)
draw('cam_side_A.json', 'ovA_sw.png', crop=(430, 345, 650, 490), sc=5)
draw('cam_side_A.json', 'ovA_ws.png', crop=(200, 350, 490, 470), sc=4)
draw('cam_side_A.json', 'ovA_ot.png', crop=(440, 350, 500, 395), sc=12)
draw('cam_side_A.json', 'ovA_ob.png', crop=(405, 435, 465, 475), sc=12)
draw('cam_side_A.json', 'ovA_sat.png', crop=(575, 345, 625, 385), sc=12)
draw('cam_side_A.json', 'ovA_sab.png', crop=(605, 455, 650, 490), sc=12)
