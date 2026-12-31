# DO328JET cabin fix batch cpm3 (2026-10-24) - round-1 items 6 (galley) + 9 (bins).  the author after the v1.14 deploy: "Go ahead for 2 and
#   3 after this deploy" (2 = galley: coffee makers + pots, handset with a coiled cord, switch strip, red latches, lighter units instead of
#   the navy trolleys; 3 = bins: MAX LOAD placards).  Photos 20 / 23 / 29 (Taos galley + service door), 43 / 44 (bins open).
#   Runs in BACKGROUND on the main file, saves a COPY:  blender -b <main.blend> --python _cpm3_build.py -- <out.blend> <result.json> [sections]
#   sections (comma list, default all): galley, bins
#   galley  CAB_Galley: beverage recess cut 6 cm deeper and 1 cm lower for two coffee makers; CAB_GalleyFittings rebuilt from the
#           build_cabin2 v1 code (unchanged parts checked against the old mesh): two coffee makers (control lamps, brew drawer with red
#           handle, silver pot with black handle in an open bay) instead of the taps, switch / lamp strip with a speaker above them, a
#           drawer row (recessed pulls, red centre latches) over smaller containers, sill instead of the shelf, coiled handset cord;
#           trolley doors navy -> brushed-aluminium M_TrolleyPanel; NEW CAB_GalleyFloorPlate: black anti-slip plate from the galley face
#           to the lav front, aluminium edge strip on the aisle side
#   bins    NEW CAB_BinPlacards: MAX LOAD 22.5 kg / 49.6 lbs placard on the aft wall of each RH bin (seen with the door open)
import bpy, bmesh, math, json, sys, time, traceback, hashlib, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT, RES = A_[0], A_[1]
SECTIONS = A_[2].split(',') if len(A_) > 2 else ['galley', 'bins']
SCR = r"C:\dev\do328jet\blender"; TAG = 'cpm3'; made = []; R = {'sections': SECTIONS, 'checks': {}, 'err': None, 't0': time.strftime('%H:%M:%S')}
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
    D = bpy.data; scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
    FW = CG['FLOOR_WL']
    C_CUT = D.collections.new('_CUT_cpm3'); scn.collection.children.link(C_CUT)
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
    def max_dev(verts, obj):
        T = bvh_world(obj)[0]; d = 0.0
        for v in verts:
            h = T.find_nearest(Vector(v)); d = max(d, h[3] if h[0] is not None else 9.0)
        return round(d * 1000, 3)
    def text_vf(body, size, extrude=0.0002, align='CENTER'):
        cu = D.curves.new("_c3txt", 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'; cu.resolution_u = 3
        o = D.objects.new("_c3txt", cu); scn.collection.objects.link(o); vl.update()
        me = D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        D.objects.remove(o); D.curves.remove(cu)
        V = [v.co.copy() for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; D.meshes.remove(me)
        return V, F
    def mapped(VF, fm):
        V, F = VF; return [fm(v.x, v.y, v.z) for v in V], F

    # ===================================================================================== galley v2
    if 'galley' in SECTIONS:
        # ---- cabin section law, as build_cabin2 (FUS_Body bisect, mirrored, lining inset)
        FBM = D.objects['FUS_Body'].data; _SEC = {}
        def section(y):
            key = round(y, 4)
            if key in _SEC: return _SEC[key]
            bm = bmesh.new(); bm.from_mesh(FBM)
            r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
            P = [v.co.copy() for v in r['geom_cut'] if isinstance(v, bmesh.types.BMVert)]; bm.free()
            P = P + [Vector((-p.x, p.y, p.z)) for p in P]
            zt = max(p.z for p in P); zb = min(p.z for p in P); zc = 0.5 * (zt + zb)
            Aa = sorted((math.atan2(p.x, p.z - zc), math.hypot(p.x, p.z - zc)) for p in P)
            Aa = [(a - 2 * math.pi, r_) for a, r_ in Aa[-3:]] + Aa + [(a + 2 * math.pi, r_) for a, r_ in Aa[:3]]
            xs = [a for a, _ in Aa]; rs = [r_ for _, r_ in Aa]
            import bisect as _bs
            def rf(phi):
                i = _bs.bisect_left(xs, phi)
                if i <= 0: return rs[0]
                if i >= len(xs): return rs[-1]
                t = (phi - xs[i - 1]) / max(xs[i] - xs[i - 1], 1e-9); return rs[i - 1] + t * (rs[i] - rs[i - 1])
            _SEC[key] = (zc, rf); return _SEC[key]
        def liner_pt(y, phi):
            zc, rf = section(y); r0 = rf(phi); z0 = zc + r0 * math.cos(phi); r = r0 - CG['liner_inset'](z0)
            return (r * math.sin(phi), zc + r * math.cos(phi))
        def liner_curve(y, s, gap=0.0):
            zc = section(y)[0]; out = []
            for k in range(0, 721):
                phi = s * math.pi * k / 720; x, z = liner_pt(y, phi)
                d = Vector((-x, zc - z)); d = d.normalized() if d.length > 1e-9 else Vector((0, -1))
                out.append((x + d.x * gap, z + d.y * gap))
            return out
        def furn_section(y, s, xin, ztop, gap, n=40, zf=FW):
            C = liner_curve(y, s, gap)
            def inside(p): return s * (p[0] - xin) >= 0 and (ztop is None or p[1] <= ztop) and p[1] >= zf
            i0 = next(i for i, p in enumerate(C) if inside(p)); i1 = max(i for i, p in enumerate(C) if inside(p))
            def cross(a, b):
                lo, hi = Vector(a), Vector(b)
                for _ in range(40):
                    m = (lo + hi) / 2
                    if inside((m.x, m.y)): hi = m
                    else: lo = m
                return (hi.x, hi.y)
            p0 = cross(C[i0 - 1], C[i0]) if i0 > 0 else C[i0]
            p1 = cross(C[i1 + 1], C[i1]) if i1 < len(C) - 1 else C[i1]
            curve = resample([p0] + C[i0:i1 + 1] + [p1], n, closed=False)
            head = [(xin, zf)]
            if ztop is not None and abs(curve[0][1] - ztop) < 1e-4: head.append((xin, ztop))
            return head + curve
        GA = G['GALLEY']; GF = G['GALLEY_FACE']; y0g, y1g, xin = GA['y0'], GA['y1'], GA['bl_in']; ztop = FW + GA['top']
        gsec = lambda y: furn_section(y, -1, xin, ztop, GA['wall_gap'], n=40, zf=FW + 0.002)
        FACE = gsec(y1g)
        body = D.objects['CAB_Galley']; Mg = body.matrix_world
        BV = [Mg @ v.co for v in body.data.vertices if abs((Mg @ v.co).y - y1g) < 1e-4]
        R['checks']['galley_face_vs_body_mm'] = round(1000 * max(min((Vector((p[0], y1g, p[1])) - b).length for b in BV) for p in FACE), 3)
        ox = lambda o_: xin - o_
        M_GW = M('M_GalleyWhite'); M_GG = M('M_GalleyGrey'); M_GIN = M('M_GalleyInside'); M_RED = M('M_HandleRed'); M_DARK = M('M_GripDark')
        M_PLAC = M('M_PlacardWhite'); M_STEEL = M('M_SteelBrushed'); M_BLK = M('M_BlackPlastic'); M_CHR = M('M_Chrome')
        M_LG = mat("M_GalleyLampGreen", (0.04, 0.42, 0.10, 1), 0.0, 0.3); M_LA = mat("M_GalleyLampAmber", (0.85, 0.42, 0.04, 1), 0.0, 0.3)
        M_LR = mat("M_GalleyLampRed", (0.70, 0.05, 0.04, 1), 0.0, 0.3)
        M_TP = mat("M_TrolleyPanel", (0.46, 0.47, 0.49, 1), 0.6, 0.35)          # brushed-aluminium unit doors (photo 20)
        M_AS = mat("M_AntiSlip", (0.022, 0.022, 0.025, 1), 0.0, 0.88)           # black anti-slip floor plate (photos 20 / 29)
        def face_panel(mb, o_a, o_b, za, zb, material, proud=0.004, inset=0.004, r=0.006):
            P = clip_rect(offset_in(ccw(FACE), 0.006), ox(o_b), ox(o_a), FW + za, FW + zb)
            if len(P) < 3: return None
            P = fillet(ccw(offset_in(ccw(P), inset)), r, 2)
            mb.add(pillow(P, proud, 0.0015, lambda a, b, c: Vector((a, y1g - 0.001 + c, b))), material)
            return P
        # ---- (a) the v1 fittings that stay, rebuilt with the build_cabin2 code into mbU (checked against the old mesh) and mbF
        mbU = MB(); mbF = MB()
        class Both:
            def add(self, VF, m, sm=False): mbU.add(VF, m, sm); mbF.add(VF, m, sm); return self
        both = Both()
        for (a, b) in GF['bays']:
            for oo in (a + 0.045, b - 0.045):                                   # red turn latches on the rail (2 per bay)
                both.add(box((ox(oo), y1g + 0.010, FW + 1.040), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.009, 0.006, 0.040), M_RED)
                both.add(cyl((ox(oo), y1g - 0.002, FW + 1.078), (ox(oo), y1g + 0.010, FW + 1.078), 0.010, 10), M_RED)
        p0, p1, pz0, pz1 = GF['phone']
        face_panel(both, p0, p1, pz0, pz1, M_GW, proud=0.010, r=0.004)
        xh = ox(GF['handset_o']); yh = y1g + 0.012; zh = FW + GF['handset_z']
        both.add(box((xh, yh + 0.020, zh), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.040, 0.008, 0.115), M_GW)
        both.add(pillow(fillet(ccw([(-0.028, -0.11), (0.028, -0.11), (0.030, 0.11), (-0.030, 0.11)]), 0.02, 3), 0.040, 0.010,
                        lambda a, b, c: Vector((xh + a, yh + 0.028 + c, zh + b))), M_BLK, True)
        for (kind, za, zb) in GF['col_parts']:
            P = face_panel(both, GF['col_o'] + 0.004, 1.2, za, zb, M_GW if kind == 'door' else M_GG, proud=0.004)
            if P and kind == 'door':
                xs = [p[0] for p in P]; xm = max(xs) - 0.035
                both.add(bx(xm - 0.010, xm + 0.010, y1g + 0.003, y1g + 0.012, FW + zb - 0.06, FW + zb - 0.02), M_GG)
            if P and kind == 'cb':
                xs = [p[0] for p in P]; xm = (max(xs) + min(xs)) / 2
                for dx in (-0.025, 0.025): both.add(bx(xm + dx - 0.008, xm + dx + 0.008, y1g + 0.003, y1g + 0.014, FW + za + 0.035, FW + za + 0.075), M_RED)
        FIT = D.objects['CAB_GalleyFittings']
        R['checks']['galley_kept_parts_dev_mm'] = max_dev(mbU.v, FIT)
        # ---- (b) compartments: drawer row on top (recessed pull, placard), smaller container below, red restraint pins (photo 23)
        cz0, cz1 = GF['cont_z']; DZ0 = 1.392; DZ1 = 1.478                       # drawer band inside the compartment opening
        cw = G['CONTAINER']['w']; ch = 0.270; czc = FW + 1.115 + ch / 2; yc1 = y1g - 0.004
        for (a, b) in GF['bays']:
            oc = (a + b) / 2
            mbF.add(bx(ox(oc) - cw / 2, ox(oc) + cw / 2, yc1 - G['CONTAINER']['d'], yc1, czc - ch / 2, czc + ch / 2), M_GG)
            mbF.add(bx(ox(oc) - 0.075, ox(oc) + 0.075, yc1, yc1 + 0.001, czc + 0.055, czc + 0.105), M_DARK)        # label window
            mbF.add(bx(ox(oc) - 0.055, ox(oc) + 0.055, yc1, yc1 + 0.001, czc + 0.005, czc + 0.030), M_PLAC)
            mbF.add(tube([(ox(oc) - 0.055, yc1, czc - 0.070), (ox(oc) - 0.055, yc1 + 0.022, czc - 0.070), (ox(oc) + 0.055, yc1 + 0.022, czc - 0.070),
                          (ox(oc) + 0.055, yc1, czc - 0.070)], 0.006, 8), M_STEEL)
            mbF.add(cyl((ox(oc) - 0.112, yc1, czc - 0.03), (ox(oc) - 0.112, yc1 + 0.012, czc - 0.03), 0.016, 14), M_STEEL)
            # drawer: white front, recessed metal pull (dark well + steel lip), small placard
            xd0, xd1 = ox(b) + 0.006, ox(a) - 0.006
            mbF.add(pillow(fillet(ccw([(xd0, FW + DZ0), (xd1, FW + DZ0), (xd1, FW + DZ1), (xd0, FW + DZ1)]), 0.004, 2), 0.012, 0.002,
                           lambda u, v, c: Vector((u, y1g - 0.010 + c, v))), M_GW)
            xm = 0.5 * (xd0 + xd1); zm = FW + 0.5 * (DZ0 + DZ1)
            mbF.add(pillow(fillet(ccw([(xm - 0.045, zm - 0.016), (xm + 0.045, zm - 0.016), (xm + 0.045, zm + 0.016), (xm - 0.045, zm + 0.016)]), 0.006, 2),
                           0.0012, 0.0004, lambda u, v, c: Vector((u, y1g + 0.002 + c, v))), M_STEEL)
            mbF.add(pillow(fillet(ccw([(xm - 0.036, zm - 0.010), (xm + 0.036, zm - 0.010), (xm + 0.036, zm + 0.008), (xm - 0.036, zm + 0.008)]), 0.005, 2),
                           0.0008, 0.0, lambda u, v, c: Vector((u, y1g + 0.0033 + c, v))), M_DARK)
            mbF.add(bx(xd1 - 0.075, xd1 - 0.015, y1g + 0.002, y1g + 0.0028, FW + DZ1 - 0.026, FW + DZ1 - 0.012), M_PLAC)
            for oo in (a + 0.004, b - 0.004):                                       # red restraint pins on the compartment sides
                for zz in (czc - 0.08, czc + 0.07): mbF.add(cyl((ox(oo), y1g - 0.002, zz), (ox(oo), y1g + 0.012, zz), 0.005, 8), M_RED)
        # red turn latch between the two drawers (photo 23) on the divider
        om = 0.5 * (GF['bays'][0][1] + GF['bays'][1][0])
        mbF.add(box((ox(om), y1g + 0.008, FW + 0.5 * (DZ0 + DZ1)), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.006, 0.006, 0.026), M_RED)
        mbF.add(cyl((ox(om), y1g - 0.002, FW + 0.5 * (DZ0 + DZ1) + 0.018), (ox(om), y1g + 0.010, FW + 0.5 * (DZ0 + DZ1) + 0.018), 0.008, 10), M_RED)
        # sill under the coffee recess (replaces the v1 shelf)
        mbF.add(bx(ox(GF['bev'][1]) + 0.002, ox(GF['bev'][0]) - 0.002, y1g - 0.020, y1g + 0.006, FW + 1.485, FW + 1.497), M_GG)
        # ---- (c) coffee recess deepened / lowered (body boolean) + back panel + two coffee makers
        BO0, BO1, BZ0, BZ1, BDEP = GF['bev'][0], GF['bev'][1], 1.497, GF['bev'][3], 0.260
        cut = cutter("cut_coffee", bx(ox(BO1), ox(BO0), y1g - BDEP, y1g + 0.05, FW + BZ0, FW + BZ1), 1)
        nb0 = len(body.data.polygons); apply_bools(body, [cut]); R['checks']['galley_body_faces'] = [nb0, len(body.data.polygons)]
        mbF.add(bx(ox(BO1) + 0.002, ox(BO0) - 0.002, y1g - BDEP, y1g - BDEP + 0.004, FW + BZ0 + 0.002, FW + BZ1 - 0.002), M_GIN)
        yb = y1g - BDEP + 0.004; yf = y1g - 0.018                                  # coffee maker back / front
        def coffee(o_l, o_r):
            xl, xr = ox(o_r), ox(o_l); xc = 0.5 * (xl + xr); hw = 0.5 * (xr - xl)
            z0, z1 = FW + BZ0 + 0.001, FW + BZ1 - 0.004; zp0, zp1 = z0 + 0.016, z0 + 0.100      # open pot bay
            mbF.add(bx(xl, xr, yb, yf, zp1, z1), M_BLK)                                         # upper body (controls + brew drawer)
            mbF.add(bx(xl, xr, yb, yf, z0, zp0), M_BLK)                                         # warmer plinth
            mbF.add(bx(xl, xl + 0.008, yb, yf, zp0, zp1), M_BLK); mbF.add(bx(xr - 0.008, xr, yb, yf, zp0, zp1), M_BLK)
            mbF.add(bx(xl + 0.008, xr - 0.008, yb, yb + 0.010, zp0, zp1), M_GIN)                # bay back
            mbF.add(bx(xl + 0.012, xr - 0.012, yf - 0.150, yf - 0.020, zp0, zp0 + 0.003), M_GG)  # warmer plate
            # control strip: five lamp buttons (red ON/OFF, green WARMER / BREW, amber HOT WATER, green) + instruction placard
            for j, mt in enumerate((M_LR, M_LG, M_LG, M_LA, M_LG)):
                xx = xl + 0.024 + j * (2 * hw - 0.048) / 4
                mbF.add(bx(xx - 0.007, xx + 0.007, yf, yf + 0.004, z1 - 0.024, z1 - 0.012), mt)
            mbF.add(bx(xl + 0.016, xr - 0.016, yf, yf + 0.0008, z1 - 0.040, z1 - 0.030), M_PLAC)
            # brew drawer with the red handle (photo 23)
            mbF.add(pillow(fillet(ccw([(xl + 0.010, zp1 + 0.008), (xr - 0.010, zp1 + 0.008), (xr - 0.010, zp1 + 0.052), (xl + 0.010, zp1 + 0.052)]), 0.004, 2),
                           0.006, 0.0015, lambda u, v, c: Vector((u, yf + c, v))), M_DARK)
            mbF.add(box((xl + 0.032, yf + 0.016, zp1 + 0.036), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.016, 0.010, 0.010), M_RED)
            mbF.add(bx(xc - 0.035, xr - 0.022, yf + 0.006, yf + 0.0075, zp1 + 0.018, zp1 + 0.022), M_STEEL)   # drawer slide rod
            # pot: silver body (bulged), black lid / handle, sitting on the warmer plate
            pc = Vector((xc, yf - 0.060, zp0 + 0.003)); rings = []
            for (dz, rr) in ((0.0, 0.034), (0.005, 0.040), (0.027, 0.044), (0.050, 0.040), (0.060, 0.031), (0.065, 0.029)):
                rings.append([pc + Vector((rr * math.cos(2 * math.pi * k / 24), rr * math.sin(2 * math.pi * k / 24), dz)) for k in range(24)])
            mbF.add(loop_tube(rings), M_CHR, True)
            mbF.add(cyl(pc + Vector((0, 0, 0.065)), pc + Vector((0, 0, 0.071)), 0.031, 20), M_BLK)
            mbF.add(cyl(pc + Vector((0, 0, 0.071)), pc + Vector((0, 0, 0.076)), 0.008, 10), M_BLK)
            mbF.add(tube([pc + Vector((-0.040, 0.010, 0.054)), pc + Vector((-0.060, 0.022, 0.056)), pc + Vector((-0.066, 0.030, 0.036)),
                          pc + Vector((-0.058, 0.026, 0.016)), pc + Vector((-0.040, 0.014, 0.012))], 0.0055, 8), M_BLK)
            mbF.add(box(pc + Vector((0.038, 0.020, 0.058)), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.010, 0.008, 0.003), M_CHR)  # spout lip
        wv = BO1 - BO0
        coffee(BO0 + 0.004, BO0 + wv / 2 - 0.003); coffee(BO0 + wv / 2 + 0.003, BO1 - 0.004)
        # ---- (d) switch / lamp strip with a speaker above the coffee makers (photos 20 / 23)
        SP = face_panel(mbF, BO0, BO1, BZ1 + 0.004, 1.775, M_GG, proud=0.006, r=0.004)
        if SP:
            xs = [p[0] for p in SP]; zs = [p[1] for p in SP]; zmid = 0.5 * (min(zs) + max(zs)); yS = y1g - 0.001 + 0.006
            xmid = 0.5 * (min(xs) + max(xs))
            mbF.add(cyl((xmid, yS - 0.002, zmid), (xmid, yS + 0.002, zmid), 0.020, 24), M_DARK)                     # speaker
            mbF.add(plate_hole(ellipse((xmid, zmid), 0.023, 0.023, 24), ellipse((xmid, zmid), 0.020, 0.020, 24), 0.003,
                               lambda u, v, c: Vector((u, yS + c, v)), n=24), M_STEEL)
            for side in (-1, 1):
                for j in range(2):                                                              # toggle switches
                    xx = xmid + side * (0.055 + 0.032 * j)
                    if not (min(xs) + 0.012 < xx < max(xs) - 0.012): continue
                    mbF.add(cyl((xx, yS, zmid), (xx, yS + 0.004, zmid), 0.006, 12), M_STEEL)
                    mbF.add(cyl((xx, yS + 0.004, zmid), (xx, yS + 0.016, zmid + 0.005), 0.0022, 8), M_STEEL)
                    mbF.add(bx(xx - 0.011, xx + 0.011, yS, yS + 0.0006, zmid - 0.020, zmid - 0.013), M_PLAC)
                xx = xmid + side * 0.135                                                        # lamp
                if min(xs) + 0.012 < xx < max(xs) - 0.012:
                    mbF.add(cyl((xx, yS, zmid), (xx, yS + 0.004, zmid), 0.005, 12), M_LA if side < 0 else M_LG)
        # ---- (e) handset cord: coiled, hanging over the drawers and back up into the panel (photo 20)
        cb = Vector((xh, yh + 0.045, zh - 0.112))
        mbF.add(helix(cb, (0, 0, -1), 0.009, 0.012, 0.260, rw=0.0026, n=6, seg=8), M_BLK)
        mbF.add(tube([cb, cb + Vector((0.0, 0.0, -0.004))], 0.0028, 6), M_BLK)
        bot = cb + Vector((0.0, 0.0, -0.262))
        mbF.add(tube([bot, bot + Vector((0.020, -0.006, -0.030)), bot + Vector((0.045, -0.018, -0.010)), Vector((xh + 0.060, y1g + 0.009, FW + GF['phone'][2] + 0.012))], 0.0028, 6), M_BLK)
        # ---- replace the fittings mesh
        me_old = FIT.data; nm = me_old.name; me_old.name = nm + '_v1'
        me_new = mbF.mesh(nm, sharp=40); me_new.transform(FIT.matrix_world.inverted()); FIT.data = me_new
        if me_old.users == 0: D.meshes.remove(me_old)
        FIT["detail"] = ("Galley face fittings v2 (cpm2/3 2026-10-24, photos 20 / 23): two coffee makers (lamp buttons, brew drawer with red handle, "
                         "silver pot with black handle in an open bay) in a deepened recess, switch / lamp strip with a speaker above them, handset "
                         "with a coiled cord, drawer row (recessed pulls, red centre latch) over the containers, red latches; column as v1.  "
                         "Sizes ESTIMATED")
        R['checks']['galley_fittings_tris'] = sum(len(p.vertices) - 2 for p in me_new.polygons)
        # ---- trolleys: navy doors -> brushed aluminium
        nt = 0
        for o in D.objects:
            if o.name.startswith('CAB_GalleyTrolley_') and o.type == 'MESH':
                for s_ in o.material_slots:
                    if s_.material and s_.material.name == 'M_TrolleyNavy': s_.material = M_TP; nt += 1
                o["detail"] = "ATLAS half-size trolley 0.302 x 0.405 x 1.031 (standard dims), brushed-aluminium door (photo 20, cpm3), latch plate"
        R['checks']['trolley_slots_recoloured'] = nt
        R['checks']['navy_users_left'] = sorted({o.name for o in D.objects if o.type == 'MESH' and any(s_.material and s_.material.name == 'M_TrolleyNavy' for s_ in o.material_slots)})
        # ---- anti-slip floor plate from the galley face to the lav front, aluminium edge strip on the aisle side (photos 20 / 29)
        LV = G['LAV']; ya, yb2 = y1g + 0.004, LV['y0'] - 0.004; xa = -0.030
        WALL = [D.objects[n] for n in ("CAB_Liner", "DOOR_Service_R_Lining", "CAB_SidewallPanels_R") if n in D.objects]
        TW = [bvh_world(o)[0] for o in WALL]; wall = []
        ys_ = [ya + (yb2 - ya) * k / 12 for k in range(13)]
        for y_ in ys_:
            best = None
            for T in TW:
                for zz in (FW + 0.006, FW + 0.030):
                    h = T.ray_cast(Vector((xa, y_, zz)), Vector((-1, 0, 0)), 2.0)
                    if h[0] is not None and (best is None or h[0].x > best): best = h[0].x
            wall.append((best if best is not None else -0.95) + 0.004)
        R['checks']['plate_wall_x'] = [round(w, 3) for w in wall]
        poly = [(xa, ya), (wall[0], ya)] + [(w, y_) for w, y_ in zip(wall, ys_)][1:-1] + [(wall[-1], yb2), (xa, yb2)]
        mbP = MB().add(pillow(ccw(poly), 0.003, 0.0008, lambda u, v, c: Vector((u, v, FW + c))), M_AS)
        mbP.add(pillow(fillet(ccw([(xa - 0.004, ya), (xa + 0.022, ya), (xa + 0.022, yb2), (xa - 0.004, yb2)]), 0.003, 2), 0.0045, 0.002,
                       lambda u, v, c: Vector((u, v, FW + c))), M_STEEL)
        old = D.objects.get('CAB_GalleyFloorPlate')
        if old: kill(old)
        fp = mbP.build('CAB_GalleyFloorPlate', list(body.users_collection), sharp=40)
        fp["detail"] = "Black anti-slip floor plate from the galley face to the lav front with an aluminium edge strip on the aisle side (photos 20 / 29, cpm3); ESTIMATED"
        fp["tag"] = 'cpm3'; fp["sec"] = 'galley'
        vl.update()
        R['checks']['galley_clash'] = overlaps([FIT, fp], [D.objects[n] for n in ("CAB_Liner", "CAB_LavShell", "CAB_PartitionAft", "CAB_Seat_L11", "CAB_Seat_R10",
                                                                                   "DOOR_Service_R_Lining", "CAB_SidewallPanels_R") if n in D.objects])
        save_res()

    # ===================================================================================== bins
    if 'bins' in SECTIONS:
        BIN = D.objects['CAB_Bin_R']; TB = bvh_world(BIN)[0]
        doors = sorted([o for o in D.objects if o.name.startswith('CAB_BinDoor_R') and not o.name.endswith('_Lo')], key=lambda o: o.name)
        M_PLAC = M('M_PlacardWhite'); M_PD = M('M_PSUDark'); M_PS = mat("M_PlacardSilver", (0.70, 0.71, 0.72, 1), 0.6, 0.35)
        mb = MB(); plog = []
        T1 = text_vf("MAX LOAD", 0.0098, extrude=0.0001); T2 = text_vf("22.5 kg    49.6 lbs", 0.0086, extrude=0.0001)
        for d in doors:
            Vw = [d.matrix_world @ v.co for v in d.data.vertices]; ya_, yb_ = min(v.y for v in Vw), max(v.y for v in Vw)
            yc = 0.5 * (ya_ + yb_); pc = Vector((-0.30, yc, 3.38))
            h = TB.ray_cast(pc, Vector((0, 1, 0)), 0.8)
            if h[0] is None: plog.append([d.name, None]); continue
            hp, hn = h[0], h[1]
            if hn.y > 0: hn = -hn
            yw = hp.y - 0.0006
            f = lambda a, b, c, yw=yw: Vector((-0.30 + a, yw - c, 3.38 + b))                   # a -> +BL (viewer's right), c -> toward the viewer (-y)
            P = fillet(ccw([(-0.051, -0.023), (0.051, -0.023), (0.051, 0.023), (-0.051, 0.023)]), 0.007, 3)
            mb.add(pillow(P, 0.0008, 0.0002, f), M_PS)
            Pi = fillet(ccw([(-0.0475, -0.0195), (0.0475, -0.0195), (0.0475, 0.0195), (-0.0475, 0.0195)]), 0.005, 3)
            mb.add(pillow(Pi, 0.0003, 0.0, lambda a, b, c, f=f: f(a, b, 0.0008 + c)), M_PLAC)
            mb.add(mapped(T1, lambda a, b, c, f=f: f(a, b + 0.0090, 0.0011 + c)), M_PD)
            mb.add(mapped(T2, lambda a, b, c, f=f: f(a, b - 0.0080, 0.0011 + c)), M_PD)
            plog.append([d.name, round(hp.y, 4), round(abs(hn.y), 3)])
        old = D.objects.get('CAB_BinPlacards')
        if old: kill(old)
        bp = mb.build('CAB_BinPlacards', list(BIN.users_collection), sharp=40)
        bp["detail"] = "MAX LOAD 22.5 kg / 49.6 lbs placard on the aft wall of each RH bin, seen with the door open (photos 43 / 44, cpm3); ESTIMATED"
        bp["tag"] = 'cpm3'; bp["sec"] = 'overhead'
        R['checks']['bin_placards'] = plog; R['checks']['bin_placard_tris'] = sum(len(p.vertices) - 2 for p in bp.data.polygons)
        vl.update()
        R['checks']['bin_placard_clash'] = overlaps([bp], [BIN] + doors + [D.objects[d.name + '_Lo'] for d in doors if d.name + '_Lo' in D.objects])
        save_res()

    # ===================================================================================== save
    for o in list(C_CUT.objects): kill(o)
    D.collections.remove(C_CUT)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True)
    R['out_md5'] = md5(OUT); R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]; R['ok'] = False
R['t1'] = time.strftime('%H:%M:%S'); save_res()
print('CPM3_DONE', R.get('ok'))
