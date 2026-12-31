# DO328JET - windshield lower frame closeout (v1.4, 2026-10-11: SKIPPED while mainpanel_geom GLARE['v7'] is set - glare_v7.py builds the
# glareshield ends / ears and the registration puts the lip into the windshield corner; v1.3: outboard of the glareshield the cap comes down onto the wedge, black coaming
# band + light-grey trim with a smooth boundary, piping curl at the glareshield end; v1.2 final panel pass: piping / wedge start at the soffit corner, navy cap below a 22 mm
# black coaming band; v1.1, 2026-10-09; v1.1 adds the coaming cap CKPT_WSCap_<L|R>, see cap_side).  Pipeline step 14j (after build_simaids.py; re-run after 14e / 14f - it
# reads the glareshield, main panel / wing and slip indicators as built).
# the author: 'Now that we have the turn coordinator in it looks like the window frame in the reference photos ends right at the turn
# coordinator'.  Photos 'cockpit main panel.jpg' (blue cockpit = the model's scheme) and 'ultra high qualiry cockpit.jpg': under the
# outboard end of the glareshield a light-grey trim wedge (the window frame / sill trim, a placard on it in the blue cockpit, a screw in
# the UHQ one) fills the corner between the glareshield wing and the panel wing; its upper edge is the glareshield wing's black-piped
# lower edge, which runs down inboard and ends at the outboard end of the slip indicator - the wedge comes to a point there.  The model
# showed the cabin lining in that corner (the glareshield lower edge level at WL ~2.745 out to BL 0.61, 7 cm above the slip indicator).
# Built here (per side, mirrored):
#   * SKIRT  (glareshield face colour M_CkGlare): from the glareshield's lower outboard edge down to the new piped edge, BL 0.50..0.70
#   * PIPING (M_SealRubber, r 4 mm): one nearly straight run from just above the slip indicator's outboard end up to the window frame
#            (windshield reveal low corner), at least 2 mm under the glareshield face where it passes the wing
#   * WEDGE  (window-reveal grey M_CkReveal, 3 mm shell): between the piping (top) and the panel / panel-wing top edge (bottom), from the
#            point at the slip indicator out to the side wall
# Edge curves are read from the scene (vertex bins), so the piece follows later changes to the glareshield or the panel.  Shape between
# the curves ESTIMATED (ruled surfaces); the piping almost straight (z ~ s^1.15) as in the photos.
import bpy, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
C_CK = bpy.data.collections["INT_Cockpit"]
PIPE_R = 0.004
SHELL = 0.003
NS = 28                      # samples along the wedge
EDGE = {}                    # side() -> cap_side(): the piped edge (captain coords) and the BL where the glareshield wing ends
MPG = {}; exec(open(SCR+r"\mainpanel_geom.py", encoding="utf-8").read(), MPG)
_t8 = math.radians(8.0); PP0 = Vector((0.0, 3.167, 2.540)); PV_ = Vector((0, -math.sin(_t8), math.cos(_t8))); PN_ = Vector((0, math.cos(_t8), math.sin(_t8)))
CAP_BAND = 0.022             # v1.2: black coaming band along the glass; below it the cap is light-grey trim where it faces aft
CAP_NAVY_X0 = 0.565          # v1.2: ... outboard of the glareshield face's tip (inboard the cap is the black deck top)  [name kept]
CAP_GREY_X0 = 0.690          # v1.2 (unused since v1.3)
CAP_NB = 3                   # v1.3: rows in the black coaming band (the profile is re-split so row CAP_NB lies CAP_BAND from the glass)
CAP_FACE_K = 0.35            # v1.3: lower share of the cap in the face colour between the face's tip and the piping curl
CAP_WEDGE_F = 0.30           # v1.3: outboard of the glareshield the cap comes down onto the wedge, this far from the piping to the wedge bottom
CURL_R = 0.0035              # v1.3: piping curling up from the skirt into the coaming at the end of the glareshield (UHQ photo)

def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def wverts(name):
    o = bpy.data.objects[name]; M = o.matrix_world
    return [M @ v.co for v in o.data.vertices]
def bins(P, x0, x1, step, pick):
    out = []; x = x0
    while x < x1 - 1e-9:
        S = [p for p in P if x <= p.x < x+step]
        if S: out.append(pick(S))
        x += step
    return out
def interp(poly, x):
    """polyline sorted by x -> point at x (clamped)"""
    if x <= poly[0].x: return poly[0].copy()
    for a, b in zip(poly[:-1], poly[1:]):
        if a.x <= x <= b.x:
            t = (x-a.x)/max(1e-9, b.x-a.x); return a.lerp(b, t)
    return poly[-1].copy()
def smooth(poly, it=2):
    P = [p.copy() for p in poly]
    for _ in range(it):
        P = [P[0]]+[(P[i-1]+2*P[i]+P[i+1])/4 for i in range(1, len(P)-1)]+[P[-1]]
    return P

