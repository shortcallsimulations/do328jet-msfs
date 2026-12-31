# DO328JET v0.90d review patch (batch D, 2026-10-20).  Edits in place; ARGS {'do': [...]}.  Review build: run through
# tools/ck/gearpb/_gp_rend2.py (never saves).  Sections:
#   floor2   'there should be no further steps after the first step into the cockpit ... No part of the nose gear box should be visible'
#            (photos: 'highest quality but missing parts', N821MW - flat carpet from the seats to the pedals, pedestal straight down to
#            the floor, dark navy wall behind the pedals): CKPT_NLGHump aft of STA 2.855 removed (its forward toe slope stays, now behind
#            the new navy toe board CKPT_FootwellFwd at STA 2.857 between the footwell walls); NLG bay roof / fittings / plumbing aft of
#            STA 2.78-2.86 brought down under the floor slab (roof 2.102 -> 2.012, compressed above WL 1.85); pedestal + trim bottoms
#            2.088 -> 2.046 (they stood on the hump)
#   endpiece 'The turn coordinator should be locked into the center of the PFD. It can't move only the window frame geometry in that
#            area can move': gs8 end piece CKPT_GSCloseout_L/R inboard end BL 0.462 -> ~0.4895 (smooth, fading out by BL 0.60), so from
#            the seat its edge meets the turn coordinator's outboard edge (0.492)
#   dzus2    'could we get the cutouts for the dzus fasteners modeled into the reversionary panel' + 'They are for sure on the same rail
#            as the CDU': SELECT / BLANK_C studs on the CDU rail (BL +-66.0), each in an edge notch like the AV-850A (semicircle R 5.9
#            at the face, chamfer to R 5.5, walls through the plate, dark rail plate at -1.2 mm), audio stud copied in flush
#   pedals   'Let's nail the rudder geometry on this pass as well' - N821MW photo through its solved camera: pads +120 mm (tops WL ~2.415),
#            pairs 3.3 cm closer (|BL| 0.312 / 0.649), housing between them narrowed and raised to the pad tops (WL 2.40)
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = globals().get('ARGS', {}) or {}
DO = set(A_.get('do', ['floor2', 'endpiece', 'dzus2', 'pedals']))
R_ = {'do': sorted(DO)}
D = bpy.data
NP = Vector((0, 0.58, 0.81)).normalized(); EX = Vector((1, 0, 0)); EY = NP.cross(EX)
if EY.z < 0: EY = -EY
def own(o):
    if o.data.users > 1: o.data = o.data.copy()
    return o.data
def sstep(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)
def islands_mat(o, mat):
    me = o.data; mi = {i for i, m in enumerate(me.materials) if m and m.name == mat}
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set(); out = []
    for f in bm.faces:
        if f.material_index not in mi or f.index in seen: continue
        st = [f]; seen.add(f.index); isl = []
        while st:
            g = st.pop(); isl.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.material_index in mi: seen.add(h.index); st.append(h)
        out.append(isl)
    bm.free(); return out
def isl_c(o, ix):
    me = o.data; mw = o.matrix_world; P = [mw @ me.vertices[v].co for f in ix for v in me.polygons[f].vertices]; return sum(P, Vector()) / len(P)
def panel_h0(o, mat='M_PedUnit'):
    me = o.data; mw = o.matrix_world; N3 = mw.to_3x3().inverted().transposed()
    best = max((p for p in me.polygons if me.materials[p.material_index] and me.materials[p.material_index].name == mat
                and (N3 @ p.normal).normalized().dot(NP) > 0.99), key=lambda p: p.area)
    return (mw @ best.center).dot(NP)
