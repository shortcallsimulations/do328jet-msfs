# DO328JET - glareshield v7.6 body + ends (v0.70, 2026-10-14).  exec'd by build_glare.py instead of glare_v7.py when GLARE['v7']['v76'] is
# set (same namespace: GL, MPG, KG, MB, made, kill, C_CK, C_GS, glass_bottom, SCR).  PANEL FRAME (z - reg_dz); shared geometry in gs76.py.
# the author's wide photo between the seats (dadcd695) + his LH phone photo (4c4b28ea), solved cameras:
#   * navy face = v7 inboard, ends in a rounded tongue at |BL| tip_u on its top line (lower edge rounded up over tip_a);
#   * bead / overhang: v7 lip inboard of sweep_u0, swings forward to the tongue, then runs along the windshield foot to the pillar (end_u)
#     - outboard of the tongue only the black bead and a thin deck to the glass;
#   * CKPT_GSEar_<s>: ONE light-grey shelf per end from the panel-wing top (light cap bar + riser = the photo's pale strip) up to the face
#     bottom / the bead underside, between the trim diagonal (the soffit ends on it) and the line wing corner -> bead end; skin-clamped
#     (the photo shelf lies up to 7 cm outside our nose skin outboard of BL ~0.62); black trim tube along the diagonal, the face bottom
#     and round the tongue tip.  The airframe lining is pressed behind the shelf by _shelf70.py.
V7 = GL['v7']; RDZ = V7['reg_dz']; V76 = GL['v76']; r_ = V7['bead_r']
_dg = bpy.context.evaluated_depsgraph_get()
def _bvh(name):
    o = bpy.data.objects.get(name)
    if o is None: return None
    oe = o.evaluated_get(_dg); me = oe.to_mesh(); M = o.matrix_world
    T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return T
_SKB = _bvh('FUS_Body'); _GLB = _bvh('GLASS_Cockpit')
def _skin_in(x, y):                    # inner surface of the (solidified) nose skin above (x, y), world WL
    h = _SKB.ray_cast(Vector((x, y, 2.40)), Vector((0.0, 0.0, 1.0)), 1.0) if _SKB else (None,)
    return h[0].z if h[0] is not None else None
N = {'G76': dict(GLARE=GL, V7=V7, V76=V76, WING=MPG['WING'], SHOULDER=MPG['PANEL_SHOULDER'], P0=tuple(KG['PANEL_P0']),
                 TILT=KG['PANEL_TILT'], skin=_skin_in)}
exec(open(SCR+r"\gs76.py", encoding="utf-8").read(), N)
UT_, UE_ = N['UT'], N['UE']
INFO76 = {'wing_corner_u': round(N['UW'], 4)}
# ------------------------------------------------------------------ body
_up = sorted(set([round(0.02*k, 4) for k in range(23)] + [0.45, 0.47, 0.50, 0.53, 0.56, 0.58, 0.592, 0.597, 0.601, 0.605, 0.608, 0.610,
                                                          0.6115, UT_, 0.615, 0.62, 0.63, 0.645, 0.66, 0.675, 0.689, 0.70, 0.72, 0.74,
                                                          0.76, 0.78, 0.795, UE_]))
us = sorted(set([-u for u in _up if u > 0] + _up))
def _gfoot(u):
    """deck's forward edge reference (panel frame): v7 glass_bottom inboard, the measured windshield foot outboard"""
    a = abs(u); gy0, gz0 = glass_bottom(u); gz0 -= RDZ; gy1, gz1 = N['glass'](a); gz1 -= RDZ; w = N['sstep'](0.50, 0.60, a)
    return gy0+(gy1-gy0)*w, gz0+(gz1-gz0)*w
_cab = Vector((0.0, 0.73, -0.68))
def _push_glass(sg, a, cy, cz):
    """bead centre (panel frame) kept r + 1.5 mm off the windshield (world); returns cy, cz, push"""
    if _GLB is None: return cy, cz, 0.0
    p = Vector((sg*a, cy, cz+RDZ)); loc, nrm, fi, d = _GLB.find_nearest(p, 0.05)
    need = r_+0.0015
    if loc is None or d >= need: return cy, cz, 0.0
    dv = p-loc; dv.x = 0.0
    dv = dv.normalized() if dv.length > 1e-9 else _cab
    if dv.dot(_cab) < 0: dv = -dv
    q = loc+dv*need; return q.y, q.z-RDZ, need-d
