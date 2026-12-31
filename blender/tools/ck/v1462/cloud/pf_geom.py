# v1.46.2 pedestal flood light = Goodrich/Hella 2LA006672-00 (datasheet ref/pedestal_light_2LA006672.png, photo ref8/overhead_panel.jpg).
# the author 2026-10-28: "Our current knob doesn't look like it's centered and it is on the real unit and yes you can add the off label".
# All geometry built in OH_PEDFLOOD_Panel local mm (x = F/O side, y = aft-up along the face, z = out of the face into the cockpit,
# slot face z = 0, CALLS / PRESS faces z = +2) and returned as WORLD triangles (metres) per object.
#   Face   (new, static)  navy 27 x 75.6 faceplate, 6 face screws + chrome bonding-tab screw, shaft nut / bushing, "OFF" (D-DIN Bold 2 mm)
#   DIM    (knob)         soft hex knob AF 19.2 -> 17.6, 17 mm long, flared skirt, white pointer on a flat (front face + down the side)
#   Click                 box round the new knob
#   LAMP   (lens head)    navy wedge boss 24.8 x 24.8 squircle, top face inclined 15.5 deg (datasheet beam) thick end towards the knob,
#                         chrome bezel, two vent slots; object origin = lens centre, rot X = 15.5 deg (local z = beam axis)
#   Lens / Lens_Lit       glass disc / lit disc on the bezel
import json, math, numpy as np
MW = np.array([[-1, -4.030306044455756e-8, 7.757838460520361e-8, -0.004394222516566515],
               [0, 0.8873932361602783, 0.4610132575035095, 3.7090842723846436],
               [-8.742277657347586e-8, 0.4610132575035095, -0.8873932361602783, 3.342818021774292], [0, 0, 0, 1]])
KNOB = (0.0, 17.79)                 # knob axis (y kept from the handout; x centred - the author)
LENS = (0.0, -19.6)                 # lens centre: datasheet knob -> lens 37.2 mm (handout had 38.9)
ALPHA = math.radians(15.5)          # datasheet beam tilt
PLATE_Z = 1.0                       # faceplate top above the unit base (unit frame)
# rev C (the author: 'push it in to the overhead panel. In the photo it's almost recessed' / 'The edge of the lenses housing closest to the
# knob appears to be almost flush with the overhead'): the whole unit sits in a pocket.  DZ = unit base below the old slot face;
# datasheet lens head 10.5 mm at the knob end -> its aft edge comes out 0.2 mm proud of the CALLS / PRESS faces (z +2.0).
DZ = -9.3
POCKET = (18.68, 38.08, 2.46)       # old slot outline (handout), now a black pocket from z +1.6 down to the floor DZ
CONSOLE_PLATE = ((-301.527, 292.739), (-203.599, 305.294), (-4.4, -6.4))   # OH_Console back plate (polys 2766 / 2767): x, y, z front / back
OFF_DEG = -41.0                     # pointer direction at OFF (L:var 0); keys [135, 0, -135] -> rest pointer at OFF - 135
REST_DEG = OFF_DEG - 135.0
GLYPH = '/mnt/user-data/uploads/do328jet/_stage/v1462/glyph_off.json'

class Mesh:
    def __init__(s, mats): s.mats = list(mats); s.T = []; s.mi = []
    def tri(s, a, b, c, m):
        s.T.append([a, b, c]); s.mi.append(s.mats.index(m))
    def quad(s, a, b, c, d, m): s.tri(a, b, c, m); s.tri(a, c, d, m)
    def loft(s, R0, R1, m, closed=True):
        n = len(R0)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n; s.quad(R0[i], R0[j], R1[j], R1[i], m)
    def fan(s, R, c, m, flip=False):
        n = len(R)
        for i in range(n):
            j = (i + 1) % n
            if flip: s.tri(c, R[j], R[i], m)
            else: s.tri(c, R[i], R[j], m)
    def world(s, M=MW, dz=0.0):
        T = np.asarray(s.T, float); T = T.copy(); T[..., 2] += dz; T *= 1e-3
        P = T.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        return P.reshape(-1, 3, 3), np.asarray(s.mi, np.int16)

