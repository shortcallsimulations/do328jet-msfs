# DO328JET - CREW SEATS v4 (2026-10-28, the author: "Pilot seats and jumpseat as well. Going for high quality and great detail" /
# "The pano photos should help you detail the seats but use every reference you can" / 737 armrest photos "I believe the arm rests on
# the do328 should fold out the same way").  Rebuilds CKPT_Seat_L/R + CKPT_SeatArm_{L,R}_{In,Out} in high detail on the v3.1 envelope
# (same cushion / back cores, so the approved sheepskin CKPT_SeatFleece_L/R and the pilot camera clearance are untouched).
#   blender -b <main copy> --factory-startup --python build_crewseat4.py -- preview <out.npz>      (dump the new seat objects, no save)
#   blender -b <main copy> --factory-startup --python build_crewseat4.py -- save <out.blend> <report.json>
# Placement = the v3.1 seats as they sit in main after the floor raise / v0.85 / v1.30 moves: centre BL +-0.466, seat datum WL 2.032
# (v3 FL 2.040 - 0.008), floor WL 1.992, cushion front STA 3.730.
# Sources (reference only):
#   FCOM E&F p6 (crew seat drawing: sprung thigh pads, recline control, back cushion = flotation cushion, life-vest storage, lumbar
#     up/down + in/out, inertia-reel lock, fore/aft adjustment, thigh-pad adjustment, vertical movement control, armrests on posts with
#     a hub at the rear, shoulder harness guides on top);  TMJ E&F 2.2 Fig. 3 text ('two folding adjustable armrests', 'vertical position
#     of the armrest is adjustable', 'inertial reel shoulder harness');
#   D-CIRJ cockpit pano (cube 20: down / left / right faces): light blue-grey riveted pan side rails and back side channels, round recline
#     hub with a black centre cap, outboard armrests folded up behind the back (pad on a riveted channel), black star knobs + lever on the
#     inboard side, large rotary buckle, inertia-reel housing on top of the back frame with the two shoulder straps over the top;
#   'harness example' / 'harness example 2' (seats out of the aircraft: 5-point harness, rotary buckle, T fore/aft handle at the front,
#     inboard armrests folded up beside the back);  UHQ / clean cockpit / N821MW (JET sheepskin covers);  737 armrest photos (fold-up
#     armrest pivoting at the seat back).
# Fixes: v3 recline hinge plates were placed at absolute BL +-0.191 (one of them on the other seat's side of the pedestal) - now on the
#   seat.
import bpy, bmesh, math, json, time, os, sys
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree
ARGS = globals().get('SEAT4_ARGS') or (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['preview', r'D:\do328_work\seat4\prev.npz'])
MODE = ARGS[0]
SCR = r"C:\dev\do328jet\blender"
TAG = "crewseat_v4"; made = []; checks = {}; warn = []; T0 = time.time()
exec(open(SCR + r"\geo_lib.py", encoding="utf-8").read())
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
C_CK = bpy.data.collections['INT_Cockpit']
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
FLS = 2.032; FLOOR = 1.992; XS = 0.466; Y0 = 3.730
S3 = dict(cush=dict(hw=0.195, d=0.470, bot=0.170, top=0.228, pad_top=0.250, pad_d=0.200, r=0.030, notch_hw=0.060, notch_d=0.170),
          base=dict(hw=0.150, v=(0.080, 0.390)),
          back=dict(v=0.460, w=0.250, recline=14.0, len=0.700, t=(0.100, 0.075), r=0.030, dish=0.030, lumbar=0.012),
          # armrests r8 (the author 2026-10-29 + FDS 737 photos): pivot rod on a block at the back frame's lower rear side; stowed upright
          # behind the cushion edge, slid in; deploy = pull out sideways (slide) then fold down.  u = deployed centre, b/c = pivot in the
          # back frame (Bf), slide = lateral travel.  Clip: 0 = down (out), 60 = up (out), 100 = up + slid in (stowed).
          arm=dict(u=0.262, b=0.157, c=0.072, len=0.330, hw=0.0325, t=0.050, fold=-104.0, slide=0.0595, f_up=60.0),
          rails=dict(u=0.130, deg=2.0),
          fleece=dict(pile=0.022, drape=0.028, drape_cu=0.020))
CAM = Vector((XS, 4.150, 3.107 - 0.107))       # pilot camera region (v3 check point, x moved with the seat)

# ------------------------------------------------------------------ 1. remove the v3 seat meshes (fleece + tracks stay)
OLD = ("CKPT_Seat_L", "CKPT_Seat_R", "CKPT_SeatArm_L_In", "CKPT_SeatArm_L_Out", "CKPT_SeatArm_R_In", "CKPT_SeatArm_R_Out")
for n in OLD:
    o = bpy.data.objects.get(n)
    if o is None: warn.append('missing ' + n); continue
    if o.children: warn.append('children on %s: %s' % (n, [c.name for c in o.children]))
    kill(o)
vl.update()

# ------------------------------------------------------------------ 2. materials (existing ones kept as they are)
def M_(name, rgba=None, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name)
    if m is None: m = mat(name, rgba or (0.5, 0.5, 0.5, 1), metal, rough)
    return m
M_SEAT = M_("M_CkSeat"); M_SFR = M_("M_CkSeatFrame"); M_VIN = M_("M_CkSeatVinyl", (0.06, 0.08, 0.17, 1), 0.0, 0.45)
M_ARM = M_("M_CkArmrest", (0.56, 0.60, 0.65, 1), 0.0, 0.65); M_HARN = M_("M_CkHarness", (0.36, 0.37, 0.38, 1), 0.0, 0.85)
M_CHR = M_("M_Chrome", (0.8, 0.8, 0.82, 1), 1.0, 0.2); M_BLK = M_("M_BlackPlastic", (0.03, 0.03, 0.035, 1))
M_LEV = M_("M_CkLever"); M_MET = M_("M_CkMetal"); M_RED = M_("M_HandleRed", (0.75, 0.06, 0.05, 1))
M_RUB = M_("M_CkSeatRubber", (0.025, 0.025, 0.028, 1), 0.0, 0.9)                 # bellows / track shoes
M_SAT = M_("M_CkSeatSatin", (0.55, 0.56, 0.58, 1), 0.85, 0.35)                   # buckle / adjusters (satin aluminium)
M_ARMS = M_("M_CkArmrestSeam", (0.40, 0.43, 0.47, 1), 0.0, 0.7)                  # armrest piping
M_PLW = M_("M_CkPlacardText", (0.85, 0.85, 0.82, 1), 0.0, 0.6)                   # white placard lettering

