# DO328JET - BAGGAGE COMPARTMENT interior (v0.38, 2026-10-10).  exec() in Blender (via _genrun.make('build_cargo.py', ...)).
# the author (9 photos of a real aircraft's compartment): "Here's some reference pics of the cargo area. We don't need the stuff under the floor
# modeled or that access panel to be removable".  Everything here is fitted to those photos + the FCOM baggage figures (nets, lamps,
# tie-down colour code) and the existing exterior (FUS_Body inner skin, CUT_DOOR_Baggage_L outline, DOOR_Baggage_L plug + its animation).
# Dimensions are ESTIMATED from the photos unless noted; nothing here is copied from another product.
#
# Layout (world: x = BL +LH, y = STA +aft, z = WL):
#   forward wall  LH (x >= -0.02) face STA 15.347 (in front of CAB_PartitionAft), RH face STA 15.405 (aft of the lav, CAB_LavShell 15.400)
#                 step return at BL -0.02, corner trim, quarter-round molding round the arch, 2 x 3 decompression panel lower LH (+ placard),
#                 stowed door net (light blue, 5 hooks on BL 0.27, white aft bar leaning at the step)
#   lower floor   WL 1.895 (door sill) STA 15.33 -> 16.17;  riser at STA 16.17 with the INSTALLED under-floor access panel (static)
#   raised floor  WL 2.225, STA 16.17 -> 17.855 (aft partition, flat, white 4 x 2 decompression grid)
#   lining        0.085 inside the inner skin (hides CAB_Frames, 0.067-0.075 deep), hole = x-projection of the door cut-out
#   jamb          tunnel from the lining to the skin along the cut-out outline, metal sill, navy stops / white guides, tan end face
#                 under the raised floor at the aft jamb
#   ceiling       2 square lamps on the centreline (STA 15.90 / 17.30), 12-hole perforation cluster, panel seams + screws
#   barrier net   dark blue, bunched (tent) from a ceiling fitting near BL -0.13 / STA 16.38 to the raised floor
#   tie-downs     cups with colour-coded rims (FCOM: red barrier net, grey door net, green restraint), barrier-net wall fittings
#   door liner    DOOR_BaggageLiner_L (child of DOOR_Baggage_L, EXT_Doors): rim with a gap for the arm fitting, 2 ribs, seal, red strips,
#                 stop lugs; inner faces of the plug re-coloured.  Depth limited by the open-door clearance to the skin (frame 100).
#   fin trim      CUT_BagInterior (closed, lining + 4 mm) -> Boolean 'BagTrim' on EMP_Fin / EMP_DorsalFin (their roots reached inside)
#   occluder      INT_EnvOccluder rebuilt to end at the partition (stepped: LH STA 15.335, RH 15.390) so the compartment gets daylight
#   CAB_PartitionAft modifier 'Door' (the v0.1x INFERRED doorway) disabled: the photos show a closed forward wall.
import bpy, bmesh, math, time, random
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
T0 = time.time(); V3 = Vector
sc = bpy.context.scene; F0 = sc.frame_current; sc.frame_set(0)

# ------------------------------------------------------------------ constants (m)
ZC = 2.55; INSET = 0.085
Y_LB, Y_LF = 15.326, 15.347          # LH forward wall slab (back / face)
Y_RB, Y_RF = 15.401, 15.405          # RH forward wall slab (lav aft wall at 15.400)
X_STEP = -0.020
Y_STEP = 16.170; Z_F1 = 1.895; Z_F2 = 2.225; Y_AFT = 17.855
DO = dict(y0=15.325, y1=16.275, z0=1.875, z1=3.475, r=0.12)          # CUT_DOOR_Baggage_L (x-extruded rounded rectangle)
DD = dict(y0=15.330, y1=16.270, z0=1.880, z1=3.470, r=0.115)         # the plug door outline (5 mm inside)

PAL = {'M_BagLiner': ((0.50, 0.39, 0.21, 1), 0.75, 0.0), 'M_BagFloor': ((0.40, 0.33, 0.21, 1), 0.85, 0.0),
       'M_BagRiser': ((0.66, 0.60, 0.46, 1), 0.7, 0.0), 'M_BagTrim': ((0.66, 0.58, 0.42, 1), 0.6, 0.0),
       'M_BagNosing': ((0.75, 0.72, 0.62, 1), 0.45, 0.3), 'M_BagPanel': ((0.40, 0.12, 0.035, 1), 0.55, 0.0),
       'M_BagNet': ((0.02, 0.12, 0.42, 1), 0.8, 0.0), 'M_BagNetLight': ((0.10, 0.40, 0.68, 1), 0.8, 0.0),
       'M_BagSill': ((0.55, 0.56, 0.58, 1), 0.35, 0.8), 'M_BagStop': ((0.04, 0.06, 0.14, 1), 0.5, 0.0),
       'M_BagWhite': ((0.80, 0.80, 0.78, 1), 0.5, 0.0), 'M_BagGrey': ((0.45, 0.46, 0.47, 1), 0.4, 0.6),
       'M_BagCup': ((0.05, 0.05, 0.055, 1), 0.6, 0.3), 'M_BagRimRed': ((0.55, 0.04, 0.03, 1), 0.5, 0.0),
       'M_BagRimGreen': ((0.05, 0.35, 0.08, 1), 0.5, 0.0), 'M_BagRimGrey': ((0.35, 0.36, 0.37, 1), 0.45, 0.4),
       'M_BagLens': ((0.85, 0.85, 0.80, 1), 0.2, 0.0), 'M_BagScrew': ((0.62, 0.62, 0.60, 1), 0.35, 0.8),
       'M_BagSeam': ((0.30, 0.235, 0.13, 1), 0.8, 0.0), 'M_BagRedTape': ((0.60, 0.05, 0.05, 1), 0.5, 0.0),
       'M_BagDoorLiner': ((0.62, 0.56, 0.42, 1), 0.6, 0.0), 'M_BagSeal': ((0.02, 0.02, 0.02, 1), 0.7, 0.0),
       'M_BagLabel': ((0.85, 0.85, 0.82, 1), 0.5, 0.0), 'M_BagInk': ((0.03, 0.03, 0.03, 1), 0.5, 0.0)}
PALETTE.update({k: v[0] for k, v in PAL.items()})
for k, (c, rg, mt) in PAL.items():
    m = mat(k); m.diffuse_color = c; m.roughness = rg; m.metallic = mt

