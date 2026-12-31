# fuselage outer-skin surface from the device sections (_fus_sections.json: STA 1.55..21.55 step 0.05, 180 polar bins about (0, zc))
import json, math, numpy as np
S = json.load(open('/home/claude/do328/skin/sv/_fus_sections.json'))
Y = np.array(S['Y']); NB = S['NB']
TH = -math.pi + (np.arange(NB) + 0.5) * 2 * math.pi / NB          # bin centres (atan2(x, z-zc): 0 = top, +90 = LH side, +-180 = bottom)
X = np.full((len(Y), NB), np.nan); Z = np.full((len(Y), NB), np.nan); ZC = np.full(len(Y), np.nan)
for i, s in enumerate(S['sec']):
    if s is None: continue
    ZC[i] = s['zc']
    X[i] = [np.nan if v is None else v for v in s['x']]; Z[i] = [np.nan if v is None else v for v in s['z']]
_ok = ~np.isnan(ZC); ZC = np.interp(Y, Y[_ok], ZC[_ok])
# fsurf2 (2026-11-13, skin maps r4): the section centre zc(STA) of the nose (STA < 5.2) is jumpy (+-5..10 mm steps where the cockpit
# glazing / openings cut the sections, e.g. 3.75 / 3.80, 4.30 / 4.35, 4.80 / 4.85) and every line drawn at a constant / traced polar angle
# about it inherited the steps (the wavy nose lap).  Robust cubic smoothing spline for STA <= 4.6, smoothstep blend to the original
# (already smooth) zc over 4.6-5.2; positions (X, Z) stay the mesh's own - only the polar parametrisation changes.
ZC_RAW = ZC.copy()
def _smooth_zc(Y, Z):
    from scipy.interpolate import UnivariateSpline
    m = Y <= 5.6; y = Y[m]; z = Z[m]; w = np.ones(len(y))
    for _it in range(8):
        sp = UnivariateSpline(y, z, w=w, k=3, s=len(y) * 0.0015 ** 2)
        r = z - sp(y); sig = 1.4826 * np.median(np.abs(r)); w = 1.0 / np.maximum(1.0, np.abs(r) / max(2.5 * sig, 0.001))
    out = Z.copy(); t = np.clip((Y - 4.6) / 0.6, 0, 1); b = t * t * (3 - 2 * t)
    out[m] = sp(y) * (1 - b[m]) + Z[m] * b[m]
    return out
ZC = _smooth_zc(Y, ZC)
# fill empty polar bins (coarse mesh / openings) by periodic interpolation of the radius, empty sections from their neighbours
_R = np.hypot(X, Z - ZC[:, None])
for _i in range(len(Y)):
    _m = ~np.isnan(_R[_i])
    if _m.sum() >= 8:
        _t = TH[_m]; _r = _R[_i, _m]
        _R[_i] = np.interp(TH, np.r_[_t - 2 * math.pi, _t, _t + 2 * math.pi], np.r_[_r, _r, _r])
    else: _R[_i] = np.nan
_rows = ~np.isnan(_R[:, 0])
for _j in range(NB): _R[:, _j] = np.interp(Y, Y[_rows], _R[_rows, _j])
X = _R * np.sin(TH)[None, :]; Z = ZC[:, None] + _R * np.cos(TH)[None, :]
def section(y):
    """outer skin polyline at STA y (interpolated between the two neighbouring sections, per bin); returns (N,3), polar angles"""
    i = int(np.clip(np.searchsorted(Y, y) - 1, 0, len(Y) - 2)); t = (y - Y[i]) / (Y[i + 1] - Y[i])
    x = X[i] * (1 - t) + X[i + 1] * t; z = Z[i] * (1 - t) + Z[i + 1] * t
    ok = ~np.isnan(x)
    return np.stack([x[ok], np.full(ok.sum(), y), z[ok]], 1), TH[ok]