# ------------------------------------------------------------------ 3. helpers (cores as v3.1)
def area2d(P): return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
def inside(P, q):
    x, y = q; c = False; n = len(P)
    for i in range(n):
        x1, y1 = P[i]; x2, y2 = P[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: c = not c
    return c
def dist_poly(P, q):
    q = Vector(q); best = 1e9
    for i in range(len(P)):
        a = Vector(P[i]); b = Vector(P[(i + 1) % len(P)]); ab = b - a; t = max(0.0, min(1.0, (q - a).dot(ab) / max(ab.length_squared, 1e-12)))
        best = min(best, (a + ab * t - q).length)
    return best
def cdt_fill(B, spacing):
    xs = [p[0] for p in B]; ys = [p[1] for p in B]; inner = []
    nx = int((max(xs) - min(xs)) / spacing) + 1; ny = int((max(ys) - min(ys)) / spacing) + 1
    for i in range(nx + 1):
        for j in range(ny + 1):
            q = (min(xs) + i * spacing + (0.5 * spacing if j % 2 else 0.0), min(ys) + j * spacing * 0.866)
            if inside(B, q) and dist_poly(B, q) > 0.55 * spacing: inner.append(q)
    pts = [Vector(p) for p in B] + [Vector(q) for q in inner]
    vo, eo, fo, ov, oe, of = delaunay_2d_cdt(pts, [], [list(range(len(B)))], 1, 1e-7)
    bmap = {}
    for k, src in enumerate(ov):
        for s_ in src:
            if s_ < len(B): bmap[s_] = k
    return [(v.x, v.y) for v in vo], [tuple(f) for f in fo], bmap
def padded(P, n_out):
    P = resample(P, n_out)
    if area2d(P) < 0: P = P[::-1]
    return P
def solid_core(P, r, nr, drape, spacing, place, depth_fn):
    """the v3 solid_cover geometry (same rings, same CDT) without the cover bookkeeping"""
    n = len(P); th = [math.pi / 2 * k / nr for k in range(nr + 1)]
    R2 = [offset_in(P, r * (1 - math.sin(t))) for t in th]; zs = [r * (1 - math.cos(t)) for t in th]
    T2, TF, bmap = cdt_fill(R2[0], spacing)
    V = [place(a, b, 0.0) for (a, b) in T2]; rings = [[bmap[i] for i in range(n)]]
    for k in range(1, nr + 1):
        ids = []
        for i, (a, b) in enumerate(R2[k]): ids.append(len(V)); V.append(place(a, b, zs[k]))
        rings.append(ids)
    ids = []
    for i, (a, b) in enumerate(P): ids.append(len(V)); V.append(place(a, b, r + drape))
    rings.append(ids); ids = []
    for i, (a, b) in enumerate(P): ids.append(len(V)); V.append(place(a, b, max(depth_fn(a, b), r + drape + 0.004)))
    rings.append(ids)
    F = list(TF)
    for k in range(len(rings) - 1):
        A = rings[k]; B_ = rings[k + 1]
        for i in range(n): F.append((A[i], A[(i + 1) % n], B_[(i + 1) % n], B_[i]))
    F.append(tuple(reversed(rings[-1])))
    return V, F
def rivet(mb, c, nrm, r=0.0021, h=0.0009, material=None, n=6):
    c = Vector(c); nrm = Vector(nrm).normalized(); e1 = nrm.orthogonal().normalized(); e2 = nrm.cross(e1)
    ring = lambda rr, hh: [c + nrm * hh + (e1 * math.cos(2 * math.pi * k / n) + e2 * math.sin(2 * math.pi * k / n)) * rr for k in range(n)]
    R0 = ring(r, 0.0); R1 = ring(r * 0.72, h * 0.75); top = c + nrm * h
    V = R0 + R1 + [top]; F = []
    for k in range(n):
        j = (k + 1) % n; F.append((k, j, n + j, n + k)); F.append((n + k, n + j, 2 * n))
    mb.add((V, F), material or M_SFR, True)
def rivet_row(mb, a, b, nrm, pitch=0.035, margin=0.012, **kw):
    a = Vector(a); b = Vector(b); L = (b - a).length; k = max(int((L - 2 * margin) / pitch), 0)
    for i in range(k + 1):
        rivet(mb, a + (b - a) * ((margin + (L - 2 * margin) * i / max(k, 1)) / L), nrm, **kw)
def screw(mb, c, nrm, r=0.0028, material=None):
    """pan head + cross slot"""
    c = Vector(c); nrm = Vector(nrm).normalized(); e1 = nrm.orthogonal().normalized(); e2 = nrm.cross(e1)
    mb.add(cyl(c, c + nrm * 0.0012, r, 10), material or M_MET)
    for e in (e1, e2): mb.add(box(c + nrm * 0.00125, e, nrm.cross(e), nrm, r * 0.75, 0.00035, 0.00006), M_BLK)
def star_knob(mb, c, axis, r=0.018, t=0.016, lobes=5, material=None):
    c = Vector(c); ax = Vector(axis).normalized(); e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1); n = lobes * 8
    def prof(rr):
        out = []
        for k in range(n):
            a = 2 * math.pi * k / n; rad = rr * (0.80 + 0.20 * math.cos(lobes * a)) ** 1.0
            out.append(e1 * math.cos(a) * rad + e2 * math.sin(a) * rad)
        return out
    rings = [[c + p for p in prof(r * 0.92)], [c + ax * (t * 0.15) + p for p in prof(r)], [c + ax * (t * 0.85) + p for p in prof(r)],
             [c + ax * t + p for p in prof(r * 0.9)]]
    mb.add(loop_tube(rings), material or M_BLK, True)
    mb.add(cyl(c + ax * t, c + ax * (t + 0.003), r * 0.45, 16), material or M_BLK)
def ribbon(mb, pts, ups, wd, t=0.0016, material=None, smooth=True):
    """strap as a thin swept box along pts (with per-point 'up' = surface normal)"""
    pts = [Vector(p) for p in pts]; ups = [Vector(u).normalized() for u in ups]; rings = []
    for i, p in enumerate(pts):
        tg = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); up = ups[i] - tg * ups[i].dot(tg)
        if up.length < 0.3: up = (rings[-1][3] - rings[-1][0]) if rings else tg.orthogonal()
        up = up.normalized(); sd = tg.cross(up)
        rings.append([p + sd * (-wd / 2) + up * (-t / 2), p + sd * (wd / 2) + up * (-t / 2), p + sd * (wd / 2) + up * (t / 2), p + sd * (-wd / 2) + up * (t / 2)])
    mb.add(loop_tube(rings), material or M_HARN, smooth)