C_CAB = bpy.data.collections['INT_Cabin']; C_BAG = coll('INT_Baggage', C_CAB); clear_coll(C_BAG)
C_DOORS = bpy.data.collections['EXT_Doors']
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for n in ('DOOR_BaggageLiner_L', 'CUT_BagInterior'): kill(n)
for n in ('EMP_Fin', 'EMP_DorsalFin'):                      # rebuild-safe: sample the skin / fins without the old trim
    o = bpy.data.objects.get(n)
    if o and o.modifiers.get('BagTrim'): o.modifiers.remove(o.modifiers['BagTrim'])
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
OUT = {'warn': []}

# ------------------------------------------------------------------ inner skin r(STA, elevation) about (BL 0, WL ZC), RH side (no cut-outs)
BODY = bpy.data.objects['FUS_Body']; BE = BODY.evaluated_get(dg); BMW = BODY.matrix_world; BMi = BMW.inverted()
TY = [15.26+0.04*i for i in range(70)]; TP = [-90+2*k for k in range(91)]
def _cast(y, ph):
    t = math.radians(ph); d = V3((-math.cos(t), 0.0, math.sin(t)))
    ok, loc, n, fi = BE.ray_cast(BMi @ V3((0.0, y, ZC)), (BMi.to_3x3() @ d).normalized(), distance=3.0)
    if not ok: return None
    p = BMW @ loc; return math.hypot(p.x, p.z-ZC)
RT = [[_cast(y, p) for p in TP] for y in TY]
nmiss = 0
for i in range(len(TY)):
    for j in range(len(TP)):
        if RT[i][j] is None:
            nmiss += 1; k = 1
            while RT[i][j] is None and k < 10:
                for jj in (j-k, j+k):
                    if 0 <= jj < len(TP) and RT[i][jj] is not None: RT[i][j] = RT[i][jj]; break
                k += 1
OUT['skin_miss'] = nmiss
def rs(y, ph):
    fy = (y-TY[0])/0.04; i = max(0, min(len(TY)-2, int(math.floor(fy)))); u = min(1.0, max(0.0, fy-i))
    fp = (max(-90.0, min(90.0, ph))+90.0)/2.0; j = max(0, min(len(TP)-2, int(math.floor(fp)))); v = min(1.0, max(0.0, fp-j))
    a = RT[i][j]*(1-v)+RT[i][j+1]*v; b = RT[i+1][j]*(1-v)+RT[i+1][j+1]*v
    return a*(1-u)+b*u
def rpsi(y, psi): return rs(y, psi if psi <= 90.0 else 180.0-psi)       # psi: 0 = LH side, 90 = top, 180 = RH side, -90 = bottom
def P(y, psi, off):
    r = rpsi(y, psi)-off; t = math.radians(psi); return V3((r*math.cos(t), y, ZC+r*math.sin(t)))
def NIN(psi):
    t = math.radians(psi); return V3((-math.cos(t), 0.0, -math.sin(t)))
def psi_z(y, z, off):
    lo, hi = -90.0, 90.0
    for _ in range(42):
        m = 0.5*(lo+hi)
        if ZC+(rs(y, m)-off)*math.sin(math.radians(m)) < z: lo = m
        else: hi = m
    return 0.5*(lo+hi)
def x_z(y, z, off):
    p = psi_z(y, z, off); return (rs(y, p)-off)*math.cos(math.radians(p))
def psi_xt(y, x, off):                                   # upper arc: polar angle where the surface reaches BL x
    lo, hi = 0.0, 180.0
    for _ in range(42):
        m = 0.5*(lo+hi)
        if (rpsi(y, m)-off)*math.cos(math.radians(m)) > x: lo = m
        else: hi = m
    return 0.5*(lo+hi)
def fr(o, Z, up=V3((0, 0, 1))):
    Z = V3(Z).normalized(); Y = up-Z*up.dot(Z)
    if Y.length < 1e-6: Y = V3((0, 1, 0))-Z*Z.y
    Y.normalize(); X = Y.cross(Z)
    M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = V3(o); return M
def frange(a, b, step):
    n = max(1, int(math.ceil((b-a)/step-1e-9))); return [a+(b-a)*k/n for k in range(n+1)]
def outline_yz(y0, y1, z0, z1, r, nc=8, step=0.05):
    """rounded rectangle in the (y, z) plane, CCW (bottom edge towards +y first), straight edges subdivided"""
    arcs = []
    for cy, cz, a0 in ((y1-r, z0+r, -90), (y1-r, z1-r, 0), (y0+r, z1-r, 90), (y0+r, z0+r, 180)):
        arcs.append([(cy+r*math.cos(math.radians(a0+90*k/nc)), cz+r*math.sin(math.radians(a0+90*k/nc))) for k in range(nc+1)])
    pts = []
    for i, arc in enumerate(arcs):
        pts += arc; e = arc[-1]; nx = arcs[(i+1) % 4][0]
        n = max(1, int(round(math.hypot(nx[0]-e[0], nx[1]-e[1])/step)))
        pts += [(e[0]+(nx[0]-e[0])*k/n, e[1]+(nx[1]-e[1])*k/n) for k in range(1, n)]
    return pts
def slab_rows(mb, rows, zt, zb, mname, nu=12):
    top = [[(xa+(xb-xa)*j/nu, y, zt) for j in range(nu+1)] for (y, xa, xb) in rows]
    bot = [[(x, y, zb) for (x, y, _) in row] for row in top]
    V, F = shell_patch(lambda i, j: top[i][j], lambda i, j: bot[i][j], range(len(rows)), range(nu+1))
    mb.add(V, F, mname, smooth=False)
def plate_y(mb, poly, y0, y1, mname):
    """planar slab between STA y0 and y1 from a star-shaped (x, z) polygon (fan from the centroid)"""
    n = len(poly); cx = sum(p[0] for p in poly)/n; cz = sum(p[1] for p in poly)/n
    V = [(x, y0, z) for x, z in poly]+[(cx, y0, cz)]+[(x, y1, z) for x, z in poly]+[(cx, y1, cz)]
    c0, c1 = n, 2*n+1; F = []
    for i in range(n):
        j = (i+1) % n
        F.append((c0, j, i)); F.append((c1, n+1+i, n+1+j)); F.append((i, j, n+1+j, n+1+i))
    mb.add(V, F, mname, smooth=False)
def box(mb, x0, x1, y0, y1, z0, z1, mname):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    mb.add(V, F, mname, smooth=False)
def ribbon(mb, pts, sides, w, mname):
    V = []; F = []
    for p, s in zip(pts, sides): V += [tuple(p-s*w/2), tuple(p+s*w/2)]
    for i in range(len(pts)-1): F.append((2*i, 2*i+1, 2*i+3, 2*i+2))
    mb.add(V, F, mname, smooth=True)