def side(sg, tag):
    """sg +1 captain (+BL), -1 F/O; geometry built in captain coordinates (x > 0) and mirrored"""
    mir = lambda p: Vector((sg*p.x, p.y, p.z))
    flip = lambda P: [Vector((sg*p.x, p.y, p.z)) for p in P]           # world -> captain coordinates (same map)
    si = bpy.data.objects['CKPT_SlipInd_'+tag]; bb = [si.matrix_world @ Vector(c) for c in si.bound_box]
    bb = flip(bb); xs = max(p.x for p in bb); zt = max(p.z for p in bb); yf = min(p.y for p in bb)
    Q0 = Vector((xs+0.003, yf+0.012, zt+0.010))                         # piping end / wedge point, just above the slip indicator's end
    # v1.2 (final panel pass): the panel top now stops at the red warning strip's top with the glareshield soffit over it (build_mainpanel
    # 1c); the piping / wedge start = the soffit's outboard front corner = the panel shoulder point (photo fairing tip u 0.502 v 0.144)
    if 'PANEL_SHOULDER' in MPG:
        u_, v_ = MPG['PANEL_SHOULDER'][1]; Q0 = PP0+u_*Vector((1, 0, 0))+v_*PV_+0.004*PN_
    # glareshield lower edge (captain coords), BL Q0.x .. 0.71
    G = flip(wverts('CKPT_Glareshield')); G = [p for p in G if p.x > Q0.x-0.02]
    def face_bottom(S):
        # the glareshield face's lower edge in this BL bin: lowest z, then the aft-most of those points (the underside is ~3 cm deep)
        zmin = min(p.z for p in S); L = [p for p in S if p.z < zmin+0.003]
        return max(L, key=lambda p: p.y)
    gs = bins(G, Q0.x, 0.71, 0.01, face_bottom)
    # wing corner = the lowest point of the edge outboard of BL 0.58 before it rises
    cand = [p for p in gs if 0.58 <= p.x <= 0.64]; G1 = min(cand, key=lambda p: p.z) if cand else gs[-1]
    # panel / panel-wing top edge
    W = flip(wverts('CKPT_PanelWing_'+tag)) + [p for p in flip(wverts('CKPT_Panel')) if p.x > Q0.x-0.01 and p.y > 3.12]
    top = bins(W, Q0.x+0.008, 0.90, 0.012, lambda S: max(S, key=lambda p: p.z))
    top = [p for p in top if p.z < Q0.z-0.006] or top                 # below the wedge point (skip the centre hump)
    bot = smooth([Q0]+[p+Vector((0, 0.003, 0.001)) for p in top])
    # piping / wedge top (photos: one straight piped line from the slip indicator to the window frame corner): Q0 -> END, nearly straight
    # (z ~ s^1.15), kept at least 2 mm under the glareshield face's lower edge while it runs along the wing
    R = flip(wverts('CKPT_Reveal_Windshield_'+tag)); R = [p for p in R if 0.72 < p.x < 0.84 and p.z < 2.88 and p.y < 3.56]
    end = (min(R, key=lambda p: p.z)+Vector((0.0, -0.006, -0.008))) if R else gs[-1]+Vector((0.08, 0.09, 0.03))
    gs_end = gs[-1].x
    def pipe_at(x):
        s = max(0.0, min(1.0, (x-Q0.x)/(end.x-Q0.x))); p = Q0.lerp(end, s); p.z = Q0.z+(end.z-Q0.z)*s**1.15
        if x <= gs_end: p.z = min(p.z, interp(gs, x).z-0.002)
        return p
    edge = [pipe_at(Q0.x+(end.x-Q0.x)*k/40) for k in range(41)]
    pipe = edge; x_pipe = end.x
    x_out = min(end.x, bot[-1].x, 0.865)
    # ---- skirt (glareshield face) between the glareshield edge and the piping, Q0.x .. end of the wing edge
    mb = MB(); n = 20; xs_ = [Q0.x+(min(gs_end, end.x)-Q0.x)*k/n for k in range(n+1)]
    U = [interp(pipe, x) for x in xs_]; Tg = [interp(gs, x)+Vector((0, -0.0012, 0.004)) for x in xs_]   # just inside the glareshield face
    def shell(A, B, mat, t=SHELL):
        """ruled strip A[i] -> B[i] with thickness t towards -normal; closed"""
        nA = len(A); V = []; F = []
        Nrm = []
        for i in range(nA):
            ta = (A[min(i+1, nA-1)]-A[max(i-1, 0)]); tb = B[i]-A[i]
            nn = ta.cross(tb); nn = nn.normalized() if nn.length > 1e-12 else Vector((0, 1, 0))
            if nn.y < 0: nn = -nn                                       # face the cockpit (aft)
            Nrm.append(nn)
        for i in range(nA): V += [tuple(A[i]), tuple(B[i]), tuple(A[i]-Nrm[i]*t), tuple(B[i]-Nrm[i]*t)]
        for i in range(nA-1):
            a = 4*i; b = 4*(i+1)
            F += [(a, b, b+1, a+1), (a+2, a+3, b+3, b+2), (a, a+2, b+2, b), (a+1, b+1, b+3, a+3)]
        F += [(0, 1, 3, 2), (4*(nA-1), 4*(nA-1)+2, 4*(nA-1)+3, 4*(nA-1)+1)]
        return V, F, mat
    V, F, m = shell(U, Tg, 'M_CkGlare'); mb.add([tuple(mir(Vector(v))) for v in V], F, m, smooth=False)
    # ---- wedge between bottom curve and piping
    xs2 = [Q0.x+(x_out-Q0.x)*k/NS for k in range(NS+1)]
    Bw = [interp(bot, x) for x in xs2]; Tw = [interp(edge, x)+Vector((0, 0.0, -PIPE_R*0.5)) for x in xs2]
    Bw[0] = Q0.copy(); Tw[0] = Q0.copy()+Vector((0, 0.0005, 0.0005))
    V, F, m = shell(Bw, Tw, 'M_CkReveal'); mb.add([tuple(mir(Vector(v))) for v in V], F, m, smooth=True)
    # ---- piping tube along the piped edge (Q0 .. end), round end cap at the slip indicator
    # v1.3: the visible piping stops where it curls up into the coaming at the end of the glareshield (cap_side adds the curl); outboard of
    # it the edge only shapes the wedge's top (behind the cap)
    P_ = [p for p in edge if p.x <= min(x_out, gs_end+0.006)+1e-6]
    v_, f_ = tube([mir(p) for p in P_], PIPE_R, n=10, smooth=True, seg=3, caps=True)
    mb.add(v_, f_, 'M_SealRubber', smooth=True)
    v_, f_, m_ = lathe([(-PIPE_R*1000, 0.0), (-PIPE_R*700, PIPE_R*700), (0.0, PIPE_R*1000), (PIPE_R*700, PIPE_R*700), (PIPE_R*1000, 0.0)], n=12, mat='M_SealRubber')
    mb.add([tuple(mir(Vector(v)+Q0)) for v in v_], f_, m_, smooth=True)
    EDGE[tag] = (edge, gs_end, bot, x_out, Q0.copy())          # v1.3: + the wedge's bottom curve / outboard end for the cap
    nm = 'CKPT_WSFrame_'+tag; kill(nm)
    ob = mb.build(nm, C_CK, sharp=40)
    ob["detail"] = ("Windshield lower frame closeout (v1, 2026-10-09): light-grey trim wedge between the glareshield wing (black-piped "
                    "lower edge) and the panel wing, coming to a point at the slip indicator's outboard end ('cockpit main panel.jpg', UHQ "
                    "photo); glareshield-face skirt above the piping. Curves read from the scene; shape between them ESTIMATED")
    return {'obj': nm, 'Q0': [round(c, 4) for c in Q0], 'G1': [round(c, 4) for c in G1], 'x_out': round(x_out, 3), 'x_pipe': round(x_pipe, 3),
            'end': [round(c, 3) for c in end],
            'bot': [[round(c, 3) for c in p] for p in bot[::3]], 'pipe': [[round(c, 3) for c in p] for p in pipe[::3]]}

