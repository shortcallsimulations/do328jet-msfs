# Tiller r8 (2026-10-22, the author: "the shape of the tiller needs to be detailed as well" after the 90 deg rest heading).
# Shape from his photos (behind-the-seat photo = the bend plane nearly face-on; close-up from aft-inboard; TMJ p25):
#   - a round DRUM base in the gap ring (r 32 mm, vertical side, softly rounded top edge),
#   - the column rises from the drum's BACK half: its back is one straight vertical line from the console up into the bend,
#   - a big concave HEEL fillet on the handle side (and on both sides, smaller) sweeps the drum top up into the neck,
#   - a slim straight neck (~28 mm), a swan bend (tight inside radius, big rounded back), and a handle that is near-level on top
#     and tapers on its underside to a rounded nose carrying the black push button.
# Overall size kept (top ~128 mm, nose ~88 mm from the pivot: knob / clickspot positions stay); proportions follow the photos.
# Output (tiller local frame: +X handle, Z up, origin on the console top at the pivot) = same JSON layout as tiller_r7d.
import numpy as np, json, math, sys
from scipy.interpolate import PchipInterpolator as PCH
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/do328/pst/til/tiller_r8.json'
NSEG = 40
R0 = 0.0320                                  # drum radius (TMJ: drum ~52 px wide through the solved camera = r 32-33 mm)
XB_COL = -0.0300                             # straight back of the column (2 mm inside the drum edge)
NB, NA = 0.0135, 0.0125                      # neck half-sizes: in the bend plane / across (TMJ: the column reads chunky, ~40 x 25 mm lower down)
LEAN = 0.0040                                # the straight back leans back 4 mm between z 40 mm and the neck (behind photo / TMJ)
XC_N = XB_COL - LEAN + NB                    # neck centre x
ZN = 0.0900                                  # top of the heel sweep / foot of the straight neck
ZB0, RB = 0.0950, 0.0240                     # bend start, bend centreline radius (inside radius ~11 mm)
HC = [(XC_N + RB, ZB0 + RB), (0.0880, 0.1060)]   # handle centreline: bend end -> nose, 10 mm droop mostly near the nose (v5 line, gentler)
# bell foot (front = handle side) and sides: vertical drum side, rounded shoulder, concave sweep up into the neck
ZK = [-0.003, 0.018, 0.0215, 0.0240, 0.0265, 0.030, 0.036, 0.044, 0.054, 0.066, 0.076, 0.084, ZN]
XFK = [R0, R0, 0.0312, 0.0293, 0.0262, 0.0228, 0.0185, 0.0135, 0.0080, 0.0025, -0.0030, -0.0060, XC_N + NB]
WK = [R0, R0, 0.0313, 0.0298, 0.0278, 0.0258, 0.0233, 0.0208, 0.0182, 0.0158, 0.0140, 0.0130, NA]
# r8b: the photos show a chunky trumpet column (at mid-height about 2/3 of the drum width, TMJ) - the flare runs all the way up
# (TMJ p25 / behind photo: a distinct drum with a crisp top rim ~25 mm up; the heel sweep starts from its top)
def sstep(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- stem (horizontal sections, z = -3 mm .. ZN)
def stem_ext(z):
    """back x, front x, side half-width of the horizontal section at height z"""
    xf = float(PCH(ZK, XFK)(np.clip(z, ZK[0], ZK[-1]))); w = float(PCH(ZK, WK)(np.clip(z, ZK[0], ZK[-1])))
    xb = -R0 + (R0 + XB_COL) * sstep((z - 0.016) / 0.024) - LEAN * max(0.0, min(1.0, (z - 0.040) / (ZN - 0.040)))  # straight back, leaning
    return xb, xf, w
zs = [-0.003, 0.0, 0.006, 0.011, 0.016, 0.019, 0.0205, 0.0215, 0.0225, 0.0235, 0.0243, 0.0250, 0.0256, 0.0262] + list(np.linspace(0.0275, ZN, 30))
V, F, M, rings = [], [], [], []
def ring_pts(c, n, b, a_, bb_, e):
    out = []
    for k in range(NSEG):
        th = 2 * math.pi * k / NSEG; cth, sth = math.cos(th), math.sin(th)
        cx = np.sign(cth) * abs(cth) ** (2 / e); sy = np.sign(sth) * abs(sth) ** (2 / e)
        out.append(c + n * (bb_ * cx) + b * (a_ * sy))
    return out
for z in zs:
    xb, xf, w = stem_ext(z); xc = 0.5 * (xb + xf); hb = 0.5 * (xf - xb)
    pts = ring_pts(np.array([xc, 0.0, z]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), w, hb, 2.0)
    rings.append([len(V) + k for k in range(NSEG)]); V += pts
# ---------------------------------------------------------------- neck + bend + handle (swept, rotation-minimising frames)
XK0, XK1 = -0.020, XC_N + RB
C = [np.array([XC_N, 0.0, ZN + (ZB0 - ZN) * k / 4]) for k in range(1, 5)]; Q = [XK0] * 4
for k in range(1, 25):
    ph = math.pi / 2 * k / 24; C.append(np.array([XC_N + RB - RB * math.cos(ph), 0.0, ZB0 + RB * math.sin(ph)])); Q.append(XK0 + (XK1 - XK0) * k / 24)
(x0, z0), (x1, z1) = HC
for k in range(1, 29):
    t = k / 28; C.append(np.array([x0 + (x1 - x0) * t, 0.0, z0 + (z1 - z0) * t * t])); Q.append(x0 + (x1 - x0) * t)   # droop mostly toward the nose
C = np.array(C)
T = np.gradient(np.vstack([[XC_N, 0, ZN], C]), axis=0)[1:]; T /= np.linalg.norm(T, axis=1)[:, None]
L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
Nf = np.zeros_like(C); prev = np.array([1.0, 0, 0])
for i in range(len(C)):
    v = prev - T[i] * (prev @ T[i]); Nf[i] = v / np.linalg.norm(v); prev = Nf[i]
Bf = np.cross(T, Nf)
# half-sizes along the sweep: a across (y), b in the bend plane; keyed by x of the centreline past the bend
XK = [XK0, XK1, 0.020, 0.040, 0.060, 0.075, 0.084, 0.088]
AK = [NA, 0.0130, 0.0126, 0.0118, 0.0108, 0.0097, 0.0088, 0.0083]
BK = [NB, 0.0136, 0.0126, 0.0114, 0.0102, 0.0090, 0.0081, 0.0076]
fa, fb = PCH(XK, AK), PCH(XK, BK)
for i, (p, t, n, b) in enumerate(zip(C, T, Nf, Bf)):
    xq = float(np.clip(Q[i], XK[0], XK[-1])); a_, bb_ = float(fa(xq)), float(fb(xq))
    e = 2.0 + 0.35 * sstep((xq - XK0) / 0.040)                  # slightly squarer handle section (flat-ish top highlight)
    pts = ring_pts(p, n, b, a_, bb_, e); rings.append([len(V) + k for k in range(NSEG)]); V += pts
for i in range(len(rings) - 1):
    for k in range(NSEG):
        k2 = (k + 1) % NSEG; F.append([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]]); M.append(2)