def disc_on(mb, p, nrm, r, h, mname, n=12, up=V3((0, 0, 1))):
    Acc(fr(p, nrm, up), mb).add(prism(circ(r*1000, n), -0.5, h*1000, mats=(mname, mname, mname)))

# ================================================================== 1. LINING (two closed thin shells, door hole by Boolean)
NUP, NLO = 84, 8
def ring_psis(y, low):
    pu = psi_z(y, Z_F2, INSET); ps = [pu+(180.0-2*pu)*k/NUP for k in range(NUP+1)]
    if low:
        pl = psi_z(y, Z_F1, INSET); lo = [pl+(pu-pl)*k/NLO for k in range(NLO)]
        ps = lo+ps+[180.0-p for p in reversed(lo)]
    return ps
def lining_solid(mb, yspecs, low):
    rings = []
    for ys in yspecs:
        yl, yr = ys if isinstance(ys, tuple) else (ys, ys)
        inner = []; outer = []
        for p in ring_psis(yl, low):
            y = yl if P(yl, p, INSET).x >= X_STEP else yr
            inner.append(P(y, p, INSET)); outer.append(P(y, p, INSET-0.004))
        rings.append(inner+outer[::-1])
    n = len(rings[0]); V = [tuple(v) for r in rings for v in r]; F = []
    for i in range(len(rings)-1):
        for k in range(n): F.append((i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k))
    m = n//2
    for i in (0, len(rings)-1):
        for k in range(m-1): F.append((i*n+k, i*n+k+1, i*n+(n-2-k), i*n+(n-1-k)))
    mb.add(V, F, 'M_BagLiner', smooth=True)
ys_f = [(15.330, 15.398)]+frange(15.400, Y_STEP, 0.05)
ys_a = frange(Y_STEP, Y_AFT+0.008, 0.05)
L1 = MB(); lining_solid(L1, ys_f, True)
L2 = MB(); lining_solid(L2, ys_a, False)
OLc = outline_yz(DO['y0'], DO['y1'], DO['z0'], DO['z1'], DO['r'], nc=8, step=0.04)
CUT = MB(); nO = len(OLc)
CUT.add([(0.15, y, z) for y, z in OLc]+[(1.6, y, z) for y, z in OLc],
        [(k, (k+1) % nO, nO+(k+1) % nO, nO+k) for k in range(nO)]+[tuple(reversed(range(nO))), tuple(range(nO, 2*nO))], 'M_BagLiner')
L1 = bool_cut(L1, CUT, C_BAG, '_BAGL1'); L2 = bool_cut(L2, CUT, C_BAG, '_BAGL2')
L1.merge(L2); o_lin = L1.build('BAG_Lining', C_BAG)
for pg in o_lin.data.polygons: pg.use_smooth = True

# ================================================================== 2. JAMB (tunnel, sill, end face, stops)
J = MB()
OL = outline_yz(DO['y0'], DO['y1'], DO['z0'], DO['z1'], DO['r'], nc=8, step=0.03)
tin = []; tout = []
Y_JF = Y_LF-0.0005                                           # forward jamb face just aft of CAB_PartitionAft (aft face 15.345)
for y, z in OL:
    yc = max(y, Y_JF); tin.append(V3((x_z(yc, z, INSET), yc, z))); tout.append(V3((x_z(yc, z, -0.001), yc, z)))
n = len(OL); V = [tuple(v) for v in tin]+[tuple(v) for v in tout]
J.add(V, [(n+k, n+(k+1) % n, (k+1) % n, k) for k in range(n)], 'M_BagTrim', smooth=False)        # normals into the opening
# metal sill over the lower-floor stretch of the bottom edge
rows = [(y, x_z(y, Z_F1, INSET)-0.025, x_z(y, DO['z0'], -0.001)) for y in frange(DO['y0']+DO['r'], DO['y1']-DO['r'], 0.05)]
slab_rows(J, rows, Z_F1+0.003, DO['z0']+0.001, 'M_BagSill', nu=4)
# tan end face under the raised floor where it meets the door opening (STA 16.17 -> aft jamb)
def zbot(y):
    yc = DO['y1']-DO['r']
    if y <= yc: return DO['z0']
    return DO['z0']+DO['r']-math.sqrt(max(0.0, DO['r']**2-(y-yc)**2))
EY = frange(Y_STEP, DO['y1'], 0.02); G = []
for y in EY:
    zb = zbot(y); G.append([V3((x_z(y, z, INSET-0.001), y, z)) for z in [zb+(Z_F2-zb)*k/6 for k in range(7)]])
Vg, Fg = grid([[tuple(p) for p in r] for r in G]); J.add(Vg, [tuple(reversed(f)) for f in Fg], 'M_BagRiser', smooth=False)   # faces +x
# stops (navy) / guides (white) on the fwd + aft jamb walls, header blocks on the top jamb
STOPS = []
for yj, sg, zs in ((Y_JF, +1, ((2.20, 'M_BagStop'), (2.48, 'M_BagWhite'), (2.75, 'M_BagStop'), (3.02, 'M_BagWhite'), (3.30, 'M_BagStop'))),
                   (DO['y1'], -1, ((2.20, 'M_BagStop'), (2.45, 'M_BagWhite'), (3.02, 'M_BagWhite'), (3.30, 'M_BagStop')))):
    for zc_, mn in zs:
        xi = x_z(yj, zc_, INSET); y0, y1 = sorted((yj, yj+sg*0.022))
        box(J, xi+0.002, xi+0.018, y0, y1, zc_-0.022, zc_+0.022, mn); STOPS.append((xi+0.018, y0, y1, zc_))
for yh in (15.62, 15.98):
    xi = x_z(yh, DO['z1'], INSET); box(J, xi+0.003, xi+0.033, yh-0.02, yh+0.02, DO['z1']-0.018, DO['z1']+0.001, 'M_BagStop')
o_jamb = J.build('BAG_Jamb', C_BAG, recalc=False)
FR_ = bpy.data.objects.get('CAB_Frames'); nsnap = 0
if FR_ is not None and not FR_.modifiers:                   # idempotent: CAB_Frames' cut ends at the door top sat at WL ~3.458 (< 3.475)
    Mf = FR_.matrix_world; Mfi = Mf.inverted()
    for v in FR_.data.vertices:
        q = Mf @ v.co
        if DO['y0'] < q.y < DO['y1'] and q.x > 0.3 and 3.30 < q.z < DO['z1']+0.002:
            q.z = DO['z1']+0.003; v.co = Mfi @ q; nsnap += 1
    FR_.data.update()
OUT['frames_snapped'] = nsnap

