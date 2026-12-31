# Centre CKPT_Glareshield: its section self-intersects - the navy face top and the horizontal underside rise up to 2.3 cm through the
# straight black top ramp (worst at |BL| 0.45).  Fix: lower every face / underside vertex that is above the ramp to 3 mm under it.
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/v124/gs2')
from objs import Z, polys, META
def ramp_fn(co, P, ML):
    """WL of the top (M_GS_Top) surface above (BL, STA): ray cast straight up through the M_GS_Top triangles"""
    T = []
    for L, mn in zip(P, ML):
        if mn != 'M_GS_Top': continue
        for j in range(1, len(L) - 1): T.append(co[[L[0], L[j], L[j + 1]]])
    T = np.array(T)
    def f(x, y):
        o = np.array([x, y, 2.5]); d = np.array([0, 0, 1.0]); v0, v1, v2 = T[:, 0], T[:, 1], T[:, 2]; e1 = v1 - v0; e2 = v2 - v0
        pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - v0
        u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ d) * inv; t = (e2 * qv).sum(1) * inv
        h = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0)
        return float(2.5 + t[h].max()) if h.any() else None          # the highest top surface above (the ramp, or the lip top)
    return f
def clamp(co, P, ML, gap=0.003):
    f = ramp_fn(co, P, ML); co2 = co.copy(); moved = {}
    idx = sorted({i for L, mn in zip(P, ML) if mn in ('M_CkGlare', 'M_GS_Under') for i in L})
    for i in idx:
        x = co[i, 0]; z = f(x - np.sign(x) * 0.002, co[i, 1])              # a hair inboard: the |BL| 0.47 boundary column sits on the strip's edge
        if z is not None and co[i, 2] > z - gap: co2[i, 2] = z - gap; moved[i] = co[i, 2] - co2[i, 2]
    return co2, moved
if __name__ == '__main__':
    co = Z['CKPT_Glareshield__co'].astype(float); P, ML = polys('CKPT_Glareshield')
    co2, mv = clamp(co, P, ML)
    d = np.array(list(mv.values())); print('moved', len(mv), 'max %.4f' % d.max() if len(d) else '')
    for b in (0.0, 0.15, 0.3, 0.45):
        ii = [i for i in mv if abs(abs(co[i, 0]) - b) < 0.02]
        if ii: print(' BL %.2f: n %d, max drop %.1f mm' % (b, len(ii), 1000 * max(mv[i] for i in ii)))
    np.save('gs_center_clamped_co.npy', co2)