FONT = r"C:\dev\do328jet\fonts\D-DIN-Bold.ttf"
_GL = {}
def glyphs(txt):
    if txt in _GL: return _GL[txt]
    f = bpy.data.fonts.load(FONT, check_existing=True)
    cu = bpy.data.curves.new('_SEAT_TXT', 'FONT'); cu.font = f; cu.body = txt; cu.size = 1.0; cu.resolution_u = 4; cu.fill_mode = 'BOTH'; cu.extrude = 0.0
    sc = bpy.data.scenes.get('_SEAT_SCENE') or bpy.data.scenes.new('_SEAT_SCENE')
    ob = bpy.data.objects.new('_SEAT_TXT', cu); sc.collection.objects.link(ob); v_ = sc.view_layers[0]; v_.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(v_.depsgraph))
    V = [(v.co.x, v.co.y) for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
    xs = [p[0] for p in V] or [0]; ys = [p[1] for p in V] or [0]
    _GL[txt] = (V, F, (min(xs), max(xs), min(ys), max(ys))); return _GL[txt]
def text(mb, txt, cap, c, ex, ey, nrm, material=None):
    V, F, (x0, x1, y0, y1) = glyphs(txt); k = cap / max(y1 - y0, 1e-6); xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    c = Vector(c); ex = Vector(ex).normalized(); ey = Vector(ey).normalized(); nrm = Vector(nrm).normalized()
    mb.add(([c + ex * ((x - xm) * k) + ey * ((y - ym) * k) + nrm * 0.0003 for x, y in V], F), material or M_PLW)

# ------------------------------------------------------------------ 4. seats
CU = S3['cush']; BK = S3['back']; AR = S3['arm']; FLC = S3['fleece']
R_ = math.radians(BK['recline']); DV = Vector((0, math.sin(R_), math.cos(R_))); NB = Vector((0, math.cos(R_), -math.sin(R_)))
def smooth(x0, x1, x):
    t = min(max((x - x0) / (x1 - x0), 0.0), 1.0); return t * t * (3 - 2 * t)
def ctop(b): return CU['pad_top'] + (CU['top'] - CU['pad_top']) * smooth(CU['pad_d'], CU['pad_d'] + 0.07, b)
P_CU = [(-CU['hw'], 0.0), (-CU['notch_hw'], 0.0), (-CU['notch_hw'], CU['notch_d']), (CU['notch_hw'], CU['notch_d']),
        (CU['notch_hw'], 0.0), (CU['hw'], 0.0), (CU['hw'], CU['d']), (-CU['hw'], CU['d'])]
R_CU = [0.050, 0.032, 0.050, 0.050, 0.032, 0.050, 0.035, 0.035]
L_BK = BK['len']
P_BK = [(-0.185, -0.03), (0.185, -0.03), (0.195, 0.31), (0.195, 0.45), (0.148, 0.52), (0.145, L_BK), (-0.145, L_BK), (-0.148, 0.52),
        (-0.195, 0.45), (-0.195, 0.31)]
R_BK = [0.035, 0.035, 0.0, 0.06, 0.05, 0.05, 0.05, 0.05, 0.06, 0.0]
def bthick(b): return BK['t'][0] + (BK['t'][1] - BK['t'][0]) * min(max(b / L_BK, 0.0), 1.0)
# r8: the back frame behind the cushion is narrower (half width -> WN) so the armrests stow upright beside it, behind the cushion
#   edge.  The cushion keeps the v3.1 outline up to c = C_FULL (the sheepskin ends at c <= 0.066), steps in by C_NAR.
WN, KN, C_FULL, C_NAR = 0.148, 0.010, 0.068, 0.071
def smin_a(a):
    x = abs(a); m = WN - KN
    return math.copysign(x if x <= m else WN - KN * math.exp(-(x - m) / KN), a)
def narrow(P): return [(smin_a(a), b) for a, b in P]
PF_BK = padded(fillet(P_BK, R_BK, 6), 170)
def bhw(b):
    """half width of the (filleted, resampled) back outline at b = max |a| where the line b crosses it"""
    best = 0.0; n = len(PF_BK)
    for i in range(n):
        (a0, b0), (a1, b1) = PF_BK[i], PF_BK[(i + 1) % n]
        if (b0 - b) * (b1 - b) <= 0 and abs(b1 - b0) > 1e-9: best = max(best, abs(a0 + (a1 - a0) * (b - b0) / (b1 - b0)))
    return best
def hr(b): return smin_a(bhw(b))                                                  # half width of the narrowed back frame
def solid_core_bk(P, r, nr, drape, spacing, place, depth_fn):
    """solid_core + the r8 step: full outline to C_FULL, narrowed outline from C_NAR to the rear face"""
    n = len(P); th = [math.pi / 2 * k / nr for k in range(nr + 1)]; PN = narrow(P)
    R2 = [offset_in(P, r * (1 - math.sin(t))) for t in th]; zs = [r * (1 - math.cos(t)) for t in th]
    T2, TF, bmap = cdt_fill(R2[0], spacing)
    V = [place(a, b, 0.0) for (a, b) in T2]; rings = [[bmap[i] for i in range(n)]]
    for k in range(1, nr + 1):
        ids = []
        for i, (a, b) in enumerate(R2[k]): ids.append(len(V)); V.append(place(a, b, zs[k]))
        rings.append(ids)
    for Q, cf in ((P, lambda a, b: r + drape), (P, lambda a, b: C_FULL), (PN, lambda a, b: C_NAR),
                  (PN, lambda a, b: max(depth_fn(a, b), C_NAR + 0.004))):
        ids = []
        for (a, b) in Q: ids.append(len(V)); V.append(place(a, b, cf(a, b)))
        rings.append(ids)
    F = list(TF)
    for k in range(len(rings) - 1):
        A = rings[k]; B_ = rings[k + 1]
        for i in range(n): F.append((A[i], A[(i + 1) % n], B_[(i + 1) % n], B_[i]))
    F.append(tuple(reversed(rings[-1])))
    return V, F

made_seats = {}
for s, tag in ((1, 'L'), (-1, 'R')):
    XC = s * XS
    W = lambda u, v, w: Vector((XC + u, Y0 + v, FLS + w))
    ui = lambda a: -s * a; uo = lambda a: s * a
    B0 = W(0, BK['v'], BK['w'])
    dish = lambda a, b: -BK['dish'] * (a / 0.195) ** 2 - BK['lumbar'] * math.sin(math.pi * min(max((b - 0.08) / 0.30, 0.0), 1.0)) ** 2
    Bw = lambda a, b, c: B0 + EX * a + DV * b + NB * (c + dish(a, b))          # cushion front surface frame (with the dish)
    Bf = lambda a, b, c: B0 + EX * a + DV * b + NB * c                          # back structure frame (no dish)
    mb = MB()
    # ---- 4a cushion + back cores (identical to v3.1 -> the fleece still fits)
    cuV, cuF = solid_core(padded(fillet(P_CU, R_CU, 6), 150), CU['r'], 5, FLC['drape_cu'], 0.030, lambda a, b, z: W(a, b, ctop(b) - z),
                          lambda a, b: ctop(b) - CU['bot'])
    bkV, bkF = solid_core_bk(padded(fillet(P_BK, R_BK, 6), 170), BK['r'], 5, FLC['drape'], 0.032, lambda a, b, z: Bw(a, b, z), lambda a, b: bthick(b))
    mb.add((cuV, cuF), M_SEAT, True); mb.add((bkV, bkF), M_SEAT, True)
    # ---- 4b track carriages (on the 2 deg rails), lower frame
    bv0, bv1 = S3['base']['v']; ymid = Y0 + (bv0 + bv1) / 2; tr = math.tan(math.radians(S3['rails']['deg']))
    for u in (-S3['rails']['u'], S3['rails']['u']):
        for v in (bv0 + 0.035, bv1 - 0.035):
            x = XC + u + s * tr * (Y0 + v - ymid); c = Vector((x, Y0 + v, FLOOR + 0.0235 + 0.009))
            rbox(mb, c, EX, EY, EZ, 0.019, 0.032, 0.009, M_RUB, r=0.004)
            for dv in (-0.020, 0.020): screw(mb, c + EY * dv + EZ * 0.009, EZ, 0.0032, M_MET)
        x = XC + u + s * tr * (Y0 + bv0 + 0.02 - ymid)
        if u * s < 0:                                                         # inboard rail: track-lock plunger
            mb.add(cyl(Vector((x, Y0 + bv0 + 0.012, FLOOR + 0.026)), Vector((x, Y0 + bv0 + 0.012, FLOOR + 0.062)), 0.0045, 12), M_CHR)
            mb.add(cyl(Vector((x, Y0 + bv0 + 0.012, FLOOR + 0.062)), Vector((x, Y0 + bv0 + 0.012, FLOOR + 0.070)), 0.008, 14), M_BLK)
        rbox(mb, Vector((XC + u, ymid, FLOOR + 0.0415 + 0.010)), EX, EY, EZ, 0.016, (bv1 - bv0) / 2, 0.010, M_SFR, r=0.003)
    for v in (bv0 + 0.035, bv1 - 0.035):
        rbox(mb, W(0, v, FLOOR - FLS + 0.0515 + 0.008), EX, EY, EZ, S3['rails']['u'] + 0.014, 0.012, 0.008, M_SFR, r=0.003)
    # ---- 4c pedestal covers (box with a raked front, riveted edges, access plates) - pano: flat light blue-grey panels
    hw = S3['base']['hw']; wb0 = FLOOR - FLS + 0.068; wb1 = 0.125
    prof = [(bv0 + 0.025, wb0), (bv1, wb0), (bv1, wb1), (bv0, wb1)]                 # (v, w) side profile, raked front
    prof = fillet(prof, [0.010, 0.010, 0.012, 0.012], 3)
    mb.add(close_loft([[W(-hw, v, w) for v, w in prof], [W(hw, v, w) for v, w in prof]]), M_SFR)
    for sg in (-1, 1):                                                            # rivet rows top / bottom edges, side panels
        n_ = EX * sg
        rivet_row(mb, W(sg * (hw + 0.0002), bv0 + 0.012, wb1 - 0.010), W(sg * (hw + 0.0002), bv1 - 0.008, wb1 - 0.010), n_)
        rivet_row(mb, W(sg * (hw + 0.0002), bv0 + 0.035, wb0 + 0.009), W(sg * (hw + 0.0002), bv1 - 0.008, wb0 + 0.009), n_)
        rivet_row(mb, W(sg * (hw + 0.0002), bv1 - 0.010, wb0 + 0.020), W(sg * (hw + 0.0002), bv1 - 0.010, wb1 - 0.020), n_, pitch=0.025)
        pc = W(sg * (hw + 0.0015), (bv0 + bv1) / 2 + 0.03, (wb0 + wb1) / 2)          # access plate with 4 screws
        rbox(mb, pc, EY, EZ, n_, 0.075, 0.024, 0.0012, M_SFR, r=0.006)
        for dv in (-0.064, 0.064):
            for dw in (-0.015, 0.015): screw(mb, pc + EY * dv + EZ * dw + n_ * 0.0012, n_, 0.0024)
    rivet_row(mb, W(-hw + 0.012, bv1 + 0.0002, wb1 - 0.010), W(hw - 0.012, bv1 + 0.0002, wb1 - 0.010), EY)
    fn = (EY * (-1) + EZ * (-0.025 / (wb1 - wb0))).normalized()
    rivet_row(mb, W(-hw + 0.014, bv0 + 0.002, wb1 - 0.010), W(hw - 0.014, bv0 + 0.002, wb1 - 0.010), fn)
    # ---- 4d column gaiter (black bellows) between the covers and the pan
    G = [(0.125, 0.000), (0.1315, 0.010), (0.138, 0.000), (0.1445, 0.010), (0.151, 0.000)]
    gw, gv0, gv1 = 0.105, 0.120, 0.350
    rings = []
    for w, d in G:
        P = fillet(ccw([(-gw + d, gv0 + d), (gw - d, gv0 + d), (gw - d, gv1 - d), (-gw + d, gv1 - d)]), 0.02, 3)
        rings.append([W(a, b, w) for a, b in P])
    mb.add(loop_tube(rings, False, False), M_RUB, True)
    # ---- 4e seat pan: tray + riveted side rails with rounded noses (pano down face)
    rbox(mb, W(0, 0.235, 0.160), EX, EY, EZ, 0.180, 0.215, 0.010, M_SFR, r=0.008)
    railp = fillet([(0.030, 0.140), (0.455, 0.140), (0.455, 0.188), (0.060, 0.188), (0.030, 0.170)], [0.012, 0.0, 0.0, 0.020, 0.012], 4)
    for sg in (-1, 1):
        x0, x1 = sg * 0.1795, sg * 0.1900
        mb.add(close_loft([[W(x0, v, w) for v, w in railp], [W(x1, v, w) for v, w in railp]]), M_SFR)
        rivet_row(mb, W(x1 + sg * 0.0001, 0.06, 0.177), W(x1 + sg * 0.0001, 0.44, 0.177), EX * sg, pitch=0.032)
        rivet_row(mb, W(x1 + sg * 0.0001, 0.06, 0.150), W(x1 + sg * 0.0001, 0.44, 0.150), EX * sg, pitch=0.064)
    # thigh-pad hinge bar + crotch-strap anchor plate in the notch
    mb.add(cyl(W(-0.150, 0.215, 0.172), W(0.150, 0.215, 0.172), 0.0055, 12), M_MET)
    rbox(mb, W(0, 0.050, 0.166), EX, EY, EZ, 0.052, 0.045, 0.004, M_SFR, r=0.006)
    # ---- 4f recline hubs (on the seat - v3 had them at absolute BL) + back side channels (rear zone, behind the fleece drape)
    HV, HWW = 0.468, 0.212
    for sg in (-1, 1):
        x0 = sg * 0.1902; x1 = sg * 0.1972
        hp = fillet([(0.405, 0.142), (0.470, 0.142), (0.505, 0.190), (0.500, 0.250), (0.445, 0.262), (0.405, 0.188)], [0.006, 0.012, 0.02, 0.02, 0.02, 0.008], 4)
        mb.add(close_loft([[W(x0, v, w) for v, w in hp], [W(x1, v, w) for v, w in hp]]), M_SFR)
        hub = W(x1, HV, HWW)
        mb.add(cyl(hub, hub + EX * sg * 0.008, 0.030, 28), M_SFR)
        mb.add(cyl(hub + EX * sg * 0.008, hub + EX * sg * 0.0115, 0.0145, 24), M_BLK)
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            rivet(mb, hub + EX * sg * 0.008 + (EY * math.cos(a) + EZ * math.sin(a)) * 0.022, EX * sg, 0.0018, 0.0008)
        # back side channel on the narrowed back frame: c from just behind the cushion step (C_NAR) to the rear face, wrapping the side
        rings_o = []; rings_i = []; CC = C_NAR + 0.0005
        bs = [-0.02 + (0.64 + 0.02) * k / 24 for k in range(25)]
        for b in bs:
            h = hr(b); bt = bthick(b)
            rings_o.append([Bw(sg * (h + 0.0045), b, CC), Bw(sg * (h + 0.0045), b, bt + 0.004), Bw(sg * (h - 0.016), b, bt + 0.004),
                            Bw(sg * (h - 0.016), b, bt + 0.0005), Bw(sg * (h - 0.0005), b, bt + 0.0005), Bw(sg * (h - 0.0005), b, CC)])
        V = []; F = []
        for r_ in rings_o: V += [tuple(p) for p in r_]
        m6 = 6
        for j in range(len(rings_o) - 1):
            for k in range(m6):
                a_ = j * m6 + k; b_ = j * m6 + (k + 1) % m6; F.append((a_, b_, b_ + m6, a_ + m6))
        F.append(tuple(reversed(range(m6)))); F.append(tuple(range((len(rings_o) - 1) * m6, len(rings_o) * m6)))
        mb.add((V, F), M_SFR)
        for b in [0.02 + 0.045 * k for k in range(14)]:
            if abs(b - AR['b']) < 0.045: continue                                     # armrest block there
            h = hr(b); rivet(mb, Bw(sg * (h + 0.0046), b, (CC + bthick(b)) / 2 + 0.002), EX * sg, 0.0019, 0.0008)
    # ---- 4g back rear: vinyl shell with piping, life-vest pouch (stitching, flap, 2 snaps, placard), top cap
    PS = offset_in(narrow(padded(fillet(P_BK, R_BK, 6), 120)), 0.006)
    mb.add(pillow(PS, 0.004, 0.0018, lambda a, b, c: Bw(a, b, bthick(b) + 0.0005 + c)), M_VIN, True)
    PP = offset_in(PS, 0.004)
    mb.add(tube([Bw(a, b, bthick(b) + 0.0045) for a, b in PP + [PP[0]]], 0.0022, 6), M_VIN, True)
    PV = fillet([(-0.125, 0.140), (0.125, 0.140), (0.125, 0.470), (-0.125, 0.470)], 0.032, 4)
    mb.add(pillow(PV, 0.030, 0.011, lambda a, b, c: Bw(a, b, bthick(b) + 0.0045 + c)), M_VIN, True)
    PST = offset_in(ccw(PV), 0.009)
    mb.add(tube([Bw(a, b, bthick(b) + 0.0045 + 0.0305) for a, b in PST + [PST[0]]], 0.0007, 4), M_ARMS)        # stitch line
    FL_ = fillet([(-0.128, 0.395), (0.128, 0.395), (0.128, 0.478), (-0.128, 0.478)], [0.02, 0.02, 0.032, 0.032], 4)
    mb.add(pillow(FL_, 0.006, 0.0025, lambda a, b, c: Bw(a, b, bthick(b) + 0.0045 + 0.030 + c)), M_VIN, True)       # flap
    for a in (-0.085, 0.085):
        c_ = Bw(a, 0.410, bthick(0.41) + 0.0045 + 0.036); mb.add(cyl(c_, c_ + NB * 0.003, 0.0065, 14), M_SAT)
    pl = Bw(0, 0.30, bthick(0.30) + 0.0045 + 0.0305)
    rbox(mb, pl, EX, DV, NB, 0.060, 0.016, 0.0006, M_BLK, r=0.003)
    text(mb, "LIFE VEST", 0.0085, pl + NB * 0.0007 + DV * 0.004, EX * -1, DV, NB)                               # read from behind
    text(mb, "UNDER SEAT BACK", 0.0045, pl + NB * 0.0007 + DV * (-0.0075), EX * -1, DV, NB)
    # ---- 4h inertia reel housing on the back's top rear + shoulder-strap guide bar over the top
    rc = Bw(0, 0.600, bthick(0.600) + 0.022)
    rbox(mb, rc, EX, DV, NB, 0.055, 0.042, 0.020, M_BLK, r=0.008)
    for a in (-0.052, 0.052): screw(mb, rc + EX * a * 0.85 + DV * (-0.030) + NB * 0.020, NB, 0.0026, M_MET)
    mb.add(cyl(rc + EX * (-0.057), rc + EX * (-0.064), 0.022, 20), M_BLK); mb.add(cyl(rc + EX * 0.057, rc + EX * 0.064, 0.022, 20), M_BLK)
    GB_B, GB_C, GB_R = L_BK + 0.010, 0.072, 0.0065                             # guide bar on the back's top rear edge (behind the fleece wrap)
    gb = [Bw(a, GB_B, GB_C) for a in (-0.122, 0.122)]
    mb.add(cyl(gb[0], gb[1], GB_R, 18), M_SAT)
    for a in (-0.126, 0.126):                                                    # bracket plates from the frame up to the bar ends
        P_ = fillet([(L_BK - 0.040, 0.060), (L_BK - 0.002, 0.060), (GB_B + 0.010, GB_C - 0.008), (GB_B + 0.010, GB_C + 0.008),
                     (L_BK - 0.002, 0.081), (L_BK - 0.040, 0.081)], [0.0, 0.004, 0.008, 0.008, 0.004, 0.0], 3)
        mb.add(close_loft([[Bw(a - 0.002, b, c) for b, c in P_], [Bw(a + 0.002, b, c) for b, c in P_]]), M_SFR)
        mb.add(cyl(Bw(a - 0.0045, GB_B, GB_C), Bw(a + 0.0045, GB_B, GB_C), 0.0045, 12), M_MET)
    # ---- 4i armrest mounts (static, r8): a block on each side of the narrowed back frame, low at the rear (FDS 737 photos: rounded
    #      block with screws, the armrest's chrome rod slides in and out of it); height-adjust knob on the block's rear face (FCOM p6)
    for side_ in ('In', 'Out'):
        sg = 1 if (ui if side_ == 'In' else uo)(1) > 0 else -1
        a0 = hr(AR['b']) + 0.0045; bc = Bf(sg * (a0 + 0.0075), AR['b'], AR['c'] - 0.001)
        rbox(mb, bc, DV, NB, EX * sg, 0.032, 0.019, 0.0075, M_SFR, r=0.007)
        for db in (-0.022, 0.022):
            for dc in (-0.010, 0.010): screw(mb, bc + EX * sg * 0.0075 + DV * db + NB * dc, EX * sg, 0.0021)
        mb.add(cyl(bc + EX * sg * 0.0075, bc + EX * sg * 0.0079, 0.0125, 20), M_BLK)                   # rod bush
        for db in (-0.020, 0.020): screw(mb, bc + NB * 0.019 + DV * db, NB, 0.0021)
        star_knob(mb, bc + NB * 0.019 + EX * sg * (-0.001), NB, 0.0085, 0.009, lobes=5)                  # armrest height
    # ---- 4j controls (FCOM p6): fore/aft T-handle (front), vertical movement lever + VERT placard (inboard), thigh-pad knob (outboard),
    #      recline lever + inertia-reel lock (inboard pan rail), lumbar knobs (outboard back channel)
    mb.add(box(W(0, bv0 + 0.004, wb1 - 0.012), EX, EY, EZ, 0.014, 0.006, 0.010), M_SFR)                  # T-handle pivot block
    mb.add(cyl(W(0, bv0 - 0.004, wb1 - 0.014), W(0, bv0 - 0.010, wb0 + 0.040), 0.0045, 10), M_CHR)
    mb.add(cyl(W(-0.034, bv0 - 0.010, wb0 + 0.040), W(0.034, bv0 - 0.010, wb0 + 0.040), 0.0085, 16), M_BLK)
    for a in (-0.034, 0.034): mb.add(cyl(W(a, bv0 - 0.010, wb0 + 0.040), W(a + (0.004 if a > 0 else -0.004), bv0 - 0.010, wb0 + 0.040), 0.0095, 16), M_BLK)
    lp = W(ui(hw + 0.003), 0.135, 0.104)                                                                  # vertical movement lever
    mb.add(cyl(lp, lp + EX * (-s) * 0.010, 0.010, 16), M_SFR)
    mb.add(tube([lp + EX * (-s) * 0.010, W(ui(hw + 0.016), 0.095, 0.112), W(ui(hw + 0.018), 0.050, 0.118)], 0.0045, 10), M_LEV)
    mb.add(cyl(W(ui(hw + 0.018), 0.052, 0.118), W(ui(hw + 0.018), 0.012, 0.120), 0.0085, 14), M_BLK)
    pv = W(ui(hw + 0.0006), 0.255, 0.082)
    rbox(mb, pv, EY, EZ, EX * (-s), 0.034, 0.011, 0.0006, M_BLK, r=0.002)
    text(mb, "VERT", 0.0085, pv + EX * (-s) * 0.0007 + EY * (-s) * 0.006, EY * (-s), EZ, EX * (-s))
    for dz in (0.0, 1.0):
        ar_ = pv + EX * (-s) * 0.0007 + EY * (-s) * (-0.022)
        tri = [ar_ + EZ * (0.006 if dz else -0.006), ar_ + EY * 0.0035 + EZ * (0.001 if dz else -0.001), ar_ - EY * 0.0035 + EZ * (0.001 if dz else -0.001)]
        mb.add((tri, [(0, 1, 2)]), M_PLW)
    star_knob(mb, W(uo(hw + 0.0005), 0.120, 0.096), EX * s, 0.017, 0.015)                                # thigh-pad adjustment
    rp = W(ui(0.1975), 0.420, 0.168)                                                                      # recline lever
    mb.add(cyl(rp, rp + EX * (-s) * 0.007, 0.009, 14), M_SFR)
    mb.add(tube([rp + EX * (-s) * 0.007, W(ui(0.207), 0.370, 0.172), W(ui(0.209), 0.300, 0.176)], 0.0042, 10), M_LEV)
    mb.add(cyl(W(ui(0.209), 0.302, 0.176), W(ui(0.209), 0.262, 0.177), 0.0080, 14), M_BLK)
    kp = W(ui(0.1905), 0.300, 0.150)                                                                      # inertia-reel lock
    mb.add(box(kp + EX * (-s) * 0.004, EY, EZ, EX, 0.012, 0.008, 0.004), M_SFR)
    mb.add(tube([kp + EX * (-s) * 0.008, W(ui(0.204), 0.265, 0.142), W(ui(0.205), 0.240, 0.135)], 0.0035, 8), M_LEV)
    mb.add(cyl(W(ui(0.205), 0.244, 0.136), W(ui(0.205), 0.226, 0.131), 0.0068, 12), M_RED)
    for sd_, r_, lb_ in ((uo, 0.017, 5), (ui, 0.015, 6)):                                                # lumbar knobs by the recline hub:
        sg_ = 1 if sd_(1) > 0 else -1                                                                       # up/down outboard, in/out inboard
        star_knob(mb, Bw(sd_(hr(0.07) + 0.0045), 0.07, 0.088), EX * sg_, r_, 0.016, lobes=lb_)
    # ---- 4k harness (unoccupied): shoulder straps from the reel over the guide bar and down the front with adjusters + tongues; lap
    #      belts from the pan rails over the cushion edges with the rotary buckle on the outboard half; crotch strap up the notch
    lift = FLC['pile'] + 0.004
    for pu in (-0.085, 0.085):
        rw = GB_R + 0.0012; pts = [Bw(pu * 0.75, 0.646, bthick(0.646) + 0.013), Bw(pu, L_BK - 0.012, GB_C + rw)]; ups = [NB, NB]
        for th in (10, 25, 40, 55, 70, 85, 100):                                  # wrap over the guide bar
            t_ = math.radians(th); pts.append(Bw(pu, GB_B + rw * math.sin(t_), GB_C + rw * math.cos(t_))); ups.append((NB * math.cos(t_) + DV * math.sin(t_)).normalized())
        for b_, c_, u_ in ((L_BK + 0.022, 0.054, DV), (L_BK + 0.022, 0.020, DV), (L_BK + 0.014, -0.012, (DV - NB).normalized()),
                           (L_BK - 0.004, -lift, -NB), (L_BK - 0.120, -lift, -NB), (L_BK - 0.230, -lift, -NB)):
            pts.append(Bw(pu, b_, c_)); ups.append(u_)
        ribbon(mb, pts, ups, 0.044, 0.0018)
        ad = Bw(pu, L_BK - 0.245, -lift - 0.003)                                                           # adjuster (satin) + tongue
        rbox(mb, ad, EX, DV, NB * (-1), 0.026, 0.014, 0.0035, M_SAT, r=0.004)
        mb.add(box(ad + DV * (-0.004) + NB * (-0.0036), EX, DV, NB, 0.020, 0.003, 0.0004), M_BLK)
        ribbon(mb, [Bw(pu, L_BK - 0.258, -lift), Bw(pu, L_BK - 0.300, -lift)], [-NB, -NB], 0.044, 0.0022)  # folded end
        tg = Bw(pu, L_BK - 0.322, -lift - 0.002)
        rbox(mb, tg, EX, DV, NB * (-1), 0.018, 0.022, 0.0014, M_CHR, r=0.004)
        mb.add(box(tg + DV * 0.006 + NB * (-0.0015), EX, DV, NB, 0.011, 0.004, 0.0003), M_BLK)
    for sg in (-1, 1):
        an = W(sg * 0.1905, 0.445, 0.178)                                                                  # anchor fitting on the rail
        mb.add(box(an + EX * sg * 0.004, EY, EZ, EX, 0.014, 0.012, 0.003), M_SAT)
        mb.add(cyl(an + EX * sg * 0.0065, an + EX * sg * 0.0095, 0.0055, 12), M_MET)
        pts = [an + EX * sg * 0.009 + EZ * 0.012, W(sg * (CU['hw'] + 0.027), 0.432, ctop(0.43) - 0.018), W(sg * (CU['hw'] - 0.004), 0.415, ctop(0.415) + lift),
               W(sg * (CU['hw'] - 0.030), 0.360, ctop(0.36) + lift), W(sg * (CU['hw'] - 0.055), 0.300, ctop(0.30) + lift),
               W(sg * (CU['hw'] - 0.075), 0.255, ctop(0.255) + lift)]
        ups = [EX * sg, (EX * sg + EZ).normalized(), EZ, EZ, EZ, EZ]
        ribbon(mb, pts, ups, 0.046, 0.0018)
        aj = W(sg * (CU['hw'] - 0.042), 0.330, ctop(0.33) + lift + 0.002)                                  # lap adjuster
        rbox(mb, aj, EX * sg * (-1), EY, EZ, 0.012, 0.027, 0.0035, M_SAT, r=0.004)
    bk_c = W(uo(CU['hw'] - 0.095), 0.230, ctop(0.23) + lift + 0.001)                                       # rotary buckle (outboard)
    n_ = 40
    body = [[bk_c + EZ * z + (EX * math.cos(2 * math.pi * k / n_) + EY * math.sin(2 * math.pi * k / n_)) * r for k in range(n_)]
            for r, z in ((0.036, 0.0), (0.0375, 0.002), (0.0375, 0.008), (0.035, 0.011))]
    mb.add(loop_tube(body), M_SAT, True)
    for k in range(5):                                                                                     # strap slots round the rim
        a = 2 * math.pi * k / 5 + 0.6; d = EX * math.cos(a) + EY * math.sin(a)
        mb.add(box(bk_c + d * 0.0372 + EZ * 0.005, d, d.cross(EZ) * -1, EZ, 0.0012, 0.010, 0.0022), M_BLK)
    dial = [[bk_c + EZ * z + (EX * math.cos(2 * math.pi * k / n_) + EY * math.sin(2 * math.pi * k / n_)) * r * (1 + 0.04 * math.cos(8 * 2 * math.pi * k / n_))
             for k in range(n_)] for r, z in ((0.027, 0.011), (0.027, 0.016), (0.024, 0.0185))]
    mb.add(loop_tube(dial), M_BLK, True)
    mb.add(box(bk_c + EZ * 0.0187 + EX * 0.008, EX, EY, EZ, 0.010, 0.0025, 0.0004), M_PLW)                 # turn arrow
    mb.add(([bk_c + EZ * 0.0188 + EX * 0.024, bk_c + EZ * 0.0188 + EX * 0.017 + EY * 0.005, bk_c + EZ * 0.0188 + EX * 0.017 - EY * 0.005], [(0, 1, 2)]), M_PLW)
    tg = W(ui(CU['hw'] - 0.090), 0.240, ctop(0.24) + lift + 0.001)                                         # other lap tongue
    rbox(mb, tg, EY, EX, EZ, 0.026, 0.017, 0.0014, M_CHR, r=0.004)
    cs = [W(0, 0.010, 0.152), W(0, 0.030, 0.168), W(0, 0.060, 0.1705), W(0, CU['notch_d'] - 0.020, 0.172), W(0, CU['notch_d'] + 0.004, ctop(CU['notch_d']) - 0.006),
          W(0, CU['notch_d'] + 0.025, ctop(CU['notch_d'] + 0.025) + lift), W(uo(0.030), 0.205, ctop(0.205) + lift)]
    ribbon(mb, cs, [EY * -1, EZ, EZ, EZ, (EZ - EY).normalized(), EZ, EZ], 0.042, 0.0020)
    ct = W(uo(0.042), 0.214, ctop(0.214) + lift + 0.002)
    rbox(mb, ct, EX, EY, EZ, 0.016, 0.022, 0.0014, M_CHR, r=0.004)
    seat = mb.build("CKPT_Seat_" + tag, [C_CK], sharp=40, origin=Matrix.Translation(W(0, 0.235, 0.0)))
    seat["detail"] = ("Crew seat v4 (2026-10-28, high detail; FCOM E&F p6, TMJ Fig. 3 text, D-CIRJ pano, harness photos, JET sheepskin photos): "
                      "track carriages + lock plunger, riveted pedestal covers with access plates, bellows, riveted pan rails, recline hubs, "
                      "back side channels, vinyl rear shell with the life-vest pouch, inertia-reel housing + guide bar, armrest posts with "
                      "height knobs, T fore/aft handle, VERT lever, thigh-pad knob, recline lever, inertia-reel lock, lumbar knobs, 5-point "
                      "harness with rotary buckle (unoccupied). Cores = v3.1 (sheepskin unchanged). Sizes ESTIMATED.")
    # ---- 4l armrests (moving, r8): vinyl pad with piping on a riveted channel; rear housing round the pivot (FDS 737 photos: box with a
    #      big rounded lower-rear corner, rivets, rising behind the pad end); chrome rod on the pivot axis that slides into the block.
    #      Origin = the deployed pivot.  anim RXS: 0 down (out) -> f_up folded up (out) -> 100 slid in (stowed behind the cushion edge).
    for side_ in ('In', 'Out'):
        ua = (ui if side_ == 'In' else uo)(AR['u']); sx = 1 if ua > 0 else -1; piv = Bf(ua, AR['b'], AR['c'])
        mb = MB()
        L_ = AR['len']; hw_ = AR['hw']
        PA = fillet([(-L_, -hw_), (-0.012, -hw_), (-0.012, hw_), (-L_, hw_)], [0.026, 0.010, 0.010, 0.026], 5)
        fpad = lambda p_, q_, c: piv + EY * p_ + EX * q_ + EZ * (0.006 + c)
        mb.add(pillow(PA, 0.036, 0.013, fpad, nr=4), M_ARM, True)
        PE = offset_in(ccw(PA), 0.0002)
        mb.add(tube([fpad(p_, q_, 0.0232) for p_, q_ in PE + [PE[0]]], 0.0018, 6), M_ARMS, True)          # piping welt
        # channel under the pad (U section, open downwards), from inside the housing to the front end cap
        ch_hw = 0.021; c0, c1 = -0.012, 0.006; pa_, pb_ = -0.064, -L_ + 0.008; pm_, ph_ = (pa_ + pb_) / 2, (pa_ - pb_) / 2
        for sg in (-1, 1):
            mb.add(box(piv + EY * pm_ + EX * (sg * (ch_hw - 0.0015)) + EZ * ((c0 + c1) / 2), EY, EX, EZ, ph_, 0.0015, (c1 - c0) / 2), M_SFR)
            rivet_row(mb, piv + EY * (pb_ + 0.010) + EX * (sg * (ch_hw + 0.0001)) + EZ * (-0.004), piv + EY * (-0.085) + EX * (sg * (ch_hw + 0.0001)) + EZ * (-0.004),
                      EX * sg, pitch=0.035, margin=0.004, r=0.0016, h=0.0007)
        mb.add(box(piv + EY * pm_ + EZ * (c1 - 0.0015), EY, EX, EZ, ph_, ch_hw, 0.0015), M_SFR)
        mb.add(box(piv + EY * (pb_ - 0.0015) + EZ * ((c0 + c1) / 2), EY, EX, EZ, 0.0015, ch_hw, (c1 - c0) / 2), M_SFR)
        # rear housing (profile in (p, z), across q +-0.027)
        HP = fillet([(-0.078, -0.013), (-0.046, -0.022), (0.026, -0.022), (0.026, 0.034), (-0.005, 0.034), (-0.011, 0.006), (-0.078, 0.006)],
                    [0.004, 0.010, 0.020, 0.009, 0.004, 0.0, 0.003], 4)
        HQ = 0.027
        mb.add(close_loft([[piv + EY * p_ + EZ * z_ + EX * q_ for p_, z_ in HP] for q_ in (-HQ, HQ)]), M_SFR)
        for q_ in (-HQ, HQ):                                                                              # rivets on both side plates
            for p_, z_ in ((-0.070, -0.001), (-0.044, -0.014), (-0.012, -0.015), (0.012, -0.012), (0.019, 0.006), (0.019, 0.025), (0.000, 0.027)):
                rivet(mb, piv + EY * p_ + EZ * z_ + EX * (q_ + math.copysign(0.0001, q_)), EX * math.copysign(1, q_), 0.0017, 0.0007)
        po = piv + EX * (sx * HQ)                                                                         # pivot cap + screw (outer side)
        mb.add(cyl(po, po + EX * (sx * 0.0022), 0.0115, 22), M_SAT)
        screw(mb, po + EX * (sx * 0.0022), EX * sx, 0.0035)
        mb.add(cyl(piv + EX * (-sx * HQ), piv + EX * (-sx * (HQ + 0.072)), 0.009, 20), M_CHR)                # slide rod (into the block)
        arm = mb.build("CKPT_SeatArm_%s_%s" % (tag, side_), [C_CK], sharp=45, origin=Matrix.Translation(piv))
        arm['anim_clip'] = 'seat_arm_%s_%s' % (tag.lower(), side_.lower()); arm['anim_kind'] = 'RXS'
        arm['anim_pts'] = [0.0, 0.0, 0.0, AR['f_up'], AR['fold'], 0.0, 100.0, AR['fold'], -sx * AR['slide']]   # [frame, deg X, slide m X]
        arm['anim_keys'] = (0.0, AR['fold'] / 2, AR['fold']); arm['msfs_node'] = True
        arm["detail"] = ("%s %s armrest v4 r8: light grey vinyl pad with piping on a riveted channel, rear housing on a chrome rod that slides "
                         "in a block low on the back frame (the author 2026-10-29: stows behind the seat cushion, pulled out parallel with the seat "
                         "then folded down; FDS 737 photos).  Clip: 0 down, %d folded up (out), 100 slid in %.1f cm = stowed (%s)"
                         % (tag, side_.lower(), AR['f_up'], AR['slide'] * 100, "starts stowed - the author" if side_ == 'In' else "starts down"))
    made_seats[tag] = seat


# ------------------------------------------------------------------ 4m. OBSERVER (jump) SEAT - new meshes on the existing objects
#   (origins, hinge axes, the seat_observer actions and the stowed pose are kept; FCOM E&F p7/8 drawing + procedure, TMJ Fig. 4,
#   photos 'cockpit mx' (stowed back: painted panel with the blue WARNING placard), D-CIRJ pano back face (reel housing + strap,
#   pin fittings).  Built in each object's local frame = the deployed pose (rotation 0).
M_LIN = M_("M_CkLiner"); M_BELT = M_("M_SeatBelt"); M_BLUEP = M_("M_PlacardBlue"); M_PLAC = M_("M_CkPlacard"); M_WARN = M_("M_CkWarn")
M_UNIT = M_("M_CkUnit")
def swap_mesh(name, mb, sharp=40):
    o = bpy.data.objects.get(name)
    if o is None: warn.append('missing ' + name); return None
    old = o.data; me = mb.mesh(name + '_v4', sharp); o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    me.name = name; made.append(name); o['detail_v4'] = 'v4 (2026-10-28) high-detail mesh, same hinge / animation'
    return o
OBS = bpy.data.objects.get('CKPT_ObserverBack')
if OBS is not None:
    W_, H_ = 0.340, 0.620                                                         # back panel (local: x into the passage = -, z up, y aft)
    mb = MB()
    PBk = fillet(ccw([(-W_, 0.0), (-0.004, 0.0), (-0.004, H_), (-W_, H_)]), [0.040, 0.034, 0.034, 0.045], 6)   # radii > the cushion inset (no folded corners)
    mb.add(pillow(PBk, 0.020, 0.006, lambda a, b, c: Vector((a, 0.030 + c, b))), M_LIN, True)                 # painted rear panel
    rivet_row(mb, Vector((-W_ + 0.012, 0.0505, 0.015)), Vector((-0.016, 0.0505, 0.015)), EY, pitch=0.045, material=M_LIN)
    rivet_row(mb, Vector((-W_ + 0.012, 0.0505, H_ - 0.015)), Vector((-0.016, 0.0505, H_ - 0.015)), EY, pitch=0.045, material=M_LIN)
    PC = offset_in(PBk, 0.016)
    mb.add(pillow(PC, 0.034, 0.012, lambda a, b, c: Vector((a, 0.031 - c, b)), nr=4), M_SEAT, True)          # cushion on the front (-y)
    for zz in (0.21, 0.42):                                                       # cushion seams
        mb.add(tube([Vector((-W_ + 0.030, -0.0032, zz)), Vector((-0.020, -0.0032, zz))], 0.0018, 6), M_SEAT, True)
    # hinge: leaf + 3 knuckles on the axis (x 0, y 0)
    for z0_, z1_ in ((0.04, 0.12), (0.27, 0.35), (0.50, 0.58)):
        mb.add(cyl(Vector((0, 0, z0_)), Vector((0, 0, z1_)), 0.0095, 14), M_MET)
        mb.add(box(Vector((-0.012, 0.024, (z0_ + z1_) / 2)), EX, EY, EZ, 0.012, 0.024, (z1_ - z0_) / 2), M_MET)
    # latch + release trigger on the free edge (FCOM: 'push the trigger for backrest release')
    mb.add(box(Vector((-W_ - 0.004, 0.040, H_ * 0.55)), EX, EY, EZ, 0.006, 0.008, 0.020), M_CHR)
    mb.add(tube([Vector((-W_ + 0.010, 0.052, H_ * 0.62)), Vector((-W_ + 0.040, 0.060, H_ * 0.62)), Vector((-W_ + 0.060, 0.060, H_ * 0.60))], 0.0045, 8), M_BLK)
    # inertia-reel housing on the top edge (light blue-grey, D-CIRJ pano) + diagonal shoulder strap down the front + tongue
    rc_ = Vector((-W_ * 0.78, 0.022, H_ + 0.028))
    rbox(mb, rc_, EX, EZ, EY, 0.045, 0.027, 0.028, M_LIN, r=0.007)
    mb.add(box(rc_ + EZ * (-0.020) + EY * (-0.029), EX, EZ, EY, 0.024, 0.0025, 0.0006), M_BLK)                 # strap slot
    sp = [rc_ + EZ * (-0.024) + EY * (-0.0085), Vector((-W_ * 0.75, -0.0055, H_ - 0.035)), Vector((-W_ * 0.55, -0.0050, H_ * 0.62)),
          Vector((-W_ * 0.33, -0.0050, H_ * 0.30)), Vector((-W_ * 0.20, -0.0050, H_ * 0.10))]
    ribbon(mb, sp, [EY * -1] * len(sp), 0.044, 0.0018, M_BELT)
    tg = Vector((-W_ * 0.17, -0.0065, H_ * 0.06))
    rbox(mb, tg, EX, EZ, EY * -1, 0.018, 0.024, 0.0014, M_CHR, r=0.004)
    # rear placards: WARNING (blue, white text) + equipment icons (white, red borders) + arrow
    wp = Vector((-W_ * 0.47, 0.0512, H_ - 0.110))
    rbox(mb, wp, EX * -1, EZ, EY, 0.105, 0.026, 0.0006, M_BLUEP, r=0.012)
    text(mb, "WARNING: SEAT BACK MUST BE LATCHED", 0.0068, wp + EY * 0.0007 + EZ * 0.008, EX * -1, EZ, EY)
    text(mb, "IN PLACE BEFORE SEAT MAY BE OCCUPIED", 0.0068, wp + EY * 0.0007 + EZ * (-0.009), EX * -1, EZ, EY)
    for k, zz in enumerate((0.40, 0.32, 0.24, 0.16)):
        c_ = Vector((-0.130, 0.0512, zz))
        rbox(mb, c_, EX * -1, EZ, EY, 0.030, 0.034, 0.0006, M_PLAC, r=0.006)
        mb.add(tube([c_ + EY * 0.0008 + EX * a_ + EZ * b_ for a_, b_ in fillet(ccw([(-0.027, -0.031), (0.027, -0.031), (0.027, 0.031), (-0.027, 0.031)]), 0.005, 3)]
                    + [c_ + EY * 0.0008 + EX * -0.027 + EZ * -0.026], 0.0012, 4), M_WARN)
    ar_ = Vector((-0.130, 0.0515, 0.095))
    mb.add(([ar_ + EZ * 0.028, ar_ + EX * 0.026 + EZ * -0.018, ar_ + EX * -0.026 + EZ * -0.018], [(0, 1, 2)]), M_WARN)
    swap_mesh('CKPT_ObserverBack', mb)
OBP = bpy.data.objects.get('CKPT_ObserverPan')
if OBP is not None:
    PW, PY = 0.392, 0.164                                                         # pan (local: x into the passage = -, y aft, z up)
    mb = MB()
    PPn = fillet(ccw([(-PW, -PY), (-0.004, -PY), (-0.004, PY), (-PW, PY)]), [0.060, 0.058, 0.058, 0.060], 6)   # radii > the cushion + seam inset
    mb.add(pillow(PPn, 0.020, 0.005, lambda a, b, c: Vector((a, b, c))), M_LIN, True)                         # painted pan frame
    rivet_row(mb, Vector((-PW + 0.015, -PY - 0.0002, 0.010)), Vector((-0.020, -PY - 0.0002, 0.010)), EY * -1, pitch=0.045, material=M_LIN)
    PCn = offset_in(PPn, 0.010)
    mb.add(pillow(PCn, 0.046, 0.016, lambda a, b, c: Vector((a, b, 0.019 + c)), nr=4), M_SEAT, True)        # cushion
    SM = offset_in(PCn, 0.024)
    mb.add(tube([Vector((a, b, 0.0655)) for a, b in SM + [SM[0]]], 0.0016, 6), M_SEAT, True)
    for y0_, y1_ in ((-0.140, -0.060), (0.060, 0.140)):                           # hinge knuckles on the axis (y along the wall)
        mb.add(cyl(Vector((0, y0_, 0)), Vector((0, y1_, 0)), 0.0095, 14), M_MET)
        mb.add(box(Vector((-0.012, (y0_ + y1_) / 2, 0.008)), EX, EY, EZ, 0.012, (y1_ - y0_) / 2, 0.008), M_MET)
    for yy in (-PY + 0.035, PY - 0.035):                                          # pin fittings on the free edge + coiled lanyards
        mb.add(cyl(Vector((-PW + 0.012, yy, 0.012)), Vector((-PW - 0.012, yy, 0.012)), 0.0065, 12), M_MET)
        mb.add(cyl(Vector((-PW - 0.012, yy, 0.012)), Vector((-PW - 0.018, yy, 0.012)), 0.010, 14), M_BLK)
        mb.add(helix(Vector((-PW - 0.004, yy, 0.026)), (0, 1 if yy < 0 else -1, 0), 0.005, 0.006, 0.07, rw=0.0013, n=6), M_MET)
    # lap belt: anchors at the rear corners, halves lying on the cushion, lift-lever buckle + tongue
    lt = 0.0675
    for sg, xa in ((1, -0.020), (-1, -PW + 0.020)):
        an = Vector((xa, PY - 0.025, 0.012))
        mb.add(box(an, EX, EY, EZ, 0.008, 0.012, 0.004), M_SAT)
        pts = [an + EZ * 0.006, Vector((xa - sg * 0.004, PY - 0.022, lt - 0.010)), Vector((xa - sg * 0.016, PY - 0.050, lt)),
               Vector((xa - sg * 0.040, PY - 0.090, lt)), Vector((-PW / 2 + sg * 0.060, 0.000, lt))]
        ribbon(mb, pts, [EY, (EY + EZ).normalized(), EZ, EZ, EZ], 0.044, 0.0018, M_BELT)
    bkl = Vector((-PW / 2 + 0.030, -0.012, lt + 0.002))
    rbox(mb, bkl, EX, EY, EZ, 0.034, 0.024, 0.004, M_SAT, r=0.006)
    rbox(mb, bkl + EZ * 0.004 + EX * 0.004, EX, EY, EZ, 0.024, 0.016, 0.0015, M_CHR, r=0.004)
    rbox(mb, Vector((-PW / 2 - 0.040, -0.008, lt + 0.001)), EX, EY, EZ, 0.022, 0.017, 0.0014, M_CHR, r=0.004)
    swap_mesh('CKPT_ObserverPan', mb)

# ------------------------------------------------------------------ 5. checks
vl.update()
def bvh_of(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [o.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
NEW = [bpy.data.objects[n] for n in made if bpy.data.objects.get(n)]
checks['tris'] = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in NEW}
ENV = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in made and not o.hide_render and not o.name.startswith(('CKPT_Seat', 'CKPT_Fleece'))
       and any(c.name in ('INT_Cockpit', 'INT_MainPanel', 'INT_SideWall', 'INT_Pedestal', 'INT_Floor') for c in o.users_collection)]
def aabb(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(v[i] for v in ws) for i in range(3)], [max(v[i] for v in ws) for i in range(3)]
def ov(a, b, pad=0.0): return all(a[0][i] - pad <= b[1][i] and b[0][i] - pad <= a[1][i] for i in range(3))
def clashes(objs):
    out = {}
    for o in objs:
        ab = aabb(o); bo = bvh_of(o)
        for e in ENV:
            if not ov(ab, aabb(e)): continue
            pairs = bo.overlap(bvh_of(e))
            if pairs: out.setdefault(o.name, []).append("%s(%d)" % (e.name, len(pairs)))
    return out
checks['clash_down'] = clashes(NEW)
arms = [o for o in NEW if o.name.startswith('CKPT_SeatArm_')]
REST_LOC = {a.name: a.location.copy() for a in arms}
def arm_pose(a, f):
    q = list(a['anim_pts']); K = [(q[i], q[i + 1], q[i + 2]) for i in range(0, len(q) - 2, 3)]
    def pw(j):
        if f <= K[0][0]: return K[0][j]
        for k0, k1 in zip(K[:-1], K[1:]):
            if f <= k1[0]: return k0[j] + (k1[j] - k0[j]) * (f - k0[0]) / max(1e-9, k1[0] - k0[0])
        return K[-1][j]
    a.rotation_euler.x = math.radians(pw(1)); a.location = REST_LOC[a.name] + Vector((pw(2), 0, 0))
# arm bodies without the chrome rod (the rod is meant to sit in the block / back frame) for the arm-vs-own-seat check
NOROD = {}
for a in arms:
    bm = bmesh.new(); bm.from_mesh(a.data); ci = [i for i, m in enumerate(a.data.materials) if m and m.name == M_CHR.name]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in ci], context='FACES')
    me = bpy.data.meshes.new(a.name + '_norod'); bm.to_mesh(me); bm.free(); NOROD[a.name] = me