# ------------------------------------------------------------------ coaming cap (v1.1, the author: 'Only concern is seeing the window frame above
# the dash as compared to the real world pictures').  Outboard of BL ~0.48 the glareshield's deck runs almost vertically from the brow
# (WL ~2.80) up to the glass and the lower windshield reveal (light grey, M_CkReveal) comes through it - up to 2.5 cm aft of the deck by the
# end of the glareshield (BL 0.70); from there to the A-pillar the reveal band is all there is between the glass and the wing piping.
# Photos (UHQ, 'cockpit main panel.jpg'): a black coaming runs along the glass bottom right out to the pillar, a dark rubber bead on the
# glass, the blue wing face below it down to the piping.
# Cap = black (M_GS_Top) 2 mm shell, per section x = const (captain BL, 6 mm steps) from the glass (10 mm above where it starts, 1.5 mm off
# it) down to the brow's aft top edge (BL 0.44 .. end of the glareshield wing), beyond that down to the brow line carried straight on to
# the A-pillar (UHQ photo: the dark bead runs on to the pillar base and the wing piping curls up into it - here the piping passes behind
# the cap); the section profile is the aft hull of those points, the reveal's section (+3 mm) and the piping, so the reveal stays behind
# it; rubber bead r 4.5 mm on the glass, black rounded lip r 3.5 mm along the lower edge; each row stops 3 mm short of the pillar / lining.
# The reveal itself is not touched.
CAP_X0 = 0.44                # inboard start (the reveal starts to come through the deck at ~BL 0.48)
CAP_DX = 0.006
CAP_CLR = 0.003              # clearance aft of the reveal
CAP_T = 0.002
CAP_ROWS = 14
CAP_RUN = 0.08               # on past the piping end into the A-pillar corner (each row stops at the pillar / lining)
TAPER_N = 7                  # inboard sections pressed down onto the glareshield deck
BEAD_R = 0.0045
LIP_R = 0.0035

