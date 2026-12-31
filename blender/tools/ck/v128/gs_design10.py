# v10 (the author 2026-10-26 after v1.24g in the sim: "Much much better! ... There's a small seam in the trim and of course underneath will
# need cleaning up but this is the shape we are going for! ... Also the bottom under the chrono appears to be sloping up? It should be
# pretty much flat on the bottom comparing with our reference pics"):
#  - the navy face stays in the centre glareshield's face plane (STA 3.314 at |BL| 0.47, -0.17 / m) with the centre's FLAT bottom (WL
#    2.8899, standing on the closeout shelf at 2.889) out to its end; its top follows the top surface (3 mm under) so the face tapers
#    and ends in a small round where it meets the windshield foot (|BL| ~0.54).  v7-v9 moved the face 15 cm aft and 1 cm up within
#    2.5 cm of the joint - from the seats the bottom edge stepped up (the 'sloping up' bottom), and that swept face pierced the top
#    surface by 0.3 mm right at the joint (the light 'seam' facet).  Wide photo (D-CPWF, solved camera): flat face bottom out to a
#    rounded end where the lip meets it.
#  - outboard of the face end the underside runs from the lip's lower edge straight to the closeout shelf's aft edge (light lining,
#    tucked 4 mm under the shelf top) - closes the see-through gaps under the lip.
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
SHELF = [(0.47, 3.3253, 2.889), (0.50, 3.3193, 2.889), (0.53, 3.3129, 2.889), (0.55, 3.3087, 2.889), (0.57, 3.3132, 2.889), (0.60, 3.3334, 2.889),
         (0.62, 3.3508, 2.889), (0.64, 3.3723, 2.8866), (0.65, 3.3897, 2.8866), (0.70, 3.4332, 2.8866), (0.75, 3.4766, 2.8866), (0.80, 3.52, 2.8866)]
def shelf(b):
    """closeout shelf (CKPT_GSCloseout_L top, M_CkLiner): its aft edge STA and top WL at BL b (sliced from the v1.24g eval mesh)"""
    bs = [x[0] for x in SHELF]; return float(np.interp(b, bs, [x[1] for x in SHELF])), float(np.interp(b, bs, [x[2] for x in SHELF]))
P.update(fb=2.8899, ks=-0.17, sf0=3.3143, tipR=0.012)
def face(b):
    """v10: centre face plane, flat bottom, top 3 mm under the top surface; returns (sF, FT, FB, on) - on = the face exists here"""
    sF = P['sf0'] + P['ks'] * (b - P['cut'])
    sF = max(sF, g(b) - 0.012 + 0.002)                                # never forward of the windshield foot
    FT = ztop(b, sF) - 0.003
    FB = P['fb']
    return sF, FT, FB
def tip():
    """BL where the face (top 3 mm under the top surface) is down to 5 mm tall"""
    b = P['cut']
    while b < 0.70:
        sF, FT, FB = face(b)
        if FT - FB < 0.005: return b
        b += 0.0005
    return b
N_ARC = 7
def ztop(b, s):
    """WL of the flat top (windshield foot -> lip top) at STA s"""
    sL, zL = lip(b); s0 = g(b) - 0.012; s1 = sL - P['rn']; zg = min(P['zg'], lip_old(b)[1] - 0.0005)
    return zg + (zL - zg) * min(1.0, max(0.0, (s - s0) / max(1e-6, s1 - s0)))
