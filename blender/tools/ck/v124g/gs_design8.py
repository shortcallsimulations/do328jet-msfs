# v8 (the author 2026-10-25 night, sim screenshots after v1.24f + his red lines: "it looks better but not great. It shoudn't go up right
# before it reaches the A pillar ... it should be a straight line from the pilots pov"): the end lip is the straight 3D continuation of
# the centre lip (fit over |BL| 0.30-0.45: STA +0.157 / m, WL -0.210 / m) - straight from every seat, not only the pilot's.  At the post
# (|BL| 0.73) the lip top comes down 4 cm to WL 2.896 (v7 bent up 3 deg at the post seen from the sim eye (0.466, 4.15, 3.163)); the
# blue photo's band flattening near its left edge (why v6/v7 bent up) is where the lens-distortion fit is least certain.  End cap -> black.
# v6 (the author 2026-10-25 late, the blue 328 photo with the solved camera + his marks: 'I think the shadow is getting modeled again'):
# the photo's lip band, back-projected onto the lip's plan plane (photo_lip_L.npy), stays at WL ~2.94-2.95 out to the post - v3-v5's
# lip ran down to WL 2.896 at the post foot = the lower edge of the shadow under the real lip.  The lip (top + bull-nose) now follows
# zL = 2.9503 - 0.05 (b - 0.47); the face / underside / tube bottom keep the v5 heights (the closeout tongue still meets them).
# v5 (the author 2026-10-25 evening, sim screenshot + the 'best reference' photo: "a little too much moving in to the a pillar and the top of
# the dashboard looks very messy. It should be a smooth flat surface"): the end piece's top is ONE straight ruled surface from the
# windshield foot to the lip top (as the centre glareshield's top - v3's 13 mm plateau snapped onto the centre's lip underside at |BL| 0.47
# = the notch), the 13 mm bull-nose lip unchanged, and every rail ends 4 mm inside the A-post's inboard face (ray cast) instead of running
# on to |BL| 0.785 through the post.  Blender coordinates (x = BL, y = STA aft, z = WL).
import sys, numpy as np
sys.path.insert(0, '/home/claude/do328/v124/gs2')
P = dict(b0=0.47, s0=3.4817, z0=2.9486, ds=0.157, dz=-0.167, cut=0.47, end=0.785, tip=0.530, R=0.030, rn=0.0065, zg=2.896, bead_r=0.0028,
         inset=0.004, lipend=0.730, zn0=2.9503, dzn=-0.21, mv=0.025, fb_aft=2.901)
def g(b): return 2.815 + 0.907 * b
def lip_old(b): return P['s0'] + P['ds'] * (b - P['b0']), P['z0'] + P['dz'] * (b - P['b0'])
def lip(b): return P['s0'] + P['ds'] * (b - P['b0']), P['zn0'] + P['dzn'] * (b - P['b0'])
def face(b):
    sL, zL = lip_old(b)
    sF = max(3.313 - 0.10 * (b - 0.46), g(b) - 0.0095 + 0.012)
    FT = min(2.942, zL - 2 * P['rn'] - 0.001)
    FB0 = 2.892 - 0.003 * (b - 0.46) / 0.14
    br = P['tip'] - P['R']
    if b >= P['tip']: rho = 0.0
    elif b <= br: rho = 1.0
    else: rho = np.sqrt(max(0.0, 1 - ((b - br) / P['R']) ** 2))
    # v7c: the face (navy panel end) moves aft to hang directly under the raised lip (the photo: panel right under the lip, bottom WL ~2.88-2.89)
    w = min(1.0, max(0.0, (b - P['cut']) / P['mv'])); w = w * w * (3 - 2 * w)
    sLn, zLn = lip(b)
    sF = sF + w * ((sLn - P['rn'] - 0.003) - sF); FT = FT + w * ((zLn - 2 * P['rn'] - 0.001) - FT)
    FB0 = FB0 + w * (P['fb_aft'] - FB0)                              # the photo's panel bottom seen at the lip: WL ~2.90
    return sF, FT, FT - (FT - FB0) * rho
N_ARC = 7
def ztop(b, s):
    """WL of the flat top (windshield foot -> lip top) at STA s"""
    sL, zL = lip(b); s0 = g(b) - 0.012; s1 = sL - P['rn']; zg = min(P['zg'], lip_old(b)[1] - 0.0005)
    return zg + (zL - zg) * min(1.0, max(0.0, (s - s0) / max(1e-6, s1 - s0)))
