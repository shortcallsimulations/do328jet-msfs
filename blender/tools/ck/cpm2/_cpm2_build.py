# DO328JET cabin photo-match fix batch cpm2 (2026-10-24) - the author on sheets 28a-c: "Seats carpet service panel and windows sound good!
#   Yes for navy and yeah I think near white/egg shell looking color for the sidewalls".
#   Runs in BACKGROUND on the main file, saves a COPY:  blender -b <main.blend> --python _cpm2_build.py -- <out.blend> <result.json> [sections]
#   sections (comma list, default all): colours, seats, psu, bezels
#   colours  M_CabFloor navy carpet, M_CabSidePanel egg-shell, M_CabLiner + M_WinBezel lighter egg-shell
#   seats    seat meshes v3: sculpted backs (headrest bulge, side bolsters, lumbar, stitched seams), thick cushions with a rolled
#            front, tray table with a chrome latch loop, bulging literature pocket; legs / side frames / arms / bar / studs as v2;
#            row-1 harness re-laid on the new front surface
#   psu      per unit: frosted reading-light lens panel, square keys (orange CALL), large ribbed air vents in raised bulges,
#            loudspeaker grille moved aft (TMJ order kept: O2 door, signs, lights, keys, vents, grille)
#   bezels   window bezels v2: thick rounded-square frame funnelling to an oval opening with a short reveal (photo 51)
import bpy, bmesh, math, json, sys, time, traceback, hashlib, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT, RES = A_[0], A_[1]
SECTIONS = A_[2].split(',') if len(A_) > 2 else ['colours', 'seats', 'psu', 'bezels']
SCR = r"C:\dev\do328jet\blender"; TAG = 'cpm2'; made = []; R = {'sections': SECTIONS, 'checks': {}, 'err': None, 't0': time.strftime('%H:%M:%S')}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def save_res(): json.dump(R, open(RES, 'w'), indent=1)
try:
    R['base_md5'] = md5(bpy.data.filepath)
    exec(open(SCR + r"\geo_lib.py", encoding="utf-8").read())
    G = {}; exec(open(SCR + r"\cabin2_geom.py", encoding="utf-8").read(), G)
    CG = {}; exec(open(SCR + r"\cabin_geom.py", encoding="utf-8").read(), CG)
    C4 = {}; exec(open(SCR + r"\cabin4_geom.py", encoding="utf-8").read(), C4)
    D = bpy.data; scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
    FW = CG['FLOOR_WL']
    def M(name): return D.materials[name]
    def bvh_world(o):
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); Mw = o.matrix_world
        V = [Mw @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
        return BVHTree.FromPolygons(V, F), V
    def overlaps(A, B):
        out = {}; TB = {}
        for a in A:
            ta = bvh_world(a)[0]
            for b in B:
                if b is a or b.type != 'MESH': continue
                if b.name not in TB: TB[b.name] = bvh_world(b)[0]
                k = len(ta.overlap(TB[b.name]))
                if k: out[a.name + '|' + b.name] = k
        return out
    smooth = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(min(max((x - e0) / (e1 - e0), 0.0), 1.0))

    # ===================================================================================== colours
    if 'colours' in SECTIONS:
        def lin(c): return ((c / 255 + 0.055) / 1.055) ** 2.4
        cf = M('M_CabFloor'); cf.diffuse_color = (lin(28), lin(36), lin(72), 1.0); cf.roughness = 0.92      # navy carpet (Taos photos)
        sp = M('M_CabSidePanel'); sp.diffuse_color = (lin(238), lin(233), lin(220), 1.0)                      # sidewall panels: egg-shell (the author)
        cl = M('M_CabLiner'); cl.diffuse_color = (lin(243), lin(240), lin(232), 1.0)                          # lining (dado, ceiling): lighter egg-shell
        cb = M('M_WinBezel'); cb.diffuse_color = (lin(242), lin(238), lin(228), 1.0)
        R['checks']['colours'] = {m.name: [round(x, 4) for x in m.diffuse_color[:3]] for m in (cf, sp, cl, cb)}

    # ===================================================================================== seats v3
    if 'seats' in SECTIONS:
        S = G['SEAT']; REC = math.radians(S['back_recline']); sR, cR = math.sin(REC), math.cos(REC)
        UL = C4['SEATC']['u_leg']
        M_LEATHER = M('M_SeatLeather'); M_LEATHER_HI = M('M_SeatHeadrest'); M_SFRAME = M('M_SeatFrame'); M_SPLAS = M('M_SeatPlastic')
        M_ARM = M('M_SeatArmrest'); M_BELT = M('M_SeatBelt'); M_CHR = M('M_Chrome'); M_PLAC = M('M_PlacardWhite')
        M_SEAM = mat("M_SeatSeam", (0.115, 0.12, 0.13, 1), 0.0, 0.6)
        M_POCKET = mat("M_SeatPocket", (0.15, 0.155, 0.165, 1), 0.0, 0.95)
        M_TRAY = mat("M_SeatTray", (0.62, 0.63, 0.64, 1), 0.0, 0.45)
        bv, bw = S['back_base']
        tb_old = lambda b: 0.095 - 0.025 * min(max(b / 0.715, 0.0), 1.0)
        TBK = lambda b: tb_old(b) + 0.012                                     # v3 back 12 mm thicker (rear face moves aft)
        # back outline half-width (v1 outline: waist at the hip, widest at the shoulders, 70 mm corner fillets on the top)
        def WB(b):
            pts = [(-0.08, 0.225), (0.18, 0.212), (0.44, 0.236), (0.60, 0.240), (0.645, 0.232)]
            if b >= 0.645: return 0.162 + math.sqrt(max(0.0, 0.07 ** 2 - (b - 0.645) ** 2))
            for (b0_, w0), (b1_, w1) in zip(pts[:-1], pts[1:]):
                if b <= b1_: return w0 + (w1 - w0) * (b - b0_) / (b1_ - b0_)
            return pts[-1][1]
        B0, B1 = -0.08, 0.715
        # front sculpt (metres toward the front): crown, headrest bulge above a seam that dips at the sides, side bolsters outside
        # V-seams that widen upward, lumbar pad, all from the Taos / Sun-Air photos (40, 46, 48) - sizes ESTIMATED
        HS = lambda a: 0.495 - 0.045 * (a / 0.20) ** 2                       # headrest seam
        BS = lambda b: 0.085 + 0.085 * (max(0.0, min(b, 0.47) - 0.02) / 0.45) ** 1.4   # bolster seam |a|
        def bulge(a, b):
            w = WB(b); crown = 0.007 * max(0.0, 1 - (a / max(w, 1e-3)) ** 2)
            hz = smooth(HS(a) - 0.012, HS(a) + 0.020, b)
            head = 0.026 * hz * max(0.0, 1 - (abs(a) / 0.215) ** 4)
            s = BS(b); body = 1 - hz
            bol = 0.020 * smooth(s - 0.004, s + 0.022, abs(a)) * smooth(0.0, 0.06, b) * body
            lum = 0.012 * math.exp(-((b - 0.12) / 0.075) ** 2) * (1 - smooth(s - 0.02, s, abs(a))) * body
            return crown + head + bol + lum
        def e_at(x, y, px=4.0, py0=3.0, py1=3.0):
            ex = max(0.0, 1 - abs(x) ** px) ** (1 / px)
            py = py0 if y < 0.5 else py1
            ey = max(0.0, 1 - abs(2 * y - 1) ** py) ** (1 / py)
            return ex * ey
        CURL = lambda b: 0.025 * smooth(0.48, 0.715, b)                      # top of the back rolls forward (photo 40 profile)
        def back_front_c(a, b):
            x = a / WB(b); y = (b - B0) / (B1 - B0); e = e_at(max(-1, min(1, x)), y)
            return TBK(b) / 2 - TBK(b) / 2 * e - bulge(a, b) * e ** 0.7 - CURL(b)
        def back_rear_c(a, b):
            x = a / WB(b); y = (b - B0) / (B1 - B0); e = e_at(max(-1, min(1, x)), y)
            return TBK(b) / 2 + TBK(b) / 2 * e - CURL(b)
        def spillow(b0, b1, W, T, cm, bul, fmap, nx=22, ny=36, px=4.0, py0=3.0, py1=3.0):
            """closed sculpted pillow over (a, b): half-width W(b), thickness T(b) about the mid-surface cm(b) (+c = rear / down),
               front bulge bul(a, b) toward -c; superelliptic edges; front and rear grids share the boundary ring"""
            xs = [math.sin(math.pi / 2 * (-1 + 2 * i / nx)) for i in range(nx + 1)]
            ys = [(1 - math.cos(math.pi * j / ny)) / 2 for j in range(ny + 1)]
            V = []; F = []; idx = {}
            for side in (0, 1):
                for j, y in enumerate(ys):
                    b = b0 + (b1 - b0) * y
                    for i, x in enumerate(xs):
                        if side == 1 and (i == 0 or i == nx or j == 0 or j == ny): idx[(1, i, j)] = idx[(0, i, j)]; continue
                        a = x * W(b); e = e_at(x, y, px, py0, py1); h = T(b) / 2 * e
                        c = cm(b) - h - bul(a, b) * e ** 0.7 if side == 0 else cm(b) + h
                        idx[(side, i, j)] = len(V); V.append(tuple(fmap(a, b, c)))
            for side in (0, 1):
                for j in range(ny):
                    for i in range(nx):
                        q = (idx[(side, i, j)], idx[(side, i + 1, j)], idx[(side, i + 1, j + 1)], idx[(side, i, j + 1)])
                        F.append(q if side == 0 else q[::-1])
            return V, F
        def ribbon2d(pts, half, cfun, fmap):
            """seam strip along a 2D (a, b) polyline, lying cfun(a, b) (already offset off the surface)"""
            V = []; F = []
            for k, (a, b) in enumerate(pts):
                p0 = pts[max(k - 1, 0)]; p1 = pts[min(k + 1, len(pts) - 1)]
                ta, tb_ = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(ta, tb_) or 1.0; na, nb = -tb_ / L * half, ta / L * half
                for sg in (-1, 1):
                    aa, bb = a + sg * na, b + sg * nb; V.append(tuple(fmap(aa, bb, cfun(aa, bb))))
            for k in range(len(pts) - 1): F.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
            return V, F
        def seam_tube(pts, half, T, P_out, P_in, lift=0.0010, sink=0.0008):
            """closed seam bead along a 2D (a, b) polyline, its sides ray-cast onto the BUILT surface (BVH T): P_out / P_in (a, b) -> points
               in front of / behind the surface; the bead stands lift proud and sinks sink into the leather"""
            rings = []
            for k, (a, b) in enumerate(pts):
                p0 = pts[max(k - 1, 0)]; p1 = pts[min(k + 1, len(pts) - 1)]
                ta, tb_ = p1[0] - p0[0], p1[1] - p0[1]; Ln = math.hypot(ta, tb_) or 1.0; na, nb = -tb_ / Ln * half, ta / Ln * half
                ring = []
                for sg in (-1, 1):
                    o_ = Vector(P_out(a + sg * na, b + sg * nb)); d_ = (Vector(P_in(a + sg * na, b + sg * nb)) - o_)
                    L_ = d_.length; d_ = d_ / L_; h = T.ray_cast(o_, d_, L_)
                    q = h[0] if h[0] is not None else o_ + d_ * (L_ / 2)
                    ring.append((q - d_ * lift, q + d_ * sink))
                rings.append([ring[0][0], ring[1][0], ring[1][1], ring[0][1]])
            return loop_tube(rings)
        def seat_mesh(kind, name, stud_u=None, no_aisle_arm=False, trim=0.0, no_centre_arm=False):
            s = 1 if kind == 'S' else -1
            L = lambda u, v, w: Vector((s * u, v, w))
            mb = MB()
            if kind == 'S': places = [(0.05, 0.51)]; arms = [(0.0, 0.05), (0.51 - trim, 0.56 - trim)]; rails = [0.05, 0.51 - trim]; u_end = 0.56 - trim
            else: places = [(0.05, 0.51), (0.56, 1.02)]; arms = [(0.0, 0.05), (0.51, 0.56)]; rails = [0.05, 0.535, 1.00]; u_end = 1.02
            if no_aisle_arm: arms = arms[1:]
            if no_centre_arm: arms = [a for a in arms if not (0.4 < a[0] < 0.6)]
            # ---- cushions v3: thick, crowned, rolled front edge, seam behind the roll and along the side bolsters
            ZB = 0.330
            ZT = lambda v: 0.452 - 0.036 * smooth(0.06, 0.48, v)                 # 0.452 at the roll -> 0.416 at the rear
            for (u0, u1) in places:
                uc = (u0 + u1) / 2; hw = (u1 - u0) / 2 - 0.003
                def cbul(a, v, hw=hw):
                    return 0.006 * max(0.0, 1 - (a / hw) ** 2) + 0.005 * math.exp(-((v - 0.065) / 0.035) ** 2) \
                        + 0.006 * smooth(0.15, 0.20, abs(a)) * smooth(0.12, 0.18, v)
                cm = lambda v: (ZT(v) + ZB) / 2; TT = lambda v: ZT(v) - ZB
                fm = lambda a, v, c, uc=uc: L(uc + a, v, c)           # c here = height: front face = top -> use z = 2cm - c
                fmz = lambda a, v, c, uc=uc: L(uc + a, v, 2 * cm(v) - c)
                VFc = spillow(0.02, 0.48, lambda v, hw=hw: hw, TT, cm, cbul, fmz, nx=16, ny=20, px=4.0, py0=2.2, py1=3.0)
                mb.add(VFc, M_LEATHER, True); Tc = BVHTree.FromPolygons([Vector(v) for v in VFc[0]], VFc[1])
                # seams on the cushion top
                def ctop(a, v, hw=hw, cbul=cbul):
                    y = (v - 0.02) / 0.46; e = e_at(max(-1, min(1, a / hw)), y, 4.0, 2.2, 3.0)
                    return 2 * cm(v) - (cm(v) - TT(v) / 2 * e - cbul(a, v) * e ** 0.7) + 0.0009
                fmc = lambda a, v, z, uc=uc: L(uc + a, v, z)
                po = lambda a, v, ctop=ctop, uc=uc: L(uc + a, v, ctop(a, v) + 0.02); pi_ = lambda a, v, ctop=ctop, uc=uc: L(uc + a, v, ctop(a, v) - 0.03)
                mb.add(seam_tube([(a, 0.135) for a in [hw * (-0.86 + 1.72 * k / 10) for k in range(11)]], 0.0014, Tc, po, pi_), M_SEAM)
                for sg in (-1, 1):
                    mb.add(seam_tube([(sg * 0.165, v) for v in [0.14 + 0.32 * k / 6 for k in range(7)]], 0.0014, Tc, po, pi_), M_SEAM)
            # ---- backs v3
            def bmap(uc):
                return lambda a, b, c: L(uc + a, bv + b * sR + c * cR, bw + b * cR - c * sR)
            PT = fillet(ccw([(-0.168, 0.255), (0.168, 0.255), (0.168, 0.545), (-0.168, 0.545)]), 0.022, 4)
            PTi = fillet(ccw([(-0.150, 0.272), (0.150, 0.272), (0.150, 0.528), (-0.150, 0.528)]), 0.015, 4)
            PP = fillet(ccw([(-0.172, 0.035), (0.172, 0.035), (0.172, 0.225), (-0.172, 0.225)]), 0.02, 3)
            PL = ccw([(-0.075, 0.455), (0.075, 0.455), (0.075, 0.495), (-0.075, 0.495)])
            for (u0, u1) in places:
                uc = (u0 + u1) / 2; bm_ = bmap(uc)
                VFb = spillow(B0, B1, WB, TBK, lambda b: TBK(b) / 2 - CURL(b), bulge, bm_, nx=20, ny=34, px=4.0, py0=3.0, py1=2.6)
                mb.add(VFb, M_LEATHER, True); Tb = BVHTree.FromPolygons([Vector(v) for v in VFb[0]], VFb[1])
                cf = lambda a, b: back_front_c(a, b) - 0.0009
                # stitched seams: headrest (dips at the sides), V bolster seams, lumbar line
                po = lambda a, b, bm_=bm_: bm_(a, b, back_front_c(a, b) - 0.02); pi_ = lambda a, b, bm_=bm_: bm_(a, b, back_front_c(a, b) + 0.03)
                mb.add(seam_tube([(a, HS(a)) for a in [-0.205 + 0.41 * k / 22 for k in range(23)]], 0.0014, Tb, po, pi_), M_SEAM)
                for sg in (-1, 1):
                    mb.add(seam_tube([(sg * BS(b), b) for b in [0.03 + (HS(BS(0.47)) - 0.04) * k / 14 for k in range(15)]], 0.0014, Tb, po, pi_), M_SEAM)
                # rear: tray table (frame + inset lid), chrome latch loop, life-vest placard, literature pocket with an elastic top band
                cr = lambda a, b: back_rear_c(a, b)
                mb.add(pillow(PT, 0.008, 0.003, lambda a, b, c, bm_=bm_: bm_(a, b, cr(a, b) - 0.002 + c)), M_SPLAS, False)
                mb.add(pillow(PTi, 0.004, 0.0015, lambda a, b, c, bm_=bm_: bm_(a, b, cr(a, b) + 0.005 + c)), M_TRAY, False)
                mb.add(pillow(PL, 0.0008, 0.0, lambda a, b, c, bm_=bm_: bm_(a, b, cr(a, b) + 0.0092 + c)), M_PLAC, False)
                lp = [bm_(x, 0.552 + 0.012 * math.sin(math.pi * (x + 0.035) / 0.07), cr(x, 0.552) + 0.010) for x in [-0.035 + 0.07 * k / 8 for k in range(9)]]
                mb.add(tube(lp, 0.0035, 8), M_CHR)
                mb.add(pillow(PP, 0.026, 0.010, lambda a, b, c, bm_=bm_: bm_(a, b, cr(a, b) - 0.006 + c * (0.55 + 0.45 * math.sin(math.pi * (b - 0.035) / 0.19)))), M_POCKET, True)
                band = fillet(ccw([(-0.172, 0.212), (0.172, 0.212), (0.172, 0.232), (-0.172, 0.232)]), 0.006, 2)
                mb.add(pillow(band, 0.006, 0.002, lambda a, b, c, bm_=bm_: bm_(a, b, cr(a, b) + 0.012 + c)), M_SEAM, False)
                # lap belt (as v2)
                wtop = lambda v: 0.452 - 0.036 * smooth(0.06, 0.48, v)
                for sg in (-1, 1):
                    pts = [(uc + sg * 0.205, 0.47), (uc + sg * 0.12, 0.37), (uc + sg * 0.03, 0.315)]
                    for (ua, va), (ub, vb) in zip(pts[:-1], pts[1:]):
                        A = L(ua, va, wtop(va) + 0.010); B = L(ub, vb, wtop(vb) + 0.010); ax = (B - A).normalized()
                        ay = Vector((0, 0, 1)).cross(ax).normalized(); az = ax.cross(ay).normalized()
                        mb.add(box((A + B) / 2, ax, ay, az, (B - A).length / 2 + 0.004, 0.022, 0.0015), M_BELT)
                mb.add(box(L(uc, 0.31, wtop(0.31) + 0.015), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.035, 0.022, 0.006), M_CHR)
            # ---- seat-pan side frames, armrests, rails, X-leg, baggage bar, wall studs: v2 (build_cabin4.py) unchanged
            SP_ARM = fillet(ccw([(0.030, 0.258), (0.380, 0.258), (0.455, 0.300), (0.488, 0.400), (0.492, 0.578), (0.455, 0.598), (0.438, 0.560),
                                 (0.430, 0.425), (0.400, 0.350), (0.340, 0.328), (0.030, 0.328)]), [0.012, 0.03, 0.05, 0.03, 0.01, 0.012, 0.01, 0.03, 0.04, 0.02, 0.012], 4)
            SP_LOW = fillet(ccw([(0.030, 0.258), (0.400, 0.258), (0.440, 0.300), (0.440, 0.328), (0.030, 0.328)]), [0.012, 0.03, 0.02, 0.01, 0.012], 4)
            lines = [((a0 + a1) / 2 if (kind == 'D' or a0 < 0.3) else 0.524 - trim, True) for (a0, a1) in arms]
            if no_aisle_arm: lines.append((0.025, False))
            if kind == 'D': lines.append((u_end - 0.025, False))
            for (ul, with_arm) in lines:
                P = SP_ARM if with_arm else SP_LOW
                mb.add(pillow(P, 0.014, 0.004, lambda a, b, c, ul=ul: L(ul - 0.007 + c, a, b)), M_SFRAME, True)
                lw = 0.030 if ul < u_end - 0.04 else 0.014
                lo = ul - lw / 2 if ul < u_end - 0.04 else ul - 0.016
                mb.add(pillow(fillet(ccw([(0.03, 0.252), (0.40, 0.252), (0.40, 0.266), (0.03, 0.266)]), 0.005, 2), lw, 0.005,
                              lambda a, b, c, lo=lo: L(lo + c, a, b)), M_SFRAME, True)
            PA = fillet(ccw([(0.060, 0.583), (0.470, 0.583), (0.470, 0.632), (0.060, 0.632)]), [0.02, 0.012, 0.012, 0.02], 4)
            PAD = fillet(ccw([(0.040, 0.600), (0.270, 0.600), (0.270, 0.646), (0.040, 0.646)]), [0.022, 0.006, 0.010, 0.022], 4)
            for (a0, a1) in arms:
                mb.add(pillow(PA, a1 - a0 - 0.004, 0.010, lambda a, b, c, a0=a0: L(a0 + 0.002 + c, a, b)), M_SPLAS, True)
                mb.add(pillow(PAD, a1 - a0, 0.012, lambda a, b, c, a0=a0: L(a0 + c, a, b)), M_ARM, True)
                mb.add(cyl(L(a0 + 0.002, 0.462, 0.588), L(a1 - 0.002, 0.462, 0.588), 0.016, 14), M_SFRAME)
            for ur in rails: mb.add(box(L(ur, 0.255, 0.300), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.010, 0.205, 0.018), M_SFRAME)
            for vt in (0.07, 0.43): mb.add(cyl(L(0.015, vt, 0.300), L(u_end - 0.015, vt, 0.300), 0.016, 12), M_SFRAME)
            def bar(p0, p1, w, t):
                p0 = Vector(p0); p1 = Vector(p1); ax = (p1 - p0).normalized(); az = Vector((s, 0, 0)); ay = az.cross(ax).normalized()
                return box((p0 + p1) / 2, ax, ay, az, (p1 - p0).length / 2, w / 2, t / 2)
            mb.add(bar(L(UL, 0.065, 0.026), L(UL, 0.530, 0.026), 0.030, 0.022), M_SFRAME)
            mb.add(box(L(UL, 0.095, 0.018), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.016, 0.040, 0.014), M_SFRAME)
            mb.add(box(L(UL, 0.505, 0.020), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.017, 0.045, 0.016), M_SFRAME)
            mb.add(cyl(L(UL - 0.022, 0.520, 0.030), L(UL + 0.022, 0.520, 0.030), 0.007, 10), M_CHR)
            out = fillet(ccw([(0.070, 0.040), (0.185, 0.040), (0.165, 0.262), (0.085, 0.262)]), 0.012, 3)
            inn = fillet(ccw([(0.105, 0.085), (0.150, 0.085), (0.138, 0.215), (0.112, 0.215)]), 0.010, 3)
            mb.add(plate_hole(out, inn, 0.016, lambda a, b, c: L(UL - 0.008 + c, a, b)), M_SFRAME)
            mb.add(bar(L(UL, 0.505, 0.035), L(UL, 0.170, 0.250), 0.032, 0.016), M_SFRAME)
            mb.add(bar(L(UL, 0.150, 0.060), L(UL, 0.430, 0.250), 0.028, 0.014), M_SFRAME)
            mb.add(cyl(L(UL - 0.012, 0.292, 0.150), L(UL + 0.012, 0.292, 0.150), 0.010, 10), M_SFRAME)
            if kind == 'S':
                bar_ = [(UL, 0.14, 0.04), (0.25, 0.13, 0.045), (0.36, 0.115, 0.055), (0.425, 0.10, 0.08), (0.46, 0.09, 0.13), (0.48, 0.08, 0.20), (0.495, 0.075, 0.29)]
            else:
                bar_ = [(UL, 0.14, 0.04), (0.70, 0.13, 0.045), (0.85, 0.115, 0.055), (0.93, 0.10, 0.075), (0.965, 0.09, 0.12), (0.985, 0.08, 0.20), (1.00, 0.075, 0.29)]
            mb.add(tube([L(*p) for p in bar_], 0.012), M_SFRAME)
            if kind == 'S' and stud_u:
                mb.add(box(L(stud_u - 0.003, 0.10, 0.075), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.003, 0.022, 0.022), M_SFRAME)
                mb.add(cyl(L(stud_u - 0.026, 0.10, 0.075), L(stud_u - 0.005, 0.10, 0.075), 0.008, 10), M_SFRAME)
                mb.add(tube([L(0.495, 0.078, 0.29), L(stud_u - 0.022, 0.10, 0.098)], 0.010), M_SFRAME)
            if kind == 'D' and stud_u:
                mb.add(cyl(L(0.925, 0.10, 0.075), L(stud_u - 0.006, 0.10, 0.075), 0.008, 10), M_SFRAME)
                mb.add(box(L(stud_u - 0.006, 0.10, 0.075), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.003, 0.022, 0.022), M_SFRAME)
                mb.add(tube([L(0.985, 0.078, 0.29), L(0.975, 0.10, 0.12), L(0.94, 0.10, 0.075)], 0.010), M_SFRAME)
            return mb.mesh(name, sharp=40)
        # wall-stud lengths ray-cast on the lining (as build_cabin4 stud_s; the double now ray-cast too)
        _TL = bvh_world(D.objects["CAB_Liner"])[0]
        def stud_ray(ys, side, inb):
            d = 9.0
            for y in ys:
                for h in (0.053, 0.075, 0.097):
                    hit = _TL.ray_cast(Vector((inb + side * 0.30, y + 0.10, FW + h)), Vector((side, 0, 0)), 1.0)
                    if hit[0] is not None: d = min(d, abs(hit[0].x))
            return d - abs(inb) - 0.001 if side > 0 else d + inb - 0.001
        LF = G['LH_FRONT']; RF = G['RH_FRONT']
        st_S = stud_ray([LF[k] for k in range(len(LF)) if k not in (0, 7, 10)], 1, G['LH_INB'])
        st_8 = stud_ray([LF[0], LF[7]], 1, G['LH_INB']); st_11 = stud_ray([LF[10]], 1, G['LH_INB'])
        st_D = stud_ray([9.0 - 0.10], -1, G['RH_INB'])
        R['checks']['studs'] = [round(x, 4) for x in (st_S, st_8, st_11, st_D)]
        MNAMES = ("ME_SeatSingle", "ME_SeatDouble", "ME_SeatSingle_L11", "ME_SeatSingleBox", "ME_SeatDouble_R01")
        for nm in MNAMES:
            me0 = D.meshes.get(nm)
            if me0: me0.name = nm + "_v2"
        ME_S = seat_mesh('S', "ME_SeatSingle", st_S); ME_D = seat_mesh('D', "ME_SeatDouble", st_D)
        ME_8 = seat_mesh('S', "ME_SeatSingleBox", st_8, no_aisle_arm=True)
        ME_11 = seat_mesh('S', "ME_SeatSingle_L11", st_11, trim=0.008)
        ME_D1 = seat_mesh('D', "ME_SeatDouble_R01", st_D, no_aisle_arm=True, no_centre_arm=True)
        seats = []
        for k in range(len(LF)):
            o = D.objects["CAB_Seat_L%02d" % (k + 1)]; o.data = ME_8 if k in (0, 7) else (ME_11 if k == 10 else ME_S); seats.append(o)
        for k in range(len(RF)):
            o = D.objects["CAB_Seat_R%02d" % (k + 1)]; o.data = ME_D1 if k == 0 else ME_D; seats.append(o)
        for nm in MNAMES:
            me0 = D.meshes.get(nm + "_v2")
            if me0 and me0.users == 0: D.meshes.remove(me0)
        for o in seats:
            o["detail"] = ("Passenger seat v3 (cpm2 2026-10-24, Taos / Sun-Air photos 27 37 40 46 48): sculpted grey leather back - headrest bulge "
                           "above a stitched seam dipping at the sides, side bolsters outside V seams, lumbar pad - thick cushion with a rolled front "
                           "and seams; rear: tray table with a chrome latch loop and the life-vest placard, bulging literature pocket with an elastic "
                           "band.  Legs / side frames / arms / baggage bar / wall studs as v2.  Sizes ESTIMATED.  Origin = inboard-front edge on the carpet")
        # row-1 harness re-laid on the v3 front surface (reel / guide / strap / tongue as build_cabin4, strap 4 mm off the leather)
        M_REEL = M('M_HarnessReel')
        def harness(seat, places, s, name):
            old = D.objects.get(name)
            if old: kill(old)
            mb = MB(); EA = Vector((s, 0, 0)); EB = Vector((0, sR, cR)); EC = Vector((0, cR, -sR))
            for uc in places:
                def bp(a, b, c, uc=uc): return Vector((s * (uc + a), bv + b * sR + c * cR, bw + b * cR - c * sR))
                A_h = 0.165; btop = 0.645 + math.sqrt(max(0.0, 0.07 ** 2 - (A_h - 0.13) ** 2)) - 0.006
                hc = bp(A_h, btop + 0.005, TBK(btop) / 2 - CURL(btop))
                mb.add(box(hc, EA, EB, EC, 0.036, 0.028, TBK(btop) / 2 + 0.006), M_REEL)
                mb.add(cyl(hc + EA * 0.036, hc + EA * 0.040, 0.022, 16), M_REEL)
                mb.add(box(bp(A_h, btop - 0.030, back_front_c(A_h, btop - 0.030) - 0.004), EA, EB, EC, 0.030, 0.006, 0.004), M_CHR)
                b0s, b1s = 0.10, btop - 0.024; n = 16
                cmin = lambda a, b, hw: min(back_front_c(a + hw * t / 4, b) for t in range(-4, 5))      # most-forward point across a width
                rings = []
                for k in range(n + 1):
                    b_ = b0s + (b1s - b0s) * k / n; ring = []
                    cm_ = cmin(A_h, b_, 0.0225) + 0.006
                    for (da, dc) in [(-0.0225 + 0.045 * t / 6, -0.0045) for t in range(7)] + [(0.0225 - 0.045 * t / 6, -0.0029) for t in range(7)]:
                        a_ = A_h + da; ring.append(bp(a_, b_, min(back_front_c(a_, b_), cm_) + dc))
                    rings.append(ring)
                mb.add(loop_tube(rings), M_BELT)
                mb.add(box(bp(A_h, 0.085, cmin(A_h, 0.085, 0.016) - 0.007), EA, EB, EC, 0.016, 0.028, 0.0015), M_CHR)
                mb.add(box(bp(A_h, 0.115, cmin(A_h, 0.115, 0.024) - 0.0065), EA, EB, EC, 0.024, 0.008, 0.0022), M_REEL)
            me = mb.mesh(name, sharp=40); me.transform(seat.matrix_world)
            o = obj(name, me, list(seat.users_collection)); parent_keep(o, seat)
            o["detail"] = "Three-point belt (shoulder harness) - row 1 (the author: 1A, 1B, 1C); reel on the back top at the wall-side shoulder INFERRED; v3: on the sculpted back"
            o["tag"] = 'cabin4'; o["sec"] = 'seats'
            return o
        L01 = D.objects['CAB_Seat_L01']; R01 = D.objects['CAB_Seat_R01']
        harness(L01, [0.28], 1, "CAB_Seat_L01_Harness"); harness(R01, [0.28, 0.79], -1, "CAB_Seat_R01_Harness")
        vl.update()
        cab_fixed = [D.objects[n] for n in ("CAB_Liner", "CAB_Frames", "CAB_Floor", "CAB_Bin_L", "CAB_Bin_R", "CAB_PartitionFwd", "CAB_PartitionAft",
                                             "HATCH_TypeIII_L", "HATCH_TypeIII_R", "CAB_Galley", "CAB_LavShell", "CAB_WinBezels") if n in D.objects]
        kids = [D.objects[n] for n in ("CAB_Seat_L01_Harness", "CAB_Seat_R01_Harness", "CAB_Seat_L01_ArmBox", "CAB_Seat_L08_ArmBox", "CAB_Seat_R01_ArmBox")]
        R['checks']['seat_clash'] = overlaps(seats + kids, cab_fixed + seats)
        R['checks']['kids_vs_own_seat'] = {k.name: len(bvh_world(k)[0].overlap(bvh_world(k.parent)[0])) for k in kids}
        R['checks']['tris'] = {m.name: sum(len(p.vertices) - 2 for p in m.polygons) for m in (ME_S, ME_D, ME_8, ME_11, ME_D1)}
        V8 = bvh_world(D.objects['CAB_Seat_L07'])[1]
        R['checks']['L07_back_max_y'] = round(max(v.y for v in V8 if v.z > FW + 0.30), 3)          # v2 checks: LH exit opening 11.708
        R['checks']['L11_to_rear_partition'] = round(CG['AFT_PARTITION'] - max(v.y for v in bvh_world(D.objects['CAB_Seat_L11'])[1]), 3)
        save_res()

    # ===================================================================================== psu v3
    if 'psu' in SECTIONS:
        BR = C4['BIN_R']; BLc = C4['BIN_L']; PS = C4['PSU']
        def catmull(P, n_per=6):
            P = [Vector(p) for p in P]; Q = [P[0] - (P[1] - P[0])] + P + [P[-1] + (P[-1] - P[-2])]; out = []
            for i in range(1, len(Q) - 2):
                p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
                for k in range(n_per):
                    t = k / n_per; t2 = t * t; t3 = t2 * t
                    out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
            out.append(P[-1]); return [(v.x, v.y) for v in out]
        zz = lambda P: [(x, FW + h) for (x, h) in P]
        BOT_R = catmull(zz(BR['bottom']), 6)[1:]; BOT_L = catmull(zz(BLc['bottom']), 6)[1:]
        def curve_z(C_, x):
            for (x0, z0), (x1, z1) in zip(C_[:-1], C_[1:]):
                if (abs(x0) - abs(x)) * (abs(x1) - abs(x)) <= 0 and abs(x1 - x0) > 1e-9:
                    t = (x - x0) / (x1 - x0); return z0 + t * (z1 - z0)
            return C_[-1][1] if abs(x) >= abs(C_[-1][0]) else C_[0][1]
        def fm_band(side):
            b0, b1 = (PS['R_band'][1], PS['R_band'][0]) if side < 0 else PS['L_band']
            C_ = BOT_R if side < 0 else BOT_L
            p0 = Vector((b0, 0, curve_z(C_, b0))); p1 = Vector((b1, 0, curve_z(C_, b1)))
            ea = (p1 - p0).normalized(); n = Vector((0, 1, 0)).cross(ea).normalized()
            if n.z > 0: n = -n
            return (lambda a, b, c: p0 + ea * a + Vector((0, b, 0)) + n * c), (p1 - p0).length, ea, n
        def rect(a0, a1, b0, b1, r=0.004): return fillet(ccw([(a0, b0), (a1, b0), (a1, b1), (a0, b1)]), r, 2)
        M_PSU = M('M_PSU'); M_PSUD = M('M_PSUDark'); M_GROOVE = M('M_CabGroove'); M_SFR = M('M_SeatFrame'); M_LITW = M('M_OH_LitW'); M_LITR = M('M_OH_LitR')
        M_FROST = mat("M_PSUFrost", (0.40, 0.405, 0.41, 1), 0.0, 0.35)          # frosted reading-light lens (unlit grey, photo 45)
        M_CALLK = mat("M_PSUCallKey", (0.80, 0.16, 0.02, 1), 0.0, 0.40)         # orange attendant-call key
        M_CALLL = mat("M_PSUCallLens", (0.45, 0.02, 0.02, 1), 0.0, 0.25)        # red call lamp lens in the frosted panel
        mbP = MB(); mbU = MB(); rdg = {}; calls = {}; unit_log = []
        def addU(VF, mt, sm=False): mbP.add(VF, mt, sm); mbU.add(VF, mt, sm)     # unchanged v2 parts (checked against the old mesh)
        for side, fronts, ids in ((-1, G['RH_FRONT'], ["R%02d" % (k + 1) for k in range(len(G['RH_FRONT']))]),
                                  (1, G['LH_FRONT'], ["L%02d" % (k + 1) for k in range(len(G['LH_FRONT']))])):
            fm, LW, ea, n = fm_band(side)
            ylo, yhi = (BR['y0'] + BR['cap_t'] + 0.01, BR['y1'] - BR['cap_t'] - 0.01) if side < 0 else (BLc['y0'] + 0.01, BLc['y1'] - 0.01)
            addU(pillow(rect(0.0, LW, ylo, yhi, 0.01), 0.0015, 0.0005, fm), M_PSU)
            ac = LW / 2; HW = 0.090 if side < 0 else 0.080; HWl = 0.062 if side < 0 else 0.054
            for k, yf in enumerate(fronts):
                yr = min(max(yf + PS['RL_DY'], ylo + 0.060), yhi - 0.230); Z0 = 0.0015; zf = Z0 + 0.0040
                def P(a0, a1, b0, b1, t, mt, r=0.004, z=Z0, unchanged=False, sm=False):
                    VF = pillow(rect(a0, a1, yr + b0, yr + b1, r), t, min(0.0008, t / 3), lambda a, b, c: fm(a, b, z + c))
                    (addU if unchanged else mbP.add)(VF, mt, sm)
                fz = lambda z: (lambda a, b, c: fm(a, b, z + c))
                if yr - 0.215 > ylo:                                                       # oxygen door (v2)
                    P(ac - HW + 0.004, ac + HW - 0.004, -0.215, -0.105, 0.0010, M_GROOVE, 0.006, unchanged=True)
                    P(ac - HW + 0.007, ac + HW - 0.007, -0.212, -0.108, 0.0016, M_PSU, 0.005, unchanged=True)
                P(ac - 0.068, ac + 0.068, -0.093, -0.061, 0.0022, M_PSUD, 0.004, unchanged=True)     # information lights strip (v2)
                for (cx, kind) in ((ac - 0.034, 'NS'), (ac + 0.034, 'FSB')):                         # unlit symbols (v2)
                    yc = yr - 0.077; dz = Z0 + 0.0024; fmd = fz(dz)
                    if kind == 'NS':
                        addU(plate_hole(ellipse((cx, yc), 0.0115, 0.0115, 20), ellipse((cx, yc), 0.0088, 0.0088, 20), 0.0004, fmd, n=20), M_PSU)
                        addU(box(fm(cx, yc, dz + 0.0002), ea * 0.7071 + Vector((0, 0.7071, 0)), ea * -0.7071 + Vector((0, 0.7071, 0)), n, 0.0105, 0.0012, 0.0002), M_PSU)
                        addU(box(fm(cx, yc, dz + 0.0002), ea, Vector((0, 1, 0)), n, 0.0075, 0.0017, 0.0002), M_PSU)
                    else:
                        addU(plate_hole(rect(cx - 0.008, cx + 0.008, yc - 0.006, yc + 0.006, 0.0015), rect(cx - 0.0055, cx + 0.0055, yc - 0.0037, yc + 0.0037, 0.001),
                                        0.0004, fmd, n=20), M_PSU)
                        for sg in (-1, 1): addU(box(fm(cx + sg * 0.0145, yc, dz + 0.0002), ea, Vector((0, 1, 0)), n, 0.0055, 0.0022, 0.0002), M_PSU)
                # ---- v3 unit plate (extended aft over the vent housings)
                P(ac - HW + 0.010, ac + HW - 0.010, -0.052, 0.146, 0.0030, M_PSU, 0.008)
                # ---- frosted reading-light panel, recessed 1.5 mm in a raised surround (photo 45)
                zp = Z0 + 0.0030
                mbP.add(plate_hole(rect(ac - HWl, ac + HWl, yr - 0.049, yr + 0.017, 0.010), rect(ac - HWl + 0.005, ac + HWl - 0.005, yr - 0.044, yr + 0.012, 0.007),
                                   0.0025, fz(zp), n=32), M_PSU, True)
                mbP.add(pillow(rect(ac - HWl + 0.0048, ac + HWl - 0.0048, yr - 0.0438, yr + 0.0118, 0.007), 0.0010, 0.0004, fz(zp)), M_FROST, True)
                acl = ac if side < 0 else ac + 0.022
                if side < 0:                                                                  # divider between the two lights
                    mbP.add(pillow(rect(ac - 0.0015, ac + 0.0015, yr - 0.044, yr - 0.006, 0.0005), 0.0025, 0.0003, fz(zp)), M_PSU)
                mbP.add(pillow(rect(acl - 0.0045, acl + 0.0045, yr + 0.0010, yr + 0.0070, 0.001), 0.0018, 0.0005, fz(zp)), M_CALLL)   # red call lamp
                # reading-light lit twins: the frosted panel (RH: aisle / window halves)
                spans = ([('A', ac - HWl + 0.007, ac - 0.0025), ('W', ac + 0.0025, ac + HWl - 0.007)] if side < 0 else [('', ac - HWl + 0.007, ac + HWl - 0.007)])
                for (sx, a0, a1) in spans:
                    rdg[ids[k] + sx] = MB().add(pillow(rect(a0, a1, yr - 0.042, yr + 0.010, 0.004), 0.0004, 0.0, fz(zp + 0.0011)), M_LITW)
                calls[ids[k]] = MB().add(pillow(rect(acl - 0.0040, acl + 0.0040, yr + 0.0015, yr + 0.0065, 0.0008), 0.0004, 0.0, fz(zp + 0.0018)), M_LITR)
                # ---- square keys: reading (sun symbol) per seat + orange CALL (person symbol); key tops at zf + 0.003 (CallLit unchanged)
                keys = ([(ac - 0.034, 'R'), (ac, 'C'), (ac + 0.034, 'R')] if side < 0 else [(ac - 0.022, 'R'), (ac + 0.022, 'C')])
                yk = yr + 0.034
                for (kx, kk) in keys:
                    hk = 0.0095 if kk == 'C' else 0.0085
                    mbP.add(pillow(rect(kx - hk - 0.002, kx + hk + 0.002, yk - hk - 0.002, yk + hk + 0.002, 0.0025), 0.0016, 0.0005, fz(zp)), M_PSUD)
                    mbP.add(pillow(rect(kx - hk, kx + hk, yk - hk, yk + hk, 0.0018), zf + 0.0030 - zp, 0.0007, fz(zp)), M_CALLK if kk == 'C' else M_PSU, True)
                    zs = zf + 0.0030
                    if kk == 'R':
                        mbP.add(pillow(ellipse((kx, yk), 0.0021, 0.0021, 12), 0.0002, 0.0, fz(zs)), M_PSUD)
                        for j in range(6):
                            t_ = 2 * math.pi * j / 6; dv = ea * math.cos(t_) + Vector((0, math.sin(t_), 0))
                            mbP.add(box(fm(kx + 0.0042 * math.cos(t_), yk + 0.0042 * math.sin(t_), zs + 0.0001), dv, n.cross(dv).normalized(), n, 0.0011, 0.0004, 0.0001), M_PSUD)
                    else:
                        mbP.add(pillow(ellipse((kx, yk + 0.0035), 0.0018, 0.0018, 12), 0.0002, 0.0, fz(zs)), M_PSUD)
                        mbP.add(pillow(ccw([(kx - 0.0035, yk - 0.0050), (kx + 0.0035, yk - 0.0050), (kx + 0.0022, yk + 0.0012), (kx - 0.0022, yk + 0.0012)]), 0.0002, 0.0, fz(zs)), M_PSUD)
                # ---- large ribbed air vents in raised housings (RH two side by side, LH one)
                vx = [ac - 0.036, ac + 0.036] if side < 0 else [ac]
                zh = zp + 0.016; kh = 0.011                                                   # housing top, knob height above it
                for cx in vx:
                    mbP.add(pillow(rect(cx - 0.033, cx + 0.033, yr + 0.050, yr + 0.140, 0.022), 0.016, 0.007, fz(zp)), M_PSU, True)
                    cy = yr + 0.095
                    mbP.add(plate_hole(ellipse((cx, cy), 0.0240, 0.0240, 32), ellipse((cx, cy), 0.0212, 0.0212, 32), 0.0003, fz(zh), n=32), M_GROOVE)   # gap ring
                    star = [(cx + (0.0206 if j % 2 else 0.0194) * math.cos(math.pi * j / 24), cy + (0.0206 if j % 2 else 0.0194) * math.sin(math.pi * j / 24)) for j in range(48)]
                    mbP.add(loop_tube([[fm(a, b, zh - 0.003) for (a, b) in star], [fm(a, b, zh + kh) for (a, b) in star]]), M_PSU)   # knurled ring
                    mbP.add(plate_hole(ellipse((cx, cy), 0.0170, 0.0170, 24), ellipse((cx, cy), 0.0154, 0.0154, 24), 0.0003, fz(zh + kh), n=24), M_PSUD)
                    mbP.add(pillow(ellipse((cx, cy), 0.0152, 0.0152, 24), 0.0018, 0.0007, fz(zh + kh), nr=1), M_PSU, True)   # rotating face
                    mbP.add(cyl(fm(cx, cy, zh + kh + 0.0016), fm(cx, cy, zh + kh + 0.0022), 0.0050, 14), M_PSUD)            # outlet
                    mbP.add(cyl(fm(cx, cy, zh + kh + 0.0022), fm(cx, cy, zh + kh + 0.0026), 0.0022, 8), M_PSU)
                # ---- loudspeaker grille, 60 mm further aft than v2 (photo 45: vents directly aft of the keys)
                P(ac - HW + 0.012, ac + HW - 0.012, 0.172, 0.282, 0.0020, M_PSU, 0.006)
                for j in range(9):
                    yj = yr + 0.180 + j * 0.011
                    mbP.add(box(fm(ac, yj + 0.003, Z0 + 0.0022), ea, Vector((0, 1, 0)), n, HW - 0.024, 0.0020, 0.0002), M_PSUD)
                unit_log.append([ids[k], round(yr, 3), round(yr + 0.282, 3), round(yhi, 3)])
        R['checks']['psu_units'] = unit_log
        old = D.objects['CAB_PSU']; OT = bvh_world(old)[0]
        PSU_NEIGH = [D.objects[n] for n in ("CAB_Bin_R", "CAB_Bin_L", "CAB_Liner") if n in D.objects] + [o for o in D.objects if o.name.startswith('CAB_Seat_') and o.type == 'MESH']
        R['checks']['psu_v2_vs_bins_seats'] = overlaps([old], PSU_NEIGH)
        dmax = 0.0
        for v in mbU.v:
            hit = OT.find_nearest(Vector(v))
            dmax = max(dmax, hit[3] if hit[0] is not None else 9.0)
        R['checks']['psu_unchanged_max_dev_mm'] = round(dmax * 1000, 3)
        me_old = old.data; me_old.name = 'CAB_PSU_v2'
        me_new = mbP.mesh('CAB_PSU', sharp=40); me_new.transform(old.matrix_world.inverted()); old.data = me_new
        if me_old.users == 0: D.meshes.remove(me_old)
        old["detail"] = ("Passenger service units v3 (cpm2 2026-10-24, photo 45 + TMJ F&E Fig. 12), per row fwd -> aft: oxygen door, NO SMOKING / "
                         "FASTEN SEAT BELT strip, frosted reading-light panel (RH two lights) with the red call lamp, square keys (reading per seat, "
                         "orange attendant CALL), large ribbed air vents in raised housings (one per seat), loudspeaker grille; sizes ESTIMATED")
        rl_n = 0
        for sid, mb_ in rdg.items():
            o = D.objects["CAB_PSU_RdgLit_" + sid]; mo = o.data; nm = mo.name; mo.name = nm + '_v2'
            me = mb_.mesh(nm, sharp=40); me.transform(o.matrix_world.inverted()); o.data = me
            if mo.users == 0: D.meshes.remove(mo)
            rl_n += 1
        R['checks']['psu_rdglit_replaced'] = rl_n; cl_n = 0
        for sid, mb_ in calls.items():                                    # CALL glow: from the key to the red lamp in the lens panel (photo 45)
            o = D.objects["CAB_PSU_CallLit_" + sid]; mo = o.data; nm = mo.name; mo.name = nm + '_v2'
            me = mb_.mesh(nm, sharp=40); me.transform(o.matrix_world.inverted()); o.data = me
            if mo.users == 0: D.meshes.remove(mo)
            o["detail"] = "Attendant-call lamp lit (red, in the frosted lens panel - photo 45; cpm2), shown while the row's CALL is on"
            cl_n += 1
        R['checks']['psu_calllit_replaced'] = cl_n
        R['checks']['psu_tris'] = sum(len(p.vertices) - 2 for p in me_new.polygons)
        vl.update()
        R['checks']['psu_v3_vs_bins_seats'] = overlaps([old], PSU_NEIGH)
        save_res()

    # ===================================================================================== window bezels v2
    if 'bezels' in SECTIONS:
        OB = D.objects['CAB_WinBezels']; Mb = OB.matrix_world
        R_REF = 1.15; NP = 48
        def cylc(p, zc): return math.hypot(p.x, p.z - zc), math.atan2(p.z - zc, abs(p.x))
        # islands of the v1 bezel -> skin cut-out ring (r > 1.17) per window
        bm = bmesh.new(); bm.from_mesh(OB.data); bm.verts.ensure_lookup_table(); seen = set(); isl = []
        for v0 in bm.verts:
            if v0.index in seen: continue
            st = [v0]; cur = []
            while st:
                v = st.pop()
                if v.index in seen: continue
                seen.add(v.index); cur.append(Mb @ v.co)
                for e in v.link_edges: st.append(e.other_vert(v))
            isl.append(cur)
        bm.free()
        shades = [o for o in D.objects if o.name.startswith('CAB_Shade_') and o.type == 'MESH']
        LIN = [D.objects[n] for n in ("CAB_Liner", "CAB_SidewallPanels_L", "CAB_SidewallPanels_R") if n in D.objects]
        LT = [bvh_world(o)[0] for o in LIN]
        def ray_r(y, zc, s, ph, rmax=1.25):
            org = Vector((0.0, y, zc)); d = Vector((s * math.cos(ph), 0.0, math.sin(ph))); best = None
            for T in LT:
                h = T.ray_cast(org, d, rmax)
                if h[0] is not None and (best is None or h[3] < best): best = h[3]
            return best
        def sel(phi, A_, B_, n_):
            c, s_ = math.cos(phi), math.sin(phi)
            return 1.0 / ((abs(c) / A_) ** n_ + (abs(s_) / B_) ** n_) ** (1.0 / n_)
        mbB = MB(); wlog = []; M_BZ = M('M_WinBezel')
        for sh in shades:
            s = 1 if sh.name[10] == 'L' else -1; yw = sh.matrix_world.translation.y; zc = sh.matrix_world.translation.z
            trav = math.radians(abs(sh['anim_keys'][2]))
            isle = min(isl, key=lambda P_: abs(sum(p.y for p in P_) / len(P_) - yw) + (0 if (sum(p.x for p in P_) > 0) == (s > 0) else 9))
            sk = [p for p in isle if cylc(p, zc)[0] > 1.17]
            # skin radius vs angle from the shade's outer face in the closed pose (shade = skin - 0.060)
            Vs = [sh.matrix_world @ sh.data.vertices[i].co for i in range(60)]
            tab = sorted({round(cylc(Vs[4 * k], zc)[1] - trav, 6): cylc(Vs[4 * k], zc)[0] + 0.060 for k in range(15)}.items())
            def rsk(ph):
                if ph <= tab[0][0]: return tab[0][1]
                for (a0, r0), (a1, r1) in zip(tab[:-1], tab[1:]):
                    if ph <= a1: return r0 + (r1 - r0) * (ph - a0) / (a1 - a0)
                return tab[-1][1]
            gV = [sh.matrix_world @ sh.data.vertices[p.vertices[j]].co for p in sh.data.polygons if sh.material_slots[p.material_index].material.name == 'M_GripDark' for j in range(len(p.vertices))]
            g_top = max(cylc(p, zc)[1] for p in gV)
            sk_ang = [cylc(p, zc)[1] for p in sk]; sk_bot = min(sk_ang)
            ph_top = g_top + math.radians(0.2); ph_bot = sk_bot + math.radians(0.5)
            ph_o = 0.5 * (ph_top + ph_bot); B1 = 0.5 * (ph_top - ph_bot) * R_REF; A1 = 0.125
            A0, B0 = A1 + 0.055, B1 + 0.060
            def W(u, v, r): ph = ph_o + v / R_REF; return Vector((s * r * math.cos(ph), yw + u, zc + r * math.sin(ph)))
            # skin cut-out ring in (u, v) polar about the oval centre, interpolated by polar angle
            skp = sorted((math.atan2((cylc(p, zc)[1] - ph_o) * R_REF, p.y - yw), math.hypot(p.y - yw, (cylc(p, zc)[1] - ph_o) * R_REF), cylc(p, zc)[0]) for p in sk)
            skp = [(a - 2 * math.pi, rr, r_) for (a, rr, r_) in skp[-2:]] + skp + [(a + 2 * math.pi, rr, r_) for (a, rr, r_) in skp[:2]]
            def sk_at(psi):
                psi = math.atan2(math.sin(psi), math.cos(psi))
                for (a0, q0, s0), (a1, q1, s1) in zip(skp[:-1], skp[1:]):
                    if a0 <= psi <= a1:
                        t = (psi - a0) / max(a1 - a0, 1e-9); return q0 + (q1 - q0) * t, s0 + (s1 - s0) * t
                return skp[0][1], skp[0][2]
            sanity = max(abs((cylc(Vs[4 * k], zc)[0] - cylc(Vs[4 * k + 3], zc)[0]) - 0.003) for k in range(15))
            ringsF = None; ringsT = [[] for _ in range(4)]; marg = 9.0; nohit = 0; rLs = []
            dens = [2 * math.pi * j / 1440 for j in range(1441)]; pts_ = [(sel(q, A0, B0, 5.0) * math.cos(q), sel(q, A0, B0, 5.0) * math.sin(q)) for q in dens]
            cum = [0.0]
            for (x0, y0), (x1, y1) in zip(pts_[:-1], pts_[1:]): cum.append(cum[-1] + 0.6 * math.hypot(x1 - x0, y1 - y0) + 0.4 * (2 * math.pi / 1440) * 0.22)
            PSIS = []; jj = 0
            for k in range(NP):
                tgt = cum[-1] * k / NP
                while cum[jj + 1] < tgt: jj += 1
                PSIS.append(dens[jj] + (dens[jj + 1] - dens[jj]) * (tgt - cum[jj]) / max(cum[jj + 1] - cum[jj], 1e-12))
            for k in range(NP):
                psi = PSIS[k]; cu, sv = math.cos(psi), math.sin(psi)
                r0 = sel(psi, A0, B0, 5.0); r1 = sel(psi, A1, B1, 2.2); w = r0 - r1
                uv = lambda rho: (rho * cu, rho * sv)
                ang = lambda rho: ph_o + rho * sv / R_REF
                rL = ray_r(yw + r0 * cu, zc, s, ang(r0))
                if rL is None:
                    rL = ray_r(yw + (r0 - 0.012) * cu, zc, s, ang(r0 - 0.012)); nohit += 1
                rL = rL if rL is not None else 1.085; rLs.append(rL)
                rho = r0 + 0.02; hole = None                                         # lining hole edge: outermost miss
                while rho > r1:
                    if ray_r(yw + rho * cu, zc, s, ang(rho)) is None: hole = rho; break
                    rho -= 0.002
                if hole is not None: marg = min(marg, r0 - hole)
                rlip = rsk(ang(r1)) - 0.083
                r3 = rL - 0.011; r4 = rlip - 0.008
                prof = [(r0, rL + 0.002), (r0, rL - 0.005), (r0 - 0.004, rL - 0.0095), (r0 - 0.010, r3)]
                for j in range(1, 8):
                    t_ = j / 7 * math.pi / 2
                    prof.append((r0 - 0.010 - (w - 0.010) * math.sin(t_), r3 + (r4 - r3) * (1 - math.cos(t_))))
                prof += [(r1, rlip), (r1 + 0.002, rlip + 0.0025), (r1 + 0.005, rlip + 0.003)]
                if ringsF is None: ringsF = [[] for _ in prof]
                for j, (rho_, rr) in enumerate(prof):
                    u_, v_ = uv(rho_); ringsF[j].append(W(u_, v_, rr))
                rs, rsk_old = sk_at(psi)
                rt0 = rsk(ang(r1 + 0.012)) - 0.055
                for j, (rho_, rr) in enumerate(((r1 + 0.040, rt0), (r1 + 0.012, rt0), (0.5 * (r1 + 0.012 + rs), 0.5 * (rt0 + rsk_old)), (rs, rsk_old))):
                    u_, v_ = uv(rho_); ringsT[j].append(W(u_, v_, rr))
            for rings_, chk in ((ringsF, 3), (ringsT, 2)):
                V_, F_ = loop_tube(rings_, False, False)
                f0 = F_[chk * NP]; a, b, c = Vector(V_[f0[0]]), Vector(V_[f0[1]]), Vector(V_[f0[2]])
                nrm = (b - a).cross(c - a); ctr = (a + b + c) / 3
                want = (Vector((0.0, ctr.y, zc)) - ctr) if chk == 3 else Vector((0.0, -1.0 if ctr.y > yw else 1.0, 0.0))
                if nrm.dot(want) < 0: F_ = [tuple(reversed(f)) for f in F_]
                mbB.add((V_, F_), M_BZ, True)
            wlog.append(dict(sh=sh.name, yw=round(yw, 3), ph_bot=round(math.degrees(ph_bot), 2), ph_top=round(math.degrees(ph_top), 2),
                             oval=[round(2 * A1, 3), round(2 * B1, 3)], outer=[round(2 * A0, 3), round(2 * B0, 3)], hole_margin=round(marg, 4),
                             rL=[round(min(rLs), 4), round(max(rLs), 4)], rL_nohit=nohit, rsk_c=round(rsk(ph_o), 4), shade_sanity=round(sanity, 5)))
        R['checks']['bezels'] = wlog
        # old-vs-new clash counts (fixed cabin + seats) and shade clearance (open / half / closed)
        fixed = [D.objects[n] for n in ("CAB_Frames", "CAB_Bin_R", "CAB_Bin_L", "GLASS_Cabin") if n in D.objects] + LIN
        seats_ = [o for o in D.objects if o.name.startswith('CAB_Seat_') and o.type == 'MESH']
        R['checks']['bezel_old_vs_fixed'] = overlaps([OB], fixed + seats_)
        me_old = OB.data; nm = me_old.name; me_old.name = nm + '_v1'
        me_new = mbB.mesh(nm, sharp=40, recalc=False); me_new.transform(Mb.inverted()); OB.data = me_new
        if me_old.users == 0: D.meshes.remove(me_old)
        vl.update()
        R['checks']['bezel_new_vs_fixed'] = overlaps([OB], fixed + seats_)
        R['checks']['bezel_tris'] = sum(len(p.vertices) - 2 for p in me_new.polygons)
        TB = bvh_world(OB)[0]; sc_ = {}
        for sh in shades:
            zc = sh.matrix_world.translation.z; tr = math.radians(abs(sh['anim_keys'][2]))
            Vw = [sh.matrix_world @ v.co for v in sh.data.vertices]; Fw = [tuple(p.vertices) for p in sh.data.polygons]
            for f_ in (0.0, 0.25, 0.5, 0.75, 1.0):
                Vr = []
                for p in Vw:
                    r_, a_ = cylc(p, zc); a2 = a_ - tr * f_; Vr.append(Vector((math.copysign(r_ * math.cos(a2), p.x), p.y, zc + r_ * math.sin(a2))))
                k_ = len(BVHTree.FromPolygons(Vr, Fw).overlap(TB))
                if k_: sc_['%s@%.2f' % (sh.name, f_)] = k_
        R['checks']['shade_vs_bezel'] = sc_
        OB["detail"] = ("Window bezels v2 (cpm2 2026-10-24, photo 51): thick rounded-square frame (~6 cm) on the lining with a rolled outer bead, "
                        "funnelling smoothly to an oval opening with a short reveal; the shade runs in a slot behind the lip (open: its lower edge and "
                        "grip show at the top of the opening); short tunnel from the slot to the skin cut-out.  Sizes ESTIMATED")
        save_res()

    # ===================================================================================== save
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True)
    R['out_md5'] = md5(OUT); R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]; R['ok'] = False
R['t1'] = time.strftime('%H:%M:%S'); save_res()
print('CPM2_DONE', R.get('ok'))