# ================================================================== 3. FLOORS, RISER (installed access panel), NOSING
FL = MB()
slab_rows(FL, [(y, X_STEP, x_z(y, Z_F1, INSET-0.003)) for y in (Y_LB, 0.5*(Y_LB+Y_RB), Y_RB)], Z_F1, Z_F1-0.010, 'M_BagFloor', nu=8)
rows = [(y, -x_z(y, Z_F1, INSET-0.003), x_z(y, Z_F1, INSET-0.003)) for y in frange(Y_RB, Y_STEP+0.012, 0.05)]
slab_rows(FL, rows, Z_F1, Z_F1-0.010, 'M_BagFloor', nu=16)
yr = sorted(set([round(y, 4) for y in frange(Y_STEP, DO['y1'], 0.035)+frange(DO['y1'], Y_AFT+0.006, 0.05)]))
rows = [(y, -x_z(y, Z_F2, INSET-0.003), x_z(y, Z_F2, INSET if y <= DO['y1']+1e-4 else INSET-0.003)) for y in yr]
slab_rows(FL, rows, Z_F2, Z_F2-0.012, 'M_BagFloor', nu=16)
zr = frange(Z_F1-0.002, Z_F2-0.013, 0.055)
xl = [x_z(Y_STEP, z, INSET) for z in zr]; xrr = [-x_z(Y_STEP, z, INSET-0.003) for z in zr]
poly = [(x, z) for x, z in zip(xl, zr)]+[(x, z) for x, z in zip(reversed(xrr), reversed(zr))]
plate_y(FL, poly, Y_STEP, Y_STEP+0.015, 'M_BagRiser')
xa_, xb_ = -x_z(Y_STEP, Z_F2, INSET-0.002), x_z(Y_STEP, Z_F2, INSET)
box(FL, xa_, xb_, Y_STEP-0.003, Y_STEP+0.028, Z_F2, Z_F2+0.003, 'M_BagNosing')
xa2, xb2 = -x_z(Y_STEP, Z_F2-0.03, INSET-0.002), x_z(Y_STEP, Z_F2-0.03, INSET)
box(FL, xa2, xb2, Y_STEP-0.003, Y_STEP, Z_F2-0.030, Z_F2+0.003, 'M_BagNosing')
# installed access panel (0.90 x 0.25): light flange, orange-brown ribbed centre, fasteners.  Frame: X = +x, Y = up, Z = -y (out)
PNL = dict(xc=-0.10, zc=2.060, hx=450.0, hz=125.0)
W = fr((PNL['xc'], Y_STEP, PNL['zc']), V3((0, -1, 0)))
A = Acc(W, FL)
A.add(prism(rr_loop(PNL['hx'], PNL['hz'], 14, 3), -0.5, 4.0, mats=('M_BagWhite',)*3))
A.add(prism(rr_loop(PNL['hx']-24, PNL['hz']-24, 8, 3), 3.0, 5.5, mats=('M_BagPanel',)*3))
for k in range(5):                                          # stiffening ribs across the short side (photo: the panel lying on the floor)
    xk = -PNL['hx']+24+(2*PNL['hx']-48)*(k+1)/6
    Acc(W @ T(xk, 0, 0), FL).add(prism(rr_loop(7, PNL['hz']-32, 2, 1), 5.0, 8.0, mats=('M_BagPanel',)*3))
for k in range(8):                                          # fasteners on the flange: 8 along each long edge, 1 on each short edge
    xk = -PNL['hx']+12+(2*PNL['hx']-24)*k/7
    for zk in (-PNL['hz']+11, PNL['hz']-11):
        Acc(W @ T(xk, zk, 0), FL).add(prism(circ(3.2, 8), 3.5, 5.0, mats=('M_BagScrew',)*3))
for xk in (-PNL['hx']+11, PNL['hx']-11):
    Acc(W @ T(xk, 0, 0), FL).add(prism(circ(3.2, 8), 3.5, 5.0, mats=('M_BagScrew',)*3))
# tie-downs: cup + colour-coded rim (FCOM code: red = barrier net, grey = door net, green = cargo restraint)
def tiedown(mb, p, nrm, rim, up=V3((0, 1, 0))):
    A_ = Acc(fr(p, nrm, up), mb)
    A_.add(lathe([(0.3, 20.5), (0.3, 31.0), (1.6, 28.0), (1.6, 20.5), (0.3, 20.5)], n=16, mat=rim))
    A_.add(lathe([(0.2, 0.0), (0.2, 20.8), (0.5, 20.8), (0.5, 0.0)], n=16, mat='M_BagCup'))
    A_.add(prism(rr_loop(4.0, 14.0, 1.5, 1), 0.4, 2.2, mats=('M_BagGrey',)*3))
TD = []
for y in (15.58, 15.98):
    for x in (-0.55, 0.0, 0.55): TD.append((x, y, Z_F1, 'M_BagRimGrey' if x > 0.3 else 'M_BagRimGreen'))
for y in (16.32, 16.85, 17.35):
    for x in (-0.45, 0.0, 0.45): TD.append((x, y, Z_F2, 'M_BagRimRed' if y < 16.5 else 'M_BagRimGreen'))
for x in (-0.30, 0.30): TD.append((x, 17.75, Z_F2, 'M_BagRimGreen'))
for x, y, z, rim in TD: tiedown(FL, V3((x, y, z)), V3((0, 0, 1)), rim)
o_floor = FL.build('BAG_Floor', C_BAG)

# ================================================================== 4. WALLS: forward wall (LH / RH / step), aft partition, trims, decompression panels
WL = MB()
zb = Z_F1-0.003
pb = psi_z(Y_LF, zb, INSET); pt = psi_xt(Y_LF, X_STEP, INSET)
arcL = [pb+(pt-pb)*k/56 for k in range(57)]
plate_y(WL, [(X_STEP, zb)]+[(P(Y_LF, p, INSET).x, P(Y_LF, p, INSET).z) for p in arcL], Y_LB, Y_LF, 'M_BagLiner')
pbR = 180.0-psi_z(Y_RF, zb, INSET-0.003); ptR = psi_xt(Y_RF, X_STEP, INSET-0.003)
arcR = [ptR+(pbR-ptR)*k/56 for k in range(57)]
plate_y(WL, [(X_STEP, zb)]+[(P(Y_RF, p, INSET-0.003).x, P(Y_RF, p, INSET-0.003).z) for p in arcR], Y_RB, Y_RF, 'M_BagLiner')
ztop = P(0.5*(Y_LF+Y_RF), psi_xt(0.5*(Y_LF+Y_RF), -0.0175, INSET), INSET).z
box(WL, -0.019, -0.016, Y_LF, Y_RB, zb, ztop-0.002, 'M_BagLiner')                    # step return (over the lav side wall)
zt2 = P(Y_RF, psi_xt(Y_RF, -0.046, INSET), INSET).z-0.004
box(WL, -0.046, -0.013, Y_RF, Y_RF+0.003, zb, zt2, 'M_BagTrim')                       # corner angle
box(WL, -0.016, -0.013, Y_RF-0.030, Y_RF+0.003, zb, zt2, 'M_BagTrim')
def molding(mb, y0, psis, R=0.028, n=5):
    rows = []
    for p in psis:
        b = P(y0, p, INSET); nin = NIN(p)
        rows.append([tuple(b+nin*(R*math.cos(math.pi/2*k/n)+0.0015)+V3((0, R*math.sin(math.pi/2*k/n)+0.0015, 0))) for k in range(n+1)])
    Vm, Fm = grid(rows); mb.add(Vm, Fm, 'M_BagTrim', smooth=True)
