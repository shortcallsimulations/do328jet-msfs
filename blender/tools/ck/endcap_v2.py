# DO328JET - glareshield END PIECES v2 (2026-10-16, the author on v1: "keep working on the glareshield").  As endcap_v1.py (read its notes)
# plus the navy face / bead the photos show near the tongue: the blue front photo (navy aircraft; its camera sits at bead height, so the
# bead's WL is robust) has the navy reaching ~1.5-2.5 cm lower than v0.75 between the shelf diagonal and the tip, its black bead running
# nearly level (WL ~2.815-2.826) from the diagonal out to a rounded tip at |BL| ~0.645, then up to the windshield base.  v2:
#   * BEAD_PX (blue photo, navy | light boundary under the bead, 2x pixels of the 1206 x 824 solve) -> blue camera rays -> the shelf ->
#     t_bead(u); the end piece's faces above t_band(u) (= t_bead rising to the crest round the tip at U_TIP) are navy M_CkGlare
#   * the black trim tube follows the photo bead: the shelf diagonal from the foot up to the first bead sample, the bead line out to the
#     tip, round the tip to the crest (replaces the v7.6 path up the diagonal / along the face bottom / round the tongue)
#   * pocket starts outboard of the tip (POCKET_IN default UT + 0.038)
# Builds (review collection CKREV_EndCap, world frame - the panel group is registered in the file):
#   CKR_GSEarLo_<s> = corner_v2's lower shelf (navy under the lip inboard of NAVY_U, grey outboard) + the black trim tube; no upper
#                     shelf / lip rail (the end piece replaces them)
#   CKR_GSEnd_<s>   = the end piece, a CLOSED solid over corner_v2's upper shelf (t = t_lip(u) .. 1, u = u_in(t) .. u_out(t)):
#                     front = shelf + OUT along the cabin-side normal (OUT_B at the lip, ramped in at the tongue like the old lip rail,
#                     OUT_T at the crest) - POCKET_D in the pocket; back = shelf - BACK (kept SKIN_MIN inside the skin); bottom = a
#                     rounded lip roll standing OUT_B proud of the lower shelf; caps at both ends.  Outward normals (closed manifold).
# Apply with apply_endcap_v1.py.  exec() with optional REMOVE=True and the parameters below.  Result in ENDCAP.
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
G_ = globals()
LIP_U1 = G_.get('LIP_U1', 0.738); LIP_U0 = G_.get('LIP_U0', 0.597); NAVY_U = G_.get('NAVY_U', 0.700)
OUT_B = G_.get('OUT_B', 0.0060); OUT_T = G_.get('OUT_T', 0.0005); BACK = G_.get('BACK', 0.010); SKIN_MIN = G_.get('SKIN_MIN', 0.002)
POCKET_D = G_.get('POCKET_D', 0.004); POCKET_W = G_.get('POCKET_W', 0.012); POCKET_B = G_.get('POCKET_B', (0.16, 0.30, 0.78, 0.90))
POCKET_IN = G_.get('POCKET_IN', 0.038); POCKET_OUT = G_.get('POCKET_OUT', 0.014); LIP_RW = G_.get('LIP_RW', 0.004)
NJ = G_.get('NJ', 110); NI = G_.get('NI', 40); NK = G_.get('NK', 8)
U_TIP = G_.get('U_TIP', 0.645); TIP_W = G_.get('TIP_W', 0.010); BEAD_R = G_.get('BEAD_R', 0.0045); BEAD_MODE = G_.get('BEAD_MODE', 'photo')
BEAD_PX = G_.get('BEAD_PX', [(500, 643), (520, 650), (540, 651), (560, 650), (580, 650), (600, 652), (620, 653), (640, 655), (660, 657), (680, 659), (700, 662)])
COLL = 'CKREV_EndCap'
R = {}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for s in ('L', 'R'): kill('CKR_GSEarLo_'+s); kill('CKR_GSEnd_'+s)
if G_.get('REMOVE'):
    c = bpy.data.collections.get(COLL)
    if c and not c.objects: bpy.data.collections.remove(c)
    result = {'removed': True}