def section(b):
    sL, zL = lip(b); rn = P['rn']; sF, FT, FB = face(b); zg = min(P['zg'], lip_old(b)[1] - 0.0005)
    # v6: the face top / underside stay 3 mm under the flat top (v5's straight top let the face poke up through it near the glass -
    # the same self-intersection the centre CKPT_Glareshield section has, which v1.24b's double-sided export made visible as the navy 'plateau')
    # v7: the face keeps its v3-v5 height (the photo's navy panel end hangs 4-5 cm below the lip); instead the top rises from the windshield
    # foot over the face top in a short wedge where the face comes to the glass (b >= ~0.53), like v3's wedge, then runs FLAT to the lip
    # top (no 13 mm plateau).  Between 0.47 and ~0.53 the face top pokes through the top exactly as the centre CKPT_Glareshield section
    # does - both single-sided now (culled from above, as before v1.24b).
    s0 = g(b) - 0.012; s1 = sL - rn
    sw = min(s1 - 0.01, max(sF + 0.008, s0 + 0.010))                # wedge top: just aft of the face, at least 1 cm from the foot
    zr = zg + (zL - zg) * (sw - s0) / max(1e-6, s1 - s0)             # straight ramp there
    wt = 0.0                                                      # v7c: no wedge (the face is under the lip now)
    zw = zr + wt * max(0.0, min(zL - 0.001, FT + 0.005) - zr)
    L = [(s0, zg, 'T'), (sw, zw, 'T')]                               # windshield foot -> wedge -> flat to the lip top
    for k, a in enumerate(np.linspace(np.pi / 2, -np.pi / 2, N_ARC)):
        L.append((sL - rn + rn * np.cos(a), zL - rn + rn * np.sin(a), 'T' if k < N_ARC - 1 else ('L' if b >= P['tip'] else 'U')))
    # v7b: beyond the face tip the raised lip gets a vertical liner fascia down to the v5 lip-bottom height (where the closeout tongue
    # meets it) - a single-sided underside sloping forward from the raised lip was edge-on from the seats (see-through gap)
    lb_s, lb_z = sL - rn, zL - 2 * rn; zo = lip_old(b)[1] - 2 * rn
    fx = min(1.0, max(0.0, (b - (P['tip'] - 0.02)) / 0.04)); fx = fx * fx * (3 - 2 * fx)
    ds_s, ds_z = lb_s + (sF + 0.002 - lb_s) * 0.5, lb_z + (FT - lb_z) * 0.5          # collinear midpoint (no fascia)
    dr_s, dr_z = lb_s - 0.002, min(lb_z - 0.001, zo)                                 # fascia foot
    # v8: with the lip back down at the v5 height the fascia is ~1 mm - a light 1 mm strip read as a bright line along the lip from the
    # seats, so it stays dark ('U') unless the fascia is a real (> 3 mm) face
    lt = 'L' if (b >= P['tip'] and fx * (lb_z - dr_z) > 0.003) else 'U'
    L[-1] = (L[-1][0], L[-1][1], lt)
    L.append((ds_s + fx * (dr_s - ds_s), ds_z + fx * (dr_z - ds_z), lt))
    L.append((sF + 0.002, FT, 'F' if FB < FT - 1e-4 else 'U'))
    L.append((sF + 0.002, FB, 'U'))                                 # tube bottom forward to the glass: dark (seen only past the glass foot)
    L.append((g(b) - 0.030, min(FB, FT) - 0.004, 'T'))
    L.append((g(b) - 0.030, zg - 0.006, 'T'))
    if b > P['cut'] + 1e-6:                                         # v7d: nothing below the lip may rise through the flat top
        L = L[:8] + [(ps, min(pz, ztop(b, ps) - 0.002), pm) for ps, pz, pm in L[8:]]
    return L
MAT = {'T': 'M_GS_Top', 'U': 'M_GS_Under', 'F': 'M_CkGlare', 'L': 'M_CkLiner'}   # 'L': under the raised lip beyond the face tip = the closeout tongue's material (seen from aft-above)
SNAP0 = None; HIT = None      # HIT(s, z) -> BL of the A-post inboard face along +BL (or None)
LIP_RAILS = range(2, 12)      # bull-nose (1-7) and the face top / bottom (8, 9); 0 = windshield foot, 10-11 = underside at the glass
def rail_end(j):
    """BL where rail j ends: P['inset'] inside the post / sill-bulb face (ray cast along +BL), at most P['end']; the lip and the face
    stop at P['lipend'] (the post's inboard edge seen from the seats) instead of running on in front of the post's flared foot"""
    lim = P['lipend'] if j in LIP_RAILS else P['end']
    if HIT is None: return lim
    b = 0.70; got = False
    for _ in range(8):
        s, z, _m = section(b)[j]; h = HIT(s, z)
        if h is None: return b if got else lim
        b = min(lim, h + P['inset']); got = True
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
    F.append((list(range((nk - 1) * m, nk * m)), 'M_GS_Top'))     # v8: black (the lip end shows at the post)   # end cap (inside the post; the sliver that shows takes the tongue's material)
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