pd = psi_z(Y_LF, DO['z1']+0.005, INSET)
molding(WL, Y_LF, [pd+(pt-pd)*k/14 for k in range(15)])
molding(WL, Y_RF, [ptR+(pbR-2.0-ptR)*k/52 for k in range(53)])
# aft partition (flat, at the raised floor) + white 4 x 2 decompression grid
zb2 = Z_F2-0.004; pa = psi_z(Y_AFT, zb2, INSET-0.003)
arcA = [pa+(180.0-2*pa)*k/90 for k in range(91)]
plate_y(WL, [(P(Y_AFT, p, INSET-0.003).x, P(Y_AFT, p, INSET-0.003).z) for p in arcA], Y_AFT, Y_AFT+0.012, 'M_BagLiner')
def dpanel(W_, hx, hy, cols, rows, pw, ph, pr, mname, label=None):
    pl = MB(); Acc(W_, pl).add(prism(rr_loop(hx, hy, 18, 3), -1.0, 8.0, mats=(mname,)*3))
    cu = MB()
    for i in range(cols):
        for j in range(rows):
            cx = -hx+(2*hx)*(i+0.5)/cols; cy = -hy+(2*hy)*(j+0.5)/rows
            Acc(W_ @ T(cx, cy, 0), cu).add(prism(rr_loop(pw/2, ph/2, pr, 3), 2.0, 12.0, mats=(mname,)*3))
    out = bool_cut(pl, cu, C_BAG, '_BAGDP')
    if label:
        lx, ly = label; Acc(W_ @ T(lx, ly, 0), out).add(prism(rr_loop(45, 17, 2, 1), 1.5, 2.6, mats=('M_BagLabel',)*3))
        for k, (w_, dy) in enumerate(((70, 6), (52, -5))):
            Acc(W_ @ T(lx, ly+dy, 0), out).add(prism(rr_loop(w_/2, 1.6, 0.5, 1), 2.4, 2.8, mats=('M_BagInk',)*3))
    return out
WL.merge(dpanel(fr((0.67, Y_LF, 2.32), V3((0, 1, 0))), 280.0, 300.0, 2, 3, 235.0, 160.0, 28.0, 'M_BagTrim', label=(140.0, 200.0)))
WL.merge(dpanel(fr((0.12, Y_AFT, Z_F2+0.72), V3((0, -1, 0))), 230.0, 120.0, 4, 2, 90.0, 90.0, 18.0, 'M_BagWhite'))
o_walls = WL.build('BAG_Walls', C_BAG)

# ================================================================== 5. NETS
NT = MB(); RNG = random.Random(328)
def clip_line(poly, p0, d):
    """Cyrus-Beck: parametric range of p0 + t d inside a convex CCW polygon (x, z)"""
    t0, t1 = -1e9, 1e9
    for i in range(len(poly)):
        a = poly[i]; b = poly[(i+1) % len(poly)]
        ex, ez = b[0]-a[0], b[1]-a[1]; nx, nz = ez, -ex           # outward normal of a CCW edge
        num = (p0[0]-a[0])*nx+(p0[1]-a[1])*nz; den = d[0]*nx+d[1]*nz
        if abs(den) < 1e-12:
            if num > 0: return None
            continue
        t = -num/den
        if den > 0: t1 = min(t1, t)
        else: t0 = max(t0, t)
    return (t0, t1) if t1-t0 > 0.02 else None
# door net, stowed flat on the LH forward wall: hooks on BL 0.27, aft bar leaning at the step
DN = [(0.355, 1.92), (0.355, 3.33), (0.01, 2.70), (0.25, 1.905)]                   # CCW: hook line up, top -> bar top -> bar foot
DN = DN if sum(DN[i][0]*DN[(i+1) % 4][1]-DN[(i+1) % 4][0]*DN[i][1] for i in range(4)) > 0 else DN[::-1]
def dn_y(x, z):
    u = min(1.0, max(0.0, (x-0.01)/0.345)); v = min(1.0, max(0.0, (z-1.905)/1.425))
    return Y_LF+0.010+0.030*math.sin(math.pi*u)*math.sin(math.pi*v)
for dx in (1.0, -1.0):
    d = V3((dx, 0, 1.25)).normalized(); nv = V3((-d.z, 0, d.x))
    cs = [q[0]*nv.x+q[1]*nv.z for q in DN]
    for c in frange(min(cs)+0.03, max(cs)-0.01, 0.085):
        p0 = (c*nv.x, c*nv.z); rg = clip_line(DN, p0, (d.x, d.z))
        if rg is None: continue
        ts = frange(rg[0]+0.004, rg[1]-0.004, 0.03); pts = []
        for t in ts:
            x, z = p0[0]+t*d.x, p0[1]+t*d.z; pts.append(V3((x, dn_y(x, z), z)))
        ribbon(NT, pts, [nv]*len(pts), 0.022, 'M_BagNetLight')
for a, b in ((DN[0], DN[1]), (DN[1], DN[2]), (DN[3], DN[0])):                  # hook line, top edge, floor edge (the bar side has the bar)
    pts = []; e = V3((b[0]-a[0], 0, b[1]-a[1])).normalized(); s = V3((-e.z, 0, e.x))
    for t in frange(0, 1, 0.04):
        x, z = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t; pts.append(V3((x, dn_y(x, z)+0.001, z)))
    ribbon(NT, pts, [s]*len(pts), 0.026, 'M_BagNetLight')
Vt, Ft = tube([(0.25, Y_LF+0.055, 1.912), (0.01, Y_LF+0.020, 2.70)], 0.011, n=10, smooth=False)
NT.add(Vt, Ft, 'M_BagWhite', smooth=True)
for z in frange(1.97, 3.32, (3.32-1.97)/4):
    box(NT, 0.340, 0.370, Y_LF, Y_LF+0.006, z-0.016, z+0.016, 'M_BagGrey')
    Vh, Fh = tube([(0.355, Y_LF+0.004, z-0.010), (0.355, Y_LF+0.020, z-0.004), (0.355, Y_LF+0.020, z+0.012)], 0.0035, n=6, seg=3)
    NT.add(Vh, Fh, 'M_BagGrey', smooth=True)
