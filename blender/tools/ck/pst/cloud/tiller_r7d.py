# Tiller r7 (2026-10-21, the author: "The tiller and light can use another pass").  Keeps the v5 swan-neck line (the author liked it) and its
# height / reach, but follows the photos (TMJ Fig. 5 at 1536 px, tan UHQ, blue front):
#   - one smooth body: a wide rounded collar on the console (no stacked drum) that flows into the neck with a short concave flare,
#   - a straight, slimmer neck (~23 mm) and a slimmer grip (~22 mm wide / tall near the bend, ~14 mm before the nose; v5 was 36 x 30),
#   - the grip droops slightly to the nose; the push button stays at the tip (separate object, rebuilt in Blender on the new nose).
# Output (tiller local frame: +X grip, Z up, origin on the console top): verts / quads + material index (0 gap ring, 2 body).
import numpy as np, json, math, sys
from scipy.interpolate import PchipInterpolator as PCH
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/do328/pst/til/tiller_r7d.json'
def catmull(P, n):
    P = np.asarray(P, float); P = np.vstack([P[0], P, P[-1]]); out = []
    seg = len(P) - 3
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n // seg, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2]); return np.array(out)
CTRL = [(0.0, 0, -0.003), (0.0, 0, 0.020), (0.0003, 0, 0.050), (0.0008, 0, 0.078), (0.0030, 0, 0.096), (0.0110, 0, 0.1110),
        (0.0250, 0, 0.1180), (0.0450, 0, 0.1150), (0.0650, 0, 0.1085), (0.0820, 0, 0.1025), (0.0905, 0, 0.0995)]
C = catmull(CTRL, 250)
L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
# section half-sizes (a = across / local y, b = in the bend plane) as a function of the centreline point
def stem_r(z):                       # collar + flare + neck (round)
    Z = [-0.003, 0.000, 0.004, 0.008, 0.013, 0.020, 0.030, 0.040, 0.050, 0.060, 0.070, 0.080, 0.090]      # v5 trumpet, rounded lip
    R = [0.0305, 0.0312, 0.0316, 0.0310, 0.0296, 0.0285, 0.0262, 0.0234, 0.0198, 0.0164, 0.0141, 0.0129, 0.0125]
    return float(PCH(Z, R)(np.clip(z, Z[0], Z[-1])))
def sec_ab(p, s):
    x, z = p[0], p[2]
    if x < 0.004:                    # stem
        r = stem_r(z); return r, r
    # grip: across a, bend-plane b; blend from the neck (0.0117) through the bend
    X = [0.004, 0.012, 0.020, 0.035, 0.050, 0.065, 0.075, 0.083, 0.088, 0.0905]
    A = [0.0125, 0.0130, 0.0133, 0.0134, 0.0136, 0.0134, 0.0125, 0.0108, 0.0092, 0.0080]   # r7d: grip stays full to a short nose (UHQ / TMJ)
    B = [0.0125, 0.0128, 0.0128, 0.0127, 0.0128, 0.0126, 0.0117, 0.0100, 0.0086, 0.0075]
    xc = np.clip(x, X[0], X[-1]); return float(PCH(X, A)(xc)), float(PCH(X, B)(xc))
NSEG = 32
# rotation-minimising frames along the centreline
T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
Nf = np.zeros_like(C); Nf[0] = [1.0, 0, 0]
for i in range(1, len(C)):
    v = Nf[i - 1] - T[i] * (Nf[i - 1] @ T[i]); Nf[i] = v / np.linalg.norm(v)
Bf = np.cross(T, Nf)
V = []; rings = []
for i, (p, t, n, b) in enumerate(zip(C, T, Nf, Bf)):
    a, bb = sec_ab(p, L[i]); ring = []
    for k in range(NSEG):
        th = 2 * math.pi * k / NSEG; c, s = math.cos(th), math.sin(th)
        # slightly squarer section on the grip (superellipse, top a little flatter: UHQ top ridge highlight)
        e = 2.0 + 0.3 * min(1.0, max(0.0, (p[0] - 0.004) / 0.026))
        cx = np.sign(c) * abs(c) ** (2 / e); sy = np.sign(s) * abs(s) ** (2 / e)
        q = p + n * (bb * cx) + b * (a * sy)
        ring.append(len(V)); V.append(q)
    rings.append(ring)
F = []; M = []
for i in range(len(rings) - 1):
    for k in range(NSEG):
        k2 = (k + 1) % NSEG; F.append([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]]); M.append(2)
# nose cap: rounded dome over the last ring (closed by a fan of shrinking rings)
p, t, n, b = C[-1], T[-1], Nf[-1], Bf[-1]; a, bb = sec_ab(p, L[-1]); last = rings[-1]
for j, (f, adv) in enumerate([(0.86, 0.0022), (0.62, 0.0038), (0.32, 0.0047)]):
    ring = []
    for k in range(NSEG):
        th = 2 * math.pi * k / NSEG; q = p + t * adv + n * (bb * f * math.cos(th)) + b * (a * f * math.sin(th)); ring.append(len(V)); V.append(q)
    for k in range(NSEG):
        k2 = (k + 1) % NSEG; F.append([last[k], last[k2], ring[k2], ring[k]]); M.append(2)
    last = ring
tip = len(V); V.append(p + t * 0.0050)
for k in range(NSEG): F.append([last[k], last[(k + 1) % NSEG], tip]); M.append(2)
# gap ring on the console top (dark annulus r 32.4 .. 34.5 mm, 0.2 mm above the console)
o = len(V); NG = 64
for k in range(NG):
    th = 2 * math.pi * k / NG; V.append((0.0324 * math.cos(th), 0.0324 * math.sin(th), 0.0002)); V.append((0.0345 * math.cos(th), 0.0345 * math.sin(th), 0.0002))
for k in range(NG):
    k2 = (k + 1) % NG; F.append([o + 2 * k, o + 2 * k + 1, o + 2 * k2 + 1, o + 2 * k2]); M.append(0)
V = np.array(V)
nose = {'tip': (C[-1] + T[-1] * 0.0050).tolist(), 'axis': T[-1].tolist(), 'r_end': float(sec_ab(C[-1], 0)[0])}
json.dump({'V': V.round(6).tolist(), 'F': F, 'M': M, 'mats': ['M_TIL_Gap', 'M_TIL_Black', 'M_TIL_Body'], 'nose': nose,
           'dims': {'height': float(V[:, 2].max()), 'reach': float(V[:, 0].max()), 'collar_r': 0.0316, 'neck_r': 0.0125}}, open(OUT, 'w'))
print('verts', len(V), 'faces', len(F), 'height %.4f reach %.4f' % (V[:, 2].max(), V[:, 0].max()), 'nose', np.round(nose['tip'], 4))
