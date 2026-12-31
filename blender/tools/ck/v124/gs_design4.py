# v3 preview (the author 2026-10-25, tan 328JET photos: "There's no bend though and the top needs to be smooth instead of sunken"):
# the coaming lip runs as ONE straight line from |BL| 0.22 (where the existing lip already lies on it) to the A-pillar foot, the coaming top
# is a ruled surface from the windshield foot to the lip (no trough), the navy face follows the glass to a rounded tip at |BL| 0.60 under the
# coaming, a black bead runs along the face's lower edge and around the tip.  Blender coordinates (x = BL, y = STA aft, z = WL).
import numpy as np
P = dict(b0=0.47, s0=3.4817, z0=2.9486, ds=0.1946, dz=-0.167,   # lip line through the existing nose at |BL| 0.47 to the A-pillar foot
         cut=0.47, end=0.785, tip=0.600, R=0.032, rn=0.0065, zg=2.896, nsec=34, bead_r=0.0028)
def g(b): return 2.815 + 0.907 * b                                   # windshield-frame top edge line (WL 2.920)
def lip(b): return P['s0'] + P['ds'] * (b - P['b0']), P['z0'] + P['dz'] * (b - P['b0'])
def face(b):
    """face STA, top WL, bottom WL (bottom == top beyond the tip)"""
    sL, zL = lip(b)
    sF = max(3.313 - 0.10 * (b - 0.46), g(b) - 0.0095 + 0.012)
    FT = min(2.942, zL - 2 * P['rn'] - 0.001)
    FB0 = 2.892 - 0.003 * (b - 0.46) / 0.14
    br = P['tip'] - P['R']
    if b >= P['tip']: rho = 0.0
    elif b <= br: rho = 1.0
    else: rho = np.sqrt(max(0.0, 1 - ((b - br) / P['R']) ** 2))
    return sF, FT, FT - (FT - FB0) * rho
def section(b, n_arc=7):
    """closed loop [(STA, WL, mat of the edge to the next point)]"""
    sL, zL = lip(b); rn = P['rn']; sF, FT, FB = face(b); zg = min(P['zg'], zL - 0.0005)
    # top like the existing coaming: black wedge up from the windshield foot, navy plateau 13 mm under the lip top, black raised rim + nose
    span = sL - rn - (g(b) - 0.012)
    zp = max(zg, zL - 0.013); tw = min(0.10, 0.40 * span); tr = min(0.06, 0.25 * span)
    L = [(g(b) - 0.012, zg, 'T'), (g(b) - 0.012 + tw, zp, 'U'), (sL - rn - tr, zp, 'T')]
    for k, a in enumerate(np.linspace(np.pi / 2, -np.pi / 2, n_arc)):
        L.append((sL - rn + rn * np.cos(a), zL - rn + rn * np.sin(a), 'T' if k < n_arc - 1 else 'U'))
    L.append((sF + 0.002, FT, 'F' if FB < FT - 1e-4 else 'U'))
    L.append((sF + 0.002, FB, 'U'))
    L.append((g(b) - 0.030, min(FB, FT) - 0.004, 'T'))
    L.append((g(b) - 0.030, zg - 0.006, 'T'))
    return L
SNAP0 = None
MAT = {'T': 'M_GS_Top', 'U': 'M_GS_Under', 'F': 'M_CkGlare'}
def loft(side=1):
    bs = np.r_[np.linspace(P['cut'], P['tip'] - P['R'], 10), np.linspace(P['tip'] - P['R'], P['tip'], 12)[1:], np.linspace(P['tip'], P['end'], 14)[1:]]
    secs = [section(b) for b in bs]; m = len(secs[0]); V = []; F = []
    if SNAP0 is not None: secs[0] = [(p[0], p[1], q[2]) for p, q in zip(SNAP0, secs[0])]
    for b, S in zip(bs, secs):
        for s, z, _ in S: V.append((side * b, s, z))
    for i in range(len(bs) - 1):
        for j in range(m):
            a0 = i * m + j; a1 = i * m + (j + 1) % m
            F.append(([a0, a1, a1 + m, a0 + m], MAT[secs[i][j][2]]))
    F.append((list(range((len(bs) - 1) * m, len(bs) * m)), 'M_GS_Top'))
    return np.array(V), F
def bead(side=1, nseg=6):
    bs = np.r_[np.linspace(0.44, P['tip'] - P['R'], 8), np.linspace(P['tip'] - P['R'], P['tip'] - 0.0005, 14)[1:]]
    path = []
    for b in bs:
        sF, FT, FB = face(b); path.append((b, sF + 0.005, FB))
    path = np.array(path); r = P['bead_r']; V = []; F = []
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t /= np.linalg.norm(t)
        u = np.cross(t, [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(t, u)
        for k in range(nseg):
            a = 2 * np.pi * k / nseg; q = p + r * (np.cos(a) * u + np.sin(a) * w); V.append((side * q[0], q[1], q[2]))
    for i in range(len(path) - 1):
        for k in range(nseg):
            a0 = i * nseg + k; a1 = i * nseg + (k + 1) % nseg; F.append(([a0, a1, a1 + nseg, a0 + nseg], 'M_GS_Top'))
    return np.array(V), F
