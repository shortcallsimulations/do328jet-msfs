# DO328JET cabin fix batch cpm4 (2026-10-24) - round-1 item 7, lavatory.  the author: "2 then 1" (lav first, then the 30/32-seat switch).
#   Photos 33 / 34 (vanity), 35 (toilet from the door), 42 (n429fj, from outside).  The v2 layout (cabin pass 2) already matches photo 35
#   (toilet against the outboard wall facing inboard, vanity across the aft end); this batch adds the photo details.
#   Runs in BACKGROUND on the main file, saves a COPY:  blender -b <main.blend> --python _cpm4_build.py -- <out.blend> <result.json> [sections]
#   sections: lav
#   lav  CAB_LavVanity: moulded counter + basin in rose-beige M_LavBasin (photos 33 / 34); toilet lid reshaped to a D (flat at the hinge,
#        photo 35); NEW CAB_LavDetail: NO SMOKING IN LAVATORY placard + ashtray on the forward wall inside (photo 35), square flush button
#        under PUSH TO FLUSH, red pictograms on the WASTE flap and the no-smoking plaque of the waste panel, tissue box on the counter
import bpy, bmesh, math, json, sys, time, traceback, hashlib, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT, RES = A_[0], A_[1]
SECTIONS = A_[2].split(',') if len(A_) > 2 else ['lav']
SCR = r"C:\dev\do328jet\blender"; TAG = 'cpm4'; made = []; R = {'sections': SECTIONS, 'checks': {}, 'err': None, 't0': time.strftime('%H:%M:%S')}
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
    def text_vf(body, size, extrude=0.0001, align='CENTER'):
        cu = D.curves.new("_c4txt", 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'; cu.resolution_u = 3
        o = D.objects.new("_c4txt", cu); scn.collection.objects.link(o); vl.update()
        me = D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        D.objects.remove(o); D.curves.remove(cu)
        V = [v.co.copy() for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; D.meshes.remove(me)
        return V, F
    def mapped(VF, fm):
        V, F = VF; return [fm(v.x, v.y, v.z) for v in V], F

    if 'lav' in SECTIONS:
        LV = G['LAV']; y0l, y1l = LV['y0'], LV['y1']; WT = LV['wall_t']; xl = LV['bl_in']
        yi0, yi1 = y0l + WT, y1l - WT; xi = xl - WT
        M_LAV = M('M_LavWhite'); M_PLAC = M('M_PlacardWhite'); M_STEEL = M('M_SteelBrushed'); M_DARK = M('M_GripDark')
        M_SRED = M('M_ExitSignRed'); M_LAVG = M('M_LavGrey')
        M_BAS = mat("M_LavBasin", (0.56, 0.44, 0.39, 1), 0.0, 0.30)          # rose-beige moulded counter + basin (photos 33 / 34)
        M_TIS = mat("M_TissueBox", (0.42, 0.43, 0.45, 1), 0.0, 0.55)
        # ---- (1) vanity colour
        VO = D.objects['CAB_LavVanity']; ns = 0
        for s_ in VO.material_slots:
            if s_.material and s_.material.name == 'M_LavWhite': s_.material = M_BAS; ns += 1
        R['checks']['vanity_slots_recoloured'] = ns
        VO["detail"] = (VO.get("detail", "") + "  cpm4: rose-beige moulded counter + basin (photos 33 / 34)")[:600]
        # ---- (2) toilet lid -> D shape: flat at the hinge (outboard), round at the front (photo 35); vertices moved in place
        LI = D.objects['CAB_LavInterior']; Mi = LI.matrix_world; Mii = Mi.inverted()
        TY0, TY1 = 14.615, 15.075; SEc = Vector((-0.790, 0.5 * (TY0 + TY1))); sa, sb = 0.194, 0.172; zl0 = FW + 0.398 + 0.0205
        nlid = 0
        for v in LI.data.vertices:
            p = Mi @ v.co
            if p.z < zl0 or p.z > FW + 0.398 + 0.040: continue
            dx, dy = p.x - SEc.x, p.y - SEc.y
            if (dx / sa) ** 2 + (dy / sb) ** 2 > 1.02: continue
            if dx < 0:                                                       # hinge half: ellipse -> superellipse n 4 (squarer)
                th = math.atan2(dy / sb, dx / sa); rr = math.hypot(dx / sa, dy / sb)
                c, s_ = math.cos(th), math.sin(th)
                k = 1.0 / ((abs(c) ** 4 + abs(s_) ** 4) ** 0.25)                # superellipse radius at that angle (unit)
                f = 1.0 + (k - 1.0) * min(1.0, abs(c) * 1.4)
                p2 = Vector((SEc.x + dx * f, SEc.y + dy * f, p.z))
                v.co = Mii @ p2; nlid += 1
        LI.data.update(); R['checks']['lid_verts_moved'] = nlid
        # ---- (3) CAB_LavDetail
        mb = MB()
        SH = D.objects['CAB_LavShell']; TS = bvh_world(SH)[0]; TI = bvh_world(LI)[0]; TV = bvh_world(VO)[0]
        def hit(T, org, d, L=1.0):
            h = T.ray_cast(Vector(org), Vector(d).normalized(), L)
            return (h[0], h[1]) if h[0] is not None else (None, None)
        # (a) NO SMOKING IN LAVATORY placard + ashtray on the forward wall's inner face, outboard of the door (photo 35)
        hp, hn = hit(TS, (-0.70, yi0 + 0.30, FW + 1.20), (0, -1, 0))
        yfw = hp.y if hp is not None else yi0
        R['checks']['fwd_wall_y'] = round(yfw, 4)
        fwf = lambda a, b, c, yfw=yfw: Vector((-0.70 - a, yfw + 0.0008 + c, FW + 1.20 + b))      # a -> viewer's right (-x when facing -y)
        mb.add(pillow(fillet(ccw([(-0.030, -0.140), (0.030, -0.140), (0.030, 0.140), (-0.030, 0.140)]), 0.006, 3), 0.0008, 0.0002, fwf), M_PLAC)
        # no-smoking symbol at the bottom: red ring + slash over a dark cigarette
        cy_ = -0.100
        mb.add(plate_hole(ellipse((0.0, cy_), 0.020, 0.020, 32), ellipse((0.0, cy_), 0.016, 0.016, 32), 0.0004,
                          lambda a, b, c: fwf(a, b, 0.0008 + c), n=32), M_SRED)
        mb.add(pillow(ccw([(-0.013, cy_ - 0.003), (0.011, cy_ - 0.003), (0.011, cy_ + 0.003), (-0.013, cy_ + 0.003)]), 0.0002, 0.0,
                      lambda a, b, c: fwf(a, b, 0.0009 + c)), M_DARK)                                   # cigarette
        sl = [(-0.0135, cy_ - 0.0115), (-0.0115, cy_ - 0.0135), (0.0135, cy_ + 0.0115), (0.0115, cy_ + 0.0135)]
        mb.add(pillow(ccw(sl), 0.0003, 0.0, lambda a, b, c: fwf(a, b, 0.0011 + c)), M_SRED)
        # vertical red legend, reading bottom -> top
        for txt, du in (("NO SMOKING", -0.008), ("IN LAVATORY", 0.010)):
            tv = text_vf(txt, 0.0135)
            mb.add(mapped(tv, lambda u, v, w, du=du: fwf(du - v, 0.030 + u, 0.0010 + w)), M_SRED)    # rotated +90 deg (not mirrored)
        # ashtray below it: steel frame + dark flap slot
        afw = lambda a, b, c, yfw=yfw: Vector((-0.70 - a, yfw + c, FW + 0.950 + b))
        mb.add(pillow(fillet(ccw([(-0.035, -0.050), (0.035, -0.050), (0.035, 0.050), (-0.035, 0.050)]), 0.006, 2), 0.022, 0.004, afw), M_STEEL, True)
        mb.add(pillow(fillet(ccw([(-0.026, 0.012), (0.026, 0.012), (0.026, 0.034), (-0.026, 0.034)]), 0.004, 2), 0.0008, 0.0, lambda a, b, c: afw(a, b, 0.0222 + c)), M_DARK)
        # (b) square flush button below PUSH TO FLUSH (outboard wall, STA 14.70, ~0.50 above the floor)
        hp, hn = hit(TI, (-0.40, 14.700, FW + 0.505), (-1, 0, 0))
        hp2, hn2 = hit(TS, (-0.40, 14.700, FW + 0.505), (-1, 0, 0))
        if hp is None or (hp2 is not None and hp2.x > hp.x): hp, hn = hp2, hn2
        if hp is not None:
            if hn.x < 0: hn = -hn
            tz = Vector((0, 0, 1)) - hn * hn.z; tz.normalize(); ty = Vector((0, 1, 0))
            bf = lambda a, b, c, hp=hp, hn=hn, tz=tz: hp + ty * a + tz * b + hn * (0.0008 + c)
            mb.add(pillow(fillet(ccw([(-0.030, -0.030), (0.030, -0.030), (0.030, 0.030), (-0.030, 0.030)]), 0.005, 2), 0.003, 0.0008, bf), M_LAVG)
            mb.add(pillow(fillet(ccw([(-0.022, -0.022), (0.022, -0.022), (0.022, 0.022), (-0.022, 0.022)]), 0.004, 2), 0.004, 0.0012,
                          lambda a, b, c: bf(a, b, 0.003 + c)), M_LAV, True)
            R['checks']['flush_button_at'] = [round(x, 3) for x in hp]
        # (c) red pictograms on the angled waste panel: hand on the WASTE flap, no-smoking symbol on the plaque
        HC = 0.860; YW0 = 15.115
        def panel_frame(a_along):
            pA = Vector((-0.626, 0, FW + HC)); pB = Vector((-0.95, 0, FW + 1.100))
            ea = (pB - pA).normalized(); en = Vector((0, 1, 0)).cross(ea).normalized()
            if en.z < 0: en = -en
            return pA, ea, en
        pA, ea, en = panel_frame(0)
        for (aa, bb, kind) in ((0.095, YW0 + 0.125, 'hand'), (0.205, YW0 + 0.125, 'nosmoke')):
            q = pA + ea * aa + Vector((0, bb, 0)) + en * 0.10
            hp, hn = hit(TI, q, -en, 0.3)
            if hp is None: R['checks'].setdefault('panel_miss', []).append(kind); continue
            ew = Vector((0, 1, 0)); eu = hn.cross(ew).normalized()
            pf = lambda a, b, c, hp=hp, hn=hn, eu=eu, ew=ew: hp + ew * a + eu * b + hn * (0.0006 + c)
            if kind == 'hand':                                                  # simple red hand: palm + four fingers + thumb
                mb.add(pillow(fillet(ccw([(-0.010, -0.014), (0.010, -0.014), (0.010, 0.002), (-0.010, 0.002)]), 0.003, 2), 0.0003, 0.0, pf), M_SRED)
                for j in range(4):
                    xx = -0.0075 + 0.005 * j
                    mb.add(pillow(fillet(ccw([(xx - 0.0018, 0.001), (xx + 0.0018, 0.001), (xx + 0.0018, 0.014 - abs(j - 1.5) * 0.002), (xx - 0.0018, 0.014 - abs(j - 1.5) * 0.002)]), 0.0015, 2),
                                  0.0003, 0.0, pf), M_SRED)
                mb.add(pillow(fillet(ccw([(0.009, -0.008), (0.017, -0.001), (0.014, 0.002), (0.007, -0.003)]), 0.001, 1), 0.0003, 0.0, pf), M_SRED)
            else:
                mb.add(plate_hole(ellipse((0.0, 0.0), 0.016, 0.016, 28), ellipse((0.0, 0.0), 0.0128, 0.0128, 28), 0.0003, pf, n=28), M_SRED)
                mb.add(pillow(ccw([(-0.010, -0.0025), (0.009, -0.0025), (0.009, 0.0025), (-0.010, 0.0025)]), 0.0002, 0.0, pf), M_DARK)
                mb.add(pillow(ccw([(-0.0108, -0.0092), (-0.0092, -0.0108), (0.0108, 0.0092), (0.0092, 0.0108)]), 0.0003, 0.0,
                              lambda a, b, c, pf=pf: pf(a, b, 0.0002 + c)), M_SRED)
            R['checks'].setdefault('panel_hits', []).append([kind] + [round(x, 3) for x in hp])
        # (d) grey tissue box on the inboard end of the counter with a tissue tuft (photo 34)
        hp, hn = hit(TV, (-0.110, 15.285, FW + 1.20), (0, 0, -1))
        zc_ = hp.z if hp is not None else FW + HC
        mb.add(pillow(fillet(ccw([(-0.050, -0.030), (0.050, -0.030), (0.050, 0.030), (-0.050, 0.030)]), 0.006, 2), 0.075, 0.004,
                      lambda a, b, c: Vector((-0.110 + a, 15.285 + b, zc_ + c))), M_TIS, True)
        mb.add(pillow(fillet(ccw([(-0.030, -0.006), (0.030, -0.006), (0.030, 0.006), (-0.030, 0.006)]), 0.003, 2), 0.0006, 0.0,
                      lambda a, b, c: Vector((-0.110 + a, 15.285 + b, zc_ + 0.075 + c))), M_DARK)
        tuft = [Vector((-0.110 + 0.022 * math.cos(2 * math.pi * k / 10) * (0.6 + 0.4 * (k % 2)), 15.285 + 0.004 * math.sin(2 * math.pi * k / 10), zc_ + 0.074)) for k in range(10)]
        V_ = tuft + [Vector((-0.110, 15.285, zc_ + 0.105)), Vector((-0.104, 15.287, zc_ + 0.098))]
        F_ = [(k, (k + 1) % 10, 10) for k in range(10)]
        mb.add((V_, F_), M_PLAC)
        R['checks']['counter_z'] = round(zc_, 4)
        old = D.objects.get('CAB_LavDetail')
        if old: kill(old)
        ld = mb.build('CAB_LavDetail', list(LI.users_collection), sharp=40)
        ld["detail"] = ("Lavatory details (cpm4 2026-10-24, photos 33 / 34 / 35): NO SMOKING IN LAVATORY placard + ashtray on the forward wall inside, "
                        "square flush button under PUSH TO FLUSH, red pictograms on the WASTE flap and the no-smoking plaque, tissue box on the counter; ESTIMATED")
        ld["tag"] = 'cpm4'; ld["sec"] = 'lav'
        R['checks']['lavdetail_tris'] = sum(len(p.vertices) - 2 for p in ld.data.polygons)
        vl.update()
        R['checks']['lav_clash'] = overlaps([ld], [D.objects[n] for n in ("CAB_LavDoorA", "CAB_LavDoorB", "CAB_Lav_LockSlide", "CAB_Lav_LockPlate", "CAB_LavLights") if n in D.objects])
        # the folding door sweeps through the forward-wall corner: check the placard / ashtray at door frames 0..100 (action played)
        la = D.objects.get('CAB_LavDoorA'); swept = {}
        if la and la.animation_data and la.animation_data.action:
            for f_ in (0, 25, 50, 75, 100):
                scn.frame_set(f_); vl.update()
                k_ = overlaps([ld], [la, D.objects['CAB_LavDoorB']])
                if k_: swept[str(f_)] = k_
            scn.frame_set(0); vl.update()
        R['checks']['door_sweep_vs_detail'] = swept
        save_res()

    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True)
    R['out_md5'] = md5(OUT); R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]; R['ok'] = False
R['t1'] = time.strftime('%H:%M:%S'); save_res()
print('CPM4_DONE', R.get('ok'))