# nose dome
p, t, n, b = C[-1], T[-1], Nf[-1], Bf[-1]; a_, bb_ = float(fa(XK[-1])), float(fb(XK[-1])); last = rings[-1]
for (f, adv) in [(0.88, 0.0024), (0.64, 0.0041), (0.34, 0.0051)]:
    pts = ring_pts(p + t * adv, n, b, a_ * f, bb_ * f, 2.0); ring = [len(V) + k for k in range(NSEG)]; V += pts
    for k in range(NSEG):
        k2 = (k + 1) % NSEG; F.append([last[k], last[k2], ring[k2], ring[k]]); M.append(2)
    last = ring
tip = len(V); V.append(p + t * 0.0054)
for k in range(NSEG): F.append([last[k], last[(k + 1) % NSEG], tip]); M.append(2)
# gap ring on the console top (dark annulus r 32.4 .. 34.5 mm, 0.2 mm proud), as r7d
o = len(V); NG = 64
for k in range(NG):
    th = 2 * math.pi * k / NG; V.append(np.array((0.0324 * math.cos(th), 0.0324 * math.sin(th), 0.0002))); V.append(np.array((0.0345 * math.cos(th), 0.0345 * math.sin(th), 0.0002)))
for k in range(NG):
    k2 = (k + 1) % NG; F.append([o + 2 * k, o + 2 * k + 1, o + 2 * k2 + 1, o + 2 * k2]); M.append(0)
V = np.array(V)
nose = {'tip': (C[-1] + T[-1] * 0.0054).tolist(), 'axis': T[-1].tolist(), 'r_end': float(fa(XK[-1]))}
prof = {'stem': [[round(z, 4)] + [round(v, 4) for v in stem_ext(z)] for z in zs], 'center': C.round(4).tolist()}
json.dump({'V': V.round(6).tolist(), 'F': F, 'M': M, 'mats': ['M_TIL_Gap', 'M_TIL_Black', 'M_TIL_Body'], 'nose': nose, 'prof': prof,
           'dims': {'height': float(V[:, 2].max()), 'reach': float(V[:, 0].max()), 'drum_r': R0, 'neck': [NB, NA], 'col_back': XB_COL}}, open(OUT, 'w'))
print('verts', len(V), 'faces', len(F), 'height %.4f reach %.4f back %.4f' % (V[:, 2].max(), V[:, 0].max(), V[:, 0].min()), 'nose', np.round(nose['tip'], 4))
