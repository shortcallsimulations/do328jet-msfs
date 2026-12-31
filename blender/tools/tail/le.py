import numpy as np, cv2, json
from topline import cam, proj, ray_bl0
LE = lambda z: 18.4991 + (z-4.5)/1.285
out = {}
for name, fn in [('bada', 'bada.jpg'), ('ljr', 'ljr.jpg')]:
    R,t,K,W,H,p = cam('cam_%s.json'%name); img = cv2.imread(fn); hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    yel = cv2.inRange(hsv, (8 if name=='ljr' else 18, 90, 110), (38, 255, 255))
    wht = cv2.inRange(hsv, (0, 0, 175), (180, 45, 255)) if name == 'bada' else cv2.inRange(hsv, (95, 0, 120), (130, 60, 215))*0
    m = cv2.morphologyEx(cv2.bitwise_or(yel, wht), cv2.MORPH_OPEN, np.ones((3,3), np.uint8))
    rows = []
    for z in np.arange(4.4, 7.3, 0.1):
        ua, v = proj(R,t,K,(0, LE(z)-0.8, z)); ub, _ = proj(R,t,K,(0, LE(z)+0.6, z)); v = int(round(v))
        seg = m[v, int(ua):int(ub)] > 0; idx = None
        for i in range(len(seg)-4):
            if seg[i:i+4].all(): idx = i; break
        if idx is None: continue
        u = int(ua) + idx
        P = ray_bl0(R,t,K, u-0.5, v)
        rows.append((round(float(z),2), round(float(P[1]),3), round(float(P[2]),3), round(float(P[1]-LE(P[2])),3)))
    out[name] = rows
    print(name); [print('  WL %.2f -> photo LE STA %.3f (WL %.3f)  photo - model %+.3f' % r) for r in rows]
json.dump(out, open('le_photo.json','w'))