def bvh_me(o, me): return BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
checks['clash_frames'] = {}; checks['arm_vs_own_seat'] = {}; checks['rod_vs_own_seat'] = {}; checks['arm_clear_mm'] = {}
SEATB = {t_: [bvh_of(bpy.data.objects[n]) for n in ("CKPT_Seat_" + t_, "CKPT_SeatFleece_" + t_)] for t_ in ('L', 'R')}
SEATO = {t_: [bpy.data.objects[n] for n in ("CKPT_Seat_" + t_, "CKPT_SeatFleece_" + t_)] for t_ in ('L', 'R')}
for f in (0, 15, 30, 45, 60, 70, 80, 90, 100):
    for a in arms: arm_pose(a, f)
    vl.update()
    cf = clashes(arms)
    if cf: checks['clash_frames'][f] = cf
    for a in arms:
        t_ = a.name.split('_')[2]; ba = bvh_me(a, NOROD[a.name]); br = bvh_of(a)
        for n, bs_ in zip(("Seat", "Fleece"), SEATB[t_]):
            k = len(ba.overlap(bs_))
            if k: checks['arm_vs_own_seat'].setdefault(a.name, []).append("f%d %s(%d)" % (f, n, k))
            k2 = len(br.overlap(bs_)) - k
            if k2: checks['rod_vs_own_seat'].setdefault(a.name, []).append("f%d %s(+%d)" % (f, n, k2))
        # minimum clearance of the arm body (no rod) to the seat + fleece surfaces, sampled at the body vertices
        dmin = 1e9; me = NOROD[a.name]
        for v in list(me.vertices)[::3]:
            p_ = a.matrix_world @ v.co
            for bs_ in SEATB[t_]:
                hit = bs_.find_nearest(p_, 0.05)
                if hit[0] is not None: dmin = min(dmin, hit[3])
        checks['arm_clear_mm'].setdefault(a.name, {})[f] = round(dmin * 1000, 1) if dmin < 1e8 else '>50'