# ---------------------------------------------------------------------------------------------------------------------------- floor2
if 'floor2' in DO:
    G = A_.get('floor2', {}); r = {}
    ZA, ZT0, ZT1, Y0, Y1 = G.get('za', 1.85), G.get('zt0', 2.102), G.get('zt1', 2.012), G.get('y0', 2.78), G.get('y1', 2.86)
    k = (ZT1 - ZA) / (ZT0 - ZA)
    for nm in ('NLG_Bay', 'NLG_BayFittings', 'NLG_BayPlumbing'):
        o = D.objects[nm]; me = own(o); mw = o.matrix_world; mi = mw.inverted(); n = 0
        for v in me.vertices:
            p = mw @ v.co; w = sstep((p.y - Y0) / (Y1 - Y0))
            if w <= 0 or p.z <= ZA: continue
            zn = ZA + (p.z - ZA) * k; v.co = mi @ Vector((p.x, p.y, p.z + w * (zn - p.z))); n += 1
        me.update(); r[nm] = n
    h = D.objects['CKPT_NLGHump']; me = own(h); mw = h.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [f for f in bm.faces if min((mw @ v.co).y for v in f.verts) >= 2.855]
    r['hump_faces_removed'] = len(kill); bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(me); bm.free(); me.update()
    for nm in ('CKPT_Pedestal', 'CKPT_PedestalTrim'):
        o = D.objects[nm]; me = own(o); mw = o.matrix_world; mi = mw.inverted(); n = 0
        for v in me.vertices:
            p = mw @ v.co
            if p.z < 2.095: v.co = mi @ Vector((p.x, p.y, 2.046)); n += 1
        me.update(); r[nm + '_bottom_verts'] = n
    # toe board between the footwell walls, navy (photos: dark wall behind the pedals)
    XW, YA_, YB_, ZB_, ZTOP = G.get('xw', 0.80), 2.852, 2.862, 2.035, G.get('ztop', 2.62)
    V = [(-XW, YA_, ZB_), (XW, YA_, ZB_), (XW, YB_, ZB_), (-XW, YB_, ZB_), (-XW, YA_, ZTOP), (XW, YA_, ZTOP), (XW, YB_, ZTOP), (-XW, YB_, ZTOP)]
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    tm = D.meshes.new('CKPT_FootwellFwd'); tm.from_pydata(V, [], F); tm.update(); tm.materials.append(D.materials['M_CkPanel'])
    to = D.objects.new('CKPT_FootwellFwd', tm); D.objects['CKPT_NLGHump'].users_collection[0].objects.link(to)
    to['detail'] = 'Toe board / forward footwell wall (v0.90d): navy panel behind the rudder pedals between the footwell walls (photos N821MW, highest quality); hides the NLG bay hump under the panel'
    for kk in ('reg_dz', 'cr_dz'):
        if kk in D.objects['CKPT_Floor']: to[kk] = D.objects['CKPT_Floor'][kk]
    r['toe_board'] = [XW, YA_, YB_, ZB_, ZTOP]
    # the cockpit floor slab forward of the toe board ran through the NLG bay hump (gear-up tyres touched it): cut away
    fo = D.objects['CKPT_Floor']; me = own(fo); mw = fo.matrix_world; mi = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(me)
    pco = mi @ Vector((0, YA_ + 0.004, 0)); pno = (mi.to_3x3() @ Vector((0, 1, 0))).normalized()
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-6, plane_co=pco, plane_no=pno, clear_inner=True)
    bm.to_mesh(me); bm.free(); me.update()
    P = [mw @ v.co for v in me.vertices]; r['floor_sta_min'] = round(min(p.y for p in P), 4)
    R_['floor2'] = r
# ---------------------------------------------------------------------------------------------------------------------------- endpiece
if 'endpiece' in DO:
    G = A_.get('endpiece', {}); X0, X1, XT = G.get('x0', 0.462), G.get('x1', 0.60), G.get('xt', 0.4895); r = {}
    eye = Vector((0.466, 4.150, 3.163))
    for s, sx in (('L', 1.0), ('R', -1.0)):
        o = D.objects['CKPT_GSCloseout_' + s]; me = own(o); mw = o.matrix_world; mi = mw.inverted()
        P = [mw @ v.co for v in me.vertices]; xmin = min(sx * p.x for p in P); dl = XT - xmin; n = 0
        for v, p in zip(me.vertices, P):
            a = sx * p.x
            if a >= X1: continue
            w = 1.0 if a <= X0 else sstep((X1 - a) / (X1 - X0))
            v.co = mi @ Vector((p.x + sx * dl * w, p.y, p.z)); n += 1
        me.update()
        P = [mw @ v.co for v in me.vertices]
        def proj(q): t = (3.153 - eye.y) / (q.y - eye.y); return eye.x + (q.x * sx - eye.x) * t, eye.z + (q.z - eye.z) * t   # mirrored seat eye
        band = [proj(q)[0] for q in P if 2.814 < proj(q)[1] < 2.836]
        r[s] = dict(moved=n, xmin_was=round(xmin, 4), shift_mm=round(dl * 1000, 1), new_xmin=round(min(sx * p.x for p in P), 4),
                    seat_view_edge_at_slip=round(min(band), 4) if band else None)
    R_['endpiece'] = r