else:
    KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
    MPG = {}; exec(open(SCR+r"\mainpanel_geom.py", encoding="utf-8").read(), MPG)
    GL = dict(MPG['GLARE']); V7 = GL['v7']; V76 = dict(GL['v76'])
    V76.update(G_.get('V76_OVR', {'k_dy': 0.0, 'k_dz': 0.0})); GL['v76'] = V76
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
    UT, UE, UW = N['UT'], N['UE'], N['UW']; R['UT_UE_UW'] = [round(UT, 4), round(UE, 4), round(UW, 4)]
    # ---- the lip line (as corner_v2): LH close-up photo (TMP_PhotoCam) lip-centre pixels -> rays -> the shelf
    X_ = Vector((-0.9995871782302856, -0.024877330288290977, -0.014373740181326866)); Y_ = Vector((-0.01179805863648653, -0.10075069218873978, 0.9948417544364929))
    Z_ = Vector((-0.026197168976068497, 0.9946005940437317, 0.10041559487581253)); RC = Matrix([X_, -Y_, -Z_]); CC = Vector((0.5562140345573425, 3.9499382972717285, 2.839988946914673))
    FW, FH = 1206, 2622; FF = 28.030181884765625/36.0*2622; FCX = 0.03826291486620903*2622; FCY = -0.026394322514533997*2622
    LIP_PX = [(180, 1298.0), (200, 1295.5), (250, 1293.0), (300, 1289.0), (350, 1279.5), (400, 1272.5), (450, 1262.5), (500, 1257.0), (550, 1247.5), (600, 1237.0), (650, 1215.5)]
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
    lip.sort(); R['lip_hits'] = len(lip)
    LU = [a for a, b, c in lip]; LT = [b for a, b, c in lip]
    LT = [LT[0]]+[(LT[i-1]+2*LT[i]+LT[i+1])/4 for i in range(1, len(LT)-1)]+[LT[-1]]
    tlip_f = N['pchip'](LU, LT)
    def t_lip(u):
        a = min(max(abs(u), LU[0]), LU[-1]); return max(0.12, min(0.92, tlip_f(a)))
    # ---- the bead: blue front photo (cam_blue_11: 1206 x 824, f 908.85, cx 42.04, cy 100.44; BEAD_PX are 2x) -> rays -> the shelf
    BR = Matrix(((-0.999973775325988, 0.007226510576315791, 0.00047561032479093504), (0.0010105527433386498, 0.20426297856722977, -0.9789155297419673),
                 (-0.007171293010579226, -0.9788893773719959, -0.2042649246072917)))
    BC = Vector((-0.025226720361460887, 4.942953627241635, 2.8236812844449335)); BF = 908.850888792683; BPX = 603+42.04425696062472; BPY = 412+100.44428689891319
    bead = []
    for px, py in BEAD_PX:
        d = (BR.transposed() @ Vector(((px/2-BPX)/BF, (py/2-BPY)/BF, 1.0))).normalized()
        loc, nrm, fi, dist = SH.ray_cast(BC, d, 6.0)
        if loc is None: continue
        u = abs(loc.x); t = N['shelf_t_at_y'](u, loc.y); bead.append((u, t))
    bead.sort(); R['bead'] = [(round(a, 4), round(b, 3)) for a, b in bead]
    BU = [a for a, b in bead]; BT = [b for a, b in bead]
    tbead_f = N['pchip'](BU, BT)
    def t_band(u):
        """navy above this t: the photo bead, rising round the tip to the crest at U_TIP; >= 1 outboard of the tip"""
        if u >= U_TIP: return 1.0
        a = min(max(u, BU[0]), BU[-1]); tb = min(0.98, tbead_f(a)); u0 = U_TIP-TIP_W
        if u <= u0: return tb
        tb0 = min(0.98, tbead_f(min(max(u0, BU[0]), BU[-1]))); q = (u-u0)/TIP_W
        return tb0+(1.0-tb0)*(1.0-math.sqrt(max(0.0, 1.0-q*q)))
    NT_LO, NQ_N, NQ_G = 8, 30, 30
    def u_b(t):
        s = 0.0 if t <= 0 else min(1.0, t/t_lip(NAVY_U)); return UW+(NAVY_U-UW)*s
    EYE = {1.0: Vector((0.436, 3.94, 3.08)), -1.0: Vector((-0.436, 3.94, 3.08))}
    CAB = {1.0: Vector((0.40, 3.90, 2.62)), -1.0: Vector((-0.40, 3.90, 2.62))}       # low / aft: always on the soffit's cabin side
    def P(sg, u, t):
        y, z = N['shelf_c'](u, t, sg); return Vector((sg*u, y, z))
    def riser(sg, u, k):
        if k == 2: return P(sg, u, 0.0)
        R_ = N['rows'](u, sg, 12)
        if k == 1: return Vector((sg*u, R_[0][1], R_[0][2]))
        f = N['foot_c'](u, sg); return Vector((sg*u, f[0], f[1]))
    class MB:
        def __init__(s): s.V = []; s.F = []; s.M = []
        def add(s, V, F, mats):
            o = len(s.V); s.V += [tuple(v) for v in V]; s.F += [tuple(i+o for i in f) for f in F]; s.M += (mats if isinstance(mats, list) else [mats]*len(F))
        def build(s, name, coll, sharp=40, recalc=False):
            me = bpy.data.meshes.new(name); me.from_pydata(s.V, [], s.F)
            names = []
            for m in s.M:
                if m not in names: names.append(m)
            for m in names: me.materials.append(bpy.data.materials[m])
            for p, m in zip(me.polygons, s.M): p.material_index = names.index(m); p.use_smooth = True
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
            if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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
        if cap1:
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
    def ss(a, b, x):
        if b <= a: return 1.0 if x >= b else 0.0
        q = max(0.0, min(1.0, (x-a)/(b-a))); return q*q*(3.0-2.0*q)
    C = bpy.data.collections.get(COLL) or bpy.data.collections.new(COLL)
    if C.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(C)
    NAVY, GREY, TRIM = 'M_CkPanel', 'M_CkLiner', 'M_GS_Top'
    NAVYG = 'M_CkGlare'
    for sg, tag in ((1.0, 'L'), (-1.0, 'R')):
        def frame(u, t):
            p = P(sg, u, t); pu = P(sg, u+0.002, t)-P(sg, u-0.002, t); pt = P(sg, u, min(1.0, t+0.01))-P(sg, u, max(0.0, t-0.01))
            n = pu.cross(pt).normalized()
            if n.dot(CAB[sg]-p) < 0: n = -n
            w = -pt.normalized(); w = (w-n*w.dot(n)).normalized()              # downhill (towards the lip / foot) in the surface
            return p, n, w
        def colpts(j, b):
            """(u, t) of column j at face fraction b (0 = lip, 1 = crest): columns follow u_in(t) .. u_out(t) like the shelf rows"""
            u = N['u_in'](1.0)+(N['u_out'](1.0)-N['u_in'](1.0))*j/NJ
            for _ in range(4):
                t = t_lip(u)+(1.0-t_lip(u))*b; u = N['u_in'](t)+(N['u_out'](t)-N['u_in'](t))*j/NJ
            return u, t_lip(u)+(1.0-t_lip(u))*b
        def out_of(u, b):
            ob_ = OUT_B*ss(LIP_U0-0.005, LIP_U0+0.020, u)
            return OUT_T+(ob_-OUT_T)*(1.0-b)**1.5, ob_
        def pocket(u, t, b):
            ua0 = UT+POCKET_IN; ua1 = N['u_out'](t)-POCKET_OUT
            if ua1-ua0 < 2*POCKET_W: return 0.0
            su = ss(ua0, ua0+POCKET_W, u)*(1.0-ss(ua1-POCKET_W, ua1, u)); sb = ss(POCKET_B[0], POCKET_B[1], b)*(1.0-ss(POCKET_B[2], POCKET_B[3], b))
            return POCKET_D*su*sb
        def front_off(u, t):
            """front surface offset along the cabin normal at shelf (u, t): end piece above the lip, 0 on the lower shelf"""
            tl = t_lip(u)
            if t < tl: return 0.0
            b = (t-tl)/max(1e-6, 1.0-tl); return out_of(u, b)[0]-pocket(u, t, b)
        def back_pt(p, n):
            q = p-n*BACK; sz = skin_in(q.x, q.y)
            if sz is not None and q.z > sz-SKIN_MIN: q = Vector((q.x, q.y, sz-SKIN_MIN))
            return q
        # ================= the end piece (closed solid), navy above the photo bead near the tongue
        rings = []; nclamp = 0
        for j in range(NJ+1):
            fr = []; bk = []
            for i in range(NI, -1, -1):                                          # crest -> lip
                b = i/NI; u, t = colpts(j, b); p, n, w = frame(u, t); o_, _ = out_of(u, b)
                fr.append(p+n*(o_-pocket(u, t, b))); q = back_pt(p, n); bk.append(q)
                if (q-(p-n*BACK)).length > 1e-6: nclamp += 1
            u, t = colpts(j, 0.0); p, n, w = frame(u, t); o_, ob_ = out_of(u, 0.0)
            cf = p+n*o_; cb = bk[-1]; mid = (cf+cb)/2; h = (cf-cb).length/2; ax = (cf-cb).normalized() if h > 1e-6 else n
            roll = [mid+ax*h*math.cos(math.pi*k/NK)+w*LIP_RW*max(0.25, ob_/OUT_B if OUT_B else 1.0)*math.sin(math.pi*k/NK) for k in range(1, NK)]
            rings.append(fr+roll+list(reversed(bk)))
        L = len(rings[0]); V = [p for r_ in rings for p in r_]; F = []; FM = []; nnavy = 0
        for j in range(NJ):
            for k in range(L):
                a_, b_ = j*L+k, j*L+(k+1) % L; F.append((a_, b_, b_+L, a_+L)); m = GREY
                if k < NI:                                                       # front face between rows k (crest side) and k+1
                    bc = 1.0-(k+0.5)/NI; uc, tc = colpts(j+0.5, bc)
                    if uc < U_TIP and tc > t_band(uc): m = NAVYG; nnavy += 1
                FM.append(m)
        for j, rev in ((0, False), (NJ, True)):                                # end caps: front/back quads + a fan round the lip roll
            base = j*L
            cap = []
            for i in range(NI):
                cap.append((base+i, base+i+1, base+L-2-i, base+L-1-i))
            ci = len(V); V.append(sum((V[base+k] for k in range(NI, NI+NK+1)), Vector())/(NK+1))
            for k in range(NI, NI+NK):
                cap.append((base+k, base+k+1, ci))
            cap.append((base+NI+NK, base+NI, ci))                           # closes the fan against the last front/back quad
            F += [tuple(reversed(f)) for f in cap] if rev else cap
            FM += [NAVYG if (j == 0 and i < NI and colpts(0, 1.0-(i+0.5)/NI)[1] > t_band(colpts(0, 1.0-(i+0.5)/NI)[0])) else GREY for i in range(NI)]+[GREY]*(NK+1)
        em = MB(); em.add(V, F, FM)
        ob = em.build('CKR_GSEnd_'+tag, C, sharp=35, recalc=True)
        me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
        nm = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
        k_ = (NJ//2)*L+NI//2; fc = me.polygons[k_]; c = fc.center
        flip = fc.normal.dot(CAB[sg]-c) < 0
        if flip:
            for p_ in me.polygons: p_.flip()
            me.update()
        ob['detail'] = ("Glareshield %s END PIECE v2 (2026-10-16, UHQ / blue front / LH close-up photos): one moulded solid outboard of the "
                        "navy tongue - face on the v7.6 shelf from the photo lip (t_lip) to the crest under the windshield-base ledge, %.0f mm proud "
                        "at the lip (rounded lip roll, ramped in at the tongue), %.0f mm recessed pocket outboard of the tip, back %.0f mm behind "
                        "the shelf inside the skin; NAVY (glareshield face) above the blue-photo bead line out to the tip at |BL| %.3f, light grey "
                        "below / outboard; closed - no backfaces or see-through.  ESTIMATED depths."
                        % ('LH' if sg > 0 else 'RH', OUT_B*1000, POCKET_D*1000, BACK*1000, U_TIP))
        R['end_'+tag] = dict(v=len(me.vertices), f=len(me.polygons), nonmanifold=nm, flipped=flip, back_clamped=nclamp, navy_faces=nnavy)
        # ================= lower shelf (corner_v2 unchanged) + the black bead along the photo line
        em = MB()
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
        # bead path in (u, t): the shelf diagonal from the foot up to the first photo sample, the photo bead out to the tip, round the
        # tip to the crest; centre = surface + cabin normal * (front offset + 0.55 R)
        UT_ = []
        if BEAD_MODE == 'diag':                                              # v2b: only the shelf diagonal (foot -> t 1); the bead along
            for k in range(17):                                              # the glareshield wedge's bottom edge is glare_wedge_v1.py's
                t = k/16; UT_.append((N['u_in'](t), t))
        else:
            t0 = BT[0]
            for k in range(13):
                t = t0*k/12; UT_.append((N['u_in'](t), t))
            ua, ub_ = BU[0], U_TIP-TIP_W
            for k in range(1, 41):
                u = ua+(ub_-ua)*k/40; UT_.append((u, t_band(u)))
            for k in range(1, 13):
                u = ub_+TIP_W*k/12; UT_.append((u, min(1.0, t_band(u))))
        tp = []
        for u, t in UT_:
            p, n, w = frame(u, t); tp.append(p+n*(front_off(u, t)+0.55*BEAD_R))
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
        V, F = tube(Q, [BEAD_R]*len(Q), 10, cap0=True, cap1=True)
        v0, v1, v2 = (Vector(V[j]) for j in F[3][:3]); nn = (v1-v0).cross(v2-v0)
        if nn.dot((v0+v1+v2)/3-Q[0]) < 0: F = [tuple(reversed(f)) for f in F]
        em.add(V, F, TRIM)
        ob = em.build('CKR_GSEarLo_'+tag, C, sharp=40)
        ob['detail'] = ("Glareshield %s end: lower shelf (navy under the lip inboard of |BL| %.3f, grey outboard) + black bead (r %.1f mm) along "
                        "the blue-photo line: shelf diagonal from the foot, nearly level out to the navy tip at |BL| %.3f, round the tip to the "
                        "crest (end piece v2, 2026-10-16)" % ('LH' if sg > 0 else 'RH', NAVY_U, BEAD_R*1000, U_TIP))
        R['lo_'+tag] = dict(v=len(ob.data.vertices), f=len(ob.data.polygons), bead_len_mm=round(Ls[-1]*1000))
    result = R
ENDCAP = result
