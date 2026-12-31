# skin maps r4 (2026-11-13): nose curves in the fsurf2 frame (smoothed zc) -> sv/nose_curves_r4.json
#  L_NOSE: traced (STA, th about the OLD zc) -> 3D on the skin table -> smoothing spline WL(STA) -> polar angle per 10 mm in the new frame
#  S_NOSE_R0 / R1 / R2: traced points -> 3D -> new-frame angle -> polynomial th(STA) (deg 1 / 2 / 2), 10 mm samples
#  J_FR10: traced points -> 3D -> new-frame angle -> quadratic STA(th), 0.5 deg samples
import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/skin/sv')
import fsurf as F1, fsurf2 as F2
from scipy.interpolate import UnivariateSpline
L = json.load(open('/home/claude/do328/skin/sv/skin_layout_v1.json'))
def Rb(F, y, th):
    i = int(np.clip(np.searchsorted(F.Y, y) - 1, 0, len(F.Y) - 2)); t = (y - F.Y[i]) / (F.Y[i + 1] - F.Y[i])
    jf = (math.radians(th) + math.pi) / (2 * math.pi) * F.NB - 0.5; j = int(math.floor(jf)); u = jf - j
    R = F._R; r0 = R[i, j % F.NB] * (1 - u) + R[i, (j + 1) % F.NB] * u; r1 = R[i + 1, j % F.NB] * (1 - u) + R[i + 1, (j + 1) % F.NB] * u
    return r0 * (1 - t) + r1 * t
def to3d(F, s_mm, th):
    y = s_mm / 1000; zc = np.interp(y, F.Y, F.ZC); r = Rb(F, y, th)
    return np.array([r * math.sin(math.radians(th)), y, zc + r * math.cos(math.radians(th))])
def th_new(p):
    return math.degrees(math.atan2(p[0], p[2] - np.interp(p[1], F2.Y, F2.ZC)))
def th_for_wl(s_mm, wl, lo=60, hi=125):
    y = s_mm / 1000; zc = np.interp(y, F2.Y, F2.ZC); tt = np.linspace(lo, hi, 2601)
    z = np.array([zc + Rb(F2, y, t) * math.cos(math.radians(t)) for t in tt]); return tt[np.argmin(np.abs(z - wl))]
out = {}
pts = np.array([l for l in L['laps'] if l['id'] == 'L_NOSE'][0]['pts'], float)
wl = np.array([to3d(F1, s, t)[2] for s, t in pts]); sp = UnivariateSpline(pts[:, 0], wl, k=3, s=len(wl) * 0.003 ** 2)
ss = np.arange(pts[0, 0], pts[-1, 0] + 0.1, 10.0); out['L_NOSE'] = np.c_[ss, [th_for_wl(s, sp(s)) for s in ss]]
for rid, deg in (('S_NOSE_R0', 1), ('S_NOSE_R1', 2), ('S_NOSE_R2', 2)):
    p = np.array([r for r in L['stringer_rows'] if r['id'] == rid][0]['pts'], float)
    tn = np.array([th_new(to3d(F1, s, t)) for s, t in p]); c = np.polyfit(p[:, 0], tn, deg)
    s2 = np.arange(p[0, 0], p[-1, 0] + 0.1, 10.0); out[rid] = np.c_[s2, np.polyval(c, s2)]
p = np.array([j for j in L['joints'] if j['id'] == 'J_FR10'][0]['pts'], float)
tn = np.array([th_new(to3d(F1, s, t)) for s, t in p]); c = np.polyfit(tn, p[:, 0], 2)
tt = np.arange(tn.min(), tn.max() + 0.01, 0.5); out['J_FR10'] = np.c_[np.polyval(c, tt), tt]
json.dump({k: v.round(3).tolist() for k, v in out.items()}, open('/home/claude/do328/skin/sv/nose_curves_r4.json', 'w'))
print({k: len(v) for k, v in out.items()})
