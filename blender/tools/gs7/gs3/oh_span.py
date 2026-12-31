# Overhang depth along the span from the straight-on photo alone (it looks up into the underside at ~7 deg; the seat photo sees it at
# ~3.5 deg, so it carries little depth information).  Crease = front ray x face plane (STA 3.37, the FGP face); bead bottom = front
# ray x a level underside at the crease height (+ rise r).  The seat photo is used as a check: predicted vs measured pixel gap between
# the bead bottom and the crease (relative, so camera rotation errors cancel).
import numpy as np, json
exec(open('gs3/overhang.py').read().split("if __name__ == '__main__':")[0])
exec(open('gs3/overhang.py').read().split('# ---------------------------------------------------------------- triangulation')[1])
d = json.load(open('gs3/overhang_px.json')); fr = d['front']; uq = d['uhq']
fx = np.array([r['x'] for r in fr], float); fcr = medf([r['cr'] for r in fr], 2); fbb = medf([r['bb'] for r in fr], 2); ftop = medf([r['top'] for r in fr], 2)
ux = np.array([r['x'] for r in uq], float); ucr = medf([r['cr'] for r in uq], 4); ubb = medf([r['bb'] for r in uq], 4)
FACE = 3.37
cr3 = []
for x, y in zip(fx, fcr):
    a, u = ray(CF, (x, y)); s = (FACE-a[1])/u[1]; cr3.append(a+s*u)
cr3 = np.array(cr3); o = np.argsort(cr3[:, 0]); cbl, cwl = cr3[o, 0], cr3[o, 2]
def onlevel(px, rise):
    a, u = ray(CF, px); z = None
    for _ in range(6):
        P = a+((z if z is not None else 2.83)-a[2])/u[2]*u if z is not None else a+(2.83-a[2])/u[2]*u
        z = np.interp(P[0], cbl, cwl)+rise
    return a+(z-a[2])/u[2]*u
rows = []
for i, x in enumerate(fx):
    C = cr3[i]
    for rise in (0.0, 0.004):
        B = onlevel((x, fbb[i]), rise)
        if rise == 0.0: B0 = B
    B4 = B
    # seat-photo check at the crease's BL: measured gap vs predicted gap (level underside)
    qc = proj(CU, C); qb = proj(CU, np.array([C[0], B0[1], B0[2]]))
    meas = np.interp(qc[0], ux, ucr)-np.interp(qc[0], ux, ubb)
    rows.append(dict(x=int(x), BL=round(-C[0], 3), crease_WL=round(C[2], 4), lip_STA=round(B0[1], 4), lip_WL=round(B0[2], 4),
                     depth_cm=round((B0[1]-FACE)*100, 1), depth_rise4_cm=round((B4[1]-FACE)*100, 1),
                     seat_gap_pred=round(qc[1]-qb[1], 1), seat_gap_meas=round(meas, 1)))
json.dump(rows, open('gs3/oh_span.json', 'w'), indent=0)
for r in rows[::4]: print(r)