# barrier net, stowed: gathered against the RH wall (photo c6) - ceiling fitting, upper + lower RH wall fittings, raised-floor edge
yA = 16.40; xA = -0.13; pA = psi_xt(yA, xA, INSET); TA = P(yA, pA, INSET)+NIN(pA)*0.035
pB = 180.0-psi_z(16.32, 2.95, INSET); pC = 180.0-psi_z(16.30, 2.27, INSET)
QB = P(16.32, pB, INSET)+NIN(pB)*0.020; QC = P(16.30, pC, INSET)+NIN(pC)*0.020; QD = V3((-0.16, 16.24, Z_F2+0.004))
nrm = (QD-QC).cross(TA-QC).normalized()
if nrm.y > 0: nrm = -nrm                                    # bulge forward, towards the door / viewer
JIT = {}
def bn(s_, u):
    k = (round(s_, 3), round(u, 3))
    if k not in JIT: JIT[k] = V3((RNG.uniform(-0.012, 0.012), RNG.uniform(-0.02, 0.02), RNG.uniform(-0.010, 0.010)))
    p = (QC*(1-u)+QD*u)*(1-s_)+(QB*(1-u)+TA*u)*s_
    edge = 0.0 if (u in (0.0, 1.0) or s_ in (0.0, 1.0)) else 1.0
    return p+nrm*(0.07*math.sin(math.pi*u)*math.sin(math.pi*s_))+JIT[k]*edge
NU, NS = 6, 9
for k in range(NU+1):                                       # straps bottom -> top
    u = k/NU; pts = [bn(j/NS, u) for j in range(NS+1)]
    sides = [(pts[min(i+1, NS)]-pts[max(i-1, 0)]).cross(nrm).normalized() for i in range(NS+1)]
    ribbon(NT, pts, sides, 0.024, 'M_BagNet')
for j in range(NS+1):                                       # cross straps
    s_ = j/NS; pts = [bn(s_, k/NU) for k in range(NU+1)]
    sides = [(pts[min(i+1, NU)]-pts[max(i-1, 0)]).cross(nrm).normalized() for i in range(NU+1)]
    ribbon(NT, pts, sides, 0.024, 'M_BagNet')
Acc(fr(P(yA, pA, INSET), NIN(pA), V3((0, 1, 0))), NT).add(prism(rr_loop(22, 30, 4, 2), -0.5, 14.0, mats=('M_BagGrey',)*3))
Vt, Ft = tube([P(yA, pA, INSET)+NIN(pA)*0.012, TA], 0.004, n=6, smooth=False); NT.add(Vt, Ft, 'M_BagGrey')
o_nets = NT.build('BAG_Nets', C_BAG, recalc=False)

# ================================================================== 6. CEILING + WALL FITTINGS (lamps, perforations, seams, screws, net fittings)
CF = MB()
for yl in (15.90, 17.30):
    p = P(yl, 90.0, INSET); W_ = fr(p, V3((0, 0, -1)), V3((0, 1, 0))); A_ = Acc(W_, CF)
    A_.add(prism(rr_loop(70, 70, 8, 2), -1.0, 10.0, mats=('M_BagWhite',)*3))
    A_.add(lathe([(9.0, 0.0), (9.0, 50.0), (12.5, 48.0), (12.5, 0.0)], n=24, mat='M_BagGrey'))
    A_.add(lathe([(12.0, 0.0), (12.0, 43.0), (13.5, 40.0), (13.5, 0.0)], n=24, mat='M_BagLens'))
for j, (yy, nx_) in enumerate(((16.39, 4), (16.45, 5), (16.51, 4))):          # 13-hole cluster (photos c5 / c6)
    for i in range(nx_):
        x_ = 0.02+(i-(nx_-1)/2)*0.065; pp = psi_xt(yy, x_, INSET)
        disc_on(CF, P(yy, pp, INSET), NIN(pp), 0.017, 0.0006, 'M_BagCup', n=14)
for ys in (16.62, 17.24):                                    # transverse panel joints
    pu = psi_z(ys, Z_F2, INSET); ps = [pu+(180-2*pu)*k/60 for k in range(61)]
    ribbon(CF, [P(ys, p, INSET+0.0006) for p in ps], [V3((0, 1, 0))]*len(ps), 0.005, 'M_BagSeam')
    for p in ps[2:-2:3]:
        for dy in (-0.014, 0.014): disc_on(CF, P(ys+dy, p, INSET), NIN(p), 0.004, 0.0008, 'M_BagScrew', n=8)
for psl, ya in ((52.0, 16.31), (128.0, Y_RF+0.01)):          # longitudinal joints (LH starts aft of the door hole)
    ys_ = frange(ya, Y_AFT-0.01, 0.04); t = math.radians(psl); tv = V3((-math.sin(t), 0, math.cos(t)))
    ribbon(CF, [P(y, psl, INSET+0.0006) for y in ys_], [tv]*len(ys_), 0.005, 'M_BagSeam')
    for y in ys_[1:-1:3]:
        for dp in (-0.9, 0.9): disc_on(CF, P(y, psl+dp, INSET), NIN(psl+dp), 0.004, 0.0008, 'M_BagScrew', n=8)
for x, zw in ((1, 2.45), (-1, 2.45), (1, 2.95), (-1, 2.95)):  # barrier-net wall fittings (red rims), STA 16.32
    pw = psi_z(16.32, zw, INSET); pw = pw if x > 0 else 180.0-pw
    tiedown(CF, P(16.32, pw, INSET), NIN(pw), 'M_BagRimRed', up=V3((0, 0, 1)))
o_ceil = CF.build('BAG_Ceiling', C_BAG)

# ================================================================== 7. DOOR LINER (child of DOOR_Baggage_L; built at frame 0)
D = bpy.data.objects['DOOR_Baggage_L']; DE = D.evaluated_get(dg); DM = D.matrix_world.copy(); DMi = DM.inverted()
def dsurf(y, z):
    ok, loc, nn, fi = DE.ray_cast(DMi @ V3((0.2, y, z)), (DMi.to_3x3() @ V3((1, 0, 0))).normalized(), distance=1.5)
    if not ok: return None
    p = DM @ loc; return p, V3((-p.x, 0.0, -(p.z-ZC))).normalized()
