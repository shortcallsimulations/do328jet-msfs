# v5 (the author 2026-10-25 evening, sim screenshot + the 'best reference' photo: "a little too much moving in to the a pillar and the top of
# the dashboard looks very messy. It should be a smooth flat surface"): the end piece's top is ONE straight ruled surface from the
# windshield foot to the lip top (as the centre glareshield's top - v3's 13 mm plateau snapped onto the centre's lip underside at |BL| 0.47
# = the notch), the 13 mm bull-nose lip unchanged, and every rail ends 4 mm inside the A-post's inboard face (ray cast) instead of running
# on to |BL| 0.785 through the post.  Blender coordinates (x = BL, y = STA aft, z = WL).
import sys, numpy as np
sys.path.insert(0, '/home/claude/do328/v124/gs2')
P = dict(b0=0.47, s0=3.4817, z0=2.9486, ds=0.1946, dz=-0.167, cut=0.47, end=0.785, tip=0.600, R=0.032, rn=0.0065, zg=2.896, bead_r=0.0028,
         inset=0.004, lipend=0.730)
def g(b): return 2.815 + 0.907 * b
def lip(b): return P['s0'] + P['ds'] * (b - P['b0']), P['z0'] + P['dz'] * (b - P['b0'])
def face(b):
    sL, zL = lip(b)
    sF = max(3.313 - 0.10 * (b - 0.46), g(b) - 0.0095 + 0.012)
    FT = min(2.942, zL - 2 * P['rn'] - 0.001)
    FB0 = 2.892 - 0.003 * (b - 0.46) / 0.14
    br = P['tip'] - P['R']
    if b >= P['tip']: rho = 0.0
    elif b <= br: rho = 1.0
    else: rho = np.sqrt(max(0.0, 1 - ((b - br) / P['R']) ** 2))
    return sF, FT, FT - (FT - FB0) * rho
N_ARC = 7
def section(b):
    sL, zL = lip(b); rn = P['rn']; sF, FT, FB = face(b); zg = min(P['zg'], zL - 0.0005)
    L = [(g(b) - 0.012, zg, 'T')]                                   # windshield foot -> straight to the lip top (one flat top)
    for k, a in enumerate(np.linspace(np.pi / 2, -np.pi / 2, N_ARC)):
        L.append((sL - rn + rn * np.cos(a), zL - rn + rn * np.sin(a), 'T' if k < N_ARC - 1 else 'U'))
    L.append((sF + 0.002, FT, 'F' if FB < FT - 1e-4 else 'U'))
    L.append((sF + 0.002, FB, 'U'))
    L.append((g(b) - 0.030, min(FB, FT) - 0.004, 'T'))
    L.append((g(b) - 0.030, zg - 0.006, 'T'))
    return L
MAT = {'T': 'M_GS_Top', 'U': 'M_GS_Under', 'F': 'M_CkGlare'}
SNAP0 = None; HIT = None      # HIT(s, z) -> BL of the A-post inboard face along +BL (or None)
LIP_RAILS = range(1, 10)      # bull-nose (1-7) and the face top / bottom (8, 9); 0 = windshield foot, 10-11 = underside at the glass
def rail_end(j):
    """BL where rail j ends: P['inset'] inside the post / sill-bulb face (ray cast along +BL), at most P['end']; the lip and the face
    stop at P['lipend'] (the post's inboard edge seen from the seats) instead of running on in front of the post's flared foot"""
    lim = P['lipend'] if j in LIP_RAILS else P['end']
    if HIT is None: return lim
    b = 0.70
    for _ in range(8):
        s, z, _m = section(b)[j]; h = HIT(s, z)
        if h is None: return lim
        b = min(lim, h + P['inset'])
    return b
def loft(side=1, nk=36):
    m = len(section(0.5)); ends = [rail_end(j) for j in range(m)]
    t = np.r_[np.linspace(0, 1, nk)]
    V = []; F = []; secs = []
    for k, tk in enumerate(t):
        row = []
        for j in range(m):
            b = P['cut'] + tk * (ends[j] - P['cut'])
            s, z, mm = section(b)[j]
            if k == 0 and SNAP0 is not None: s, z = SNAP0[j][0], SNAP0[j][1]
            row.append((b, s, z, mm))
        secs.append(row)
    for row in secs:
        for b, s, z, _ in row: V.append((side * b, s, z))
    for i in range(nk - 1):
        for j in range(m):
            a0 = i * m + j; a1 = i * m + (j + 1) % m
            F.append(([a0, a1, a1 + m, a0 + m], MAT[secs[i][j][3]]))
    F.append((list(range((nk - 1) * m, nk * m)), 'M_GS_Top'))    # end cap (inside the post)
    return np.array(V), F, ends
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