def at(y, th_deg):
    """skin point at STA y, polar angle th (deg, 0 top, 90 LH, 180 bottom) - nearest valid bin, linear in y"""
    j = int(((math.radians(th_deg) + math.pi) / (2 * math.pi) * NB)) % NB
    i = int(np.clip(np.searchsorted(Y, y) - 1, 0, len(Y) - 2)); t = (y - Y[i]) / (Y[i + 1] - Y[i])
    for dj in (0, 1, -1, 2, -2, 3, -3):
        jj = (j + dj) % NB
        if not (np.isnan(X[i, jj]) or np.isnan(X[i + 1, jj])):
            return np.array([X[i, jj] * (1 - t) + X[i + 1, jj] * t, y, Z[i, jj] * (1 - t) + Z[i + 1, jj] * t])
    return None
# frame stations (mm): FR1-FR15 from the Nose.png drawing; FR15/22/35/45 from TMJ section joints; FR16-21, FR23-34, FR36-44 = equal pitch (ESTIMATED)
FR = {'FR1': 2050, 'FR2': 2271, 'FR3': 2492, 'FR4': 2770, 'FR5': 2965, 'FR6': 3230, 'FR7': 3491.5, 'FR8': 3785, 'FR9': 4150, 'FR10': 4480,
      'FR10A': 4544, 'FR11': 4890, 'FR12': 5080, 'FR13': 5468, 'FR14': 5856, 'FR14A': 6016, 'FR15': 6411}
FR_SRC = {k: 'drawing' for k in FR}
for n in range(16, 22): FR['FR%d' % n] = 6411 + (n - 15) * (9176 - 6411) / 7; FR_SRC['FR%d' % n] = 'estimated (equal pitch FR15-FR22)'
FR['FR22'] = 9176; FR_SRC['FR22'] = 'drawing'
for n in range(23, 35): FR['FR%d' % n] = 9176 + (n - 22) * (14391 - 9176) / 13; FR_SRC['FR%d' % n] = 'estimated (equal pitch FR22-FR35)'
FR['FR35'] = 14391; FR_SRC['FR35'] = 'drawing'
for n in range(36, 45): FR['FR%d' % n] = 14391 + (n - 35) * (17976.5 - 14391) / 10; FR_SRC['FR%d' % n] = 'estimated (equal pitch FR35-FR45)'
FR['FR45'] = 17976.5; FR_SRC['FR45'] = 'drawing'
def r_skin(y, th):
    """skin radius about (0, zc(y)) at STA y, polar angle th (rad); also returns zc"""
    i = int(np.clip(np.searchsorted(Y, y) - 1, 0, len(Y) - 2)); t = (y - Y[i]) / (Y[i + 1] - Y[i])
    f = (th + math.pi) / (2 * math.pi) * NB - 0.5; j0 = int(math.floor(f)) % NB; j1 = (j0 + 1) % NB; u = f - math.floor(f)
    def R(ii, jj):
        if np.isnan(X[ii, jj]): return np.nan
        return math.hypot(X[ii, jj], Z[ii, jj] - ZC[ii])
    r = (R(i, j0) * (1 - u) + R(i, j1) * u) * (1 - t) + (R(i + 1, j0) * (1 - u) + R(i + 1, j1) * u) * t
    zc = ZC[i] * (1 - t) + ZC[i + 1] * t
    return r, zc
def hit(cam, u, v, tmax=80.0):
    """photo pixel -> first skin intersection (point, STA mm, polar deg, WL) or None"""
    O, dvec = cam.ray(u, v); prev = None
    ts = np.arange(1.0, tmax, 0.01)
    for t in ts:
        P = O + dvec * t
        if not (Y[0] < P[1] < Y[-1]): prev = None; continue
        zc0 = float(np.interp(P[1], Y, ZC)); r, zc = r_skin(P[1], math.atan2(P[0], P[2] - zc0))
        if np.isnan(r): prev = None; continue
        th = math.atan2(P[0], P[2] - zc); rr = math.hypot(P[0], P[2] - zc); g = rr - r
        if g <= 0 and prev is not None:
            a, b = t - 0.01, t
            for _ in range(30):
                m = 0.5 * (a + b); Pm = O + dvec * m; rm, zcm = r_skin(Pm[1], math.atan2(Pm[0], Pm[2] - zc))
                if math.hypot(Pm[0], Pm[2] - zcm) - rm > 0: a = m
                else: b = m
            P = O + dvec * b; r, zc = r_skin(P[1], math.atan2(P[0], P[2] - zc))
            return P, P[1] * 1000, math.degrees(math.atan2(P[0], P[2] - zc)), P[2]
        prev = g
    return None