def section(b):
    sL, zL = lip(b); rn = P['rn']; zg = min(P['zg'], lip_old(b)[1] - 0.0005)
    s0 = g(b) - 0.012; s1 = sL - rn
    bt = TIP; sF, FT, FB = face(min(b, bt))
    L = [(s0, zg, 'T'), (max(s0 + 0.010, min(s1 - 0.01, sF)), 0.0, 'T')]
    L[1] = (L[1][0], ztop(b, L[1][0]), 'T')                          # on the straight top, right above the face
    outb = b >= bt
    for k, a in enumerate(np.linspace(np.pi / 2, -np.pi / 2, N_ARC)):
        L.append((sL - rn + rn * np.cos(a), zL - rn + rn * np.sin(a), 'T' if k < N_ARC - 1 else ('L' if outb else 'U')))
    lb_s, lb_z = sL - rn, zL - 2 * rn                                  # lip's lower edge (rail 8)
    if not outb:
        # face end: the bottom rounds up into the top over the last tipR (quarter circle in BL - FB rises to FT at the tip)
        R = P['tipR']; FBr = FB
        if b > bt - R:
            u = (b - (bt - R)) / R; FBr = FT - (FT - FB) * np.sqrt(max(0.0, 1 - u * u))
        sF, FT, FB = face(b)
        um = (lb_s + sF) / 2; uz = min((lb_z + FT) / 2, ztop(b, um) - 0.003)
        L.append((um, uz, 'U'))                                       # 9  underside (dark) between the lip and the face top
        L.append((sF, FT, 'F'))                                        # 10 face top -> face (navy)
        L.append((sF, FBr, 'U'))                                       # 11 face bottom -> bottom (dark, on the shelf)
    else:
        # the closeout's top edge (its vertical aft wall, M_CkLiner): the lining comes down over it and ends 7 mm below its top, 4 mm
        # forward of its aft face - from the seats (also a lowered eye) no gap is left between the lip and the closeout
        es, ez = shelf(b); es -= 0.004; ez -= 0.007
        es = min(es, lb_s - 0.004)
        L.append(((lb_s + es) / 2, (lb_z + ez) / 2, 'L'))             # 9  light lining under the lip
        L.append((es, ez, 'U'))                                        # 10 behind the closeout wall from here
        L.append((es - 0.003, ez - 0.001, 'U'))                        # 11
    zb = min(L[11][1], P['fb']) - 0.004
    s12 = min(g(b) - 0.030, L[11][0] - 0.012)                          # stays forward of the closeout wall (hidden)
    L.append((s12, zb, 'T'))                                           # 12 bottom forward toward the glass
    L.append((s12, zg - 0.006, 'T'))                                   # 13
    return L
TIP = None
MAT = {'T': 'M_GS_Top', 'U': 'M_GS_Under', 'F': 'M_CkGlare', 'L': 'M_CkLiner'}
TIP = tip()   # 'L': under the raised lip beyond the face tip = the closeout tongue's material (seen from aft-above)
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
    # v10: denser sections over the face end (tip round) - t on the lip rails' span
    bl = np.r_[np.linspace(P['cut'], P['lipend'], nk - 8), np.arange(TIP - P['tipR'], TIP + 0.006, 0.002)]
    bl = np.unique(np.round(bl, 5)); t = (bl - P['cut']) / (P['lipend'] - P['cut']); nk = len(t)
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
    """v10: no bead (the centre face has none; the flat bottom runs straight into the face end)"""
    return np.zeros((0, 3)), []
def bead_v7(side=1, nseg=6):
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

# v10b: filler under the glareshield end - closes the see-through gap (to the nose skin / wiper, seen from an eye a few cm below the
# default) between the closeout's floor (forward end) and the main-panel top, |BL| 0.48-0.66 (outboard the window lining bridges it).
# Sliced from the v1.24g scene (filler.py).  Light lining.
FILL = [(0.48, (3.23, 2.84), (3.147, 2.839)), (0.50, (3.217, 2.833), (3.148, 2.828)), (0.52, (3.203, 2.827), (3.149, 2.817)),
        (0.54, (3.19, 2.821), (3.152, 2.817)), (0.56, (3.196, 2.817), (3.152, 2.789)), (0.58, (3.211, 2.808), (3.153, 2.782)),
        (0.60, (3.225, 2.802), (3.155, 2.775)), (0.62, (3.238, 2.80), (3.158, 2.769)), (0.64, (3.251, 2.797), (3.157, 2.761)),
        (0.66, (3.264, 2.795), (3.159, 2.755))]
def filler(side=1):
    V = []; F = []
    for b, (fs, fz), (qs, qz) in FILL:
        V.append((side * b, fs + 0.004, fz + 0.002))      # 4 mm into the closeout floor's end (overlap, no crack)
        V.append((side * b, qs + 0.003, qz + 0.001))      # onto the panel top's aft edge
    for i in range(len(FILL) - 1):
        a = 2 * i; F.append(([a, a + 1, a + 3, a + 2], 'M_CkLiner'))
    return np.array(V), F

# v10b: backstop behind the closeout's upper part, |BL| 0.48-0.60 - its sloped top plate and the wall below leave a crack (seen from
# a lowered eye: the wiper / nose skin through it).  5 mm forward of the closeout's upper part, WL 2.838-2.884, dark (reads as shadow).
BACK = [(0.48, 3.260), (0.50, 3.273), (0.52, 3.286), (0.54, 3.296), (0.56, 3.302), (0.58, 3.313), (0.60, 3.328)]
def backstop(side=1):
    V = []; F = []
    for b, s in BACK:
        V.append((side * b, s - 0.005, 2.884)); V.append((side * b, s - 0.005, 2.838))
    for i in range(len(BACK) - 1):
        a = 2 * i; F.append(([a, a + 1, a + 3, a + 2], 'M_GS_Under'))
    return np.array(V), F