for a in arms: arm_pose(a, 0)
for me in NOROD.values(): bpy.data.meshes.remove(me)
vl.update()
# sheepskin still on the cushion: fleece vertices of the back part that now lie outside the narrowed frame AND behind the step
fl_out = {}
for t_, s_ in (('L', 1), ('R', -1)):
    fo = bpy.data.objects["CKPT_SeatFleece_" + t_]; B0_ = Vector((s_ * XS, Y0 + BK['v'], FLS + BK['w'])); n_ = 0
    for v in fo.data.vertices:
        p_ = fo.matrix_world @ v.co - B0_; a_ = p_.x; b_ = p_.dot(DV); c_ = p_.dot(NB)
        if b_ < -0.05: continue
        dsh = -BK['dish'] * (a_ / 0.195) ** 2 - BK['lumbar'] * math.sin(math.pi * min(max((b_ - 0.08) / 0.30, 0.0), 1.0)) ** 2
        if c_ - dsh > C_FULL and abs(a_) > WN + 0.002: n_ += 1
    fl_out[t_] = n_
checks['fleece_past_step'] = fl_out
seatL = [bpy.data.objects[n] for n in ("CKPT_Seat_L", "CKPT_SeatFleece_L", "CKPT_SeatArm_L_In", "CKPT_SeatArm_L_Out")]
checks['cam_dist'] = {o.name: round((bvh_of(o).find_nearest(CAM)[0] - CAM).length, 3) for o in seatL}
sc_ = bpy.data.scenes.get('_SEAT_SCENE')
if sc_: bpy.data.scenes.remove(sc_)
checks['made'] = made; checks['t'] = round(time.time() - T0, 1); checks['warn'] = warn