class _Sec:
    """plane sections x = const (captain coordinates) of a mesh object; face_ok(P) filters faces"""
    def __init__(self, name, sg, face_ok=None):
        self.F = []; o = bpy.data.objects.get(name)
        if o is None: return
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
        V = [M @ v.co for v in me.vertices]; V = [Vector((sg*p.x, p.y, p.z)) for p in V]
        for pl in me.polygons:
            P = [V[i] for i in pl.vertices]
            if face_ok and not face_ok(P): continue
            self.F.append((min(p.x for p in P), max(p.x for p in P), P))
        oe.to_mesh_clear()
    def at(self, x):
        out = []
        for x0, x1, P in self.F:
            if not (x0 < x < x1): continue
            n = len(P)
            for k in range(n):
                a, b = P[k], P[(k+1) % n]
                if (a.x-x)*(b.x-x) < 0:
                    q = a.lerp(b, (x-a.x)/(b.x-a.x)); out.append((q.y, q.z))
        return out

def _band_face(P):
    """lower windshield reveal band (faces the windshield's lower edge, not the pillar / centre post / top)"""
    if max(p.z for p in P) > 2.90: return False
    n = (P[1]-P[0]).cross(P[2]-P[0])
    if n.length < 1e-12: return False
    n.normalize(); return n.x*n.y < -0.05

def _upper_hull(pts):
    """pts (y, z) -> chain of max y, ordered by z"""
    pts = sorted(set(pts), key=lambda p: (p[1], p[0])); h = []
    for p in pts:
        while len(h) >= 2:
            o, a = h[-2], h[-1]
            if (a[1]-o[1])*(p[0]-o[0])-(a[0]-o[0])*(p[1]-o[1]) >= 0: h.pop()
            else: break
        h.append(p)
    return h

def _resample(ch, n):
    L = [0.0]
    for a, b in zip(ch[:-1], ch[1:]): L.append(L[-1]+math.hypot(b[0]-a[0], b[1]-a[1]))
    out = []
    for k in range(n):
        s = L[-1]*k/(n-1); i = 0
        while i < len(L)-2 and L[i+1] < s: i += 1
        t = 0.0 if L[i+1]-L[i] < 1e-12 else (s-L[i])/(L[i+1]-L[i])
        out.append((ch[i][0]+(ch[i+1][0]-ch[i][0])*t, ch[i][1]+(ch[i+1][1]-ch[i][1])*t))
    return out