NMISS = [0]
def dpt(y, z, h):
    s = dsurf(y, z)
    if s is None:
        NMISS[0] += 1; yy = min(max(y, DD['y0']+0.02), DD['y1']-0.02); zz = min(max(z, DD['z0']+0.02), DD['z1']-0.02); s = dsurf(yy, zz)
    p, nn = s; return p+nn*h
def dband(mb, path, w, h0, h1, mname, closed):
    rows = []; m = len(path)
    for i, (y, z) in enumerate(path):
        a = path[(i-1) % m] if (closed or i > 0) else path[i]; b = path[(i+1) % m] if (closed or i < m-1) else path[i]
        ty, tz = b[0]-a[0], b[1]-a[1]; L = math.hypot(ty, tz); my, mz = -tz/L, ty/L
        rows.append([tuple(dpt(y+sw*w*my, z+sw*w*mz, hh)) for sw, hh in ((1, h0), (1, h1), (-1, h1), (-1, h0))])
    Vb = [v for q in rows for v in q]; Fb = []
    for i in range(m if closed else m-1):
        j = (i+1) % m
        for k in range(4): Fb.append((4*i+k, 4*i+(k+1) % 4, 4*j+(k+1) % 4, 4*j+k))
    if not closed: Fb.append((3, 2, 1, 0)); Fb.append((4*(m-1), 4*(m-1)+1, 4*(m-1)+2, 4*(m-1)+3))
    mb.add(Vb, Fb, mname, smooth=False)
RIM_H = 0.013; GAP = (2.47, 2.88)                            # gap in the aft rim for the arm fitting (DOOR_BaggageArmFitting_L)
def gapped(inset, step):
    loop = outline_yz(DD['y0']+inset, DD['y1']-inset, DD['z0']+inset, DD['z1']-inset, DD['r']-inset, nc=6, step=step)
    ya = DD['y1']-inset; n_ = len(loop)
    ingap = [abs(p[0]-ya) < 1e-6 and GAP[0] <= p[1] <= GAP[1] for p in loop]
    i0 = max(i for i in range(n_) if ingap[i])                 # last gap point on the aft edge (going up) -> start after it
    seq = [loop[(i0+1+k) % n_] for k in range(n_)]
    return [p for p in seq if not (abs(p[0]-ya) < 1e-6 and GAP[0] <= p[1] <= GAP[1])]
DL = MB()
dband(DL, gapped(0.0475, 0.03), 0.0225, -0.002, RIM_H, 'M_BagDoorLiner', False)
dband(DL, gapped(0.012, 0.03), 0.004, -0.002, 0.003, 'M_BagSeal', False)
for zr_ in (2.30, 3.05):
    dband(DL, [(y, zr_) for y in frange(DD['y0']+0.075, DD['y1']-0.075, 0.04)], 0.018, -0.002, 0.010, 'M_BagTrim', False)
yF, yA_ = DD['y0']+0.0475, DD['y1']-0.0475
for yy, zs in ((yF, (2.15, 2.70, 3.25)), (yA_, (2.15, 3.25))):
    for zc_ in zs: dband(DL, [(yy, zc_-0.03), (yy, zc_), (yy, zc_+0.03)], 0.0226, RIM_H-0.001, RIM_H+0.0008, 'M_BagRedTape', False)
for yy, zs in ((yF, (2.00, 2.42, 2.95, 3.33)), (yA_, (2.00, 2.42, 2.95, 3.33))):
    for zc_ in zs:
        p = dpt(yy, zc_, RIM_H); nn = dsurf(yy, zc_)[1]; A_ = Acc(fr(p, nn), DL)
        A_.add(prism(circ(15, 12), -0.5, 2.0, mats=('M_BagGrey',)*3)); A_.add(prism(circ(11, 6), 2.0, 9.0, mats=('M_BagSill',)*3))
o_dl = DL.build('DOOR_BaggageLiner_L', C_DOORS, frame=DM)
o_dl.parent = D; o_dl.matrix_parent_inverse = Matrix.Identity(4); o_dl.matrix_basis = Matrix.Identity(4)
o_dl['detail'] = 'v0.38 baggage door inner liner (photos): rim with arm-fitting gap, ribs, seal, red strips, stop lugs. ESTIMATED.'
OUT['door_ray_miss'] = NMISS[0]
# recolour the plug's inner faces
me = D.data
if me.users > 1: D.data = me = me.copy()
mi = next((i for i, m in enumerate(me.materials) if m and m.name == 'M_BagDoorLiner'), None)
if mi is None: me.materials.append(bpy.data.materials['M_BagDoorLiner']); mi = len(me.materials)-1
nin_ = 0
for pg in me.polygons:
    if pg.normal.x < -0.35: pg.material_index = mi; nin_ += 1
OUT['door_inner_faces'] = nin_

# ================================================================== 8. FIN / DORSAL-FIN TRIM (their roots reached inside the lining)
CC = MB(); ysC = frange(15.30, Y_AFT+0.004, 0.05); NA_ = 72
Vc = [tuple(P(y, 360.0*k/NA_ if 360.0*k/NA_ <= 270 else 360.0*k/NA_-360.0, INSET-0.004)) for y in ysC for k in range(NA_)]
Fc = []
for i in range(len(ysC)-1):
    for k in range(NA_): Fc.append((i*NA_+k, i*NA_+(k+1) % NA_, (i+1)*NA_+(k+1) % NA_, (i+1)*NA_+k))
c0 = len(Vc); Vc.append((0.0, ysC[0], ZC)); c1 = len(Vc); Vc.append((0.0, ysC[-1], ZC)); last = (len(ysC)-1)*NA_
for k in range(NA_): Fc.append((c0, (k+1) % NA_, k)); Fc.append((c1, last+k, last+(k+1) % NA_))
CC.add(Vc, Fc, 'M_Blockout', smooth=False)
cutc = bpy.data.objects['CUT_DOOR_Baggage_L'].users_collection[0]
o_cut = CC.build('CUT_BagInterior', cutc, sharp=None)
o_cut.display_type = 'WIRE'; o_cut.hide_render = True
try: o_cut.hide_set(True)
except RuntimeError: pass                                    # the cutter collection is excluded from the view layer
fin = {}
for n_ in ('EMP_Fin', 'EMP_DorsalFin'):
    o = bpy.data.objects.get(n_)
    if o is None: continue
    nv0 = len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
    md = o.modifiers.new('BagTrim', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = o_cut
    bpy.context.view_layer.update(); dg2 = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg2); M_ = o.matrix_world
    zs = [(M_ @ v.co) for v in ev.data.vertices]
    inside = 0
    for q in zs:
        if 15.35 < q.y < Y_AFT-0.01:
            p_ = psi_xt(q.y, q.x, INSET) if q.z > ZC else None
            if p_ is not None and q.z < P(q.y, p_, INSET).z-0.002: inside += 1
    bm = bmesh.new(); bm.from_mesh(o.data); nm = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    fin[n_] = dict(nv0=nv0, nv1=len(ev.data.vertices), inside_after=inside, nonmanifold_src=nm)