# ------------------------------------------------------------------ 6. output
def dump(path, names):
    import numpy as np
    arr = {}; meta = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
        T = [[tuple(M @ me.vertices[i].co) for i in t.vertices] for t in me.loop_triangles]
        mi = [me.polygons[t.polygon_index].material_index for t in me.loop_triangles]
        arr[n + '__T'] = np.array(T, np.float32).reshape(-1, 3, 3); arr[n + '__mi'] = np.array(mi, np.int16)
        meta[n] = {'mats': [m.name if m else None for m in o.data.materials], 'n': len(T), 'colls': [c.name for c in o.users_collection],
                   'parent': o.parent.name if o.parent else None, 'tags': {}}
        oe.to_mesh_clear()
    np.savez(path, **arr); json.dump(meta, open(path + '.json', 'w'))
if MODE == 'preview':
    dump(ARGS[1], made + ['CKPT_SeatFleece_L', 'CKPT_SeatFleece_R', 'CKPT_SeatTracks_L', 'CKPT_SeatTracks_R', 'CKPT_ObserverMount'])
    json.dump(dict(ok=True, checks=checks), open(ARGS[1] + '.report.json', 'w'), indent=1, default=str)
elif MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=ARGS[1], compress=True)
    json.dump(dict(ok=True, checks=checks), open(ARGS[2], 'w'), indent=1, default=str)
print('SEAT4_DONE', json.dumps(checks, default=str)[:3000])
