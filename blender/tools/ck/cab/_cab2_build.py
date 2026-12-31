# DO328JET cabin pass c2 (the author 2026-10-24: "all of the seats have 'handles' on top which don't exist on the real plane and the overhead
# bins should be bi-fold") - BACKGROUND on the main file, saves a COPY (never the main file):
#   A. seats: the 48-vert M_SeatPlastic grab handle on top of the backrest (all verts above local z 1.06) removed from every ME_Seat* mesh
#   B. RH bin doors CAB_BinDoor_R01-08 -> bi-fold (photos 36 / 43 / 44 / 49, TMJ Fig. 11 / E&F p15: a seam ~40 % down the closed face,
#      handle pocket on the lower panel; open = upper panel up under the ceiling, lower panel folded back under it, sloping down
#      outboard into the bin mouth, outer face + handle pocket facing down to the aisle):
#        upper  CAB_BinDoor_Rnn      hinge at the ceiling (unchanged), 0 -> -100 deg about local X (as before)
#        lower  CAB_BinDoor_Rnn_Lo   child, pivot on the INNER skin at the seam, 0 -> +125 deg about local X (fold inward), the fold
#               lags the lift (smoothstep 20..100 %) so the lip swings clear of the bin floor
#      both keyframed (actions bin_rnn_<object>, frames 0-100, linear) - msfs_export takes the clip name from the action; the exporter's
#      anim_clip / anim_kind / anim_keys props are removed from the upper panel.  2 mm seam gap; the old lip latch (M_GripDark) replaced by a
#      handle pocket (frame + recess, light back / dark slot) mid lower panel.
#   C. bin dividers (inside CAB_Bin_R at the door joints): trapezoid - front edge from the floor just behind the closed door (x -0.215) up
#      to x -0.260 at the lining (photos: MAX LOAD dividers set back at the top) - room for the folded lower panel.
#   usage: blender -b <main.blend> --python _cab2_build.py -- <out_copy.blend> <result.json>
import bpy, bmesh, sys, json, math, hashlib, os, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUTB, RES = a[0], a[1]
R = {'main': bpy.data.filepath, 't0': time.strftime('%H:%M:%S')}
SCR = r"C:\dev\do328jet\blender"
try:
    if os.path.abspath(OUTB).lower() == os.path.abspath(bpy.data.filepath).lower(): raise SystemExit('refusing to overwrite the main file')
    sc = bpy.context.scene; sc.frame_set(0); vl = bpy.context.view_layer; D = bpy.data
    C4 = {}; exec(open(SCR + r"\cabin4_geom.py", encoding="utf-8").read(), C4)
    CG = {}; exec(open(SCR + r"\cabin_geom.py", encoding="utf-8").read(), CG)
    FW = CG['FLOOR_WL']; BR = C4['BIN_R']
    def comps(bm):
        bm.verts.ensure_lookup_table(); seen = set(); out = []
        for v in bm.verts:
            if v.index in seen: continue
            st = [v]; c = []; seen.add(v.index)
            while st:
                x = st.pop(); c.append(x)
                for e in x.link_edges:
                    y = e.other_vert(x)
                    if y.index not in seen: seen.add(y.index); st.append(y)
            out.append(c)
        return out
    def sstep(e0, e1, x):
        t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
    # ======================================================================================== A. seat handles
    RA = {}
    for me in [m for m in D.meshes if m.name.startswith('ME_Seat')]:
        bm = bmesh.new(); bm.from_mesh(me); kill = []
        for c in comps(bm):
            if len(c) <= 64 and min(v.co.z for v in c) > 1.06:
                mats = {me.materials[f.material_index].name for v in c for f in v.link_faces}
                if mats == {'M_SeatPlastic'}: kill += c
        if kill: bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); me.update()
        RA[me.name] = [len(kill), me.users]; bm.free()
    R['A_seat_handles_removed_verts'] = RA
    # ======================================================================================== C. dividers -> trapezoids
    ob = D.objects['CAB_Bin_R']; me = ob.data; Mi = ob.matrix_world.inverted()
    i_in = [i for i, s in enumerate(ob.material_slots) if s.material and s.material.name == 'M_CabBinInside']
    P0 = Mi @ Vector((-0.215, 0.0, FW + 1.515)); P1 = Mi @ Vector((-0.260, 0.0, FW + 1.800))
    dv = P1 - P0; nrm = Vector((dv.z, 0.0, -dv.x)).normalized()                       # toward +x (the bin mouth) - cleared
    if nrm.x < 0: nrm = -nrm
    bm = bmesh.new(); bm.from_mesh(me); ndiv = 0; cut_e = []
    nb0 = sum(1 for e in bm.edges if e.is_boundary)
    for c in comps(bm):
        fs = {f for v in c for f in v.link_faces}
        if not fs or any(f.material_index not in i_in for f in fs): continue
        es = {e for v in c for e in v.link_edges}
        r = bmesh.ops.bisect_plane(bm, geom=list(c) + list(es) + list(fs), plane_co=P0, plane_no=nrm, clear_outer=True)
        cut_e += [g for g in r['geom_cut'] if isinstance(g, bmesh.types.BMEdge)]
        ndiv += 1
    bm.verts.ensure_lookup_table()
    bnd = [e for e in cut_e if e.is_valid and e.is_boundary]
    if bnd:
        nf = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)['faces']
        for f in nf: f.material_index = i_in[0]
    bm.to_mesh(me); me.update(); bm.free()
    me.set_sharp_from_angle(angle=math.radians(30))
    R['C_dividers'] = {'cut': ndiv, 'filled_boundary_edges': len(bnd), 'boundary_edges_before': nb0}
    # ======================================================================================== B. bi-fold doors
    def catmull(P, n_per=6):
        P = [Vector(p) for p in P]; Q = [P[0] - (P[1] - P[0])] + P + [P[-1] + (P[-1] - P[-2])]; out = []
        for i in range(1, len(Q) - 2):
            p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
            for k in range(n_per):
                t = k / n_per; t2 = t * t; t3 = t2 * t
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
        out.append(P[-1]); return [(v.x, v.y) for v in out]
    def offset_curve(C, d, side=1):
        out = []
        for i, p in enumerate(C):
            a_ = Vector(C[max(i - 1, 0)]); b_ = Vector(C[min(i + 1, len(C) - 1)]); t = (b_ - a_).normalized(); n = Vector((-t.y, t.x)) * side
            out.append((p[0] + n.x * d, p[1] + n.y * d))
        return out
    FACE = catmull([(x, FW + h) for (x, h) in BR['face']], 6)            # world (x, z), hinge -> lip (outer skin)
    INNER = offset_curve(FACE, BR['t_door'], side=-1)                     # inner skin
    Hx, Hz = BR['hinge'][0], FW + BR['hinge'][1]
    def loc2(p): return Vector((0.0, p[1] - Hz, p[0] - Hx))               # world (x, z) -> door local (X=STA, Y=up, Z=BL)
    KS = 12                                                               # seam = control point 2 (h 1.655) = catmull sample 12
    S_out = loc2(FACE[KS]); S_in = loc2(INNER[KS])
    T = (loc2(FACE[KS + 1]) - loc2(FACE[KS - 1])).normalized()            # down the face
    GAP = 0.0015                                                          # 3 mm seam gap
    # polyline of the outer face in local (Y, Z) with arc length - handle pocket placement
    FL = [loc2(p) for p in FACE]; ARC = [0.0]
    for i in range(1, len(FL)): ARC.append(ARC[-1] + (FL[i] - FL[i - 1]).length)
    s_seam = ARC[KS]
    def on_face(u):
        """point + unit tangent (down) + outward normal on the outer face at arc length u (local, X = 0)"""
        for i in range(1, len(FL)):
            if ARC[i] >= u or i == len(FL) - 1:
                t = (u - ARC[i - 1]) / max(1e-9, ARC[i] - ARC[i - 1]); p = FL[i - 1].lerp(FL[i], t)
                tg = (FL[i] - FL[i - 1]).normalized(); nout = Vector((0.0, -tg.z, tg.y))
                if nout.z < 0: nout = -nout                                       # outward = toward +BL (the aisle) / down
                return p, tg, nout
    def u_samples(u0, u1):
        return [u0] + [s for s in ARC if u0 < s < u1] + [u1]
    PK = dict(c=s_seam + 0.130, hw_o=0.043, hh_o=0.048, hw_i=0.033, hh_i=0.038, top=0.0020, skirt=-0.0010, floor=0.0006, split=0.45)
    m_bin = D.materials['M_CabBin']; m_dark = D.materials['M_GripDark']; m_in = D.materials['M_CabBinInside']
    m_grv = D.materials.get('M_CabGroove') or m_dark                     # seam faces dark -> the seam reads as a line (photos 36 / 49)
    RB = {}; doors = []
    for k in range(1, BR['n_doors'] + 1):
        up = D.objects['CAB_BinDoor_R%02d' % k]; W0 = up.matrix_world.copy()
        me0 = up.data; L = max(v.co.x for v in me0.vertices)
        # -- old latch out
        bm = bmesh.new(); bm.from_mesh(me0)
        gi = [i for i, mm in enumerate(me0.materials) if mm and mm.name == 'M_GripDark']
        dead = [f for f in bm.faces if f.material_index in gi]
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        loose = [v for v in bm.verts if not v.link_faces]
        if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
        # -- split at the seam
        bu = bm.copy(); bl = bm.copy(); bm.free()
        ru = bmesh.ops.bisect_plane(bu, geom=list(bu.verts) + list(bu.edges) + list(bu.faces), plane_co=S_out - T * GAP, plane_no=T, clear_outer=True)
        rl = bmesh.ops.bisect_plane(bl, geom=list(bl.verts) + list(bl.edges) + list(bl.faces), plane_co=S_out + T * GAP, plane_no=T, clear_inner=True)
        for b_, r_ in ((bu, ru), (bl, rl)):
            e_ = [g for g in r_['geom_cut'] if isinstance(g, bmesh.types.BMEdge) and g.is_valid and g.is_boundary]
            if e_:
                for f in bmesh.ops.holes_fill(b_, edges=e_, sides=0)['faces']: f.material_index = 3 if b_ is bl else 2
        # lower panel: local frame origin on the inner skin at the seam
        for v in bl.verts: v.co -= S_in
        # -- handle pocket (lower panel, outer face), bent to the face
        def P3(X, u, off):
            p, tg, n = on_face(u); q = p + n * off; return Vector((X, q.y, q.z)) - S_in
        Xc = 0.5 * L
        vcache = {}
        def V(X, u, off):
            key = (round(X, 6), round(u, 6), round(off, 6))
            if key not in vcache: vcache[key] = bl.verts.new(P3(X, u, off))
            return vcache[key]
        def quad(a_, b_, c_, d_, want, mi):
            f = bl.faces.new((a_, b_, c_, d_)); f.material_index = mi; f.normal_update()
            if f.normal.dot(want) < 0: f.normal_flip()
            return f
        def patch(X0, X1, u0, u1, off, mi):                                 # surface patch following the face
            us = u_samples(u0, u1)
            for ua, ub in zip(us[:-1], us[1:]):
                _, _, n = on_face(0.5 * (ua + ub))
                quad(V(X0, ua, off), V(X1, ua, off), V(X1, ub, off), V(X0, ub, off), Vector((0, n.y, n.z)), mi)
        def wall_u(X0, X1, u, o0, o1, want_sign, mi):                       # wall across the face at arc u (normal +/- tangent)
            _, tg, _ = on_face(u)
            quad(V(X0, u, o0), V(X1, u, o0), V(X1, u, o1), V(X0, u, o1), Vector((0, tg.y, tg.z)) * want_sign, mi)
        def wall_x(X, u0, u1, o0, o1, want_sign, mi):                       # wall along the face at X (normal +/- X)
            us = u_samples(u0, u1)
            for ua, ub in zip(us[:-1], us[1:]):
                quad(V(X, ua, o0), V(X, ub, o0), V(X, ub, o1), V(X, ua, o1), Vector((want_sign, 0, 0)), mi)
        uo0, uo1 = PK['c'] - PK['hh_o'], PK['c'] + PK['hh_o']; ui0, ui1 = PK['c'] - PK['hh_i'], PK['c'] + PK['hh_i']
        xo0, xo1 = Xc - PK['hw_o'], Xc + PK['hw_o']; xi0, xi1 = Xc - PK['hw_i'], Xc + PK['hw_i']
        tp, sk, fl = PK['top'], PK['skirt'], PK['floor']
        patch(xo0, xo1, uo0, ui0, tp, 0); patch(xo0, xo1, ui1, uo1, tp, 0)                  # frame top: upper / lower bands
        patch(xo0, xi0, ui0, ui1, tp, 0); patch(xi1, xo1, ui0, ui1, tp, 0)                  # frame top: side bands
        wall_u(xo0, xo1, uo0, sk, tp, -1, 0); wall_u(xo0, xo1, uo1, sk, tp, 1, 0)            # outer skirt
        wall_x(xo0, uo0, uo1, sk, tp, -1, 0); wall_x(xo1, uo0, uo1, sk, tp, 1, 0)
        wall_u(xi0, xi1, ui0, fl, tp, 1, 0); wall_u(xi0, xi1, ui1, fl, tp, -1, 0)            # inner walls (face the recess)
        wall_x(xi0, ui0, ui1, fl, tp, 1, 0); wall_x(xi1, ui0, ui1, fl, tp, -1, 0)
        us_ = ui0 + PK['split'] * (ui1 - ui0)
        bl.normal_update()
        if len(bl.faces) == 0: raise RuntimeError('empty lower panel')
        mats_l = [m_bin, m_dark, m_in, m_grv]
        # recess floor: dark (upper part, the finger recess going up under the panel), light back (lower part)
        patch(xi0, xi1, ui0, us_, fl, 1); patch(xi0, xi1, us_, ui1, fl, 2)
        bmesh.ops.remove_doubles(bl, verts=list(bl.verts), dist=1e-6)
        # -- meshes
        meU = D.meshes.new('CAB_BinDoor_R%02d' % k); bu.to_mesh(meU); bu.free()
        for mm in list(me0.materials) + [m_grv]: meU.materials.append(mm)
        meL = D.meshes.new('CAB_BinDoor_R%02d_Lo' % k); bl.to_mesh(meL); bl.free()
        for mm in mats_l: meL.materials.append(mm)
        for m_ in (meU, meL):
            for p in m_.polygons: p.use_smooth = True
            m_.set_sharp_from_angle(angle=math.radians(30)); m_.update()
        old = up.data; up.data = meU
        if old.users == 0: D.meshes.remove(old)
        meU.name = 'CAB_BinDoor_R%02d' % k
        lo = D.objects.new('CAB_BinDoor_R%02d_Lo' % k, meL)
        for c in up.users_collection: c.objects.link(lo)
        # -- transforms: base orientation in delta_rotation, the clip rotates rotation_euler.x about local X
        Rb = W0.to_3x3(); e0 = Rb.to_euler('XYZ')
        up.rotation_mode = 'XYZ'; up.delta_rotation_euler = e0; up.rotation_euler = (0.0, 0.0, 0.0); up.location = W0.translation
        lo.rotation_mode = 'XYZ'
        lo.parent = up; lo.matrix_parent_inverse = W0.inverted()
        lo.location = W0 @ S_in; lo.delta_rotation_euler = e0; lo.rotation_euler = (0.0, 0.0, 0.0)
        vl.update()
        err = (up.matrix_world - W0).to_3x3().to_euler()
        for kk in ('anim_clip', 'anim_kind', 'anim_keys'):
            if kk in up.keys(): del up[kk]
        clip = 'bin_r%02d' % k
        for o_, nm in ((up, 'upper'), (lo, 'lower')):
            o_['tag'] = up.get('tag', 'cabin4'); o_['sec'] = up.get('sec', 'overhead'); o_['msfs_node'] = 1; o_['anim'] = clip; o_['anim_seconds'] = 1.2
        up['detail'] = ("RH overhead bin door %d UPPER panel (c2 bi-fold): hinge at the ceiling (local X = STA), clip %s 0 closed -> 100 open "
                        "= -100 deg about local X; lower panel CAB_BinDoor_R%02d_Lo rides on it" % (k, clip, k))
        lo['detail'] = ("RH overhead bin door %d LOWER panel (c2 bi-fold): pivot on the inner skin at the seam (h 1.655), clip %s 0 -> 100 = "
                        "0 -> +125 deg about local X (fold inward, smoothstep 20..100 %%), handle pocket mid panel" % (k, clip))
        # -- keys
        for o_ in (up, lo):
            o_.animation_data_create(); act = D.actions.new('%s_%s' % (clip, o_.name)); o_.animation_data.action = act
        for f in range(0, 101, 2):
            t = f / 100.0
            up.rotation_euler = (math.radians(-100.0 * t), 0.0, 0.0); lo.rotation_euler = (math.radians(125.0 * sstep(0.2, 1.0, t)), 0.0, 0.0)
            up.keyframe_insert('rotation_euler', index=0, frame=f); lo.keyframe_insert('rotation_euler', index=0, frame=f)
        for o_ in (up, lo):
            o_.rotation_euler = (0.0, 0.0, 0.0)
            ad = o_.animation_data; fcs = []
            try: fcs = list(ad.action.fcurves)
            except Exception: pass
            if not fcs:
                try:
                    for lay in ad.action.layers:
                        for st in lay.strips:
                            cb = st.channelbag(ad.action_slot); fcs += list(cb.fcurves)
                except Exception: pass
            for fc in fcs:
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        doors += [up, lo]
        RB[k] = {'L': round(L, 4), 'nf_up': len(meU.polygons), 'nf_lo': len(meL.polygons), 'rest_err': [round(x, 6) for x in err]}
    sc.frame_set(0); vl.update()
    R['B_doors'] = RB
    R['B_seam_local'] = {'S_out': [round(x, 4) for x in S_out], 'S_in': [round(x, 4) for x in S_in], 'T': [round(x, 4) for x in T], 'pocket_arc_from_seam': PK['c'] - s_seam, 'gap_mm': 2000 * GAP}
    # ======================================================================================== checks (frames 0..100)
    dg = bpy.context.evaluated_depsgraph_get()
    def bvh(o):
        M = o.matrix_world; me_ = o.data
        return BVHTree.FromPolygons([M @ v.co for v in me_.vertices], [tuple(p.vertices) for p in me_.polygons])
    fixed_names = ['CAB_Bin_R', 'CAB_Liner', 'CAB_Bin_L', 'CAB_PSU', 'CAB_PartitionFwd', 'CAB_Ceiling', 'CAB_CeilDetail', 'CAB_LightStrips']
    fixed = [D.objects[n] for n in fixed_names if n in D.objects]
    R['check_fixed'] = [o.name for o in fixed]
    FB = {o.name: bvh(o) for o in fixed}
    CK = {}
    for f in (0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100):
        sc.frame_set(f); vl.update()
        DB = {o.name: bvh(o) for o in doors}
        hits = {}
        for o in doors:
            for n, b in FB.items():
                c = len(DB[o.name].overlap(b))
                if c: hits['%s|%s' % (o.name, n)] = c
        for i, o in enumerate(doors):                      # neighbours (different doors) only
            for o2 in doors[i + 1:]:
                if o2.name[:15] == o.name[:15]: continue
                c = len(DB[o.name].overlap(DB[o2.name]))
                if c: hits['%s|%s' % (o.name, o2.name)] = c
        lo3 = D.objects['CAB_BinDoor_R03_Lo']; up3 = D.objects['CAB_BinDoor_R03']
        zl = [lo3.matrix_world @ v.co for v in lo3.data.vertices]; zu = [up3.matrix_world @ v.co for v in up3.data.vertices]
        CK[f] = {'hits': hits, 'lo_z': [round(min(v.z for v in zl), 3), round(max(v.z for v in zl), 3)],
                 'lo_x': [round(min(v.x for v in zl), 3), round(max(v.x for v in zl), 3)], 'up_zmax': round(max(v.z for v in zu), 3),
                 'all_x_max': round(max(v.x for v in zl + zu), 3)}
    sc.frame_set(0); vl.update()
    R['checks'] = CK
    # seats: nothing left above the old handle
    R['seat_top_z'] = {m.name: round(max(v.co.z for v in m.vertices), 4) for m in D.meshes if m.name.startswith('ME_Seat')}
    bpy.ops.wm.save_as_mainfile(filepath=OUTB, copy=True, compress=False)
    R['saved'] = OUTB; R['md5'] = hashlib.md5(open(OUTB, 'rb').read()).hexdigest(); R['ok'] = True; R['t1'] = time.strftime('%H:%M:%S')
    json.dump(R, open(RES, 'w'), indent=1)
    print('CAB2_BUILD_DONE')
except Exception:
    import traceback; R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]; json.dump(R, open(RES, 'w'), indent=1); raise