OUT['fin_trim'] = fin

# ================================================================== 9. PARTITION DOORWAY OFF, OCCLUDER STEPPED AT THE PARTITION
P_ = bpy.data.objects.get('CAB_PartitionAft')
if P_ and P_.modifiers.get('Door'):
    P_.modifiers['Door'].show_viewport = False; P_.modifiers['Door'].show_render = False
    P_['detail'] = P_.get('detail', '')+' | v0.38: INFERRED doorway (modifier Door) disabled - the baggage photos show a closed forward wall.'
GO = {}; exec(open(SCR+r"\build_occluder.py", encoding="utf-8").read(), GO)
def occluder_stepped(y_lh=15.335, y_rh=15.390, xs=X_STEP):
    import numpy as np
    A_, B_ = GO['body_edges'](); NA = GO['NA']; INS = GO['INSET']; ring = GO['ring']
    S = [(y, rg) for y, rg in GO['stations'](A_, B_) if y < y_lh-0.02]
    S.append((y_lh, ring(A_, B_, y_lh))); S[0] = (GO['Y0'], ring(A_, B_, 2.06))
    verts = []; faces = []
    for y, (zc, th, R) in S:
        for t, r in zip(th, R-INS): verts.append([r*math.cos(t), y, zc+r*math.sin(t)])
    nr = len(S)
    for j in range(nr-1):
        for i in range(NA):
            a, b = j*NA+i, j*NA+(i+1) % NA; faces.append((a, b, b+NA, a+NA))
    cf = len(verts); verts.append([0.0, S[0][0], S[0][1][0]])
    for i in range(NA): faces.append((cf, (i+1) % NA, i))
    L = (nr-1)*NA; th = S[-1][1][1]
    it = min((i for i in range(NA) if math.cos(th[i]) < 0 and math.sin(th[i]) > 0), key=lambda i: th[i])     # RH, just past the top
    ib = max((i for i in range(NA) if math.cos(th[i]) < 0 and math.sin(th[i]) < 0), key=lambda i: th[i])     # RH, just past the bottom
    rh = [(it+k) % NA for k in range(NA) if math.cos(th[(it+k) % NA]) < 0]                                 # it .. wrap .. ib
    verts[L+it][0] = xs; verts[L+ib][0] = xs
    zc2, th2, R2 = ring(A_, B_, y_rh); E = {}
    for i in rh:
        r = R2[i]-INS; E[i] = len(verts); verts.append([xs if i in (it, ib) else r*math.cos(th2[i]), y_rh, zc2+r*math.sin(th2[i])])
    for a, b in zip(rh[:-1], rh[1:]): faces.append((L+a, L+b, E[b], E[a]))
    faces.append((L+ib, L+it, E[it], E[ib]))
    lh = [(ib+k) % NA for k in range((it-ib) % NA+1)]                                                      # ib .. it through the LH
    faces.append(tuple(L+i for i in lh)); faces.append(tuple(E[i] for i in rh))
    o = bpy.data.objects[GO['NAME']]; me_ = o.data
    me_.clear_geometry(); me_.from_pydata([tuple(v) for v in verts], [], faces); me_.update()
    bm = bmesh.new(); bm.from_mesh(me_); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.normal_flip()
    bm.to_mesh(me_); bm.free()
    for pg in me_.polygons: pg.use_smooth = True
    me_.materials.clear(); me_.materials.append(bpy.data.materials['M_EnvOccluder'])
    bm = bmesh.new(); bm.from_mesh(me_); nm = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    r = GO['check'](o, S); r['nonmanifold_edges'] = nm; r['tris'] = sum(len(p.vertices)-2 for p in me_.polygons)
    r['step'] = dict(y_lh=y_lh, y_rh=y_rh, x=xs, rh_n=len(rh), lh_n=len(lh))
    o['detail'] = 'v0.38: ends at the baggage partition, stepped (LH STA %.3f / RH (lav) %.3f at BL %.3f)' % (y_lh, y_rh, xs)
    return r
OUT['occluder'] = occluder_stepped()

# ================================================================== 10. CHECKS: volume, door-liner clearance (open door), stops vs closed door
vol = 0.0; dy = 0.01; y = Y_LF+dy/2
while y < Y_AFT:
    zf = Z_F1 if y < Y_STEP else Z_F2; p0 = psi_z(y, zf, INSET)
    poly = [(P(y, p, INSET).x, P(y, p, INSET).z) for p in [p0+(180-2*p0)*k/120 for k in range(121)]]
    if y < Y_RF: poly = clip_poly(poly, X_STEP, 5.0, -5.0, 9.0)
    a = 0.0
    for i in range(len(poly)):
        x1, z1 = poly[i]; x2, z2 = poly[(i+1) % len(poly)]; a += x1*z2-x2*z1
    vol += abs(a)/2*dy; y += dy
OUT['volume_m3'] = round(vol, 3); OUT['volume_cuft'] = round(vol*35.3147, 1)
sc.frame_set(100); bpy.context.view_layer.update(); dg3 = bpy.context.evaluated_depsgraph_get()
BE3 = BODY.evaluated_get(dg3); Mw = o_dl.matrix_world; worst = 9.0; bad = 0
for v in list(o_dl.data.vertices)[::2]:
    q = Mw @ v.co
    ok, loc, nn, fi = BE3.ray_cast(BMi @ q, (BMi.to_3x3() @ V3((-1, 0, 0))).normalized(), distance=0.3)
    if not ok: continue
    nw = (BMW.to_3x3() @ nn)
    if nw.x < 0: bad += 1
    else: worst = min(worst, (q-(BMW @ loc)).length)
OUT['liner_open'] = dict(min_clear=round(worst, 4), inside=bad)
sc.frame_set(0); bpy.context.view_layer.update()
clash = 0
for xs_, y0_, y1_, zc_ in STOPS:
    for yq in (y0_, y1_):
        if DD['y0'] <= yq <= DD['y1']:
            s = dsurf(yq, zc_)
            if s and s[0].x < xs_: clash += 1
OUT['stops_vs_closed_door'] = clash
sc.frame_set(F0)
OUT['objects'] = {o.name: [len(o.data.vertices), len(o.data.polygons)] for o in (o_lin, o_jamb, o_floor, o_walls, o_nets, o_ceil, o_dl)}
OUT['t'] = round(time.time()-T0, 1)
result = OUT
