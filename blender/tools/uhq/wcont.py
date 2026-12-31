import cv2, numpy as np, json
im = cv2.imread('/mnt/user-data/uploads/DO328 Jet/ultra high qualiry cockpit.jpg')
g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (9, 9), 0)
m = (g < 30).astype(np.uint8)
n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
out = {}
vis = im.copy()
for name, (x0, x1) in {'WL': (540, 2830), 'WR': (2990, 5270), 'SL': (0, 450), 'SR': (5380, 5820)}.items():
    ids = [i for i in range(1, n) if st[i][4] > 150000 and st[i][0] >= x0-15 and st[i][0]+st[i][2] <= x1+15]
    i = max(ids, key=lambda k: st[k][4])
    mm = (lab == i).astype(np.uint8)*255
    mm = cv2.morphologyEx(mm, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    cs, _ = cv2.findContours(mm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :]
    out[name] = c[::4].tolist()
    for j, p in enumerate(c[::40]):
        col = (0, 0, 255) if (j // 10) % 2 else (0, 255, 255)
        cv2.circle(vis, tuple(int(v) for v in p), 6, col, -1)
        if j % 10 == 0: cv2.putText(vis, '%s%d' % (name, j*10), (int(p[0])+8, int(p[1])), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 255, 0), 3)
json.dump(out, open('wcont.json', 'w'))
cv2.imwrite('wcont_vis.jpg', cv2.resize(vis[200:1400, :], (1940, 400)))
cv2.imwrite('wcont_visL.jpg', cv2.resize(vis[250:1300, 0:2950], (1475, 525)))
cv2.imwrite('wcont_visR.jpg', cv2.resize(vis[250:1300, 2870:5820], (1475, 525)))