RINGS = []; _push = 0.0
CEN = []
for u in us:                            # bead centres, kept off the glass, then smoothed along the span (the per-ring push made a sawtooth)
    a = abs(u); sg = 1.0 if u >= 0 else -1.0
    cy, czw = N['bead_c'](a); cz = czw-RDZ
    if a > 0.55:
        cy, cz, pm = _push_glass(sg, a, cy, cz); _push = max(_push, pm)
    CEN.append((cy, cz))
for _ in range(3):
    S_ = list(CEN)
    for i, u in enumerate(us):
        if abs(u) > UT_+1e-6 and 0 < i < len(us)-1 and (us[i-1] > 0) == (u > 0) == (us[i+1] > 0) and abs(us[i-1]) > UT_+1e-6:
            S_[i] = (0.25*CEN[i-1][0]+0.5*CEN[i][0]+0.25*CEN[i+1][0], 0.25*CEN[i-1][1]+0.5*CEN[i][1]+0.25*CEN[i+1][1])
    CEN = S_
for u, (cy, cz) in zip(us, CEN):
    a = abs(u); sg = 1.0 if u >= 0 else -1.0
    ztb = cz-r_
    if a <= UT_+1e-9:
        zt = N['zt_p'](a); zb = min(N['zb_p'](a), zt-0.001); yb = N['face_y_p'](zb); yt = N['face_y_p'](zt)
    gy, gz = _gfoot(u)
    if a <= UT_+1e-9:
        bead = [(cy+r_*math.cos(math.radians(t_)), cz+r_*math.sin(math.radians(t_))) for t_ in (-90, -45, 0, 45, 90)]
        dy = gy+0.006; dz = min(gz-0.006, ztb+2*r_-0.002); low = min(zb-0.002, dz-0.02)
        prof = [(yb, zb), (yt, zt), (cy-0.003, ztb)]+bead+[(cy-0.006, ztb+2*r_), (dy, dz), (dy, low)]
    else:                               # v7.6: light lip block under / behind the bead (photo: light band under the bead) instead of the face
        L_ = V76['lip']; w_ = N['lipw'](a)          # lip grows in over lip_ramp outboard of the tip (no block start at the tongue)
        bead = [(cy+r_*math.cos(math.radians(t_)), cz+r_*math.sin(math.radians(t_))) for t_ in (-30, 0, 30, 60, 90)]
        dy = gy+0.006; dz = min(gz, ztb+2*r_-0.002); low = dz-0.001          # nothing hangs below the lip / the shelf's top
        prof = [(cy+dy_*w_, cz-r_+(dz_+r_)*w_) for dy_, dz_ in L_]+bead+[(cy-0.006, ztb+2*r_), (dy, dz), (dy, low)]
    RINGS.append([(u, y, z) for y, z in prof])
INFO76['bead_glass_push_mm'] = round(_push*1000, 1)
NR = len(RINGS[0])
SEGM = ['M_CkGlare', 'M_GS_Under']+['M_GS_Top']*7+['M_GS_Under', 'M_GS_Under']
LIPSEG = ['M_CkLiner']*3+['M_GS_Top']*6+['M_GS_Under', 'M_GS_Under']
Vg = [p for rr in RINGS for p in rr]; Fg = []; Mg = []
for i in range(len(RINGS)-1):
    a0, a1 = NR*i, NR*(i+1)
    out_ = abs(RINGS[i][0][0]) > UT_+1e-6 and abs(RINGS[i+1][0][0]) > UT_+1e-6         # both rings outboard of the tongue: lip scheme
    for k in range(NR):
        Fg.append((a0+k, a0+(k+1) % NR, a1+(k+1) % NR, a1+k))
        Mg.append(LIPSEG[k] if out_ else SEGM[k])
