# DO328JET - LH side-wall furnishing panel brought inboard (v0.59g, 2026-10-12).
# the author (TMJ Furnishing p25 comparison): "Can I see what deeper would look like?" -> "I'd like to see the more accurate version" ->
# trial tools/lhside/trial_lhpanel.py v2 (review/lhpanel_trial.jpg) -> "Yes please build it that way".
# The photo shows a flat moulded wall round the document alcove with a deep straight reveal: the furnishing panel above the side console
# stands well inboard of the model's generic lining (which sits ~6 cm inside the skin there).  CKPT_SidePanel_L = one smooth panel DZ_IN
# inboard of the lining (degree-4 fit of the lining, offset), from the stowage unit's aft end forward to the alcove at full depth, then
# tapering back onto the lining by Y_F (the nose narrows and the glareshield ear sits above it); bottom on the console top (forward of
# Y_STEP) / the stowage unit's trough floor (aft), top = a ledge just under the side-window sill (lower at the forward end, under the
# ear).  The document alcove opens through it: its walls are continued along the alcove axis from the lining out to the panel face
# (alcove 24 -> ~69 mm deep).  Return strips close the panel back to the lining; the lining behind stays (fully enclosed - trim at unwrap).
# Airframe part (never registered), final heights.  Pipeline: _tex1run step 4.45 - after build_docdoor2 (needs CKPT_DocAlcove and the cut
# lining) and before build_handmic / build_lhside / build_ckptlights, which put the wall items on its face.  40 mm = ESTIMATED.
# v2 (v0.61, 2026-10-13, the author's v0.60 test: "It should match the captains side just without the tiller and document door"): SIDE = 'L'
# (default) / 'R' - the R panel is the same build mirrored onto the RH lining (rays from the cockpit outboard, all geometry worked in the
# LH convention x > 0 = outboard and mirrored at the end), without the document alcove (no hole, no alcove walls).  Run once per side.
import bpy, bmesh, math, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import numpy as np
SIDE = globals().get('SIDE', 'L'); SG = 1.0 if SIDE == 'L' else -1.0; ALC = SIDE == 'L'      # v2: side, LH-convention sign, alcove
T0 = time.time(); TAG = "sidepanel_v2"; NAME = "CKPT_SidePanel_" + SIDE
DZ_IN = float(globals().get('DZ_IN', 0.040))
REG = 0.115                                                   # registration of the console top (panel frame 2.290 -> 2.405)
Y_F, Y_T, Y_A, Y_STEP = 3.300, 3.470, 4.452, 3.901            # forward end (on the lining) / full depth from / aft end / console aft face
Z_TOP = 2.742                                                 # ledge under the side-window sill (reveal bottom ~2.747)
Z_B1 = 2.290+REG-0.010                                        # 10 mm down behind the registered console top (v1 +1.5 mm left a slit)
Z_B2 = 2.276                                                  # aft: 2 mm into the stowage unit's trough floor (top 2.278)
TOP_FWD = [(3.525, Z_TOP), (3.500, 2.692), (Y_F, 2.660)]      # forward top edge: under the GS ear (bottom ~2.689); the hand-mic clip sits below it
GRID, OSTEP = 0.014, 0.010
R = {'warn': []}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
kill(NAME); bpy.context.view_layer.update()
C_SW = bpy.data.collections.get('INT_SideWall') or bpy.data.collections['INT_Cockpit']
dg = bpy.context.evaluated_depsgraph_get()
def world_tree(names):
    V = []; F = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); off = len(V)
        V += [oe.matrix_world @ v.co for v in me.vertices]; F += [tuple(i+off for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
LT = world_tree(['CKPT_Liner']+(['CKPT_DocAlcoveFill'] if ALC else []))
def ray(y, z):
    h = LT.ray_cast(Vector((SG*0.60, y, z)), Vector((SG, 0, 0)), 0.8); return SG*h[0].x if h[0] is not None else None   # LH convention
def s_(y):
    if y <= Y_F: return 0.0
    if y >= Y_T: return 1.0
    t = (y-Y_F)/(Y_T-Y_F); return t*t*(3-2*t)
# smooth lining: degree-4 fit to ray hits over the panel area, outside the alcove
H = [(y, z, ray(y, z)) for y in np.arange(Y_F, Y_A+0.011, 0.02) for z in np.arange(Z_B2, Z_TOP+0.011, 0.02)
     if not (3.49 <= y <= 3.78 and 2.43 <= z <= 2.71)]
H = np.array([h for h in H if h[2] is not None])
def basis(y, z):
    y = np.asarray(y, float)-3.8; z = np.asarray(z, float)-2.5
    return np.stack([y**i*z**j for i in range(5) for j in range(5-i)], -1)
LK, *_ = np.linalg.lstsq(basis(H[:, 0], H[:, 1]), H[:, 2], rcond=None)
resid = basis(H[:, 0], H[:, 1]) @ LK-H[:, 2]
def fit_x(y, z): return float(basis(y, z) @ LK)
def face_x(y, z):
    s = s_(y); r = ray(y, z); f = fit_x(y, z)-DZ_IN
    rr = (r if r is not None else fit_x(y, z))-0.001
    x = s*f+(1-s)*rr
    return min(x, r-0.001) if r is not None else x                 # never behind the lining
def face(y, z): return Vector((face_x(y, z), y, z))
def back(y, z):
    r = ray(y, z); return Vector(((r if r is not None else fit_x(y, z))+0.003, y, z))
# alcove: continue its walls along its axis from the lining ring (CKPT_DocAlcove front ring) out to the panel face
FR, BK, FP = [], [], []
if ALC:                                                              # v2: LH only (no document door on the RH)
    alc = bpy.data.objects['CKPT_DocAlcove']; Ma = alc.matrix_world; nv = len(alc.data.vertices)//2
    FR = [Ma @ alc.data.vertices[i].co for i in range(nv)]; BK = [Ma @ alc.data.vertices[nv+i].co for i in range(nv)]
    nin = Vector(((FR[0]-BK[0]).x, (FR[0]-BK[0]).y, 0.0)).normalized()          # level, into the cockpit
    for p in FR:
        q = p.copy()
        for _ in range(6): q = q+nin*((face_x(q.y, q.z)-q.x)/nin.x)
        FP.append(q)
HOLE = [(q.y, q.z) for q in FP]
OUTL = [(Y_F, Z_B1), (Y_STEP, Z_B1), (Y_STEP, Z_B2), (Y_A, Z_B2), (Y_A, Z_TOP)]+TOP_FWD
def resample(poly, step):
    out = []
    for k in range(len(poly)):
        a, b = Vector(poly[k]), Vector(poly[(k+1) % len(poly)]); n = max(1, int((b-a).length/step))
        out += [tuple(a+(b-a)*(i/n)) for i in range(n)]
    return out
OUT = resample(OUTL, OSTEP)
def in_poly(pt, poly):
    x, y = pt; c = False
    for k in range(len(poly)):
        (x1, y1), (x2, y2) = poly[k], poly[(k+1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
    return c
grid = [(Y_F+i*GRID, Z_B2+j*GRID) for i in range(int((Y_A-Y_F)/GRID)+1) for j in range(int((Z_TOP-Z_B2)/GRID)+1)]
grid = [g for g in grid if in_poly(g, OUTL) and not (HOLE and in_poly(g, HOLE)) and min(math.hypot(g[0]-q[0], g[1]-q[1]) for q in OUT+HOLE) > 0.005]
pts = OUT+HOLE+grid; ed = [(k, (k+1) % len(OUT)) for k in range(len(OUT))]
o_ = len(OUT); ed += [(o_+k, o_+(k+1) % len(HOLE)) for k in range(len(HOLE))]
res = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-7); vco = [(v.x, v.y) for v in res[0]]
IM = {}                                                              # input point -> output vertex
for oi, origs in enumerate(res[3]):
    for ii in origs: IM[ii] = oi
def cen(f): return tuple(sum((Vector(vco[i]) for i in f), Vector((0, 0)))/3)
tris = [f for f in res[2] if len(f) == 3 and in_poly(cen(f), OUTL) and not (HOLE and in_poly(cen(f), HOLE))]
V = [face(y, z) for y, z in vco]
for k, q in enumerate(FP): V[IM[o_+k]] = q.copy()                  # hole ring exactly on the extended alcove walls
F = []
for f in tris:
    q = [V[i] for i in f]; nrm = (q[1]-q[0]).cross(q[2]-q[0]); F.append(tuple(f) if nrm.x < 0 else tuple(reversed(f)))
n_face = len(F)
# return strips (ledge, ends, bottom): face edge -> 3 mm into the lining; none where the face already sits on the lining
n_ = len(OUT); strips = 0
for k in range(n_):
    a, b = IM[k], IM[(k+1) % n_]
    ba, bb = back(*OUT[k]), back(*OUT[(k+1) % n_])
    if (ba-V[a]).x > 0.0035 or (bb-V[b]).x > 0.0035:
        ia = len(V); V += [ba, bb]; F.append((a, b, ia+1, ia)); strips += 1
# alcove wall extension: panel-face ring (shared with the face) -> the old front ring on the lining
o1 = len(V); V += [p.copy() for p in FR]; n2 = len(FR)
for k in range(n2): F.append((IM[o_+k], IM[o_+(k+1) % n2], o1+(k+1) % n2, o1+k))
me = bpy.data.meshes.new(NAME); me.from_pydata([(SG*p.x, p.y, p.z) for p in V], [], F); me.update()   # v2: LH convention -> side
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.faces.ensure_lookup_table()
if sum(1 for f in bm.faces[:n_face] if f.normal.x*SG > 0) > n_face//2:   # the face must look into the cockpit (-x LH / +x RH)
    for f in bm.faces: f.normal_flip()
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
me.materials.append(bpy.data.materials.get('M_CkLiner'))
pan = bpy.data.objects.new(NAME, me); C_SW.objects.link(pan)
me.set_sharp_from_angle(angle=math.radians(40))
pan['tag'] = TAG; pan['dz_in'] = DZ_IN
pan['detail'] = ("%s side-wall furnishing panel v0.59g / v2 (TMJ Furnishing p25: flat moulded wall round the document alcove with a deep straight "
                 "reveal): %.0f mm inboard of the lining STA %.3f-%.3f, tapering onto the lining by STA %.3f; bottom on the console top (WL %.4f) "
                 "/ the stowage unit's trough floor (WL %.3f aft of STA %.3f), ledge under the side-window sill WL %.3f; the alcove opens through "
                 "it (walls continued; RH: the LH panel mirrored, no alcove - the author) - depth ESTIMATED" % (SIDE, DZ_IN*1000, Y_T, Y_A, Y_F, Z_B1, Z_B2, Y_STEP, Z_TOP))
bpy.context.view_layer.update()
xs = [V[i].x for i in range(len(vco))]
dep = (FP[0]-BK[0]).length if FP else 0.0
R.update(name=NAME, tris=len(me.polygons), face_tris=n_face, strips=strips, fit_resid_mm=[round(float(np.abs(resid).max())*1000, 1),
         round(float(np.sqrt((resid**2).mean()))*1000, 1)], face_x_range=[round(min(xs), 3), round(max(xs), 3)],
         alcove_depth_mm=round(dep*1000, 1), t=round(time.time()-T0, 1))
R['side'] = SIDE
LHPANEL = R
result = R