def cap_side(sg, tag):
    mir = lambda p: Vector((sg*p.x, p.y, p.z))
    nm = 'CKPT_WSCap_'+tag; kill(nm); bpy.context.view_layer.update()   # (the rays below must not see an old cap)
    dg = bpy.context.evaluated_depsgraph_get(); scn = bpy.context.scene
    edge, gs_end, botc, x_out, Q0c = EDGE[tag]; x_end = edge[-1].x
    def wedge_pt(x, f):
        xc = min(max(x, Q0c.x+0.004), x_out-0.001); T_ = interp(edge, xc)+Vector((0, 0, -PIPE_R*0.5)); B_ = interp(botc, xc); return T_.lerp(B_, f)
    GS = _Sec('CKPT_Glareshield', sg); RV = _Sec('CKPT_Reveal_Windshield_'+tag, sg, _band_face)
    def glass_at(x, z):
        hit, loc, nn, i, ob, M = scn.ray_cast(dg, mir(Vector((x, 3.60, z))), Vector((0, -1, 0)))
        return loc.y if (hit and ob.name == 'GLASS_Cockpit') else None
    def glass_line(x):
        z = 2.78
        while z < 2.96:
            if glass_at(x, z) is not None: break
            z += 0.002
        else: return None
        lo, hi = z-0.002, z
        for _ in range(6):
            m = (lo+hi)/2
            if glass_at(x, m) is not None: hi = m
            else: lo = m
        y10 = glass_at(x, hi+0.010)
        return (hi, y10) if y10 is not None else None
    x_cap = x_end+CAP_RUN
    n = int((x_cap-CAP_X0)/CAP_DX); XS = [CAP_X0+CAP_DX*k for k in range(n+1)]
    if x_cap-XS[-1] > 0.002: XS.append(x_cap)
    GL = [glass_line(x) for x in XS]
    ok = []
    for i, g in enumerate(GL):                                          # contiguous run from the inboard end (the pillar hides the glass)
        if g is None: break
        ok.append(i)
    if len(ok) < 4: return None
    i1 = ok[-1]; i0 = ok[max(0, len(ok)-6)]                            # beyond the last glass hit (the pillar): straight on
    for i in range(i1+1, len(XS)):
        t = (XS[i]-XS[i1])/(XS[i1]-XS[i0]); GL[i] = tuple(GL[i1][k]+(GL[i1][k]-GL[i0][k])*t for k in (0, 1))
    zg = [g[0] for g in GL]; y10 = [g[1] for g in GL]
    for _ in range(3):
        zg = [zg[0]]+[(zg[i-1]+2*zg[i]+zg[i+1])/4 for i in range(1, len(zg)-1)]+[zg[-1]]
        y10 = [y10[0]]+[(y10[i-1]+2*y10[i]+y10[i+1])/4 for i in range(1, len(y10)-1)]+[y10[-1]]
    ROWS = []; ZONE = []; OBS = []; LA = []; LB = []; push = 0.0; nA = nB = 0
    for i, x in enumerate(XS):
        H = (y10[i]+0.0015, zg[i]+0.010)
        g = [p for p in GS.at(x) if p[1] < H[1]-0.02 and p[0] > H[0]-0.012]
        if g and x <= gs_end+0.004:
            zt = max(p[1] for p in g); A = max((p for p in g if p[1] >= zt-0.003), key=lambda p: p[0])
            Lo = [A[0]+0.002, A[1]+0.0025]; ZONE.append('A'); nA += 1; LA.append((x, Lo[0], Lo[1]))
            pobs = []
        elif x <= gs_end+0.004 and LA:
            # a section inside the glareshield's span with no usable glareshield points: carry the brow line on (the v1.1 rule)
            Q = LA[-8:]; n_ = len(Q); mx = sum(q[0] for q in Q)/n_
            sxx = sum((q[0]-mx)**2 for q in Q) or 1e-9
            by = sum((q[0]-mx)*(q[1]-sum(r[1] for r in Q)/n_) for q in Q)/sxx; bz = sum((q[0]-mx)*(q[2]-sum(r[2] for r in Q)/n_) for q in Q)/sxx
            Lo = [sum(q[1] for q in Q)/n_+by*(x-mx), sum(q[2] for q in Q)/n_+bz*(x-mx)]; ZONE.append('A'); nA += 1; pobs = []
        else:
            # beyond the glareshield wing (v1.1-1.2: the brow line carried straight on to the pillar, the piping behind the cap).
            # v1.3 (the author: the cap 'hanging plate' / staircase): the cap comes down onto the light-grey wedge (CAP_WEDGE_F below the piping),
            # passing aft of the piping - one surface from the coaming band at the glass down to the sill, as the photos' window-frame trim
            if x <= x_out-0.001 or len(LB) < 3:
                Wp_ = wedge_pt(x, CAP_WEDGE_F); ly, lz = Wp_.y+0.0025, Wp_.z            # 2.5 mm aft of the wedge (the shell is 2 mm)
            else:                                                                  # beyond the wedge's end: carry its line on
                (xa, ya, za), (xb, yb, zb) = LB[-3], LB[-1]; t_ = (x-xb)/max(1e-6, xb-xa); ly, lz = yb+(yb-ya)*t_, zb+(zb-za)*t_
            LB.append((x, ly, lz))
            pobs = []
            if x <= x_end:
                P = interp(edge, x); pobs = [(P.y+PIPE_R+0.002, P.z+k*PIPE_R) for k in (-1.0, -0.5, 0.0, 0.5, 1.0)]
            Lo = [ly, lz]; ZONE.append('B' if x <= x_end else 'C'); nB += 1
        obs = [(y+CAP_CLR, z) for y, z in RV.at(x) if Lo[1]-0.004 <= z <= H[1]]+[p for p in pobs if Lo[1]-0.004 <= p[1] <= H[1]]
        obs += [(y+0.0015, z) for y, z in GS.at(x) if Lo[1]+0.001 < z < H[1]]
        keep = []
        for y, z in obs:
            if z < Lo[1]+0.002: Lo[0] = max(Lo[0], y)
            else: keep.append((y, min(z, H[1]-0.0005)))
        if ZONE[-1] == 'A':
            # v1.3 (the author: 'There shouldn't be any curve on the top of the dash above the glareshield'): over the glareshield the cap is
            # STRAIGHT from the glass to the brow - the line is swung aft about the glass edge until it clears the deck / reveal (a flat
            # coaming with a slight brow overhang) instead of bulging over them (v1.1-1.2 convex hull = the curved scoop)
            for y_, z_ in keep:
                if Lo[1] < z_ < H[1]-1e-6:
                    Lo[0] = max(Lo[0], H[0]+(y_-H[0])*(H[1]-Lo[1])/(H[1]-z_))
            ch = [tuple(Lo), H]
        else:
            ch = _upper_hull([tuple(Lo), H]+keep)
            if ch[0] != tuple(Lo) or ch[-1] != H: ch = [tuple(Lo)]+[p for p in ch if p not in (tuple(Lo), H)]+[H]
        line = lambda z: Lo[0]+(H[0]-Lo[0])*(z-Lo[1])/max(1e-9, H[1]-Lo[1])
        push = max([push]+[p[0]-line(p[1]) for p in ch])
        ROWS.append([Vector((x, y, z)) for y, z in reversed(_resample(ch, CAP_ROWS))])   # row 0 on the glass, last on the brow / piping
        OBS.append(keep)
    # ---- fair the surface (along BL and across the profile) while keeping it aft of the reveal / piping: smooth, push the segment
    #      covering each obstacle aft (with a small margin until the last pass)
    pushed = 0
    def enforce(margin):
        nonlocal pushed
        for i in range(len(ROWS)):
            R = ROWS[i]
            if ZONE[i] == 'A':                                                 # v1.3: straight sections - swing the line about the glass
                Hh, Ll = R[0], R[-1]
                for oy, oz in OBS[i]:
                    if Ll.z < oz < Hh.z-1e-6:
                        req = Hh.y+(oy+margin-Hh.y)*(Hh.z-Ll.z)/(Hh.z-oz)
                        if req > Ll.y+1e-5: Ll = Vector((Ll.x, req, Ll.z)); pushed += 1
                ROWS[i] = [Hh.lerp(Ll, r/(CAP_ROWS-1)) for r in range(CAP_ROWS)]
                continue
            for _ in range(4):
                moved = False
                for oy, oz in OBS[i]:
                    for r in range(CAP_ROWS-1):
                        a, b = R[r+1], R[r]                              # a lower, b upper
                        if a.z <= oz <= b.z and b.z-a.z > 1e-9:
                            yl = a.y+(b.y-a.y)*(oz-a.z)/(b.z-a.z)
                            if yl < oy+margin-1e-5:
                                dy = oy+margin-yl; a.y += dy; b.y += dy; moved = True; pushed += 1
                            break
                if not moved: break
    for it in range(5):
        ROWS = [ROWS[0]]+[[(ROWS[i-1][r]+2*ROWS[i][r]+ROWS[i+1][r])/4 for r in range(CAP_ROWS)] for i in range(1, len(ROWS)-1)]+[ROWS[-1]]
        if it < 4:
            ROWS = [[R[0]]+[(R[r-1]+2*R[r]+R[r+1])/4 for r in range(1, CAP_ROWS-1)]+[R[-1]] for R in ROWS]
        enforce(0.0012 if it < 4 else 0.0003)
    # ---- v1.3: re-split each faired profile so the black coaming band is exactly rows 0..CAP_NB (CAP_BAND from the glass): the band /
    #      trim boundary is then a smooth row line (v1.2 coloured whole quads by arc length -> staircase)
    def _split(R, zone):
        L = [0.0]
        for a, b in zip(R[:-1], R[1:]): L.append(L[-1]+(b-a).length)
        Lt = L[-1]; sb = min(CAP_BAND, 0.5*Lt); nb = CAP_NB; n = len(R)
        x_ = R[0].x
        if zone == 'A' and x_ > CAP_NAVY_X0:
            # over the glareshield's outboard coaming (beyond the face's tip): the lower CAP_FACE_K of the cap is the face extension
            # (navy), its share growing over 35 mm from the tip - the UHQ photo's face running on below the widening dark coaming
            k_ = CAP_FACE_K*min(1.0, (x_-CAP_NAVY_X0)/0.035); sb = max(sb, (1.0-k_)*Lt)
        tg = [sb*k/nb for k in range(nb)]+[sb+(Lt-sb)*k/(n-1-nb) for k in range(n-nb)]
        out = []; j = 0
        for t in tg:
            while j < n-2 and L[j+1] < t: j += 1
            f = 0.0 if L[j+1]-L[j] < 1e-12 else (t-L[j])/(L[j+1]-L[j]); out.append(R[j].lerp(R[j+1], max(0.0, min(1.0, f))))
        return out
    ROWS = [_split(R, ZONE[i]) for i, R in enumerate(ROWS)]
    iB = next((i for i, z_ in enumerate(ZONE) if z_ != 'A'), len(ROWS))       # first section outboard of the glareshield
    # ---- normals; inboard taper: the first sections pressed down onto the glareshield deck
    m = len(ROWS); NRM = []
    for i in range(m):
        tx = ROWS[min(i+1, m-1)][0]-ROWS[max(i-1, 0)][0]; row = []
        sgn = 1.0 if tx.cross(ROWS[i][1]-ROWS[i][0]).dot(Vector((0, 0.7, 0.7))) >= 0 else -1.0   # one side for the whole section
        for r in range(CAP_ROWS):
            tr = ROWS[i][min(r+1, CAP_ROWS-1)]-ROWS[i][max(r-1, 0)]
            nn = tx.cross(tr)*sgn; nn = nn.normalized() if nn.length > 1e-12 else Vector((0, 0.7, 0.7))
            row.append(nn)
        NRM.append(row)
    gso = bpy.data.objects['CKPT_Glareshield']
    for i in range(min(TAPER_N, m)):
        w = (i/TAPER_N)**1.5
        for r in range(CAP_ROWS):
            p = ROWS[i][r]; nn = NRM[i][r]
            hit, loc, nrm_, fi, ob_, M_ = scn.ray_cast(dg, mir(p+nn*0.01), mir(-nn).normalized(), distance=0.05)
            if hit and ob_ == gso:
                d = (mir(p+nn*0.01)-loc).length-0.01
                if d > 0.0006: ROWS[i][r] = p-nn*(d-0.0006)*(1-w)
    # ---- A-pillar: each row runs on until it meets the pillar / side lining (rays along the row), stopping 3 mm short of it
    ACC = ('CKPT_Liner', 'CKPT_Reveal_', 'FUS_Body')
    def first_hit(a, b):
        o = mir(a); d = mir(b)-mir(a); L = d.length
        if L < 1e-9: return None
        d = d/L; t0 = 0.0
        for _ in range(8):
            hit, loc, nn_, fi, ob_, M_ = scn.ray_cast(dg, o+d*t0, d, distance=L+0.003-t0)
            if not hit: return None
            if ob_.name.startswith(ACC): return Vector((sg*loc.x, loc.y, loc.z))
            t0 = (loc-o).length+1e-4
        return None
    PF = None; rvo = bpy.data.objects.get('CKPT_Reveal_Windshield_'+tag)      # fallback: the pillar's inner face (lowest pillar-side
    if rvo is not None:                                                          # face of the reveal), for rows below the pillar trim
        Mr = rvo.matrix_world
        for pl in rvo.data.polygons:
            P = [Mr @ rvo.data.vertices[k].co for k in pl.vertices]; P = [Vector((sg*p.x, p.y, p.z)) for p in P]
            fn = (P[1]-P[0]).cross(P[2]-P[0])
            if fn.length < 1e-12: continue
            fn.normalize(); c = sum(P, Vector())/len(P); zl = min(p.z for p in P)
            if fn.x*fn.y <= 0.05 or c.x < 0.65 or zl > 2.90: continue
            if PF is None or zl < PF[2]: PF = (c, fn if fn.y > 0 else -fn, zl)
    sd = (lambda p: PF[1].dot(p-PF[0])+0.003) if PF else (lambda p: -1.0)
    CL = [m]*CAP_ROWS; nray = 0
    for r in range(CAP_ROWS):
        for i in range(1, m):
            if ROWS[i][r].x <= 0.70: continue
            a, b = ROWS[i-1][r], ROWS[i][r]; h = first_hit(a, b); q = None
            if h is not None: q = h-(b-a).normalized()*0.003; nray += 1
            elif sd(b) > 0:
                sa, sb = sd(a), sd(b); q = a.lerp(b, sa/(sa-sb)) if sa < 0 else a.copy()
            if q is not None:
                for k in range(i, m): ROWS[k][r] = q.copy()
                CL[r] = i; break
    m = min(m, max(CL)+1); ROWS = ROWS[:m]; NRM = NRM[:m]; ZONE = ZONE[:m]
    # ---- shell
    mb = MB(); V = []; F = []; FM = []
    for i in range(m):
        for r in range(CAP_ROWS):
            nn = NRM[i][r]
            V += [tuple(mir(ROWS[i][r])), tuple(mir(ROWS[i][r]-nn*CAP_T))]
    idx = lambda i, r, s: 2*(i*CAP_ROWS+r)+s
    # v1.2 (final panel pass; photos 'cockpit main panel.jpg' / the author's blue cockpit: the glareshield face runs on to the pillar with a
    # ~2 cm black coaming along the glass): face material per quad - black within CAP_BAND of the glass, on up-facing (deck) quads and
    # inboard of CAP_NAVY_X0 (blended over 2 cm), glareshield-face navy (M_CkGlare) elsewhere
    SL = []
    for i in range(m):
        acc_ = [0.0]
        for r in range(1, CAP_ROWS): acc_.append(acc_[-1]+(ROWS[i][r]-ROWS[i][r-1]).length)
        SL.append(acc_)
    def qmat(i, r):
        # v1.3: black over the glareshield (zone A) and in the coaming band along the glass; light-grey window-frame trim below the band
        # outboard of the glareshield (the boundary follows the section at the end of the glareshield, where the piping curls up)
        if r < CAP_NB: return 'M_GS_Top'
        if i <= iB-1:                                                     # over the glareshield: black deck inboard of the face's tip,
            return 'M_CkGlare' if ROWS[i][r].x > CAP_NAVY_X0 else 'M_GS_Top'   # its navy face extension outboard of it
        return 'M_CkReveal'
    for i in range(m-1):
        for r in range(CAP_ROWS-1):
            q = qmat(i, r)
            F += [(idx(i, r, 0), idx(i+1, r, 0), idx(i+1, r+1, 0), idx(i, r+1, 0)), (idx(i, r, 1), idx(i, r+1, 1), idx(i+1, r+1, 1), idx(i+1, r, 1))]; FM += [q, q]
        for r in (0, CAP_ROWS-1):
            F.append((idx(i, r, 0), idx(i, r, 1), idx(i+1, r, 1), idx(i+1, r, 0))); FM.append(qmat(i, min(r, CAP_ROWS-2)))
    for i in (0, m-1):
        for r in range(CAP_ROWS-1):
            F.append((idx(i, r, 0), idx(i, r+1, 0), idx(i, r+1, 1), idx(i, r, 1))); FM.append(qmat(min(i, m-2), r))
    mb.add(V, F, FM, smooth=True)
    NAVY_Q = (iB, FM.count('M_CkGlare'), FM.count('M_CkReveal'))
    # ---- beads: rubber on the glass, rounded black lip along the brow
    bead = [R[0]+Vector((0, 0.0025, -0.001)) for R in ROWS[:min(m, CL[0]+1)]]; T = min(TAPER_N, m-2)
    v_, f_ = tube([mir(p) for p in bead[:T+1]], BEAD_R, n=10, smooth=True, seg=2, caps=True, radii=[0.0008, BEAD_R]); mb.add(v_, f_, 'M_SealRubber', smooth=True)
    v_, f_ = tube([mir(p) for p in bead[T:]], BEAD_R, n=10, smooth=True, seg=2, caps=True); mb.add(v_, f_, 'M_SealRubber', smooth=True)
    lip = [ROWS[i][-1]+Vector((0, -0.0005, -0.0012)) for i in range(T, min(m, CL[-1]+1, iB))]     # v1.3: zone A only (B/C rest on the wedge)
    # v1.3: piping curling up along the band / trim boundary (section iB) from the skirt piping into the coaming band (UHQ photo)
    if 0 < iB < m:
        zc_ = interp(edge, ROWS[iB][0].x).z
        cp = [ROWS[iB][r]+NRM[iB][r]*0.0015 for r in range(CAP_NB, CAP_ROWS) if ROWS[iB][r].z >= zc_-0.004]
        if len(cp) >= 2:
            v_, f_ = tube([mir(p) for p in cp], CURL_R, n=10, smooth=True, seg=3, caps=True); mb.add(v_, f_, 'M_SealRubber', smooth=True)
    if len(lip) >= 3:
        lt = [ROWS[i][-1]+Vector((0, -0.0005, -0.0012)) for i in range(0, T+1)]
        v_, f_ = tube([mir(p) for p in lt], LIP_R, n=10, smooth=True, seg=2, caps=True, radii=[0.0006, LIP_R]); mb.add(v_, f_, 'M_GS_Top', smooth=True)
        v_, f_ = tube([mir(p) for p in lip], LIP_R, n=10, smooth=True, seg=2, caps=True); mb.add(v_, f_, 'M_GS_Top', smooth=True)
    ob = mb.build(nm, C_CK, sharp=40)
    ob["detail"] = ("Coaming cap (v1.1, 2026-10-09): black coaming from the windshield glass (rubber bead) down to the glareshield brow / "
                    "the wing piping, BL %.2f to the A-pillar, kept aft of the lower windshield reveal - the coaming meets the glass as in "
                    "the photos (the author: 'seeing the window frame above the dash')" % CAP_X0)
    return {'obj': nm, 'zones': ''.join(ZONE), 'navy_quads': NAVY_Q, 'sections': m, 'zone_A': nA, 'zone_B': nB-ZONE.count('C'), 'x_end': round(max(R[0].x for R in ROWS), 3), 'glass_hits': len(ok),
            'max_push_mm': round(push*1000, 1), 'pillar_clip': [min(CL), max(CL), m], 'clip_rays': nray, 'row_pushes': pushed, 'zone_C': ZONE.count('C'), 'zg0': round(zg[0], 4), 'zg1': round(zg[-1], 4),
            'H0': [round(c, 4) for c in ROWS[0][0]], 'L0': [round(c, 4) for c in ROWS[0][-1]],
            'Hm': [round(c, 4) for c in ROWS[m//2][0]], 'Lm': [round(c, 4) for c in ROWS[m//2][-1]],
            'H1': [round(c, 4) for c in ROWS[-1][0]], 'L1': [round(c, 4) for c in ROWS[-1][-1]]}

if MPG['GLARE'].get('v7'):
    # v1.4 (2026-10-11): glareshield v7 builds its own end pieces (glare_v7.py: CKPT_GSEar_<s> lining, trim, soffit end) and, with the
    # cockpit registration (_register.py), its lip runs into the windshield corner - the skirt / piping / wedge and the coaming cap are
    # not built; any left from v1.3 are removed.
    for _n in ('CKPT_WSFrame_L', 'CKPT_WSFrame_R', 'CKPT_WSCap_L', 'CKPT_WSCap_R'): kill(_n)
    result = {'skipped': 'glareshield v7 - ends built by glare_v7.py'}
else:
    result = {tag: side(sg, tag) for sg, tag in ((1, 'L'), (-1, 'R'))}
    result.update({'cap_'+tag: cap_side(sg, tag) for sg, tag in ((1, 'L'), (-1, 'R'))})
