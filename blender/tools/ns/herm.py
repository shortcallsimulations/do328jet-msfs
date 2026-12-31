# Hermite cheek patch: per ring, replace the curve between the cheek start (glazing land edge / crown / side-window band) and the
# max-breadth point by a C1 cubic Hermite whose handle length (fullness) is lam_old(STA) + dlam(STA).
import json, math, numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize_scalar
import bump as BP
Y, TH, X0, Z0, ZCr = BP.Y, BP.TH, BP.X0, BP.Z0, BP.ZCr
KA = BP.theta_a()
def herm(P0, m0, P1, m1, t):
    t = t[:, None]; h00 = 2*t**3-3*t**2+1; h10 = t**3-2*t**2+t; h01 = -2*t**3+3*t**2; h11 = t**3-t**2
    return h00*P0+h10*m0+h01*P1+h11*m1
def ring_setup(i, extra_deg=6.0):
    k0 = int(np.searchsorted(TH, KA[i]+math.radians(1.0)))
    kmax = int(np.argmax(X0[i])); k1 = min(int(np.searchsorted(TH, TH[kmax]+math.radians(extra_deg))), len(TH)-3)
    P = np.c_[X0[i], Z0[i]]
    def tan(k):
        a, b = P[max(k-1, 0)], P[min(k+1, len(TH)-1)]; d = b-a; return d/np.linalg.norm(d)
    t0 = tan(k0) if k0 > 0 else np.array([1.0, 0.0])
    return k0, k1, P[k0], t0, P[k1], tan(k1)
def curve(i, lam, n=400):
    k0, k1, P0, t0, P1, t1 = ring_setup(i); L = np.linalg.norm(P1-P0)
    C = herm(P0, lam*L*t0, P1, lam*L*t1, np.linspace(0, 1, n)); return k0, k1, C
def resample(i, C, k0, k1):
    zc = ZCr[i]; th = np.arctan2(C[:, 0], C[:, 1]-zc); r = np.hypot(C[:, 0], C[:, 1]-zc); o = np.argsort(th)
    return np.interp(TH[k0:k1+1], th[o], r[o])
LAM_OLD = np.full(len(Y), np.nan)
def lam_old(i):
    k0, k1, *_ = ring_setup(i); r_old = np.hypot(X0[i, k0:k1+1], Z0[i, k0:k1+1]-ZCr[i])
    f = lambda lam: np.mean((resample(i, curve(i, lam)[2], k0, k1)-r_old)**2)
    res = minimize_scalar(f, bounds=(0.3, 3.0), method='bounded'); return res.x, math.sqrt(res.fun)
def build(KY, DL, y_lo=1.6, y_hi=4.6):
    cs = CubicSpline(KY, DL, bc_type='clamped')
    X = X0.copy(); Z = Z0.copy(); info = {}
    for i, y in enumerate(Y):
        if not (y_lo < y < y_hi): continue
        if np.isnan(LAM_OLD[i]): LAM_OLD[i] = lam_old(i)[0]
        dl = float(cs(y)) if KY[0] < y < KY[-1] else 0.0
        if abs(dl) < 1e-6: continue
        k0, k1, C = curve(i, LAM_OLD[i]+dl); r = resample(i, C, k0, k1)
        r_old = np.hypot(X0[i, k0:k1+1], Z0[i, k0:k1+1]-ZCr[i])
        # blend from the old radius to the Hermite one by |dl| (dl==0 -> exactly the old surface even where the fit is imperfect)
        w = min(1.0, abs(dl)/0.15); rn = r_old + w*(r - r_old) if dl > 0 else r_old + w*(r-r_old)
        X[i, k0:k1+1] = rn*np.sin(TH[k0:k1+1]); Z[i, k0:k1+1] = ZCr[i]+rn*np.cos(TH[k0:k1+1])
    return X, Z
