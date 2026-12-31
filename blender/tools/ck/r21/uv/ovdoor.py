# r21: overlap census restricted to the door panels (DOOR_Service_R / DOOR_Baggage_L) against the skin, 2K.
import numpy as np, json, sys
d = np.load(sys.argv[1]); P = d['P'].astype(np.float64); UV = d['UV'].astype(np.float64); PART = d['PART']; names = [str(n) for n in d['names']]
N = 2048
def tri_texels(ids):
    out = {}
    for t in ids:
        T = np.stack([UV[t, :, 0] * N - 0.5, (1 - UV[t, :, 1]) * N - 0.5], -1)
        x0, x1 = int(np.floor(T[:, 0].min())), int(np.ceil(T[:, 0].max())); y0, y1 = int(np.floor(T[:, 1].min())), int(np.ceil(T[:, 1].max()))
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        def e(a, b): return (T[b, 0] - T[a, 0]) * (gy - T[a, 1]) - (T[b, 1] - T[a, 1]) * (gx - T[a, 0])
        e0, e1, e2 = e(0, 1), e(1, 2), e(2, 0)
        ins = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
        for yy, xx in zip(gy[ins], gx[ins]): out.setdefault((yy, xx), []).append(t)
    return out
def nrm(t):
    a, b, c = P[t]; n = np.cross(b - a, c - a); n /= np.linalg.norm(n) + 1e-12; cc = P[t].mean(0)
    rad = np.array([cc[0] - (0.026 * cc[1] - 0.366), 0, cc[2] - (0.0582 * cc[1] + 1.6357)]); rad /= np.linalg.norm(rad); return float(n @ rad)
for door in ('DOOR_Baggage_L', 'DOOR_Service_R'):
    di = names.index(door); si = names.index('FUS_Fuselage')
    dt = np.nonzero(PART == di)[0]; DT = tri_texels(dt)
    uvb = (UV[dt, :, 0].min() - 0.01, UV[dt, :, 0].max() + 0.01, UV[dt, :, 1].min() - 0.01, UV[dt, :, 1].max() + 0.01)
    st = np.nonzero((PART == si) & (UV[:, :, 0].min(1) < uvb[1]) & (UV[:, :, 0].max(1) > uvb[0]) & (UV[:, :, 1].min(1) < uvb[3]) & (UV[:, :, 1].max(1) > uvb[2]))[0]
    ST = tri_texels(st)
    ov = [(k, DT[k], ST[k]) for k in DT if k in ST]
    far = [(k, a, b) for k, a, b in ov if np.linalg.norm(P[a[0]].mean(0) - P[b[0]].mean(0)) > 0.02]
    print(door, 'door texels', len(DT), 'overlap', len(ov), 'far (>2cm)', len(far))
    dn = [nrm(a[0]) for k, a, b in far]; sn = [nrm(b[0]) for k, a, b in far]
    if far:
        print('  door tri normal.rad: min %.2f max %.2f; skin tri normal.rad: min %.2f max %.2f' % (min(dn), max(dn), min(sn), max(sn)))
        for k, a, b in far[:6]: print('  uv', round(k[1] / N, 4), round(1 - k[0] / N, 4), 'door', P[a[0]].mean(0).round(3), round(nrm(a[0]), 2), 'skin', P[b[0]].mean(0).round(3), round(nrm(b[0]), 2))