Fg.append(tuple(reversed(range(NR)))); Mg.append('M_GS_Top'); Fg.append(tuple(range(NR*(len(RINGS)-1), NR*len(RINGS)))); Mg.append('M_GS_Top')
kill("CKPT_Glareshield")
gb = MB(); gb.add(Vg, Fg, Mg, smooth=False)
gob = gb.build("CKPT_Glareshield", C_CK, sharp=30); made.append(gob.name)
gob["detail"] = ("Glareshield v7.6 (v0.70, the author's wide photo between the seats + LH phone photo, solved cameras): v7 face / overhang / bead "
                 "inboard; navy face ends in a rounded tongue at |BL| %.3f on its top line; the lip swings forward from |BL| %.2f and outboard "
                 "of the tongue the black bead runs along the windshield foot (%.0f mm aft / %.0f mm up of the glass's lowest edge, two-view "
                 "triangulation) to the pillar at |BL| %.3f with a thin deck to the glass; registered +%.3f m by _register.py"
                 % (UT_, V76['sweep_u0'], V76['hug_dy']*1000, V76['hug_dz']*1000, UE_, RDZ))
cnt = [Mg.count('M_CkGlare'), Mg.count('M_GS_Top'), Mg.count('M_GS_Under')]
def face_y(z): return N['face_y_p'](z)
def g_zt(u): return N['zt_p'](u)
def g_h(u): return max(0.0, N['zt_p'](u)-N['zb_p'](u))
# ------------------------------------------------------------------ ends: shelf + cap + trim
EYE = {1.0: Vector((0.436, 3.94, 3.08)), -1.0: Vector((-0.436, 3.94, 3.08))}
def _orient(V, F, sg, k=None):
    k = len(F)//2 if k is None else k; v0, v1, v2 = (Vector(V[j]) for j in F[k][:3]); n = (v1-v0).cross(v2-v0); c = (v0+v1+v2)/3
    eye = EYE[sg]-Vector((0.0, 0.0, RDZ))
    return F if n.dot(eye-c) > 0 else [tuple(reversed(f)) for f in F]
def _tube(path, R, ns=8):
    V = []; F = []
    for k, p in enumerate(path):
        t_ = (path[min(k+1, len(path)-1)]-path[max(k-1, 0)]).normalized(); a_ = t_.cross(Vector((1, 0, 0)))
        if a_.length < 1e-6: a_ = t_.cross(Vector((0, 1, 0)))
        a_.normalize(); b_ = t_.cross(a_)
        for m_ in range(ns):
            ang = 2*math.pi*m_/ns; q = p+a_*R*math.cos(ang)+b_*R*math.sin(ang); V.append(tuple(q))
    for k in range(len(path)-1):
        for m_ in range(ns):
            a_, b_ = k*ns+m_, k*ns+(m_+1) % ns; F.append((a_, b_, b_+ns, a_+ns))
    c0 = len(V); V.append(tuple(path[0])); c1 = len(V); V.append(tuple(path[-1]))
    F += [(c0, (m_+1) % ns, m_) for m_ in range(ns)]+[(c1, (len(path)-1)*ns+m_, (len(path)-1)*ns+(m_+1) % ns) for m_ in range(ns)]
    return V, F
def _smooth_path(P, step, it):
    """resample a polyline at ~step and Chaikin-smooth it (ends kept) - the trim's diagonal / face-bottom / tip pieces met in kinks"""
    L = [0.0]
    for a_, b_ in zip(P[:-1], P[1:]): L.append(L[-1]+(b_-a_).length)
    n = max(2, int(L[-1]/step)+1); Q = []
    for k in range(n):
        s_ = L[-1]*k/(n-1); j = max(i for i in range(len(L)-1) if L[i] <= s_+1e-12) if s_ < L[-1] else len(L)-2
        t_ = (s_-L[j])/max(1e-9, L[j+1]-L[j]); Q.append(P[j].lerp(P[j+1], t_))
    for _ in range(it):
        R = [Q[0]]
        for a_, b_ in zip(Q[:-1], Q[1:]): R += [a_.lerp(b_, 0.25), a_.lerp(b_, 0.75)]
        R.append(Q[-1]); Q = R
    return Q
def _outward(V, F, axis):
    """closed tube / bar: flip all faces if the first side face points towards its axis point"""
    v0, v1, v2 = (Vector(V[j]) for j in F[0][:3]); n = (v1-v0).cross(v2-v0); c = (v0+v1+v2)/3
    return F if n.dot(c-Vector(axis[0])) > 0 else [tuple(reversed(f)) for f in F]
