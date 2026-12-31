# DO328JET cabin seat-layout switch (seatcfg, 2026-10-25) - the author: "2 then 1" (lav, then the seat switch); layouts 30 / 31 / 32 seats,
#   default today's 31.  The RH 10 doubles and the LH rows they share stay as they are; the LH parts that differ go into layout groups:
#     CAB_LayA  31 + 32  LH singles L02-L06 at 30 in (7.056 ... 10.104)           XML: (L:DO328_CABIN_LAYOUT) 1 !=
#     CAB_LayB  30       LH singles L02B-L05B at 36 in (7.208 ... 9.952)          XML: == 1
#     CAB_LayC  31 + 30  aft LH single L11 (14.549)                               XML: 2 !=
#     CAB_LayD  32       aft LH DOUBLE L11A (aisle) / L11W (window) at 14.549     XML: == 2   (FCOM 32-seat plan: double beside the lav)
#   Each group node (msfs_node) is the group's PSU units; its seats (+ track piece) are parented and merge into it at export.
#   Row placards: CAB_RowPlacards keeps the RH row (static); LH rows per layout: CAB_RowPlac_L31 / L30 / L32 (XML == 0 / 1 / 2).
#   PSU lit / click nodes: the 31-layout names are kept (CAB_PSU_RdgLit_L02 ...); new ones for 30 (L02B-L05B) and 32 (L11A, L11W, call L11D);
#   NO SMOKING / FASTEN BELT lit twins: CAB_PSU_LitNS_L / _LitFSB_L = the common LH units, + _LA / _LB / _LC / _LD per group.
#   Geometry is REGENERATED with the cpm2 PSU v3 code (units) + the cabin-pass-2 code (click spots, sign twins, new placards); the build
#   first regenerates today's PSU / nodes / placard plates and checks them against the file (max deviation reported, must be ~0).  The file's
#   placard lettering is not the pass-2 text (re-made later), so the file's RH row and LH row (= 31 layout) are kept as they are.
#   Runs in BACKGROUND on the main file, saves a COPY:  blender -b <main.blend> --python _seatcfg_build.py -- <out.blend> <result.json>
import bpy, bmesh, math, json, sys, time, traceback, hashlib, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT, RES = A_[0], A_[1]
SCR = r"C:\dev\do328jet\blender"; TAG = 'seatcfg'; made = []; R = {'checks': {}, 'err': None, 't0': time.strftime('%H:%M:%S')}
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
    FW = CG['FLOOR_WL']; CK = R['checks']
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
    def mb_dev(mb, o):
        """max distance (mm) new verts -> old surface and old verts -> new surface; vertex / face counts"""
        if isinstance(mb, list): mbs = mb
        else: mbs = [mb]
        V = []; F = []
        for m_ in mbs:
            off = len(V); V += [Vector(p) for p in m_.v]; F += [tuple(off + i for i in f) for f in m_.f]
        TN = BVHTree.FromPolygons(V, F); TO, VO = bvh_world(o)
        d1 = max((TO.find_nearest(v)[3] for v in V), default=0.0); d2 = max((TN.find_nearest(v)[3] for v in VO), default=0.0)
        return dict(dev_mm=round(1000 * max(d1, d2), 4), nv=[len(V), len(VO)], nf=[len(F), len(o.data.polygons)])
    smooth = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(min(max((x - e0) / (e1 - e0), 0.0), 1.0))
    # ------------------------------------------------------------------ materials (all exist in the file)
    M_PSU = M('M_PSU'); M_PSUD = M('M_PSUDark'); M_GROOVE = M('M_CabGroove'); M_SFR = M('M_SeatFrame'); M_LITW = M('M_OH_LitW')
    M_LITR = M('M_OH_LitR'); M_LITA = M('M_OH_LitA'); M_FROST = M('M_PSUFrost'); M_CALLK = M('M_PSUCallKey'); M_CALLL = M('M_PSUCallLens')
    M_CLICK = M('M_OH_Click'); M_PLAC = M('M_PlacardWhite')
    C_OH = D.collections['INT_Overhead']; C_SW = D.collections['INT_Sidewall']; C_SEAT = D.collections['INT_Seats']

    # ================================================================== lining law (build_cabin4) - for the row placards
    _FB = D.objects['FUS_Body']
    _tmp_me = _FB.data.copy(); _tmp = D.objects.new("_tmpF4", _tmp_me); scn.collection.objects.link(_tmp)
    _mm = _tmp.modifiers.new("M", 'MIRROR'); _mm.use_axis[0] = True; _mm.use_mirror_merge = True
    vl.update(); FMESH = D.meshes.new_from_object(_tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    D.objects.remove(_tmp, do_unlink=True); D.meshes.remove(_tmp_me)
    _SEC = {}
    def section(y):
        key = round(y, 4)
        if key in _SEC: return _SEC[key]
        bm = bmesh.new(); bm.from_mesh(FMESH)
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
        P = [v.co.copy() for v in r['geom_cut'] if isinstance(v, bmesh.types.BMVert)]; bm.free()
        zt = max(p.z for p in P); zb = min(p.z for p in P); zc = 0.5 * (zt + zb)
        A = sorted((math.atan2(p.x, p.z - zc), math.hypot(p.x, p.z - zc)) for p in P)
        A = [(a - 2 * math.pi, r_) for a, r_ in A[-3:]] + A + [(a + 2 * math.pi, r_) for a, r_ in A[:3]]
        xs = [a for a, _ in A]; rs = [r_ for _, r_ in A]
        import bisect as _bs
        def rf(phi):
            i = _bs.bisect_left(xs, phi)
            if i <= 0: return rs[0]
            if i >= len(xs): return rs[-1]
            t = (phi - xs[i - 1]) / max(xs[i] - xs[i - 1], 1e-9); return rs[i - 1] + t * (rs[i] - rs[i - 1])
        _SEC[key] = (zc, rf); return _SEC[key]
    def liner_pt(y, phi, gap=0.0):
        zc, rf = section(y); r0 = rf(phi); z0 = zc + r0 * math.cos(phi); r = r0 - CG['liner_inset'](z0) - gap
        return (r * math.sin(phi), zc + r * math.cos(phi))
    def phi_of_z(y, z, s, gap=0.0, lo=2.0, hi=178.0):
        a, b = math.radians(lo), math.radians(hi)
        for _ in range(50):
            m = 0.5 * (a + b)
            if liner_pt(y, s * m, gap)[1] > z: a = m
            else: b = m
        return s * 0.5 * (a + b)
    def plane_frame(c, n, up_hint=(0, 0, 1)):
        n = Vector(n).normalized(); ey = Vector((0, 1, 0)); ey = (ey - n * ey.dot(n)).normalized(); ez = n.cross(ey).normalized()
        if ez.dot(Vector(up_hint)) < 0: ez = -ez
        return Vector(c), ey, ez, n
    _TS = D.scenes.new('_seatcfg_txt'); _TVL = _TS.view_layers[0]          # text evaluated in a tiny scene (the cabin scene's update is slow)
    def text_vf(body, size, extrude=0.0004, align='CENTER', res=None):
        cu = D.curves.new("_c4txt", 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'
        if res: cu.resolution_u = res
        o = D.objects.new("_c4txt", cu); _TS.collection.objects.link(o); _TVL.update()
        me = D.meshes.new_from_object(o.evaluated_get(_TVL.depsgraph))
        D.objects.remove(o); D.curves.remove(cu)
        V = [v.co.copy() for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; D.meshes.remove(me)
        return V, F
    def mapped(VF, fm):
        V, F = VF; return [fm(v.x, v.y, v.z) for v in V], F
    SD = C4['SIDE']; PL_ = C4['PLACARD']; PS = C4['PSU']
    def placard(mb, sd, yf, label, text=True):
        """cabin pass 2 row placard ('n A' / 'n BC') under the light strip, row reference yf + RL_DY"""
        s = 1 if sd == 'L' else -1; hc = (SD['h_hi_' + sd] - 0.050)
        yr = yf + PS['RL_DY']; zr = FW + hc
        ph = phi_of_z(yr, zr, s, SD['gap'] + SD['t']); x_, z_ = liner_pt(yr, ph, SD['gap'] + SD['t'])
        nn = Vector((-x_, 0, section(yr)[0] - z_)).normalized()
        cfr, ey_, ez_, nrm = plane_frame((x_, yr, z_), nn)
        ey_ = Vector((0, -1, 0)) if s > 0 else Vector((0, 1, 0))
        f = lambda a, b, c, cfr=cfr, ey_=ey_, ez_=ez_, nrm=nrm: cfr + ey_ * a + ez_ * b + nrm * c
        P = fillet(ccw([(-PL_['w'] / 2, -PL_['h'] / 2), (PL_['w'] / 2, -PL_['h'] / 2), (PL_['w'] / 2, PL_['h'] / 2), (-PL_['w'] / 2, PL_['h'] / 2)]), 0.006, 3)
        mb.add(pillow(P, PL_['t'], 0.001, f), M_PLAC)
        if not text: return
        tv = text_vf(label, 0.016, 0.0002)
        mb.add(mapped(tv, lambda a, b, c, f=f: f(a, b - 0.0005, PL_['t'] + 0.0003 + c)), M_PSUD)

    # ================================================================== PSU band (cpm2) + one unit
    BR = C4['BIN_R']; BLc = C4['BIN_L']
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
    BAND = {s: fm_band(s) for s in (-1, 1)}
    YLIM = {-1: (BR['y0'] + BR['cap_t'] + 0.01, BR['y1'] - BR['cap_t'] - 0.01), 1: (BLc['y0'] + 0.01, BLc['y1'] - 0.01)}
    def rail(mb, side):
        fm, LW, ea, n = BAND[side]; ylo, yhi = YLIM[side]
        mb.add(pillow(rect(0.0, LW, ylo, yhi, 0.01), 0.0015, 0.0005, fm), M_PSU)
    def unit(side, yf, two, row, seats, mbP, mbNS, mbFSB, nodes):
        """one PSU unit (cpm2 v3 geometry) + its sign twins (into mbNS / mbFSB) and lit / click node MBs (into nodes{name: MB}).
        two = two reading lights (RH units, the 32-layout LH double); seats = seat ids in band order (aisle first)"""
        fm, LW, ea, n = BAND[side]; ylo, yhi = YLIM[side]
        ac = LW / 2
        HW = 0.090 if side < 0 else 0.080
        HWl = 0.062 if side < 0 else (0.058 if two else 0.054)
        yr = min(max(yf + PS['RL_DY'], ylo + 0.060), yhi - 0.230); Z0 = 0.0015; zf = Z0 + 0.0040
        def P(a0, a1, b0, b1, t, mt, r=0.004, z=Z0, sm=False):
            mbP.add(pillow(rect(a0, a1, yr + b0, yr + b1, r), t, min(0.0008, t / 3), lambda a, b, c: fm(a, b, z + c)), mt, sm)
        fz = lambda z: (lambda a, b, c: fm(a, b, z + c))
        if yr - 0.215 > ylo:                                                       # oxygen door (v2)
            P(ac - HW + 0.004, ac + HW - 0.004, -0.215, -0.105, 0.0010, M_GROOVE, 0.006)
            P(ac - HW + 0.007, ac + HW - 0.007, -0.212, -0.108, 0.0016, M_PSU, 0.005)
        P(ac - 0.068, ac + 0.068, -0.093, -0.061, 0.0022, M_PSUD, 0.004)          # information lights strip (v2)
        for (cx, kind) in ((ac - 0.034, 'NS'), (ac + 0.034, 'FSB')):               # symbols: unlit (v2) + lit twin (v2)
            yc = yr - 0.077
            for mb_, mt, dz in ((mbP, M_PSU, Z0 + 0.0024), (mbNS if kind == 'NS' else mbFSB, M_LITR if kind == 'NS' else M_LITA, Z0 + 0.0027)):
                fmd = fz(dz)
                if kind == 'NS':
                    mb_.add(plate_hole(ellipse((cx, yc), 0.0115, 0.0115, 20), ellipse((cx, yc), 0.0088, 0.0088, 20), 0.0004, fmd, n=20), mt)
                    mb_.add(box(fm(cx, yc, dz + 0.0002), ea * 0.7071 + Vector((0, 0.7071, 0)), ea * -0.7071 + Vector((0, 0.7071, 0)), n, 0.0105, 0.0012, 0.0002), mt)
                    mb_.add(box(fm(cx, yc, dz + 0.0002), ea, Vector((0, 1, 0)), n, 0.0075, 0.0017, 0.0002), mt)
                else:
                    mb_.add(plate_hole(rect(cx - 0.008, cx + 0.008, yc - 0.006, yc + 0.006, 0.0015), rect(cx - 0.0055, cx + 0.0055, yc - 0.0037, yc + 0.0037, 0.001),
                                       0.0004, fmd, n=20), mt)
                    for sg in (-1, 1): mb_.add(box(fm(cx + sg * 0.0145, yc, dz + 0.0002), ea, Vector((0, 1, 0)), n, 0.0055, 0.0022, 0.0002), mt)
        P(ac - HW + 0.010, ac + HW - 0.010, -0.052, 0.146, 0.0030, M_PSU, 0.008)  # v3 unit plate
        zp = Z0 + 0.0030
        mbP.add(plate_hole(rect(ac - HWl, ac + HWl, yr - 0.049, yr + 0.017, 0.010), rect(ac - HWl + 0.005, ac + HWl - 0.005, yr - 0.044, yr + 0.012, 0.007),
                           0.0025, fz(zp), n=32), M_PSU, True)
        mbP.add(pillow(rect(ac - HWl + 0.0048, ac + HWl - 0.0048, yr - 0.0438, yr + 0.0118, 0.007), 0.0010, 0.0004, fz(zp)), M_FROST, True)
        acl = ac if two else ac + 0.022
        if two:
            mbP.add(pillow(rect(ac - 0.0015, ac + 0.0015, yr - 0.044, yr - 0.006, 0.0005), 0.0025, 0.0003, fz(zp)), M_PSU)
        mbP.add(pillow(rect(acl - 0.0045, acl + 0.0045, yr + 0.0010, yr + 0.0070, 0.001), 0.0018, 0.0005, fz(zp)), M_CALLL)
        spans = ([(seats[0], ac - HWl + 0.007, ac - 0.0025), (seats[1], ac + 0.0025, ac + HWl - 0.007)] if two else [(seats[0], ac - HWl + 0.007, ac + HWl - 0.007)])
        for (sid, a0, a1) in spans:
            nodes['CAB_PSU_RdgLit_' + sid] = MB().add(pillow(rect(a0, a1, yr - 0.042, yr + 0.010, 0.004), 0.0004, 0.0, fz(zp + 0.0011)), M_LITW)
        nodes['CAB_PSU_CallLit_' + row] = MB().add(pillow(rect(acl - 0.0040, acl + 0.0040, yr + 0.0015, yr + 0.0065, 0.0008), 0.0004, 0.0, fz(zp + 0.0018)), M_LITR)
        keys = ([(ac - 0.034, 'R'), (ac, 'C'), (ac + 0.034, 'R')] if two else [(ac - 0.022, 'R'), (ac + 0.022, 'C')])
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
        vx = [ac - 0.036, ac + 0.036] if two else [ac]
        zh = zp + 0.016; kh = 0.011
        for cx in vx:
            mbP.add(pillow(rect(cx - 0.033, cx + 0.033, yr + 0.050, yr + 0.140, 0.022), 0.016, 0.007, fz(zp)), M_PSU, True)
            cy = yr + 0.095
            mbP.add(plate_hole(ellipse((cx, cy), 0.0240, 0.0240, 32), ellipse((cx, cy), 0.0212, 0.0212, 32), 0.0003, fz(zh), n=32), M_GROOVE)
            star = [(cx + (0.0206 if j % 2 else 0.0194) * math.cos(math.pi * j / 24), cy + (0.0206 if j % 2 else 0.0194) * math.sin(math.pi * j / 24)) for j in range(48)]
            mbP.add(loop_tube([[fm(a, b, zh - 0.003) for (a, b) in star], [fm(a, b, zh + kh) for (a, b) in star]]), M_PSU)
            mbP.add(plate_hole(ellipse((cx, cy), 0.0170, 0.0170, 24), ellipse((cx, cy), 0.0154, 0.0154, 24), 0.0003, fz(zh + kh), n=24), M_PSUD)
            mbP.add(pillow(ellipse((cx, cy), 0.0152, 0.0152, 24), 0.0018, 0.0007, fz(zh + kh), nr=1), M_PSU, True)
            mbP.add(cyl(fm(cx, cy, zh + kh + 0.0016), fm(cx, cy, zh + kh + 0.0022), 0.0050, 14), M_PSUD)
            mbP.add(cyl(fm(cx, cy, zh + kh + 0.0022), fm(cx, cy, zh + kh + 0.0026), 0.0022, 8), M_PSU)
        P(ac - HW + 0.012, ac + HW - 0.012, 0.172, 0.282, 0.0020, M_PSU, 0.006)   # loudspeaker grille
        for j in range(9):
            yj = yr + 0.180 + j * 0.011
            mbP.add(box(fm(ac, yj + 0.003, Z0 + 0.0022), ea, Vector((0, 1, 0)), n, HW - 0.024, 0.0020, 0.0002), M_PSUD)
        # click spots (cabin pass 2): reading per seat (over its lens half + key), CALL over the orange key
        lens = [ac - 0.034, ac + 0.034] if two else [ac]
        for j, a_ in enumerate(lens):
            ca0, ca1 = (a_ - 0.022, a_ + 0.022) if two else (ac - 0.036, ac + 0.012)
            nodes['CAB_PSU_RdgClick_' + seats[j]] = MB().add(pillow(rect(ca0, ca1, yr - 0.042, yr + 0.044, 0.002), 0.010, 0.0, lambda a, b, c: fm(a, b, zf - 0.001 + c)), M_CLICK)
        nodes['CAB_PSU_CallClick_' + row] = MB().add(pillow(rect(acl - 0.011 if two else ac + 0.013, acl + 0.011, yr + 0.024, yr + 0.046, 0.002), 0.010, 0.0,
                                                           lambda a, b, c: fm(a, b, zf - 0.001 + c)), M_CLICK)
        return round(yr, 4)

    LHF = G['LH_FRONT']; RHF = G['RH_FRONT']
    L_IDS = ["L%02d" % (k + 1) for k in range(len(LHF))]; R_IDS = ["R%02d" % (k + 1) for k in range(len(RHF))]
    CK['lh_front'] = LHF; CK['rh_front'] = RHF

    # ================================================================== 1. regenerate TODAY's PSU / nodes / placards and compare
    mbAll = MB(); nsA = {s: MB() for s in 'LR'}; fsbA = {s: MB() for s in 'LR'}; ndA = {}
    for side, fronts, ids in ((-1, RHF, R_IDS), (1, LHF, L_IDS)):
        sd = 'R' if side < 0 else 'L'; rail(mbAll, side)
        for k, yf in enumerate(fronts):
            unit(side, yf, side < 0, ids[k], [ids[k] + 'A', ids[k] + 'W'] if side < 0 else [ids[k]], mbAll, nsA[sd], fsbA[sd], ndA)
    CK['t_psu_regen'] = time.strftime('%H:%M:%S')
    rg = {'CAB_PSU': mb_dev(mbAll, D.objects['CAB_PSU'])}
    for sd in 'LR':
        rg['CAB_PSU_LitNS_' + sd] = mb_dev(nsA[sd], D.objects['CAB_PSU_LitNS_' + sd]); rg['CAB_PSU_LitFSB_' + sd] = mb_dev(fsbA[sd], D.objects['CAB_PSU_LitFSB_' + sd])
    nd_dev = {}
    for nm, mb_ in ndA.items():
        o = D.objects.get(nm)
        nd_dev[nm] = mb_dev(mb_, o)['dev_mm'] if o else 'MISSING'
    rg['nodes_max_dev_mm'] = max(v for v in nd_dev.values() if not isinstance(v, str)); rg['nodes_missing'] = [k for k, v in nd_dev.items() if isinstance(v, str)]
    rg['nodes_n'] = len(nd_dev)
    # placards: the file's lettering is not the cabin-pass-2 text any more (made differently later) -> the file's placards are KEPT (RH, and
    # LH as the 31 layout); only the PLATES are regenerated here to prove the placard frame, so new placards (30 / 32 layouts) sit right
    RP = D.objects['CAB_RowPlacards']; RPW = RP.matrix_world; rp_me = RP.data; RPM = [m.name for m in rp_me.materials]
    YRL = [yf + PS['RL_DY'] for yf in LHF]; LHP = {}
    for p_ in rp_me.polygons:
        c_ = RPW @ p_.center
        if c_.x > 0: LHP.setdefault(min(range(len(YRL)), key=lambda i: abs(YRL[i] - c_.y)), []).append(p_.index)
    def faces_dev(mb, obj, idxs):
        me_ = obj.data; Wm = obj.matrix_world; V = []; F = []; vm = {}
        for i in idxs:
            f_ = []
            for v in me_.polygons[i].vertices:
                if v not in vm: vm[v] = len(V); V.append(Wm @ me_.vertices[v].co)
                f_.append(vm[v])
            F.append(tuple(f_))
        TO = BVHTree.FromPolygons(V, F); VN = [Vector(q) for q in mb.v]; TN = BVHTree.FromPolygons(VN, mb.f)
        return round(1000 * max(max(TO.find_nearest(v)[3] for v in VN), max(TN.find_nearest(v)[3] for v in V)), 4)
    pl_dev = {}
    for k in (0, 5, 10):
        mbp = MB(); placard(mbp, 'L', LHF[k], '', text=False)
        pl_dev['L%02d' % (k + 1)] = faces_dev(mbp, RP, [i for i in LHP[k] if RPM[rp_me.polygons[i].material_index] == 'M_PlacardWhite'])
    rg['placard_plates_dev_mm'] = pl_dev; rg['placard_lh_faces'] = {str(k + 1): len(v) for k, v in sorted(LHP.items())}
    rg['CAB_RowPlacards'] = {'dev_mm': max(pl_dev.values())}
    CK['regen_vs_file'] = rg; save_res()
    worst = max(rg['CAB_PSU']['dev_mm'], rg['nodes_max_dev_mm'], rg['CAB_RowPlacards']['dev_mm'],
                *[rg[k]['dev_mm'] for k in rg if k.startswith('CAB_PSU_Lit')])
    if worst > 0.05 or rg['nodes_missing']: raise RuntimeError('regenerated geometry differs from the file (max %.4f mm) - stop' % worst)

    # ================================================================== 2. layouts
    CK['t_layouts'] = time.strftime('%H:%M:%S'); save_res()
    Y_B = [round(LHF[0] + 0.9144 * k, 3) for k in range(1, 5)]                          # 30 layout: 36 in from L01 (L07 at 10.866 = L01 + 5 x 36 in)
    CK['y_B'] = Y_B; CK['pitch_B_to_L07_in'] = round((LHF[6] - Y_B[-1]) / 0.0254, 2)
    GROUPS = {   # name: (side units: [(yf, two, row, seats)], visible-in layouts)
        'A': ([(LHF[k], False, L_IDS[k], [L_IDS[k]]) for k in range(1, 6)], (31, 32)),
        'B': ([(y, False, 'L%02dB' % (k + 2), ['L%02dB' % (k + 2)]) for k, y in enumerate(Y_B)], (30,)),
        'C': ([(LHF[10], False, 'L11', ['L11'])], (31, 30)),
        'D': ([(LHF[10], True, 'L11D', ['L11A', 'L11W'])], (32,)),
    }
    COMMON_L = [0, 6, 7, 8, 9]
    # ---- common PSU (rails, RH units, LH common units) + common sign twins (LH)
    mbC = MB(); nsC = MB(); fsbC = MB(); ndC = {}; nsR = MB(); fsbR = MB()
    rail(mbC, -1); rail(mbC, 1)
    for k, yf in enumerate(RHF): unit(-1, yf, True, R_IDS[k], [R_IDS[k] + 'A', R_IDS[k] + 'W'], mbC, nsR, fsbR, ndC)
    for k in COMMON_L: unit(1, LHF[k], False, L_IDS[k], [L_IDS[k]], mbC, nsC, fsbC, ndC)
    def replace_mesh(o, mb_, sharp=40):
        mo = o.data; nm = mo.name; mo.name = nm + '_pre_seatcfg'
        me = mb_.mesh(nm, sharp=sharp); me.transform(o.matrix_world.inverted()); o.data = me
        if mo.users == 0: D.meshes.remove(mo)
        return o
    psu = replace_mesh(D.objects['CAB_PSU'], mbC)
    psu["detail"] = (str(psu.get("detail", "")) + " | seatcfg 2026-10-25: rails + RH units + the LH units common to the 30 / 31 / 32 layouts "
                     "(L01, L07-L10); the other LH units are in CAB_LayA-D")
    replace_mesh(D.objects['CAB_PSU_LitNS_L'], nsC); replace_mesh(D.objects['CAB_PSU_LitFSB_L'], fsbC)
    CK['common_psu_tris'] = sum(len(p.vertices) - 2 for p in psu.data.polygons)
    # ---- group nodes
    def newobj(name, me, colls, props):
        old = D.objects.get(name)
        if old is not None: kill(old)
        o = D.objects.new(name, me)
        for c in colls: c.objects.link(o)
        for k, v in props.items(): o[k] = v
        o["tag"] = TAG; made.append(name); return o
    LAYDET = {'A': "LH singles L02-L06 at 30 in (31- and 32-seat layouts)", 'B': "LH singles 2-5 at 36 in (30-seat layout: L02B-L05B)",
              'C': "aft LH single L11 (31- and 30-seat layouts)", 'D': "aft LH double L11A / L11W beside the lavatory (32-seat layout, FCOM plan)"}
    grp = {}; gnodes = {}; yr_log = {}
    for g, (units, lays) in GROUPS.items():
        mbG = MB(); nsG = MB(); fsbG = MB(); ndG = {}
        yr_log[g] = [unit(1, yf, two, row, seats, mbG, nsG, fsbG, ndG) for (yf, two, row, seats) in units]
        o = newobj('CAB_Lay' + g, mbG.mesh('CAB_Lay' + g, sharp=40), [C_OH], {'msfs_node': 1, 'layouts': ','.join(str(x) for x in lays),
                   'detail': "Seat layout group %s (%s): its PSU units; seats parented here merge into this node.  XML Visibility on "
                             "L:DO328_CABIN_LAYOUT (0 = 31, 1 = 30, 2 = 32 seats)" % (g, LAYDET[g])})
        grp[g] = o
        for kind, mb_ in (('NS', nsG), ('FSB', fsbG)):
            newobj('CAB_PSU_Lit%s_L%s' % (kind, g), mb_.mesh('CAB_PSU_Lit%s_L%s' % (kind, g), sharp=40), [C_OH],
                   {'msfs_node': 1, 'detail': "%s symbols lit, LH PSUs of layout group %s" % ('NO SMOKING' if kind == 'NS' else 'FASTEN SEAT BELT', g)})
        for nm, mb_ in ndG.items():
            o_ = D.objects.get(nm)
            if o_ is not None:                                                       # today's 31-layout node: same geometry (checked above)
                gnodes.setdefault(g, []).append([nm, 'kept']); continue
            newobj(nm, mb_.mesh(nm, sharp=40), [C_OH], {'msfs_node': 1, 'layout_group': g})
            gnodes.setdefault(g, []).append([nm, 'new'])
    CK['unit_yr'] = yr_log; CK['group_nodes'] = gnodes
    # ---- seats
    def parent0(ch, par): ch.parent = par; ch.matrix_parent_inverse = Matrix.Identity(4)
    for k in range(1, 6): parent0(D.objects['CAB_Seat_' + L_IDS[k]], grp['A'])
    parent0(D.objects['CAB_Seat_L11'], grp['C'])
    tpl = D.objects['CAB_Seat_L02']; xS = tpl.matrix_world.translation.x
    for k, y in enumerate(Y_B):
        sid = 'L%02dB' % (k + 2)
        o = newobj('CAB_Seat_' + sid, tpl.data, list(tpl.users_collection), {'seat': sid, 'places': '1', 'front_sta': str(y), 'layout_group': 'B',
                   'detail': str(tpl.get('detail', '')) + ' | seatcfg: 30-seat layout row %d (36 in pitch)' % (k + 2)})
        parent0(o, grp['B']); o.matrix_basis = Matrix.Translation((xS, y, tpl.matrix_world.translation.z))
    # ---- 32: LH double = the RH double mirrored about its own frame (x -> -x), placed between the lavatory and the LH wall
    RD = D.objects['CAB_Seat_R05']; meD = RD.data.copy(); meD.name = 'ME_SeatDouble_LH'
    bm = bmesh.new(); bm.from_mesh(meD); bmesh.ops.scale(bm, vec=(-1, 1, 1), verts=bm.verts); bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(meD); bm.free(); meD.update()
    WALL = [D.objects[n] for n in ('CAB_Liner', 'CAB_SidewallPanels_L', 'CAB_WinBezels', 'CAB_Frames') if n in D.objects] + \
           [o for o in D.objects if o.name.startswith('CAB_Shade_L')]
    LAV = [o for o in D.objects if o.type == 'MESH' and o.name.startswith(('CAB_Lav', 'CAB_PartitionAft')) and not o.get('msfs_node')
           and not o.name.endswith('_cut')]
    def union_bvh(objs, y0, y1):
        V = []; F = []
        for o in objs:
            T, VO = bvh_world(o); off = len(V)
            me_ = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            for p in me_.polygons:
                ys = [VO[i].y for i in p.vertices]
                if max(ys) < y0 or min(ys) > y1: continue
                F.append(tuple(off + i for i in p.vertices))
            o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear(); V += VO
        return BVHTree.FromPolygons(V, F)
    yD = LHF[10]; TW = union_bvh(WALL, yD - 0.2, yD + 0.9); TL = union_bvh(LAV, yD - 0.2, yD + 0.9)
    zS = tpl.matrix_world.translation.z
    def ray_min(T, VV, d):
        best = 9.0; arg = None
        for v in VV:
            h = T.ray_cast(v, Vector(d), 2.0)
            if h[0] is not None and h[3] < best: best = h[3]; arg = v
        return best, arg
    L11 = D.objects['CAB_Seat_L11']; V11 = [L11.matrix_world @ v.co for v in L11.data.vertices]
    cw11, _ = ray_min(TW, V11, (1, 0, 0))
    CWT = min(max(cw11, 0.002), 0.010); LAVC = 0.010                             # wall clearance as L11's (2..10 mm), 10 mm to the lavatory
    XM = max(v.co.x for v in meD.vertices); W0 = XM - min(v.co.x for v in meD.vertices)
    sx = 1.0; it_log = []
    for it in range(4):                                                          # narrow the double (about its outboard edge) if it does not fit
        VD = [Vector((XM - sx * (XM - v.co.x), v.co.y + yD, v.co.z + zS)) for v in meD.vertices]      # at x0 = 0
        dw, vw = ray_min(TW, VD, (1, 0, 0)); dl, vl_ = ray_min(TL, VD, (-1, 0, 0))
        free = dw + dl - CWT - LAVC; it_log.append([round(sx, 4), round(dw, 4), round(dl, 4), round(free, 4)])
        if free >= -0.0002: break
        sx = sx + free / W0 - 0.0005
    if free < -0.0005: raise RuntimeError('LH double does not fit beside the lavatory: short %.1f mm' % (-1000 * free))
    if sx < 0.999:
        for v in meD.vertices: v.co.x = XM - sx * (XM - v.co.x)
        meD.update()
    x0 = dw - CWT
    # r2: rays from vertices already inside the lining miss it (r1: 38 tri contacts at the front-lower outboard corner, where the lining
    # curves in towards the floor) -> step inboard until the double has no triangle overlap with the wall parts, keeping 8 mm to the lavatory
    FD = [tuple(p_.vertices) for p_ in meD.polygons]
    def seat_bvh(x): return BVHTree.FromPolygons([Vector((v.co.x + x, v.co.y + yD, v.co.z + zS)) for v in meD.vertices], FD)
    ov_log = []
    for it in range(20):
        Ts = seat_bvh(x0); nw = len(Ts.overlap(TW)); nl = len(Ts.overlap(TL)); ov_log.append([round(x0, 4), nw, nl])
        if nw == 0 or dl + x0 - 0.002 < 0.008: break
        x0 -= 0.002
    # r2b: 8 mm from the lavatory and the front-lower outboard corner still touches the in-curving lining -> narrow the double about its
    # aisle edge (as the row-11 single's outboard trim, cabin pass 2) in 0.4 % steps until it is clear (max 3 %)
    X0 = [v.co.x for v in meD.vertices]; xin = min(X0); s2 = 1.0
    while nw and s2 > 0.9705:
        s2 = round(s2 - 0.004, 4)
        for v, x_ in zip(meD.vertices, X0): v.co.x = xin + (x_ - xin) * s2
        Ts = seat_bvh(x0); nw = len(Ts.overlap(TW)); nl = len(Ts.overlap(TL)); ov_log.append(['scale', s2, nw, nl])
    meD.update(); sx = sx * s2
    if nw or nl: raise RuntimeError('LH double still touches the wall (%d) / lavatory (%d) at x0 %.4f: %s' % (nw, nl, x0, ov_log))
    CK['double_place'] = dict(L11_wall_clear=round(cw11, 4), target_wall=CWT, iters=it_log, width_scale=round(sx, 4), width=round(sx * W0, 4),
                              overlap_steps=ov_log, x0=round(x0, 4), wall_clear_ray=round(dw - x0, 4), lav_clear=round(dl + x0, 4),
                              wall_pt=[round(c, 3) for c in vw] if vw else None, lav_pt=[round(c, 3) for c in vl_] if vl_ else None)
    oD = newobj('CAB_Seat_L11D', meD, list(tpl.users_collection), {'seat': 'L11A,L11W', 'places': '2', 'front_sta': str(yD), 'layout_group': 'D',
                'detail': "Passenger seat v3 DOUBLE on the LH side (seatcfg 2026-10-25): the RH double mirrored%s, aft LH row of the 32-seat layout "
                          "(FCOM E&F plan: aft-left double beside the lavatory)" % ('' if sx >= 0.999 else ', %.1f %% narrower' % (100 * (1 - sx)))})
    oD.matrix_basis = Matrix.Translation((x0, yD, zS)); parent0(oD, grp['D'])
    # floor track under the double's aisle leg (the RH double stands on the RH track at its aisle leg; same section as CAB_SeatTracks)
    feet = sorted(v.co.x + x0 for v in meD.vertices if v.co.z + zS < FW + 0.015)
    xa = [x for x in feet if x < x0 + 0.30]; xt = (min(xa) + max(xa)) / 2 if xa else x0 + 0.10
    RF = [RD.matrix_world @ v.co for v in RD.data.vertices if (RD.matrix_world @ v.co).z < FW + 0.015]
    CK['feet'] = dict(R05=[round(min(p.x for p in RF), 3), round(max(p.x for p in RF), 3)], L11D_aisle=[round(min(xa), 3), round(max(xa), 3)] if xa else None,
                      track_x=round(xt, 3))
    mbT = MB(); mbT.add(bx(xt - 0.016, xt + 0.016, yD - 0.10, 15.169, 1.759, 1.763), M('M_SeatTrack'))
    oT = newobj('CAB_SeatTrack_L11D', mbT.mesh('CAB_SeatTrack_L11D', sharp=40), [C_SEAT], {'layout_group': 'D', 'detail': "LH double's aisle-leg floor track (32-seat layout)"})
    parent0(oT, grp['D'])
    # ---- row placards: the file's RH row stays in CAB_RowPlacards; the file's LH row = the 31 layout; 30 / 32 made by the placard code
    lh_all = set(i for v in LHP.values() for i in v)
    def mesh_to_mb(mb, obj, keep):
        me_ = obj.data; Wm = obj.matrix_world; by = {}
        for p_ in me_.polygons:
            if p_.index in keep: by.setdefault((p_.material_index, p_.use_smooth), []).append(p_)
        for (mi, sm), ps in by.items():
            vm = {}; V = []; F = []
            for p_ in ps:
                f_ = []
                for v in p_.vertices:
                    if v not in vm: vm[v] = len(V); V.append(tuple(Wm @ me_.vertices[v].co))
                    f_.append(vm[v])
                F.append(tuple(f_))
            mb.add((V, F), me_.materials[mi], sm)
        return mb
    mbL31 = mesh_to_mb(MB(), RP, lh_all)
    bm = bmesh.new(); bm.from_mesh(rp_me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if f_.index in lh_all], context='FACES'); bm.to_mesh(rp_me); bm.free(); rp_me.update()
    RP["detail"] = str(RP.get("detail", "")) + " | seatcfg: RH rows only; LH rows per layout in CAB_RowPlac_L31 (the former LH row) / L30 / L32"
    LAY_ROWS = {31: [(y, "%d  A" % (k + 1)) for k, y in enumerate(LHF)],
                30: [(y, "%d  A" % (k + 1)) for k, y in enumerate([LHF[0]] + Y_B + LHF[6:])],
                32: [(y, "%d  A" % (k + 1)) for k, y in enumerate(LHF[:10])] + [(LHF[10], "11  AB")]}
    for lay, rows in LAY_ROWS.items():
        if lay == 31: mbL = mbL31
        else:
            mbL = MB()
            for (y, lab) in rows: placard(mbL, 'L', y, lab)
        newobj('CAB_RowPlac_L%d' % lay, mbL.mesh('CAB_RowPlac_L%d' % lay, sharp=40), [C_SW], {'msfs_node': 1,
               'detail': "LH row placards, %d-seat layout (XML Visibility L:DO328_CABIN_LAYOUT == %d)" % (lay, {31: 0, 30: 1, 32: 2}[lay])})
    CK['placard_rows'] = {str(k): [[round(y, 3), lab] for (y, lab) in v] for k, v in LAY_ROWS.items()}
    vl.update()

    # ================================================================== 3. checks
    CK['t_checks'] = time.strftime('%H:%M:%S'); save_res()
    def tri(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
    def gsum(g):
        o = grp[g]; kids = [c for c in o.children]
        return dict(node_v=len(o.data.vertices) + sum(len(c.data.vertices) for c in kids if c.type == 'MESH'),
                    node_tris=tri(o) + sum(tri(c) for c in kids if c.type == 'MESH'), kids=[c.name for c in kids])
    CK['groups'] = {g: gsum(g) for g in grp}
    CK['placard_tris'] = {n: tri(D.objects[n]) for n in ('CAB_RowPlacards', 'CAB_RowPlac_L31', 'CAB_RowPlac_L30', 'CAB_RowPlac_L32')}
    ENV = [D.objects[n] for n in ('CAB_Liner', 'CAB_SidewallPanels_L', 'CAB_WinBezels', 'CAB_Floor', 'CAB_SeatTracks', 'CAB_Bin_L', 'CAB_PSU') if n in D.objects] + \
          [o for o in D.objects if o.name.startswith('CAB_Shade_L')] + LAV
    seatsL = lambda names: [D.objects[n] for n in names]
    # the same clash test for today's seats (reference) and the new ones: overlap counts with the cabin, neighbours of each layout
    CK['clash_ref_31'] = overlaps(seatsL(['CAB_Seat_L%02d' % k for k in range(1, 12)]), ENV)
    CK['clash_B'] = overlaps(seatsL(['CAB_Seat_L%02dB' % k for k in range(2, 6)]), ENV + seatsL(['CAB_Seat_L01', 'CAB_Seat_L07']))
    CK['clash_B_vs_neigh'] = overlaps(seatsL(['CAB_Seat_L%02dB' % k for k in range(2, 6)]), seatsL(['CAB_Seat_L01', 'CAB_Seat_L07'] + ['CAB_Seat_L%02dB' % k for k in range(2, 6)]))
    CK['clash_D'] = overlaps([oD, oT], ENV + seatsL(['CAB_Seat_L10']))
    CK['clash_ref_R05'] = overlaps([RD], [D.objects[n] for n in ('CAB_Liner', 'CAB_Floor', 'CAB_SeatTracks') if n in D.objects])
    CK['clash_units'] = overlaps([grp[g] for g in grp], [D.objects[n] for n in ('CAB_Bin_L', 'CAB_Liner', 'CAB_PSU') if n in D.objects])
    # lavatory door sweep vs the double (door clip played)
    la = D.objects.get('CAB_LavDoorA'); lb = D.objects.get('CAB_LavDoorB'); sw = {}
    if la and la.animation_data and la.animation_data.action:
        for f_ in (0, 25, 50, 75, 100):
            scn.frame_set(f_); vl.update()
            k_ = overlaps([oD], [la, lb])
            if k_: sw[str(f_)] = k_
        scn.frame_set(0); vl.update()
    CK['lavdoor_sweep_vs_double'] = sw
    # aisle at the double: inboard edge and the lav door / RH partition gap
    CK['double_bb'] = [round(min((oD.matrix_world @ v.co)[i] for v in meD.vertices), 3) for i in range(3)] + \
                      [round(max((oD.matrix_world @ v.co)[i] for v in meD.vertices), 3) for i in range(3)]
    CK['made'] = made
    D.scenes.remove(_TS)
    save_res()
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True)
    R['out_md5'] = md5(OUT); R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]; R['ok'] = False
R['t1'] = time.strftime('%H:%M:%S'); save_res()
print('SEATCFG_DONE', R.get('ok'))
