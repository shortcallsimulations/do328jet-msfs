# r7b decorations on the explicit sill: vent grilles exactly on the top curve (0.6 mm proud), lip along the glass line, screw cap point.
import numpy as np, json, sys, math
sys.argv = [sys.argv[0], '/home/claude/do328/pst/r7c'] + sys.argv[1:]
R7 = sys.argv[1]
src = open('/home/claude/do328/pst/pst_sdf2.py').read().split('# ------------------------------------------------ helpers')[0]
g = {'__name__': 'deco2'}; exec(compile(src, 'pst_sdf2_head', 'exec'), g)
sill_profile = g['sill_profile']; PRM = g['PRM']; bezier = g['bezier']
def top_curve(y):
    P, inf = sill_profile(y); xn, zn = inf['xn'], inf['zn']
    G = np.array([inf['xg'], inf['zg']]); T0 = np.array([xn + 0.014, zn + 0.006]); d = G - T0
    K = T0 + np.array([PRM['BULGE'][0] * d[0], PRM['BULGE'][1] * d[1]]); return G, K, T0
def band(y, f):
    G, K, T0 = top_curve(y); t = f
    p = (1 - t) ** 2 * G + 2 * (1 - t) * t * K + t * t * T0; dp = 2 * (1 - t) * (K - G) + 2 * t * (T0 - K); dp /= np.linalg.norm(dp)
    n = np.array([dp[1], -dp[0]])                    # outward: rotate the tangent (G -> T0 runs inboard-down) so n points up / inboard
    if n[1] < 0: n = -n
    return np.array([p[0], y, p[1]]), np.array([n[0], 0.0, n[1]])
GR = [(3.635, 0.140), (3.800, 0.140), (3.965, 0.140)]; W = 0.0135; FC = 0.30
verts, faces, mats = [], [], []
for yc, Lg in GR:
    nu, nv = 28, 6; o = len(verts); rr = 2 * W / Lg
    for i in range(nu + 1):
        u = i / nu; y = yc - Lg / 2 + Lg * u; tt = (u - 0.5) * 2
        r = 1.0 if abs(tt) <= 1 - rr else math.sqrt(max(0.0, 1 - ((abs(tt) - (1 - rr)) / rr) ** 2))
        c, nc = band(y, FC)
        for j in range(nv + 1):
            f = FC + (j / nv - 0.5) * 0.20 * r
            p, n = band(y, f); verts.append(p + n * 0.0006)
    for i in range(nu):
        for j in range(nv):
            a = o + i * (nv + 1) + j; faces.append([a, a + nv + 1, a + nv + 2, a + 1]); mats.append(1)
# lip along the glass line (half-round 2.2 mm)
ring = []
for y in np.arange(PRM['Y_SEAM'] - 0.085, PRM['Y_END'] - 0.001, 0.004):
    G, K, T0 = top_curve(y); d = (K - G) / np.linalg.norm(K - G); n = np.array([d[1], -d[0]]); n = n if n[1] > 0 else -n
    gg = np.array([G[0] - 0.0004, G[1]])
    ring.append([np.array([q[0], y, q[1]]) for q in [gg + d * (0.0024 - 0.0024 * math.cos(a)) + n * (0.0020 * math.sin(a)) for a in np.linspace(0, math.pi, 7)]])
o = len(verts); m = 7
for sec in ring: verts += sec
for i in range(len(ring) - 1):
    for j in range(m - 1):
        a = o + i * m + j; faces.append([a, a + 1, a + m + 1, a + m]); mats.append(0)
V = np.array(verts); F = np.array(faces)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 0]])
cen = V[F].mean(1); _, nrm = zip(*[band(c[1], FC) for c in cen])
flip = (fn * np.array(nrm)).sum(1) < 0; F[flip] = F[flip][:, ::-1]
old = json.load(open('/home/claude/do328/pst/r7/deco_L.json'))
json.dump({'grilles': GR, 'cap': old['cap'], 'band_f': FC}, open(R7 + '/deco_L.json', 'w'), indent=1)
np.savez_compressed(R7 + '/deco_L.npz', V=V.astype(np.float32), F=F.astype(np.int32), M=np.array(mats, np.int32))
print('deco', len(V), len(F), 'flipped', int(flip.sum()))