NQ = V76.get('ear_nq', 72); NT = V76.get('ear_nt', 12)
for sg, tag in ((1.0, 'L'), (-1.0, 'R')):
    kill("CKPT_GSEar_"+tag); em = MB()
    # shelf grid: rows = [cap corner, riser top, ruled rows]; columns between the slanted inboard / outboard edges of each row
    G = []
    for i in range(NT+2):
        t = max(0.0, (i-1)/NT); ui = N['u_in'](t); uo = N['u_out'](t); row = []
        for j in range(NQ+1):
            u = ui+(uo-ui)*j/NQ; R = N['rows'](u, sg, NT); _, y, z = R[i]; row.append((sg*u, y, z-RDZ))
        G.append(row)
    V = [p for row in G for p in row]; F = []
    for i in range(NT+1):
        for j in range(NQ):
            a = i*(NQ+1)+j; F.append((a, a+1, a+NQ+2, a+NQ+1))
    em.add(V, _orient(V, F, sg, (NT//2)*NQ+NQ//2), 'M_CkLiner', smooth=True)
    # cap bar on the wing top (the photo's pale strip), from the crease to the wing corner, ends closed
    ucs = [SHu for SHu in [MPG['PANEL_SHOULDER'][-1][0]+0.004+(N['UW']-MPG['PANEL_SHOULDER'][-1][0]-0.004)*k/40 for k in range(41)]]
    CS = [[(sg*u, y, z-RDZ) for y, z in N['cap_section'](u, sg)] for u in ucs]; nc = len(CS[0])
    Vc = [p for s_ in CS for p in s_]; Fc = []
    for k in range(len(CS)-1):
        for m_ in range(nc): Fc.append((k*nc+m_, k*nc+(m_+1) % nc, (k+1)*nc+(m_+1) % nc, (k+1)*nc+m_))
    Fc.append(tuple(reversed(range(nc)))); Fc.append(tuple(range((len(CS)-1)*nc, len(CS)*nc)))
    Fc = _outward(Vc, Fc, [sum((Vector(p) for p in s_), Vector())/nc for s_ in CS])
    em.add(Vc, Fc, 'M_CkLiner', smooth=False)
    # black trim tube: up the diagonal (on the shelf's cabin side), along the face bottom, round the tongue tip to the bead
    path = []
    for k in range(9):
        t = k/8; u = N['u_in'](t); y, z = N['shelf_c'](u, t, sg); path.append(Vector((sg*u, y+0.0021, z-0.0021-RDZ)))
    a = V76['diag'][1]; u0 = UT_-V76['tip_a']
    while a < u0-1e-9:
        a = min(a+0.008, u0); y, z = N['face_bot'](a); path.append(Vector((sg*a, y+0.0022, z-0.0022-RDZ)))
    E = []
    for k in range(13):
        a = u0+(UT_-u0)*k/12; y, z = N['face_bot'](a); E.append((a, y, z))
    for k in range(1, 13):
        pa, pz = E[k-1][0], E[k-1][2]; na, nz = E[min(k+1, 12)][0], E[min(k+1, 12)][2]; tu, tz = na-pa, nz-pz
        L_ = math.hypot(tu, tz) or 1.0; nu, nz_ = tz/L_, -tu/L_                      # outward = outboard / down of the rounded end
        a, y, z = E[k]; path.append(Vector((sg*(a+0.0022*nu), y+0.0022, z+0.0022*nz_-RDZ)))
    path = _smooth_path(path, 0.004, 3)
    tv, tf = _tube(path, V76.get('trim_r', 0.0035))
    tf = _outward(tv, tf, path)
    em.add(tv, tf, 'M_GS_Top', smooth=True)
    eo = em.build("CKPT_GSEar_"+tag, C_GS, recalc=False, sharp=40); made.append(eo.name)
    eo["detail"] = ("Glareshield %s end v7.6: one light-grey shelf from the panel-wing top (light cap bar = the photo's pale strip) up to the "
                    "face bottom / the bead underside, inboard edge on the trim diagonal (soffit end), outboard edge wing corner -> bead "
                    "end, kept %.0f mm inside the nose skin (the photo's shelf / wing corner lie outside our skin outboard of BL ~0.62); "
                    "black trim along the diagonal, the face bottom and round the tongue tip" % ('LH' if sg > 0 else 'RH', V76['skin_clr']*1000))
    INFO76[tag] = dict(verts=len(eo.data.vertices), faces=len(eo.data.polygons))
EAR_INFO = INFO76