def P3(x, y, z): return (float(x), float(y), float(z))
# ------------------------------------------------------------------------------------------------ outlines
def rrect(hx, hy, r, k=6):
    pts = []
    for cx, cy, a0 in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        for i in range(k + 1):
            a = math.radians(a0 + 90 * i / k); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)
def rhex(af, rc, rot_deg, k=5, nflat=3):
    """rounded hexagon, across flats af, corner radius rc; flat normals at rot_deg + i*60.  Same point count for any af / rc."""
    a = af / 2.0; ai = a - rc; pts = []
    for i in range(6):
        t0 = math.radians(rot_deg + 60 * i); t1 = math.radians(rot_deg + 60 * (i + 1))
        # flat i (normal t0): from corner (t0 - 30) to corner (t0 + 30), straight part
        Rc = ai / math.cos(math.radians(30))
        c0 = np.array([Rc * math.cos(t0 - math.radians(30)), Rc * math.sin(t0 - math.radians(30))])
        c1 = np.array([Rc * math.cos(t0 + math.radians(30)), Rc * math.sin(t0 + math.radians(30))])
        nrm = np.array([math.cos(t0), math.sin(t0)])
        for j in range(nflat):
            f = j / nflat; pts.append(tuple(c0 + (c1 - c0) * f + nrm * rc))
        for j in range(k):                                   # arc round corner c1 from normal t0 to t1
            t = t0 + (t1 - t0) * j / k; pts.append((c1[0] + rc * math.cos(t), c1[1] + rc * math.sin(t)))
    return np.array(pts)
def squircle(ax, ay, n=3.5, N=128):
    pts = []
    for i in range(N):
        t = 2 * math.pi * i / N; c, s_ = math.cos(t), math.sin(t)
        pts.append((ax * math.copysign(abs(c) ** (2 / n), c), ay * math.copysign(abs(s_) ** (2 / n), s_)))
    return np.array(pts)
def inset(P, d):
    n = len(P); out = []
    for i in range(n):
        t = P[(i + 1) % n] - P[i - 1]; nn = np.array([t[1], -t[0]]); nn /= np.linalg.norm(nn)
        out.append(P[i] - nn * d)                             # CCW outline: (ty, -tx) points outward
    return np.array(out)
def ring(P2, z, off=(0, 0)): return [P3(p[0] + off[0], p[1] + off[1], z if np.isscalar(z) else z[i]) for i, p in enumerate(P2)]
def circ(r, N=24, off=(0, 0)): return np.array([(off[0] + r * math.cos(2 * math.pi * i / N), off[1] + r * math.sin(2 * math.pi * i / N)) for i in range(N)])