# ---------------------------------------------------------------------------------------------------------------------------- dzus2
if 'dzus2' in DO:
    G = A_.get('dzus2', {}); RAIL = G.get('rail', 0.0660); r = {}
    au = D.objects['CKPT_PED_AUDIO_L']; am = au.data; aw = au.matrix_world; H0a = panel_h0(au); an = [m.name if m else '' for m in am.materials]
    c0 = EX * 0.2143 + EY * (-1.1337); c0 = c0 + NP * (H0a - c0.dot(NP))
    # refine the audio stud centre: mean of its M_PedSlot verts within 6 mm
    Q = [aw @ am.vertices[v].co for p in am.polygons if an[p.material_index] == 'M_PedSlot' for v in p.vertices]
    Q = [q for q in Q if ((q - c0) - NP * (q - c0).dot(NP)).length < 0.006]; cq = sum(Q, Vector()) / len(Q); c0 = cq + NP * (H0a - cq.dot(NP))
    SV = []; SF = []; SM = []; vm = {}
    for p in am.polygons:
        if an[p.material_index] not in ('M_PedSlot', 'M_PedKnob'): continue
        d = aw @ p.center - c0
        if (d - NP * d.dot(NP)).length > 0.0051 or d.dot(NP) < -0.003: continue
        idx = []
        for v in p.vertices:
            if v not in vm: vm[v] = len(SV); SV.append(aw @ am.vertices[v].co - c0)
            idx.append(vm[v])
        SF.append(idx); SM.append(an[p.material_index])
    r['stud'] = dict(faces=len(SF), top_mm=round(max(q.dot(NP) for q in SV) * 1000, 3), bottom_mm=round(min(q.dot(NP) for q in SV) * 1000, 3))
    LEV = [(0.0012, 0.0059), (0.0, 0.0059), (-0.00015, 0.00565), (-0.0006, 0.0055), (-0.0065, 0.0055)]   # (h, R) of the notch cutter
    for nm in ('CKPT_PED_SELECT', 'CKPT_PED_BLANK_C'):
        o = D.objects[nm]; me = own(o); mw = o.matrix_world; mi = mw.inverted(); H0t = panel_h0(o)
        names = [m.name if m else '' for m in me.materials]
        # 1) batch C's surface studs out (their collar centres give the rows)
        COLL = [isl_c(o, ix) for ix in islands_mat(o, 'M_PedSlot') if len(ix) > 40]
        bad = {i for i, n in enumerate(names) if n in ('M_PedSlot', 'M_PedKnob', 'M_PedScreen')}
        old = [mw @ me.polygons[i].center for i in range(len(me.polygons)) if me.polygons[i].material_index in bad]
        vs_old = sorted({round(q.dot(EY), 3) for q in old})
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(me); bm.free(); me.update()
        # stud rows: the v of batch C's stud collars (M_PedSlot islands of > 40 faces)
        rows = sorted({round(c.dot(EY), 4) for c in COLL})
        P = [mw @ v.co for v in me.vertices]; edge = max(abs(p.x) for p in P)
        centres = [(sg, EX * (sg * RAIL) + EY * vv + NP * H0t) for vv in rows for sg in (1, -1)]
        # 2) notch cutters (one mesh), boolean difference, applied through the evaluated mesh (no operators)
        CV = []; CF = []
        for sg, c in centres:
            L = edge - RAIL + 0.004
            ring_pts = []
            for k_ in range(17):
                t = math.pi / 2 + math.pi * k_ / 16; ring_pts.append((math.cos(t), math.sin(t)))
            base = len(CV); nr = None
            for h_, R in LEV:
                pts = [(R * a, R * b) for a, b in ring_pts] + [(L, -R), (L, R)]
                nr = len(pts)
                for du_, dv_ in pts: CV.append(tuple(c + EX * (sg * du_) + EY * dv_ + NP * h_))
            nl = len(LEV)
            for li in range(nl - 1):
                for j in range(nr):
                    a0 = base + li * nr + j; a1 = base + li * nr + (j + 1) % nr; b0 = a0 + nr; b1 = a1 + nr
                    CF.append((a0, a1, b1, b0) if sg > 0 else (a0, b0, b1, a1))
            top = [base + j for j in range(nr)]; bot = [base + (nl - 1) * nr + j for j in range(nr)]
            CF.append(tuple(reversed(top)) if sg > 0 else tuple(top)); CF.append(tuple(bot) if sg > 0 else tuple(reversed(bot)))
        cm = D.meshes.new('_CUT_dzus'); cm.from_pydata(CV, [], CF); cm.update(); cm.materials.append(D.materials['M_PedUnit'])
        bmc = bmesh.new(); bmc.from_mesh(cm); bmesh.ops.recalc_face_normals(bmc, faces=bmc.faces); bmc.to_mesh(cm); bmc.free()
        co = D.objects.new('_CUT_dzus', cm); bpy.context.scene.collection.objects.link(co)
        md = o.modifiers.new('dzus_notch', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co
        try: md.use_hole_tolerant = True
        except Exception: pass
        try: md.material_mode = 'TRANSFER'
        except Exception: pass
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg)
        nmesh = D.meshes.new_from_object(oe, preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.remove(md); oldme = o.data; nmesh.name = oldme.name; oldme.name = oldme.name + '_pre_v090d'; o.data = nmesh
        if oldme.users == 0: D.meshes.remove(oldme)
        # the boolean re-triangulates the plate faces: keep them flat (custom corner normals = face normals for the plate material)
        me = o.data; ui = {i for i, m in enumerate(me.materials) if m and m.name == 'M_PedUnit'}
        cn = [tuple(c.vector) for c in me.corner_normals]
        for poly in me.polygons:
            if poly.material_index in ui:
                poly.use_smooth = False
                for li in poly.loop_indices: cn[li] = tuple(poly.normal)
        me.normals_split_custom_set(cn); me.update()
        D.objects.remove(co); D.meshes.remove(cm)
        me = o.data; mw = o.matrix_world; mi = mw.inverted(); names = [m.name if m else '' for m in me.materials]
        for m in set(SM) | {'M_PedScreen'}:
            if m not in names: me.materials.append(D.materials[m]); names.append(m)
        # 3) rail plate (dark) + the audio stud, flush, in each notch
        bm = bmesh.new(); bm.from_mesh(me); added = 0
        for sg, c in centres:
            q = []
            for du_, dv_ in ((-0.0057, -0.0057), (edge - RAIL - 0.0002, -0.0057), (edge - RAIL - 0.0002, 0.0057), (-0.0057, 0.0057)):
                q.append(bm.verts.new(mi @ (c + EX * (sg * du_) + EY * dv_ + NP * (-0.0012))))
            f = bm.faces.new(q if sg < 0 else list(reversed(q))); f.material_index = names.index('M_PedScreen'); added += 1
            vs = [bm.verts.new(mi @ (c + p)) for p in SV]
            for idx, m in zip(SF, SM):
                try:
                    f = bm.faces.new([vs[i] for i in idx]); f.material_index = names.index(m); f.smooth = False; added += 1
                except ValueError: pass
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
        r[nm] = dict(rows_v_mm=[round(x * 1000, 1) for x in rows], rail_mm=RAIL * 1000, edge_mm=round(edge * 1000, 2), faces=len(me.polygons), added=added, h0=round(H0t, 5))
    R_['dzus2'] = r
# ---------------------------------------------------------------------------------------------------------------------------- pedals
if 'pedals' in DO:
    # 'Let's nail the rudder geometry on this pass' - N821MW (= 'full cockpit and yoke shape', camera lg1900 + the 0.048 registration):
    # pads at STA ~2.95-3.0 with their tops at WL ~2.39-2.44 (ours 2.295, lowered with the floor in v0.90c), pad centres |BL| ~0.31 / ~0.65
    # (ours 0.276 / 0.676 - the pair centred on the column as before, 3.3 cm closer together), navy housing between the pads as tall as the
    # pads.  Pads + arm stubs +DZ, housing narrowed to the new pad spacing and raised (slot band with the stubs, top to HTOP), outboard
    # floor channel follows its pad, inboard channel stays (it covers the NLG actuator's gear-up spot) and gets a cover plate there.
    G = A_.get('pedals', {}); DZ, XIN, XOUT, HTOP = G.get('dz', 0.12), G.get('x_in', 0.312), G.get('x_out', 0.649), G.get('housing_top', 2.40)
    r = {}
    def wbb(o):
        P = [o.matrix_world @ v.co for v in o.data.vertices]; return P
    for s_, sx in (('L', 1.0), ('R', -1.0)):
        rr = {}; dxs = {}
        for n, xt in ((1, XOUT), (2, XIN)):
            arm = D.objects['CKPT_PedalArm_%s%d' % (s_, n)]; pad = D.objects['CKPT_Pedal_%s%d' % (s_, n)]
            P = wbb(pad); pc = (min(p.x for p in P) + max(p.x for p in P)) / 2; dx = sx * xt - pc; dxs[n] = dx
            arm.matrix_world = Matrix.Translation(Vector((dx, 0, DZ))) @ arm.matrix_world
            rr['pad%d_x' % n] = [round(pc, 4), round(sx * xt, 4)]
        bpy.context.view_layer.update()
        ch = D.objects['CKPT_PedalChannel_%s1' % s_]; ch.matrix_world = Matrix.Translation(Vector((dxs[1], 0, 0))) @ ch.matrix_world
        # housing: x between the pads (same 8.5 mm gaps as before), raised in two bands
        hb = D.objects['CKPT_PedalBox_%s' % s_]; me = own(hb); mw = hb.matrix_world; mi = mw.inverted()
        P = [mw @ v.co for v in me.vertices]; a0 = min(sx * p.x for p in P); a1 = max(sx * p.x for p in P); top0 = max(p.z for p in P)
        p2 = wbb(D.objects['CKPT_Pedal_%s2' % s_]); p1 = wbb(D.objects['CKPT_Pedal_%s1' % s_])
        in_edge = max(sx * p.x for p in p2); out_edge = min(sx * p.x for p in p1)
        b0, b1 = in_edge + 0.0085, out_edge - 0.0085
        sock = [mw @ me.vertices[v].co for f in me.polygons if me.materials[f.material_index].name == 'M_PedalSocket' for v in f.vertices]
        zs1 = max(q.z for q in sock) if sock else 2.15
        extra = HTOP - (top0 + DZ)
        for v, p in zip(me.vertices, P):
            a = sx * p.x; an = b0 + (a - a0) * (b1 - b0) / (a1 - a0)
            z = p.z + DZ * sstep((p.z - 2.06) / 0.02) + extra * sstep((p.z - (zs1 + 0.006)) / 0.02)
            v.co = mi @ Vector((sx * an, p.y, z))
        me.update()
        for nm in ('CKPT_PedalCrank_%s' % s_, 'CKPT_PedalPlacard_%s' % s_):
            o = D.objects.get(nm)
            if not o: continue
            q = o.matrix_world.translation; a = sx * q.x; an = b0 + (a - a0) * (b1 - b0) / (a1 - a0)
            o.matrix_world = Matrix.Translation(Vector((sx * an - q.x, 0, 0))) @ o.matrix_world
        # cover plate over the inboard channel where the NLG actuator lies with the gear up (L side; R mirrored for symmetry)
        c2 = D.objects['CKPT_PedalChannel_%s2' % s_]; Q = wbb(c2)
        x0, x1 = min(q.x for q in Q), max(q.x for q in Q); ztop = max(q.z for q in Q)
        Vc = [(x0, 2.925, ztop - 0.002), (x1, 2.925, ztop - 0.002), (x1, 3.078, ztop - 0.002), (x0, 3.078, ztop - 0.002),
              (x0, 2.925, ztop + 0.0005), (x1, 2.925, ztop + 0.0005), (x1, 3.078, ztop + 0.0005), (x0, 3.078, ztop + 0.0005)]
        Fc = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        cm = D.meshes.new('CKPT_PedalCover_%s' % s_); cm.from_pydata(Vc, [], Fc); cm.update(); cm.materials.append(D.materials['M_PedalTread'])
        co = D.objects.new('CKPT_PedalCover_%s' % s_, cm); c2.users_collection[0].objects.link(co)
        for kk in ('reg_dz', 'cr_dz'):
            if kk in c2: co[kk] = c2[kk]
        co['detail'] = 'Cover plate on the inboard pedal floor channel over STA 2.925-3.078 (v0.90d): the NLG actuator lies just under the floor there with the gear up'
        P = [mw @ v.co for v in me.vertices]
        rr.update(housing_x=[round(a0, 4), round(a1, 4), '->', round(b0, 4), round(b1, 4)], housing_top=[round(top0, 4), round(max(p.z for p in P), 4)], slot_top=round(zs1, 4),
                  pad_top=round(max(q.z for q in wbb(D.objects['CKPT_Pedal_%s1' % s_])), 4), pad_bottom=round(min(q.z for q in wbb(D.objects['CKPT_Pedal_%s1' % s_])), 4))
        r[s_] = rr
    R_['pedals'] = r
# ---------------------------------------------------------------------------------------------------------------------------- checks
if A_.get('check', True):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); hits = {}
    skip = ('CKPT_Seat', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_YK', 'CKPT_EFB', 'CKPT_Observer', 'CKPT_CrewSeat', 'CKPT_Pilot', 'CKPT_HandMic', 'CKPT_Mic')
    for eye in ((0.466, 4.15, 3.163), (0.40, 4.25, 2.90), (0.25, 4.10, 2.80), (-0.466, 4.15, 3.163), (-0.25, 4.10, 2.80)):
        E = Vector(eye)
        for xi in range(-14, 15):
            for y in (2.6, 2.75, 2.88, 2.95, 3.05, 3.2, 3.4, 3.6, 3.8):
                for z in (2.05, 2.10, 2.18, 2.30):
                    d = (Vector((xi * 0.055, y, z)) - E).normalized(); p = E.copy(); nm = None
                    for _ in range(12):
                        ok, loc, nor, idx, ob, mx = sc.ray_cast(dg, p, d)
                        if not ok: break
                        if ob.name.startswith(skip) or ob.name.endswith('_Click') or ob.hide_render: p = loc + d * 1e-4; continue
                        nm = ob.name; break
                    if nm and (nm.startswith(('NLG', 'FUS_')) or 'NLGHump' in nm): hits.setdefault(nm, []).append([eye, round(xi * 0.055, 3), y, z])
    R_['visible_from_seats'] = {k: (len(v), v[:6]) for k, v in hits.items()}
if A_.get('check_gear', True):
    # gear UP (98 deg, strut extended): clearance from every gear vertex straight up to the bay structure, and gear vertices above
    # the cockpit floor slab bottom (WL 2.023) aft of the toe board; then back to the file's default pose (down, static)
    g = {'__name__': '__nlg__'}; pth = r"C:\dev\do328jet\blender\nlg_pose.py"; exec(compile(open(pth, encoding='utf-8').read(), pth, 'exec'), g)
    g['nlg_pose'](98.0, 0.0, 0.0); dg = bpy.context.evaluated_depsgraph_get()
    Ps = []; Fs = []
    for nm in ('NLG_Bay', 'NLG_BayFittings', 'NLG_BayPlumbing', 'CKPT_Floor'):
        o = D.objects[nm]; oe = o.evaluated_get(dg); m = oe.to_mesh(); b = len(Ps)
        Ps += [o.matrix_world @ v.co for v in m.vertices]; Fs += [[b + i for i in p.vertices] for p in m.polygons]; oe.to_mesh_clear()
    BV = BVHTree.FromPolygons(Ps, Fs, all_triangles=False)
    mins = []; above = {}
    for o in D.objects:
        if 'nlg_part' not in o.keys() or o.type != 'MESH': continue
        oe = o.evaluated_get(dg); m = oe.to_mesh(); mw = o.matrix_world
        for vi, v in enumerate(m.vertices):
            if vi % 3: continue
            q = mw @ v.co
            if q.z < 1.80 or abs(q.x) > 0.36: continue
            hh = BV.ray_cast(q + Vector((0, 0, 1e-5)), Vector((0, 0, 1)), 0.3)
            if hh[0] is not None: mins.append((round(hh[3] * 1000, 1), o.name, [round(c, 4) for c in q]))
            if q.z > 2.023 and q.y > 2.862: above[o.name] = max(above.get(o.name, 0), round(q.z, 4))
        oe.to_mesh_clear()
    mins.sort()
    R_['gear_up'] = dict(min_clear_mm=mins[:8], above_floor_slab_aft_of_toe_board=above)
    g['nlg_pose'](98.0, 0.0, 0.0) if A_.get('leave_gear_up') else g['nlg_pose'](0.0, 1.0, 0.0)
R_['ok'] = True
RESULT = R_
