# NS4c (2026-10-18, the author chose option A): NS4b + a locally shorter land-edge taper below each windshield lower-outboard corner, so the
# lifted cockpit's PFD bezel top-outboard corner fits under the skin.  Same base field as NS4/NS4b (NS1 x1.35, Gaussian 8 deg / 0.10 m,
# 3 passes, x K); the C1 smoothstep taper from the continuous land / side-window edge is TAPER deg (24) except around STA YC, where it
# shrinks to TMIN deg (Gaussian in STA, sigma SY).  Writes nose_surface_ns4c.json + _ns4c_field.json.
import sys, os, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns')
import ns4
from scipy.ndimage import gaussian_filter
Y, TH, X0, Z0, ZC, R0 = ns4.Y, ns4.TH, ns4.X0, ns4.Z0, ns4.ZC, ns4.R0
TAPER = float(os.environ.get('TAPER', '24')); TMIN = float(os.environ.get('TMIN', '6')); YC = float(os.environ.get('YC', '3.16'))
SY = float(os.environ.get('SY', '0.09')); K = float(os.environ.get('K', '1.1')); KLOC = float(os.environ.get('KLOC', '1.0'))
def build():
    ka = ns4.theta_a_cont(); kas = ka.copy(); nz = ka > 0; kas[nz] = gaussian_filter(ka, 2.0)[nz]
    F1 = json.load(open('/home/claude/do328/ns/_ns_field.json')); dr1 = np.array(F1['R1'])-R0
    dy = np.median(np.diff(Y)); dth = np.median(np.diff(TH))
    drs = 1.35*dr1
    for _ in range(3): drs = gaussian_filter(drs, sigma=(0.10/dy, math.radians(8)/dth), mode='nearest')
    drs = np.maximum(drs, 0)
    g = np.exp(-((Y-YC)/SY)**2)
    tap = TAPER-(TAPER-TMIN)*g; kk = K*(1+(KLOC-1)*g)
    W = np.zeros_like(R0)
    for i in range(len(Y)):
        u = np.clip((TH-kas[i])/math.radians(tap[i]), 0, 1); W[i] = u*u*(3-2*u)
    R4 = R0 + kk[:, None]*drs*W; R4[:, 0] = R0[:, 0]; R4[:, -1] = R0[:, -1]
    same = np.abs(R4-R0).max(1) < 2e-5; R4[same] = R0[same]
    return R4, kas, drs, tap, same
def build_smoothed(sm=(4.0, 1.0), scale=1.5):
    # NS4d: the NS4c change against NS4b, Gaussian-smoothed (sm = sigma rings, sigma polar nodes) and rescaled - removes the ring-to-ring
    # ripple of the base field that the short taper exposed (STA 2nd difference 5.9 -> 0.8 mm) while keeping the PFD corner 8 mm inside
    R4, kas, drs, tap, same = build()
    Fb = json.load(open('/home/claude/do328/ns/_ns4b_field.json')); Rb = np.array(Fb['R1'])
    D = np.maximum(gaussian_filter(R4-Rb, sigma=sm, mode='nearest'), 0)*scale
    R = Rb+D; R[:, 0] = R0[:, 0]; R[:, -1] = R0[:, -1]
    same = np.abs(R-R0).max(1) < 2e-5
    return R, kas, drs, tap, same
if __name__ == '__main__':
    import smoothdr as SD
    if os.environ.get('SMOOTH'):
        sm = tuple(float(v) for v in os.environ['SMOOTH'].split(',')); R4, kas, drs, tap, same = build_smoothed(sm, float(os.environ.get('SCALE', '1.5')))
    else:
        R4, kas, drs, tap, same = build()
    X, Z = SD.to_xz(R4); X[same] = X0[same]; Z[same] = Z0[same]
    tag = os.environ.get('OUT', 'ns4c')
    json.dump(dict(Y=Y.tolist(), TH=TH.tolist(), X=X.round(5).tolist(), Z=Z.round(5).tolist(),
                   note=('nose-shoulder %s (2026-10-18): ' % os.environ.get('OUT', 'ns4c'))+'NS4b (NS1 field x1.35, Gaussian 8 deg / 0.10 m x3, x%.2f, C1 smoothstep %.0f deg from the continuous land / side-window edge) with the taper shortened to %.1f deg around STA %.2f (Gaussian sigma %.2f m, local K x%.2f) so the lifted cockpit PFD corner fits under the skin below each windshield lower-outboard corner' % (K, TAPER, TMIN, YC, SY, KLOC) + ('; change vs NS4b smoothed sigma %s and x%s (NS4d)' % (os.environ.get('SMOOTH'), os.environ.get('SCALE')) if os.environ.get('SMOOTH') else '')),
              open('/home/claude/do328/ns/nose_surface_%s.json' % tag, 'w'), separators=(',', ':'))
    json.dump(dict(Y=Y.tolist(), TH=TH.tolist(), ZC=ZC.tolist(), R0=R0.round(6).tolist(), R1=R4.round(6).tolist()), open('/home/claude/do328/ns/_%s_field.json' % tag, 'w'), separators=(',', ':'))
    np.save('/home/claude/do328/ns/_%s_R.npy' % tag, R4)
    print('written', tag)
