# DO328JET - cockpit outboard corners v2 (2026-10-16, the author on v1 vs the UHQ photo: "Go ahead and build with those corrections"): as v1
# plus ONE smooth soffit - the shelf's top line runs to the bead's underside (V76 k_dy = k_dz = 0; the light lip block under the bead is
# collapsed onto the bead by fix_corner_v2.py) and the lip is re-cast onto that shelf.  v1 notes:  Builds CKR_GSEar_<L|R> in the collection CKREV_Corner as a replacement for CKPT_GSEar_<L|R> (glare_v76.py):
#   * same light-grey shelf under each glareshield end (gs76.py geometry, same skin clamp), but split along the photo's light LIP;
#   * the lip = a light rounded rail on the shelf where the LH close-up photo (TMP_PhotoCam, 4c4b28ea) sees it: photo lip pixels
#     back-projected onto the shelf (it runs nearly level at WL ~2.76 from the tongue tip outboard-aft to |BL| LIP_U1, rounded end);
#     the frontal photo agrees within ~1 cm;
#   * below the lip the shelf is NAVY inboard of the line wing corner -> lip at |BL| NAVY_U (both photos: the panel wing's navy runs up
#     to the lip there), light grey outboard (the shaded lining under the lip);
#   * no cap bar on the wing top edge (v7.6 read the photo's pale strip as a cap bar on the drooping wing top - it is the lip); a navy
#     strip closes the wing top edge to the shelf instead;
#   * black trim tube along the diagonal, the face bottom and round the tongue tip as v7.6.
# exec() with optional REMOVE=True (delete the review objects).  World frame (the panel group is registered in the file).
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
LIP_U1 = globals().get('LIP_U1', 0.738); LIP_U0 = globals().get('LIP_U0', 0.597); NAVY_U = globals().get('NAVY_U', 0.700); LIP_R = 0.0055; LIP_UP = 0.0008; LIP_DZ = globals().get('LIP_DZ', 0.0)
COLL = 'CKREV_Corner'
R = {}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for s in ('L', 'R'): kill('CKR_GSEar_'+s)
if globals().get('REMOVE'):
    c = bpy.data.collections.get(COLL)
    if c and not c.objects: bpy.data.collections.remove(c)
    result = {'removed': True}
