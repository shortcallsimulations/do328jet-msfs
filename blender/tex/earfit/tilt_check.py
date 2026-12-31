# Which ear-face tilt makes the photo's sticker a rectangle?  Plane through the cast top edge (TL-TR on the model lip), rotated about
# that edge by theta from the model's fitted plane; the photo's bottom corners are intersected with it and tested for squareness.
import json, sys, numpy as np
exec(open('flat_sheet.py').read().split('# height field')[0])
def ray(px):
    d = Rc.T @ np.array([(px[0]-Wp/2)/f, (px[1]-Hp/2)/f, 1.0]); return d/np.linalg.norm(d)
t = (cTR-cTL)/np.linalg.norm(cTR-cTL); nP = n0-(n0 @ t)*t; nP /= np.linalg.norm(nP); bP = np.cross(t, nP)
rows = []
for th in np.radians(np.arange(-60, 61, 2.0)):
    n = np.cos(th)*nP+np.sin(th)*bP
    Q = {}
    for k, px in (('BL', BL), ('BR', BR), ('BLm', BOT[1]), ):
        d = ray(px); s = ((cTL-Cc) @ n)/(d @ n); Q[k] = Cc+s*d
    a1 = np.degrees(np.arccos(np.clip((Q['BL']-cTL) @ t/np.linalg.norm(Q['BL']-cTL), -1, 1)))
    a2 = np.degrees(np.arccos(np.clip((Q['BR']-cTR) @ (-t)/np.linalg.norm(Q['BR']-cTR), -1, 1)))
    L1, L2 = np.linalg.norm(Q['BL']-cTL)*1000, np.linalg.norm(Q['BR']-cTR)*1000
    rows.append((np.degrees(th), a1, a2, L1, L2, n))
best = min(rows, key=lambda r: (r[1]-90)**2+(r[2]-90)**2+((r[3]-r[4])/2)**2)
for r in rows[::3]: print('theta %5.0f  angle TL %5.1f  TR %5.1f  left %6.1f  right %6.1f mm' % r[:5])
print('best theta %.0f deg: TL %.1f TR %.1f, left %.1f right %.1f mm, normal %s (model plane %s), top edge %.1f mm' % (
      best[0], best[1], best[2], best[3], best[4], np.round(best[5], 3), np.round(n0, 3), np.linalg.norm(cTR-cTL)*1000))
