# DO328JET glareshield pass gs8 (2026-10-20) - REVIEW BUILD patch.  Runs on whatever session executes it (background render patch via
# _gs8_rend.py, or the live session for the apply after the author's OK).  Never saves.  No os.remove.
#   1. outer face sections angled: outboard of the crease at |BL| u_c the navy face turns psi deg (outboard end FORWARD) - the chrono /
#      WARN-CAUTN / GS CNCL sections face slightly outboard (photo finding 5, glareshield_gs8_status.md).  CKPT_Glareshield ring roles
#      0 (face bottom) / 1 (face top) move along y, clamped c_glass behind the windshield's inner surface and, at the ends, c_bead behind
#      the closeout's black bead (so the face ends on the bead along the windshield, as the photos show); bead / coaming / deck stay.
#   2. items on the outer sections (GS_Chrono_*, GS_MWC_*, GS_GSCNCL_*) rigidly onto the angled plane (rotation about the crease line).
#   3. soffit (CKPT_GS_Soffit): split at |BL| u_c, rear edge follows the new face bottom (ruled) -> centre facet + two outer facets;
#      flood housings (GS_UnderLights / GS_FloodLens_Lit, |BL| > 0.3) re-seated on the new facet.
#   4. closeouts (CKPT_GSCloseout_L/R): navy chin between the bead and the face bottom follows the face bottom (scaled towards the bead).
#   5. CKPT_Panel: the 4 top-edge corners that stood 5.3-5.8 cm aft of the panel plane (a wedge hiding the red warning panel and the
#      FLAPS OVR / COM1 HOT / TCAS ALRT row) back onto the DU / panel plane.
#   6. WARN/CAUTN + GS CNCL switch-lights: silver bezel -> dark bezel (the author).
#   v3 (step 2): bead polyline + tongue end XT from the end-piece JSON (ARGS 'ep'); outboard of the tongue the coaming brow is pulled
#      onto the glass as a seal strip and the face strip folds in under it; closeouts replaced by the end piece mesh.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = globals().get('ARGS', {}) or {}
PSI = math.radians(A_.get('psi', 12.0)); UC = A_.get('u_c', 0.22); TP = math.tan(PSI)
CG = A_.get('c_glass', 0.010); CB = A_.get('c_bead', 0.006); YJ = A_.get('y_junction', 3.146)
BEZ_MAT = A_.get('bezel_mat', 'M_FGP_Bezel')
R_ = {'psi': math.degrees(PSI), 'u_c': UC}
O = Vector((0.0, 3.36611, 2.9383)); YF = Vector((0.0, -0.2601, 0.96558)); ZF = Vector((0.0, 0.96558, 0.2601))
def yface(z): return O.y - (ZF.z/ZF.y)*(z - O.z)                      # flat (centre) face plane
# ---- windshield inner surface
dg = bpy.context.evaluated_depsgraph_get()
def bvh_world(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
GT = bvh_world(bpy.data.objects['GLASS_Cockpit'])
def glass_y(x, z):
    o = Vector((x, 2.70, z)); d = Vector((0.0, 1.0, 0.0)); best = None
    for _ in range(8):
        h = GT.ray_cast(o, d, 3.62-o.y)
        if h[0] is None: break
        best = h[0].y; o = h[0]+d*1e-4
    return best
# ---- black bead (gs8 step 2 v3): polyline from the end-piece JSON (photo cameras uhq / blue): wedge tip TIP, nearly level along the
#      tongue's lower edge, curls up into the seal at the tongue end XT.  Outboard of XT the coaming brow (ring roles 2..8) is pulled
#      forward onto the glass (seal strip) and the face strip (roles 0/1) folds in under it; the end piece box sits below.
import json as _json
D_ = _json.load(open(A_['ep'], encoding='utf-8')) if A_.get('ep') else None
if D_ and D_.get('bead'):
    BEADP = [tuple(p) for p in D_['bead']]; XT = D_['XT']
else:
    BEADP = [tuple(A_.get('tip', (0.465, 3.240, 2.848))), tuple(A_.get('T', (0.609, 3.362, 2.900)))]; XT = BEADP[-1][0]
BLEV = [BEADP[0]]
for p in BEADP[1:]:
    if p[0] > BLEV[-1][0]: BLEV.append(p)
    else: break
BT = BEADP[0]; BA = (XT, 0.0, 0.0)
def bead_pt(ax):
    ax = min(max(ax, BLEV[0][0]), BLEV[-1][0])
    for a, b in zip(BLEV[:-1], BLEV[1:]):
        if a[0] <= ax <= b[0]:
            t = (ax-a[0])/(b[0]-a[0]); return (a[1]+t*(b[1]-a[1]), a[2]+t*(b[2]-a[2]))
    return (BLEV[-1][1], BLEV[-1][2])
def bead_y(ax): return bead_pt(ax)[0]
def smooth(t): t = min(1.0, max(0.0, t)); return t*t*(3-2*t)
def fb_new(x, y, z, role):
    """new (y, z) of a face vertex (role 0 bottom / 1 top) at BL x, height z, old y  (|x| <= XT; outboard handled with the brow)"""
    ax = abs(x)
    if ax <= UC+1e-6: return y, z
    yn = y-(ax-UC)*TP
    g = glass_y(x, z)
    if g is not None: yn = max(yn, g+CG)
    zn = z
    if role == 0 and BT[0] <= ax <= BA[0]:
        by, bz = bead_pt(ax); yn = max(yn, by+CB); zn = max(z, bz+0.004)
    if role == 1 and BT[0] <= ax <= BA[0]:
        zn = max(z, bead_pt(ax)[1]+0.006)
    return min(yn, y) if ax <= BA[0] else yn, zn
# ================================================================ 1. CKPT_Glareshield face
gs = bpy.data.objects['CKPT_Glareshield']; me = gs.data; mw = gs.matrix_world; mi = mw.inverted()
rings = {}
for v in me.vertices:
    rings.setdefault(round((mw @ v.co).x, 4), []).append(v.index)
FB = {}                                                          # BL -> (old y, new y, z) of the face bottom
n_moved = 0; bad = 0
n_brow = 0
for x, idx in rings.items():
    idx.sort()
    if len(idx) != 11: bad += 1; continue
    ax = abs(x); P = [mw @ me.vertices[i].co for i in idx]; N = [p.copy() for p in P]
    w = smooth((ax-(XT-0.025))/0.03)
    if w > 0:                                                         # brow -> seal strip on the glass
        g2 = glass_y(x, P[2].z); dy = max(0.0, P[2].y-(g2+0.006))*w if g2 is not None else 0.0
        for r in range(2, 9):
            g = glass_y(x, P[r].z); N[r].y = max(P[r].y-dy, (g+0.004) if g is not None else -9.0)
        kz = 1.0-0.55*smooth((ax-XT)/0.02)                            # seal strip ~half the brow height (photos: thin seal)
        for r in range(3, 9):
            g0 = glass_y(x, N[r].z); zn = N[2].z+(N[r].z-N[2].z)*kz; g1 = glass_y(x, zn)
            if g0 is not None and g1 is not None: N[r].y = g1+(N[r].y-g0)
            N[r].z = zn
    if ax > XT:                                                       # face strip folds in under the seal strip
        N[1] = N[2]+Vector((0.0, -0.001, -0.0015)); N[0] = N[2]+Vector((0.0, -0.002, -0.003))
    else:
        for role in (0, 1):
            yn, zn = fb_new(P[role].x, P[role].y, P[role].z, role); N[role] = Vector((P[role].x, yn, zn))
        if w > 0: N[1].y = min(N[1].y, N[2].y-0.001)
    FB[x] = (P[0].y, N[0].y, P[0].z)
    for r in range(0, 9):
        if (N[r]-P[r]).length > 1e-7:
            me.vertices[idx[r]].co = mi @ N[r]; n_moved += 1; n_brow += (r >= 2)
me.update()
R_['glareshield'] = dict(moved=n_moved, brow=n_brow, rings=len(rings), bad_rings=bad, XT=XT)
XS = sorted(FB)
def fb_delta(x):
    """face-bottom displacement (new-old, y) at BL x, interpolated between rings"""
    if x <= XS[0]: return FB[XS[0]][1]-FB[XS[0]][0]
    if x >= XS[-1]: return FB[XS[-1]][1]-FB[XS[-1]][0]
    for a, b in zip(XS[:-1], XS[1:]):
        if a <= x <= b:
            t = (x-a)/(b-a) if b > a else 0.0
            return (1-t)*(FB[a][1]-FB[a][0])+t*(FB[b][1]-FB[b][0])
def fb_old(x):
    for a, b in zip(XS[:-1], XS[1:]):
        if a <= x <= b:
            t = (x-a)/(b-a) if b > a else 0.0; return (1-t)*FB[a][0]+t*FB[b][0]
    return FB[XS[0]][0] if x < XS[0] else FB[XS[-1]][0]
# ================================================================ 2. items on the outer sections (rigid)
def crease_rot(side):
    Xo = Vector((side, 0.0, 0.0)); X1 = Vector((side, -TP, 0.0)); X1 = (X1-X1.dot(YF)*YF).normalized()
    Z1 = X1.cross(YF).normalized()
    if Z1.dot(ZF) < 0: Z1 = -Z1
    Z0 = Xo.cross(YF).normalized()
    if Z0.dot(ZF) < 0: Z0 = -Z0
    M0 = Matrix((Xo, YF, Z0)).transposed(); M1 = Matrix((X1, YF, Z1)).transposed()
    Rm = (M1 @ M0.transposed()).to_4x4(); Q = Vector((side*UC, O.y, O.z))
    return Matrix.Translation(Q) @ Rm @ Matrix.Translation(-Q)
ROT = {1: crease_rot(1.0), -1: crease_rot(-1.0)}
items = []
for nm in ('GS_Chrono_L', 'GS_MWC_L', 'GS_GSCNCL_L', 'GS_Chrono_R', 'GS_MWC_R', 'GS_GSCNCL_R'):
    o = bpy.data.objects.get(nm)
    if not o or o.parent: continue
    s = 1 if o.matrix_world.translation.x > 0 else -1
    o.matrix_world = ROT[s] @ o.matrix_world; items.append(nm)
R_['items'] = items
# ================================================================ 3. soffit + flood housings
so = bpy.data.objects['CKPT_GS_Soffit']; sm = so.data; smw = so.matrix_world; smi = smw.inverted()
bm = bmesh.new(); bm.from_mesh(sm)
for xc in (UC, -UC):
    co = smi @ Vector((xc, 3.2, 2.87)); no = (smi.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=co, plane_no=no)
bm.to_mesh(sm); bm.free(); sm.update()
def soff_t(p):
    yo = fb_old(abs(p.x)) if abs(p.x) <= XS[-1] else 3.379
    return max(0.0, min(1.0, (p.y-YJ)/max(1e-6, yo-YJ)))
ns = 0
for v in sm.vertices:
    p = smw @ v.co; ax = abs(p.x)
    if ax <= UC+1e-6: continue
    d = fb_delta(ax)*soff_t(p)
    if abs(d) > 1e-7: v.co = smi @ Vector((p.x, p.y+d, p.z)); ns += 1
sm.update(); R_['soffit'] = dict(moved=ns, verts=len(sm.vertices))
def soffit_frame(x, t, new):
    """point / frame on the soffit (top surface) at BL x, param t (old or new rear edge)"""
    F = Vector((x, YJ, 2.856)); Ro = Vector((x, fb_old(abs(x)), 2.8915))
    Rr = Ro+Vector((0, fb_delta(abs(x)) if new else 0.0, 0))
    e2 = (Rr-F).normalized(); s = 1 if x > 0 else -1
    dydx = (-TP*t*s) if (new and abs(x) > UC) else 0.0
    e1 = Vector((1.0, dydx, 0.0)).normalized(); n = e1.cross(e2).normalized()
    if n.z > 0: n = -n
    e1 = e2.cross(n).normalized()
    return F+(Rr-F)*t, Matrix((e1, e2, n)).transposed()
fl = {}
for nm in ('GS_UnderLights', 'GS_FloodLens_Lit'):
    o = bpy.data.objects.get(nm)
    if not o: continue
    m = o.data; omw = o.matrix_world; omi = omw.inverted(); cnt = 0
    for s in (1, -1):
        idx = [v.index for v in m.vertices if (omw @ v.co).x*s > 0.30]
        if not idx: continue
        P = [omw @ m.vertices[i].co for i in idx]; c0 = sum(P, Vector())/len(P)
        t = soff_t(c0); p0, M0 = soffit_frame(c0.x, t, False); p1, M1 = soffit_frame(c0.x, t, True)
        Rm = M1 @ M0.transposed(); c1 = c0+(p1-p0)
        for i, p in zip(idx, P): m.vertices[i].co = omi @ (c1+Rm @ (p-c0)); cnt += 1
    m.update(); fl[nm] = cnt
R_['floods'] = fl
# ================================================================ 4. closeouts -> end pieces (gs8 step 2) or chin squeeze (gs8a)
co_ = {}
EPJ = A_.get('ep')
if EPJ:
    import json as _json
    D_ = _json.load(open(EPJ, encoding='utf-8'))
    for nm, sx in (('CKPT_GSCloseout_L', 1.0), ('CKPT_GSCloseout_R', -1.0)):
        o = bpy.data.objects.get(nm)
        if not o: continue
        omi = o.matrix_world.inverted()
        Vw = [Vector((sx*p[0], p[1], p[2])) for p in D_['verts']]
        Fs = [list(f) if sx > 0 else list(reversed(f)) for f in D_['faces']]
        me_new = bpy.data.meshes.new(nm+'_gs8ep')
        me_new.from_pydata([tuple(omi @ p) for p in Vw], [], Fs)
        for mn in D_['matnames']:
            me_new.materials.append(bpy.data.materials.get(mn))
        for pl, mi_ in zip(me_new.polygons, D_['mats']): pl.material_index = mi_; pl.use_smooth = True
        me_new.validate(); me_new.update()
        old = o.data; o.data = me_new; co_[nm] = dict(verts=len(me_new.vertices), faces=len(me_new.polygons), old=old.name)
    R_['closeouts'] = co_
for nm in (() if EPJ else ('CKPT_GSCloseout_L', 'CKPT_GSCloseout_R')):
    o = bpy.data.objects.get(nm)
    if not o: continue
    m = o.data; omw = o.matrix_world; omi = omw.inverted(); cnt = 0; inv = 0
    for v in m.vertices:
        p = omw @ v.co; ax = abs(p.x)
        if ax < BT[0]-0.002 or ax > BA[0]+0.02: continue
        yb = bead_y(min(ax, BA[0]))+CB; yo = fb_old(ax)
        if p.y <= yb or p.z > 2.905: continue
        w = max(0.0, min(1.0, (p.y-yb)/max(1e-6, yo-yb)))
        d = fb_delta(ax)*w
        if abs(d) > 1e-7:
            yn = max(p.y+d, yb); v.co = omi @ Vector((p.x, yn, p.z)); cnt += 1
    m.update(); co_[nm] = cnt
if not EPJ: R_['closeouts'] = co_
# ================================================================ 5. panel top corners onto the panel plane
pn = bpy.data.objects['CKPT_Panel']; pm = pn.data; pmw = pn.matrix_world; pmi = pmw.inverted(); fixed = []
def yplane(z): return 3.167-0.140535*(z-2.703)
for v in pm.vertices:
    p = pmw @ v.co
    if p.z > 2.84 and p.y > yplane(p.z)+0.004:
        v.co = pmi @ Vector((p.x, yplane(p.z), p.z)); fixed.append(v.index)
pm.update(); R_['panel_top'] = fixed
# ================================================================ 6. switch-light bezels dark
bz = []
mat = bpy.data.materials.get(BEZ_MAT)
for nm in ('GS_MWC_L', 'GS_MWC_R', 'GS_GSCNCL_L', 'GS_GSCNCL_R'):
    o = bpy.data.objects.get(nm)
    if not o or not mat: continue
    if o.data.users > 1: o.data = o.data.copy()
    for i, ms in enumerate(o.data.materials):
        if ms and ms.name == 'M_OH_BezelSilver': o.data.materials[i] = mat; bz.append(nm)
R_['bezels'] = bz
# ================================================================ checks
mins = []
for x in sorted(FB):
    if abs(x) <= UC: continue
    yo, yn, z = FB[x]; g = glass_y(x, z)
    mins.append((round(x, 3), round(yn, 4), round((yn-g) if g else 9.0, 4), round(yn-yo, 4)))
R_['face_bottom'] = [m for m in mins if m[0] > 0][::4]
RESULT = R_