else:
    KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
    MPG = {}; exec(open(SCR+r"\mainpanel_geom.py", encoding="utf-8").read(), MPG)
    GL = dict(MPG['GLARE']); V7 = GL['v7']; V76 = dict(GL['v76']); RDZ = V7['reg_dz']
    V76.update(globals().get('V76_OVR', {'k_dy': 0.0, 'k_dz': 0.0})); GL['v76'] = V76
    dg = bpy.context.evaluated_depsgraph_get()
    def bvh(name, mats=None):
        o = bpy.data.objects[name]; oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
        F = [tuple(p.vertices) for p in me.polygons if mats is None or me.materials[p.material_index].name in mats]
        T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], F); oe.to_mesh_clear(); return T
    SKB = bvh('FUS_Body')
    def skin_in(x, y):
        h = SKB.ray_cast(Vector((x, y, 2.40)), Vector((0.0, 0.0, 1.0)), 1.0); return h[0].z if h[0] is not None else None
    N = {'G76': dict(GLARE=GL, V7=V7, V76=V76, WING=MPG['WING'], SHOULDER=MPG['PANEL_SHOULDER'], P0=tuple(KG['PANEL_P0']),
                     TILT=KG['PANEL_TILT'], skin=skin_in)}
    exec(open(SCR+r"\gs76.py", encoding="utf-8").read(), N)
    UT, UE, UW = N['UT'], N['UE'], N['UW']; R['UW'] = round(UW, 4)
    # ---- the lip: LH close-up photo (TMP_PhotoCam) lip-centre pixels -> rays -> the existing LH shelf
    X_ = Vector((-0.9995871782302856, -0.024877330288290977, -0.014373740181326866)); Y_ = Vector((-0.01179805863648653, -0.10075069218873978, 0.9948417544364929))
    Z_ = Vector((-0.026197168976068497, 0.9946005940437317, 0.10041559487581253)); RC = Matrix([X_, -Y_, -Z_]); CC = Vector((0.5562140345573425, 3.9499382972717285, 2.839988946914673))
    FW, FH = 1206, 2622; FF = 28.030181884765625/36.0*2622; FCX = 0.03826291486620903*2622; FCY = -0.026394322514533997*2622
    LIP_PX = [(180, 1298.0), (200, 1295.5), (250, 1293.0), (300, 1289.0), (350, 1279.5), (400, 1272.5), (450, 1262.5), (500, 1257.0), (550, 1247.5), (600, 1237.0), (650, 1215.5)]
    SH_OLD = bvh('CKPT_GSEar_L', {'M_CkLiner'})
    _V = []; _F = []; _nu, _nt = 90, 40
    for i in range(_nt+1):
        t = i/_nt
        for j in range(_nu+1):
            u = N['u_in'](t)+(N['u_out'](t)-N['u_in'](t))*j/_nu; y, z = N['shelf_c'](u, t, 1.0); _V.append(Vector((u, y, z)))
    for i in range(_nt):
        for j in range(_nu):
            a = i*(_nu+1)+j; _F.append((a, a+1, a+_nu+2, a+_nu+1))
    SH = BVHTree.FromPolygons(_V, _F)
    lip = []
    for px, py in LIP_PX:
        d = (RC.transposed() @ Vector(((px-(FW/2+FCX))/FF, (py-(FH/2+FCY))/FF, 1.0))).normalized()
        loc, nrm, fi, dist = SH.ray_cast(CC, d, 2.0)
        if loc is None: continue
        u = abs(loc.x); t = N['shelf_t_at_y'](u, loc.y); lip.append((u, t, tuple(round(v, 4) for v in loc)))
    lip.sort()
    R['lip_hits'] = lip
    LU = [a for a, b, c in lip]; LT = [b for a, b, c in lip]
    # smooth t over u (3-point), monotone cubic, held flat beyond the samples
    LT = [LT[0]]+[(LT[i-1]+2*LT[i]+LT[i+1])/4 for i in range(1, len(LT)-1)]+[LT[-1]]
    tlip_f = N['pchip'](LU, LT)
    def t_lip(u):
        a = min(max(abs(u), LU[0]), LU[-1]); return max(0.12, min(0.92, tlip_f(a)))
    NT_LO, NT_HI, NQ_N, NQ_G = 8, 8, 30, 30
    def u_b(t):                                  # navy | grey boundary across the lower shelf: wing corner (t=0) -> NAVY_U at the lip
        s = 0.0 if t <= 0 else min(1.0, t/t_lip(NAVY_U)); return UW+(NAVY_U-UW)*s
    EYE = {1.0: Vector((0.436, 3.94, 3.08)), -1.0: Vector((-0.436, 3.94, 3.08))}
    def P(sg, u, t):
        y, z = N['shelf_c'](u, t, sg); return Vector((sg*u, y, z))
    def riser(sg, u, k):
        """k = 0: wing top edge on the face (foot, skin-clamped); 1: cap corner; 2: riser top (= shelf t 0)"""
        if k == 2: return P(sg, u, 0.0)
        R_ = N['rows'](u, sg, 12)
        if k == 1: return Vector((sg*u, R_[0][1], R_[0][2]))
        f = N['foot_c'](u, sg); return Vector((sg*u, f[0], f[1]))
    class MB:
        def __init__(s): s.V = []; s.F = []; s.M = []
        def add(s, V, F, mats):
            o = len(s.V); s.V += [tuple(v) for v in V]; s.F += [tuple(i+o for i in f) for f in F]; s.M += (mats if isinstance(mats, list) else [mats]*len(F))
        def build(s, name, coll, sharp=40):
            me = bpy.data.meshes.new(name); me.from_pydata(s.V, [], s.F)
            names = []
            for m in s.M:
                if m not in names: names.append(m)
            for m in names: me.materials.append(bpy.data.materials[m])
            for p, m in zip(me.polygons, s.M): p.material_index = names.index(m); p.use_smooth = True
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
            for e in bm.edges:
                if len(e.link_faces) == 2 and (e.calc_face_angle(0.0) > math.radians(sharp) or e.link_faces[0].material_index != e.link_faces[1].material_index):
                    e.smooth = False
            bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(name, me); coll.objects.link(ob); return ob
    def orient(V, F, sg):
        k = len(F)//2; v0, v1, v2 = (Vector(V[j]) for j in F[k][:3]); n = (v1-v0).cross(v2-v0); c = (v0+v1+v2)/3
        return F if n.dot(EYE[sg]-c) > 0 else [tuple(reversed(f)) for f in F]
    def grid(rows):
        V = [p for r in rows for p in r]; m = len(rows[0]); F = []
        for i in range(len(rows)-1):
            for j in range(m-1):
                a = i*m+j; F.append((a, a+1, a+m+1, a+m))
        return V, F
    def tube(path, radii, ns=10, cap0=False, cap1=True):
        V = []; F = []; frames = []
        for k, p in enumerate(path):
            t_ = (path[min(k+1, len(path)-1)]-path[max(k-1, 0)]).normalized(); a_ = t_.cross(Vector((0, 0, 1)))
            if a_.length < 1e-6: a_ = t_.cross(Vector((0, 1, 0)))
            a_.normalize(); b_ = t_.cross(a_); frames.append((t_, a_, b_))
            for m_ in range(ns):
                ang = 2*math.pi*m_/ns; V.append(tuple(p+a_*radii[k]*math.cos(ang)+b_*radii[k]*math.sin(ang)))
        for k in range(len(path)-1):
            for m_ in range(ns):
                a_, b_ = k*ns+m_, k*ns+(m_+1) % ns; F.append((a_, b_, b_+ns, a_+ns))
        if cap1:                                  # rounded end: 3 shrinking rings + a pole
            t_, a_, b_ = frames[-1]; r0 = radii[-1]; base = len(V)
            for q, (sc, off) in enumerate(((0.85, 0.55), (0.55, 0.85), (0.2, 0.99))):
                for m_ in range(ns):
                    ang = 2*math.pi*m_/ns; V.append(tuple(path[-1]+t_*r0*off+a_*r0*sc*math.cos(ang)+b_*r0*sc*math.sin(ang)))
            prev = (len(path)-1)*ns
            for q in range(3):
                cur = base+q*ns
                for m_ in range(ns): F.append((prev+m_, prev+(m_+1) % ns, cur+(m_+1) % ns, cur+m_))
                prev = cur
            pole = len(V); V.append(tuple(path[-1]+t_*r0)); F += [(prev+m_, prev+(m_+1) % ns, pole) for m_ in range(ns)]
        if cap0:
            c0 = len(V); V.append(tuple(path[0])); F += [(c0, (m_+1) % ns, m_) for m_ in range(ns)]
        return V, F
    C = bpy.data.collections.get(COLL) or bpy.data.collections.new(COLL)
    if C.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(C)
    NAVY, GREY, TRIM = 'M_CkPanel', 'M_CkLiner', 'M_GS_Top'
    for sg, tag in ((1.0, 'L'), (-1.0, 'R')):
        em = MB()
        # -- lower shelf, navy part: columns u_in(t) .. u_b(t); rows: foot, cap corner, riser top, then t = s * t_lip(u)
        def lower_rows(ua_f, ub_f, nq):
            rows = []
            for k in range(3):
                row = []
                for j in range(nq+1):
                    u = ua_f(0.0)+(ub_f(0.0)-ua_f(0.0))*j/nq; row.append(riser(sg, u, k))
                rows.append(row)
            for i in range(1, NT_LO+1):
                s = i/NT_LO; row = []
                for j in range(nq+1):
                    u = ua_f(0.0)+(ub_f(0.0)-ua_f(0.0))*j/nq
                    for _ in range(3):
                        t = s*t_lip(u); u = ua_f(t)+(ub_f(t)-ua_f(t))*j/nq
                    row.append(P(sg, u, s*t_lip(u)))
                rows.append(row)
            return rows
        V, F = grid(lower_rows(N['u_in'], u_b, NQ_N)); em.add(V, orient(V, F, sg), NAVY)
        # -- lower shelf, grey part outboard of the boundary (no foot / riser rows: t >= 0 only)
        rows = []
        for i in range(0, NT_LO+1):
            s = i/NT_LO; row = []
            for j in range(NQ_G+1):
                u = u_b(0.0)+(N['u_out'](0.0)-u_b(0.0))*j/NQ_G
                for _ in range(3):
                    t = s*t_lip(u); u = u_b(t)+(N['u_out'](t)-u_b(t))*j/NQ_G
                row.append(P(sg, u, s*t_lip(u)))
            rows.append(row)
        V, F = grid(rows); em.add(V, orient(V, F, sg), GREY)
        # -- upper shelf (grey): t = t_lip(u) .. 1 across u_in(t) .. u_out(t)
        rows = []
        for i in range(0, NT_HI+1):
            s = i/NT_HI; row = []
            for j in range(NQ_N+NQ_G+1):
                u = N['u_in'](1.0)+(N['u_out'](1.0)-N['u_in'](1.0))*j/(NQ_N+NQ_G)
                for _ in range(3):
                    t = t_lip(u)+(1.0-t_lip(u))*s; u = N['u_in'](t)+(N['u_out'](t)-N['u_in'](t))*j/(NQ_N+NQ_G)
                row.append(P(sg, u, t_lip(u)+(1.0-t_lip(u))*s))
            rows.append(row)
        V, F = grid(rows); em.add(V, orient(V, F, sg), GREY)
        # -- the lip rail: on the shelf at t_lip(u) (+ LIP_DZ), from the tongue (inboard, radius ramps in) to LIP_U1 (rounded end)
        u0 = LIP_U0; us = [u0+(LIP_U1-u0)*k/80 for k in range(81)]
        # v1b: a molded edge, not a rod - flat elliptical section in the shelf's frame (LIP_A across the shelf, LIP_B out of it,
        # centred LIP_UP off the surface), ramped in at the tongue, closed with shrinking rings at the outboard end
        LIP_A, LIP_B, NS = 0.0065, 0.0030, 12
        sec = []
        for k, u in enumerate(us):
            t = t_lip(u); p = P(sg, u, t); pu = P(sg, u+0.002, t)-P(sg, u-0.002, t); pt = P(sg, u, t+0.01)-P(sg, u, t-0.01)
            n = pu.cross(pt).normalized()
            if n.dot(EYE[sg]-p) < 0: n = -n
            w = pt.normalized(); w = (w-n*w.dot(n)).normalized()
            s = min(1.0, (u-u0)/0.015+0.15)
            if u > LIP_U1-0.006: s *= math.sqrt(max(0.0, 1.0-((u-(LIP_U1-0.006))/0.0065)**2))+1e-3
            c = p+n*LIP_UP+Vector((0, 0, LIP_DZ))
            sec.append([c+w*LIP_A*s*math.cos(2*math.pi*m/NS)+n*LIP_B*s*math.sin(2*math.pi*m/NS) for m in range(NS)])
        V = [q for r_ in sec for q in r_]; F = []
        for k in range(len(sec)-1):
            for m in range(NS):
                a_, b_ = k*NS+m, k*NS+(m+1) % NS; F.append((a_, b_, b_+NS, a_+NS))
        c0 = len(V); V.append(sum(sec[0], Vector())/NS); F += [(c0, (m+1) % NS, m) for m in range(NS)]
        c1 = len(V); V.append(sum(sec[-1], Vector())/NS); F += [(c1, (len(sec)-1)*NS+m, (len(sec)-1)*NS+(m+1) % NS) for m in range(NS)]
        mid = len(sec)//2; cen = sum(sec[mid], Vector())/NS
        v0, v1, v2 = (Vector(V[j]) for j in F[mid*NS][:3]); nn = (v1-v0).cross(v2-v0)
        if nn.dot((v0+v1+v2)/3-cen) < 0: F = [tuple(reversed(f)) for f in F]
        em.add(V, F, GREY)
        # -- black trim tube as v7.6 (diagonal on the shelf's cabin side, face bottom, round the tongue tip) - world frame
        tp = []
        for k in range(9):
            t = k/8; u = N['u_in'](t); y, z = N['shelf_c'](u, t, sg); tp.append(Vector((sg*u, y+0.0021, z-0.0021)))
        a = V76['diag'][1]; ua0 = UT-V76['tip_a']
        while a < ua0-1e-9:
            a = min(a+0.008, ua0); y, z = N['face_bot'](a); tp.append(Vector((sg*a, y+0.0022, z-0.0022)))
        E = []
        for k in range(13):
            a = ua0+(UT-ua0)*k/12; y, z = N['face_bot'](a); E.append((a, y, z))
        for k in range(1, 13):
            pa, pz = E[k-1][0], E[k-1][2]; na, nz = E[min(k+1, 12)][0], E[min(k+1, 12)][2]; tu, tz = na-pa, nz-pz
            L_ = math.hypot(tu, tz) or 1.0; nu, nz_ = tz/L_, -tu/L_
            a, y, z = E[k]; tp.append(Vector((sg*(a+0.0022*nu), y+0.0022, z+0.0022*nz_)))
        # resample + Chaikin as v7.6
        Ls = [0.0]
        for a_, b_ in zip(tp[:-1], tp[1:]): Ls.append(Ls[-1]+(b_-a_).length)
        n_ = max(2, int(Ls[-1]/0.004)+1); Q = []
        for k in range(n_):
            s_ = Ls[-1]*k/(n_-1); j = max(i for i in range(len(Ls)-1) if Ls[i] <= s_+1e-12) if s_ < Ls[-1] else len(Ls)-2
            Q.append(tp[j].lerp(tp[j+1], (s_-Ls[j])/max(1e-9, Ls[j+1]-Ls[j])))
        for _ in range(3):
            Rr = [Q[0]]
            for a_, b_ in zip(Q[:-1], Q[1:]): Rr += [a_.lerp(b_, 0.25), a_.lerp(b_, 0.75)]
            Rr.append(Q[-1]); Q = Rr
        V, F = tube(Q, [V76.get('trim_r', 0.0035)]*len(Q), 8, cap0=True, cap1=False)
        v0, v1, v2 = (Vector(V[j]) for j in F[3][:3]); nn = (v1-v0).cross(v2-v0)
        if nn.dot((v0+v1+v2)/3-Q[0]) < 0: F = [tuple(reversed(f)) for f in F]
        em.add(V, F, TRIM)
        ob = em.build('CKR_GSEar_'+tag, C, sharp=40)
        ob['detail'] = ("Glareshield %s end corner v1 (review, 2026-10-16): v7.6 shelf split along the photo lip (light rail, |BL| to %.3f), "
                        "navy below the lip inboard of |BL| %.3f, no cap bar" % ('LH' if sg > 0 else 'RH', LIP_U1, NAVY_U))
        R[tag] = dict(v=len(ob.data.vertices), f=len(ob.data.polygons))
    # check against the existing shelf: max distance of the new upper/lower shelf vertices from CKPT_GSEar_L's shelf
    o = bpy.data.objects['CKR_GSEar_L']; d = []
    for p in o.data.polygons:
        if o.data.materials[p.material_index].name in (NAVY, GREY):
            c = o.matrix_world @ p.center; h = SH.find_nearest(c, 0.05); d.append(h[3] if h[0] is not None else 0.05)
    d.sort(); R['dist_to_old_shelf_mm'] = [round(d[len(d)//2]*1000, 2), round(d[int(len(d)*0.95)]*1000, 2), round(d[-1]*1000, 2)]
    result = R
CORNER = result