# ------------------------------------------------------------------------------------------------ Face (static)
def build_face():
    M = Mesh(['M_OH_DeadFront', 'M_OH_PanelBlack', 'M_OH_NutDark', 'M_OH_Screw', 'M_OH_Nut', 'M_OH_KnobLine'])
    hx, hy = 13.5, 37.8
    o0 = rrect(hx, hy, 1.6); o1 = rrect(hx - 0.25, hy - 0.25, 1.35)
    R0 = ring(o0, 0.05); R1 = ring(o0, PLATE_Z - 0.25); R2 = ring(o1, PLATE_Z)
    M.loft(R0, R1, 'M_OH_DeadFront'); M.loft(R1, R2, 'M_OH_DeadFront')
    M.fan(R2, P3(0, 0, PLATE_Z), 'M_OH_DeadFront'); M.fan(R0, P3(0, 0, 0.05), 'M_OH_DeadFront', flip=True)
    z = PLATE_Z
    # face screws (datasheet: +-7.5 mm, knob +11.4 / -18.4, lens -15.6 here so they stay on the 75.6 mm plate)
    for sx in (-7.5, 7.5):
        for sy in (KNOB[1] + 11.4, KNOB[1] - 18.4, LENS[1] - 15.6):
            c = (sx, sy)
            M.loft(ring(circ(1.95, 24, c), z + 0.004), ring(circ(1.5, 24, c), z + 0.004), 'M_OH_PanelBlack')     # counterbore shadow ring
            prof = [(1.5, 0.0), (1.48, 0.25), (1.35, 0.45), (1.1, 0.6), (0.7, 0.68)]
            Rs = [ring(circ(r, 24, c), z + h) for r, h in prof]
            for a, b in zip(Rs[:-1], Rs[1:]): M.loft(a, b, 'M_OH_NutDark')
            M.fan(Rs[-1], P3(c[0], c[1], z + 0.69), 'M_OH_NutDark')
            for ang in (45, 135):                                                                                # Phillips cross
                d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); e = np.array([-d[1], d[0]])
                q = [np.array(c) + d * s1 * 0.85 + e * s2 * 0.2 for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                M.quad(*[P3(p[0], p[1], z + 0.70) for p in q], 'M_OH_PanelBlack')
    # chrome bonding-tab screw at the top centre (photo; datasheet bonding tab DIN 29576-3)
    c = (0.0, 35.0)
    prof = [(2.2, 0.0), (2.18, 0.45), (2.0, 0.8), (1.6, 1.05), (0.9, 1.18)]
    Rs = [ring(circ(r, 28, c), z + h) for r, h in prof]
    for a, b in zip(Rs[:-1], Rs[1:]): M.loft(a, b, 'M_OH_Screw')
    M.fan(Rs[-1], P3(c[0], c[1], z + 1.2), 'M_OH_Screw')
    for ang in (0, 90):
        d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); e = np.array([-d[1], d[0]])
        q = [np.array(c) + d * s1 * 1.3 + e * s2 * 0.28 for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        M.quad(*[P3(p[0], p[1], z + 1.215) for p in q], 'M_OH_PanelBlack')
    # shaft nut (hex AF 9, chamfered) + bushing under the knob
    kc = KNOB
    n0 = rhex(9.0, 0.3, REST_DEG + 30, k=2, nflat=1); n1 = rhex(8.4, 0.3, REST_DEG + 30, k=2, nflat=1)
    Ra = ring(n0, z, kc); Rb = ring(n0, z + 1.05, kc); Rc = ring(n1, z + 1.35, kc)
    M.loft(Ra, Rb, 'M_OH_NutDark'); M.loft(Rb, Rc, 'M_OH_NutDark'); M.fan(Rc, P3(kc[0], kc[1], z + 1.35), 'M_OH_NutDark')
    b0 = ring(circ(4.0, 28, kc), z + 1.35); b1 = ring(circ(4.0, 28, kc), KZ0 + 0.4)            # datasheet collar (~8 mm, 10.5 to the knob)
    M.loft(b0, b1, 'M_OH_NutDark'); M.fan(b1, P3(kc[0], kc[1], KZ0 + 0.4), 'M_OH_NutDark')
    # OFF (D-DIN Bold, cap 2.0 mm) at the OFF end of the pointer travel, outside the knob skirt
    G = json.load(open(GLYPH))['dinb']; V = np.array(G['V']); y0, y1 = 0.0, 0.64728; k = 2.0 / (y1 - y0)
    xm = (V[:, 0].min() + V[:, 0].max()) / 2; ym = (y0 + y1) / 2
    r_lab = 14.0; cx = kc[0] + r_lab * math.cos(math.radians(OFF_DEG)); cy = kc[1] + r_lab * math.sin(math.radians(OFF_DEG))
    cx = min(cx, 13.5 - 0.45 - (V[:, 0].max() - xm) * k)
    W = [P3((v[0] - xm) * k + cx, (v[1] - ym) * k + cy, z + 0.012) for v in V]
    for t in G['T']:
        a, b, c3 = (W[i] for i in t)
        if ((b[0] - a[0]) * (c3[1] - a[1]) - (b[1] - a[1]) * (c3[0] - a[0])) < 0: b, c3 = c3, b
        M.tri(a, b, c3, 'M_OH_KnobLine')
    M.label = (cx, cy)
    return M

# ------------------------------------------------------------------------------------------------ knob (local = panel axes at KNOB)
KZ0 = PLATE_Z + 10.5                # knob back face: datasheet 10.50 mm off the faceplate (collar goes 0.4 into the skirt recess)
def knob_profile():
    """(af, rc, z) rings from the back (skirt) to the start of the front fillet, then fillet, then dome cap"""
    L = [(20.4, 2.6, KZ0), (20.4, 2.6, KZ0 + 0.9), (19.6, 2.3, KZ0 + 1.25), (19.2, 2.2, KZ0 + 1.6)]
    zf = KZ0 + 17.2; L.append((17.8, 2.2, zf))                     # knob 19.05 long (datasheet)
    rf = 1.6
    for i in range(1, 7):
        t = math.radians(90 * i / 6); L.append((17.8 - 2 * rf * (1 - math.cos(t)), max(0.6, 2.2 - rf * (1 - math.cos(t))), zf + rf * math.sin(t)))
    return L, zf + rf
def build_knob():
    M = Mesh(['M_OH_Knob', 'M_OH_KnobLine'])
    L, ztop = knob_profile()
    Rs = [ring(rhex(af, rc, REST_DEG), z) for af, rc, z in L]
    for a, b in zip(Rs[:-1], Rs[1:]): M.loft(a, b, 'M_OH_Knob')
    M.fan(Rs[0], P3(0, 0, KZ0), 'M_OH_Knob', flip=True)
    # front cap: gentle dome (0.25 mm) on concentric rings
    last = rhex(L[-1][0], L[-1][1], REST_DEG); prev = Rs[-1]
    for f in (0.75, 0.5, 0.25):
        R = ring(last * f, ztop + 0.25 * (1 - f * f)); M.loft(prev, R, 'M_OH_Knob'); prev = R
    M.fan(prev, P3(0, 0, ztop + 0.25), 'M_OH_Knob')
    # white pointer on the flat at REST_DEG: front face (r 2.2 -> fillet), over the fillet, down the side to the skirt
    d = np.array([math.cos(math.radians(REST_DEG)), math.sin(math.radians(REST_DEG))]); e = np.array([-d[1], d[0]]); w = 0.45; eps = 0.07
    path = []                                                  # (radial distance along d, z, outward normal in (d, z))
    a_last = L[-1][0] / 2
    for r in np.linspace(2.2, a_last * 0.999, 6):
        f = r / a_last; zz = ztop + 0.25 * (1 - f * f); path.append((r, zz + eps, None))
    zf = L[4][2]; rf = 1.6; a_f = L[4][0] / 2
    for i in range(1, 7):                                      # fillet centre (a_f - rf, zf)
        t = math.radians(90 - 90 * i / 6); path.append((a_f - rf + (rf + eps) * math.cos(t), zf + (rf + eps) * math.sin(t), None))
    for zz in np.linspace(zf, KZ0 + 1.7, 6)[1:]:                 # flat tapers 19.2 -> 17.8 between z (KZ0+1.6) and zf
        f = (zz - (KZ0 + 1.6)) / (zf - (KZ0 + 1.6)); a = (19.2 + (17.8 - 19.2) * f) / 2; path.append((a + eps, zz, None))
    prevpair = None
    for r, zz, _ in path:
        p = d * r; A = P3(*(p - e * w), zz); B = P3(*(p + e * w), zz)
        if prevpair: M.quad(prevpair[0], prevpair[1], B, A, 'M_OH_KnobLine')
        prevpair = (A, B)
    M.ztop = ztop + 0.25
    return M
def knob_world(M):
    Mk = MW.copy(); Mk[:3, 3] = MW[:3, :3] @ np.array([KNOB[0], KNOB[1], DZ]) * 1e-3 + MW[:3, 3]; return M.world(Mk)
def build_click():
    M = Mesh(['M_OH_Click']); a = 12.4; z0, z1 = PLATE_Z + 9.0, KZ0 + 19.4
    c = [P3(x, y, z) for z in (z0, z1) for x, y in ((-a, -a), (a, -a), (a, a), (-a, a))]
    for i in range(4):
        j = (i + 1) % 4; M.quad(c[i], c[j], c[4 + j], c[4 + i], 'M_OH_Click')
    M.quad(c[4], c[5], c[6], c[7], 'M_OH_Click'); M.quad(c[3], c[2], c[1], c[0], 'M_OH_Click')
    return M

# ------------------------------------------------------------------------------------------------ lens head (panel coords at LENS)
U = np.array([1.0, 0, 0]); VV = np.array([0, math.cos(ALPHA), math.sin(ALPHA)]); NN = np.array([0, -math.sin(ALPHA), math.cos(ALPHA)])
H_AFT = 10.5                                                    # boss height above the plate at its aft (knob-side) edge (rev B: 10 -> 8, the author 'push it in a little')
BAY = 13.0
BAX = 13.55                                                     # rev B: full unit width (faceplate 27.0, 0.05 proud of its sides)
ZC = PLATE_Z + H_AFT - BAY * math.tan(ALPHA)                    # lens-centre height (panel z)
CEN = np.array([LENS[0], LENS[1], ZC])
def zplane(x, y): return ZC + (y - LENS[1]) * math.tan(ALPHA)
def pl(a, b, h=0.0): return tuple(CEN + U * a + VV * b + NN * h)
def build_lamp():
    M = Mesh(['M_OH_DeadFront', 'M_OH_Chrome', 'M_OH_PanelBlack'])
    N = 128; O = squircle(BAX, BAY, 4.0, N); rf = 1.4
    base = ring(O, 0.05, LENS)
    zt = [zplane(p[0], p[1] + LENS[1]) for p in O]
    wall = ring(O, [z - rf for z in zt], LENS)
    M.loft(base, wall, 'M_OH_DeadFront')
    prev = wall
    for i in range(1, 6):                                       # fillet: inset by rf(1-cos), up by rf sin, along the plane normal
        t = math.radians(90 * i / 5); Oi = inset(O, rf * (1 - math.cos(t)))
        R = [tuple(np.array(P3(p[0] + LENS[0], p[1] + LENS[1], zplane(p[0], p[1] + LENS[1]))) - NN * rf * (1 - math.sin(t)) * 0 + np.array([0, 0, -rf * (1 - math.sin(t))])) for p in Oi]
        M.loft(prev, R, 'M_OH_DeadFront'); prev = R
    Oin = inset(O, rf)
    # annulus to the bezel (R 8.9 in plane coords), matched by direction
    Rb = 8.9; bez = []
    for p in Oin:
        phi = math.atan2(p[1], p[0]); psi = math.atan2(math.sin(phi) / math.cos(ALPHA), math.cos(phi))
        bez.append(pl(Rb * math.cos(psi), Rb * math.sin(psi)))
    top_out = [P3(p[0] + LENS[0], p[1] + LENS[1], zplane(p[0], p[1] + LENS[1])) for p in Oin]
    for f in (0.33, 0.66):
        R = [tuple(np.array(a) + (np.array(b) - np.array(a)) * f) for a, b in zip(top_out, bez)]
        M.loft(prev, R, 'M_OH_DeadFront'); prev = R
    M.loft(prev, bez, 'M_OH_DeadFront')
    M.fan(base, P3(LENS[0], LENS[1], 0.05), 'M_OH_DeadFront', flip=True)
    # chrome bezel profile (r, h) on the plane, same angular sampling
    psis = [math.atan2((np.array(b) - CEN) @ VV, (np.array(b) - CEN) @ U) for b in bez]
    prof = [(8.85, 0.3), (8.55, 0.58), (8.1, 0.72), (7.6, 0.66), (7.3, 0.42), (7.2, 0.1), (7.15, -0.35)]
    Rs = [[pl(r * math.cos(s), r * math.sin(s), h) for s in psis] for r, h in prof]
    prev = bez
    for R in Rs: M.loft(prev, R, 'M_OH_Chrome'); prev = R
    # vent slots at the two forward corners (datasheet front view)
    for sg in (-1, 1):
        c = np.array([sg * 8.6, -8.6]); dd = np.array([1.0, sg * 1.0]) / math.sqrt(2); ee = np.array([-dd[1], dd[0]])   # tangent to the corner
        q = [c + dd * s1 * 1.4 + ee * s2 * 0.45 for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        pts = [pl(p[0], p[1] / math.cos(ALPHA), 0.012) for p in q]
        M.quad(*pts, 'M_OH_PanelBlack')
    return M, psis
def build_lens(psis, lit=False):
    M = Mesh(['M_OH_LitW' if lit else 'M_OH_FloodLens']); m = M.mats[0]
    off = 0.06 if lit else 0.0
    prof = [(7.16, -0.38), (5.5, -0.22), (3.5, -0.12), (1.6, -0.08)]
    Rs = [[pl(r * math.cos(s), r * math.sin(s), h + off) for s in psis[::2]] for r, h in prof]
    for a, b in zip(Rs[:-1], Rs[1:]): M.loft(a, b, m)
    M.fan(Rs[-1], pl(0, 0, -0.06 + off), m)
    return M

def build_pocket():
    """OH_PEDFLOOD_Panel new mesh: black pocket in the old slot outline, walls z +1.6 -> DZ, floor at DZ (panel frame mm)"""
    M = Mesh(['M_OH_PanelBlack']); hx, hy, r = POCKET; O = rrect(hx, hy, r, 6)
    top = ring(O, 1.6); bot = ring(O, DZ)
    M.loft(bot, top, 'M_OH_PanelBlack')                       # CCW outline, bottom -> top: normals face out; flipped below to face in
    M.T = [[t[0], t[2], t[1]] for t in M.T]
    M.fan(bot, P3(0, 0, DZ), 'M_OH_PanelBlack')
    return M
def console_patch():
    """OH_Console back plate with a hole at the pocket: front (z -4.4, +z) and back (z -6.4, -z) faces, world tris"""
    (x0, x1), (y0, y1), (zf, zb) = CONSOLE_PLATE; hx, hy, _ = POCKET
    rects = [(x0, -hx, y0, y1), (hx, x1, y0, y1), (-hx, hx, y0, -hy), (-hx, hx, hy, y1)]
    M = Mesh(['M_OH_Back'])
    for a0, a1, b0, b1 in rects:
        M.quad(P3(a0, b0, zf), P3(a1, b0, zf), P3(a1, b1, zf), P3(a0, b1, zf), 'M_OH_Back')
        M.quad(P3(a0, b0, zb), P3(a0, b1, zb), P3(a1, b1, zb), P3(a1, b0, zb), 'M_OH_Back')
    return M.world()
def build_all():
    face = build_face(); knob = build_knob(); click = build_click(); lamp, psis = build_lamp()
    lens = build_lens(psis); lit = build_lens(psis, True)
    pocket = build_pocket()
    out = {'OH_PEDFLOOD_Face': face.world(dz=DZ) + (face.mats,), 'OH_PEDFLOOD_PED_FLOOD_DIM': knob_world(knob) + (knob.mats,),
           'OH_PEDFLOOD_PED_FLOOD_DIM_Click': knob_world(click) + (click.mats,), 'OH_PEDFLOOD_PED_FLOOD_LAMP': lamp.world(dz=DZ) + (lamp.mats,),
           'OH_PEDFLOOD_PED_FLOOD_LAMP_Lens': lens.world(dz=DZ) + (lens.mats,), 'OH_PEDFLOOD_PED_FLOOD_LAMP_Lens_Lit': lit.world(dz=DZ) + (lit.mats,),
           'OH_PEDFLOOD_Panel': pocket.world() + (pocket.mats,)}
    info = {'label_c': face.label, 'knob_top_z': knob.ztop + DZ, 'knob_back_z': KZ0 + DZ, 'lens_c_z': ZC + DZ, 'housing_aft_top_z': PLATE_Z + H_AFT + DZ,
            'lamp_loc_m': [LENS[0] * 1e-3, LENS[1] * 1e-3, (ZC + DZ) * 1e-3],
            'lamp_rot_x': ALPHA, 'knob_loc_m': [KNOB[0] * 1e-3, KNOB[1] * 1e-3, DZ * 1e-3], 'rest_deg': REST_DEG, 'off_deg': OFF_DEG}
    return out, info
if __name__ == '__main__':
    out, info = build_all()
    for k, (T, mi, mats) in out.items(): print(k, len(T), mats)
    print(info)
