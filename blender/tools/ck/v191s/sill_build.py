# DO328JET main-door sill candidate r4 (s3 squawk 2 "line under the main cabin door"; the author on r3: "Is there any way to hide that seam?").
# What the geometry really is (r4 analysis, frame 0 = door closed): the fuselage skin (FUS_Fuselage, a closed shell with rim faces at its
# cut-outs) is INTACT under the door except for a 5-12 mm band between its door cut edge (WL 1.725, STA 5.21-5.75, rising into the door
# corners at 5.13 / 5.83) and the door's rounded bottom edge (~1.730-1.7375).  The cabin floor's door threshold (CAB_Floor, WL 1.682-1.707,
# x 0.914) and the cabin liner (x up to 0.926) stand up to 3.5 cm OUTSIDE the intact skin over STA 4.99-6.02 -> the navy / white bar.
# r1-r3 laid a 1 m closure over the whole area just inboard of an interpolated contour: it crossed the faceted skin -> the jagged seam.
# r4:
#   1. CAB_Floor / CAB_Liner: vertices outboard of (skin contour - 4 mm) in the band pulled in to contour - 6 mm (as r3) -> behind the skin.
#   2. FUS_DoorSillMain_L only fills the real gap: its lower boundary IS the skin's cut-edge chain (the exact skin vertices, their UV_TEX
#      and shading normals -> no step, no overlap, continuous livery and shading), its top runs just under the door's bottom face (WL
#      1.7295, the last 1.2 mm stepping 1 mm in so the door's rounded bottom edge reads as the door seam); constrained Delaunay fill with
#      interior points on the skin contour; M_Blockout.  + the sill top face from there inboard to the threshold plate (M_StairWhite, the
#      jamb lining's UV_TEX spot) - seen only with the door open.  The object must join texsets FUSELAGE (export input).
# Fingerprint check of every other object.  Saves the review copy + report.
#   blender -b <main.blend> --python sill_build.py -- <out.blend> <report.json>
import bpy, bmesh, sys, os, json, time, hashlib, numpy as np
from mathutils import Vector
from mathutils.geometry import intersect_point_tri, barycentric_transform, delaunay_2d_cdt
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
D = bpy.data; sc = bpy.context.scene
R = {'rev': 'r4', 'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['src_md5'] = md5f(D.filepath)
NEW = 'FUS_DoorSillMain_L'; MOD = ('CAB_Floor', 'CAB_Liner')
if NEW in D.objects: raise RuntimeError(NEW + ' exists already')
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(s.material.name if s.material else '' for s in o.material_slots),
            tuple(round(x, 5) for r in o.matrix_world for x in r))
sc.frame_set(0)
FP0 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in MOD}
dg = bpy.context.evaluated_depsgraph_get()
FUS = D.objects['FUS_Fuselage']; MW = FUS.matrix_world
if any(abs(MW[i][j] - (1 if i == j else 0)) > 1e-9 for i in range(4) for j in range(4)) or len(FUS.modifiers): raise RuntimeError('FUS_Fuselage not identity / has modifiers')
me = FUS.data; uvl = me.uv_layers['UV_TEX'].data; CN = me.corner_normals
# ---------------- skin contour columns just outside the band (STA 4.975 / 6.035): x, UV, normal per WL
YL, YR = 4.975, 6.035
ZP = [1.6790, 1.6850, 1.6925, 1.7000, 1.7075, 1.7150, 1.7225, 1.7300, 1.7385, 1.7460, 1.7535, 1.7600]
def skin(y, z):
    hit, loc, nor, idx, obj, mat = sc.ray_cast(dg, Vector((3.0, y, z)), Vector((-1, 0, 0)))
    if not hit or obj.name != 'FUS_Fuselage': raise RuntimeError('skin sample missed at %.3f %.4f: %s' % (y, z, obj.name if hit else '-'))
    p = me.polygons[idx]; vs = [me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices]
    us = [Vector((uvl[li].uv[0], uvl[li].uv[1], 0)) for li in p.loop_indices]; ns = [Vector(CN[li].vector) for li in p.loop_indices]
    for k in range(1, len(vs) - 1):
        t = (vs[0], vs[k], vs[k + 1])
        if intersect_point_tri(loc, *t) is not None or k == len(vs) - 2:
            uv = barycentric_transform(loc, *t, us[0], us[k], us[k + 1]); nn = barycentric_transform(loc, *t, ns[0], ns[k], ns[k + 1]); break
    return loc.x, (uv[0], uv[1]), Vector(nn).normalized(), FUS.material_slots[p.material_index].material.name
L = [skin(YL, z) for z in ZP]; Rr = [skin(YR, z) for z in ZP]
if any(s_[3] != 'M_Blockout' for s_ in L + Rr): R['problems'].append('skin material is not M_Blockout everywhere')
def contour(y, z):
    t = (y - YL) / (YR - YL)
    return float(np.interp(z, ZP, [p[0] for p in L]) * (1 - t) + np.interp(z, ZP, [p[0] for p in Rr]) * t)
def cnormal(y, z):
    t = (y - YL) / (YR - YL)
    v = Vector([float(np.interp(z, ZP, [p[2][i] for p in L]) * (1 - t) + np.interp(z, ZP, [p[2][i] for p in Rr]) * t) for i in range(3)])
    return v.normalized()
# ---------------- the skin's door cut edge under the door: boundary of its outer faces (shared edge with a rim face)
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
nref = Vector((0.73, 0, -0.69)).normalized()
def inb(c): return 4.90 < c.y < 6.12 and 1.60 < c.z < 1.80 and c.x > 0.80
O = set(f.index for f in bm.faces if inb(f.calc_center_median()) and f.normal.dot(nref) > 0.8)
cand = set()
for f in bm.faces:
    if f.index not in O: continue
    for e in f.edges:
        if any(g.index in O for g in e.link_faces if g.index != f.index): continue
        m = (e.verts[0].co + e.verts[1].co) / 2
        if 4.95 < m.y < 6.08 and 1.665 < m.z < 1.7585: cand.add(e)
adj = {}
for e in cand:
    v0, v1 = e.verts; adj.setdefault(v0.index, []).append(v1.index); adj.setdefault(v1.index, []).append(v0.index)
ends = [k for k, v in adj.items() if len(v) == 1]
if len(ends) != 2 or any(len(v) > 2 for v in adj.values()): raise RuntimeError('cut-edge chain not a single path: ends %d' % len(ends))
chain = [min(ends, key=lambda i: bm.verts[i].co.y)]; prev = None
while True:
    nx = [n for n in adj[chain[-1]] if n != prev and n not in chain]
    if not nx: break
    prev = chain[-1]; chain.append(nx[0])
if len(chain) != len(adj): raise RuntimeError('chain incomplete')
# per chain vertex: position, UV and shading normal from its outer-face loops
cv = {}
for i in chain:
    v = bm.verts[i]; uvs = []; nrm = Vector()
    for lp in v.link_loops:
        if lp.face.index in O: uvs.append(tuple(uvl[lp.index].uv)); nrm += Vector(CN[lp.index].vector)
    if not uvs: raise RuntimeError('chain vertex without an outer face loop')
    if max(abs(u[0] - uvs[0][0]) + abs(u[1] - uvs[0][1]) for u in uvs) > 1e-6: R['problems'].append('UV seam at chain vertex %d' % i)
    cv[i] = (v.co.copy(), uvs[0], nrm.normalized())
bm.free()
R['chain'] = [[round(cv[i][0].y, 4), round(cv[i][0].z, 4), round(cv[i][0].x, 4)] for i in chain]
# ---------------- the fill polygon: the chain clipped at ZT + the top line just under the door
ZT, ZF, IN_T = 1.7295, 1.7283, 0.001          # top WL (door bottom face ~1.730), flush up to ZF, top line IN_T inboard (door seam)
def inset(z): return 0.0 if z <= ZF else IN_T * min(1.0, (z - ZF) / (ZT - ZF))
P = []                                         # (pos, uv, normal, exact)
def cross(a_, b_):
    pa, ua, na = cv[a_]; pb, ub, nb = cv[b_]; t = (ZT - pa.z) / (pb.z - pa.z)
    return (pa.lerp(pb, t), (ua[0] + (ub[0] - ua[0]) * t, ua[1] + (ub[1] - ua[1]) * t), na.lerp(nb, t).normalized(), True)
inside = [k for k, i in enumerate(chain) if cv[i][0].z <= ZT]
k0, k1 = inside[0], inside[-1]
if inside != list(range(k0, k1 + 1)): raise RuntimeError('chain dips above ZT inside the span')
P.append(cross(chain[k0 - 1], chain[k0]))
for k in range(k0, k1 + 1): p_, u_, n_ = cv[chain[k]]; P.append((p_.copy(), u_, n_, True))
P.append(cross(chain[k1], chain[k1 + 1]))
nb = len(P)
# affine UV model fitted to the chain (for the top line and the interior points)
A = np.array([[1, p[0].y, p[0].z] for p in P]); Uu = np.array([p[1][0] for p in P]); Uv = np.array([p[1][1] for p in P])
cu = np.linalg.lstsq(A, Uu, rcond=None)[0]; cvv = np.linalg.lstsq(A, Uv, rcond=None)[0]
R['uv_fit_resid'] = [float(np.abs(A @ cu - Uu).max()), float(np.abs(A @ cvv - Uv).max())]
uvm = lambda y, z: (float(cu[0] + cu[1] * y + cu[2] * z), float(cvv[0] + cvv[1] * y + cvv[2] * z))
yl, yr = P[0][0].y, P[nb - 1][0].y
tops = [yr - (yr - yl) * s for s in np.linspace(0, 1, max(3, int((yr - yl) / 0.02) + 1))][1:-1]
for y in tops:
    z = ZT; P.append((Vector((contour(y, z) - inset(z), y, z)), uvm(y, z), cnormal(y, z), False))
poly = list(range(len(P)))
# interior points: mid-band, every 2 cm, where the gap is > 3 mm
cz = lambda y: float(np.interp(y, [p[0].y for p in P[:nb]], [p[0].z for p in P[:nb]]))
for y in np.arange(yl + 0.01, yr - 0.005, 0.02):
    zc = cz(y)
    if ZT - zc > 0.003:
        z = (zc + ZT) / 2; P.append((Vector((contour(y, z) - inset(z), y, z)), uvm(y, z), cnormal(y, z), False))
cdt = delaunay_2d_cdt([(p[0].y, p[0].z) for p in P], [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))], [], 0, 1e-7, True)
vco, eds, fcs, orig_v = cdt[0], cdt[1], cdt[2], cdt[3]
if len(vco) != len(P): R['problems'].append('CDT added / merged vertices: %d -> %d' % (len(P), len(vco)))
PG = [(P[i][0].y, P[i][0].z) for i in poly]
def pip(x, y):                                                           # even-odd point in polygon
    c = False; n = len(PG)
    for i in range(n):
        x1, y1 = PG[i]; x2, y2 = PG[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
tris = []
for f in fcs:
    cyz = np.mean([vco[i] for i in f], axis=0)
    if pip(cyz[0], cyz[1]): tris.append([orig_v[i][0] for i in f])
# ---------------- mesh: fill (M_Blockout) + sill top face (M_StairWhite)
J = D.objects['FUS_DoorFrameMain_L']; jm = J.data; jsl = [k for k, s_ in enumerate(J.material_slots) if s_.material and s_.material.name == 'M_StairWhite']
best = min(((J.matrix_world @ p.center - Vector((0.93, 5.10, 1.95))).length, p) for p in jm.polygons if p.material_index in jsl)
JUV = tuple(jm.uv_layers['UV_TEX'].data[best[1].loop_indices[0]].uv); R['top_uv'] = [round(c, 5) for c in JUV]
XTOP_IN, ZTOP_IN = 0.884, 1.7255
verts = [tuple(p[0]) for p in P]; faces = [(t, 0) for t in tris]
top_ids = [0] + list(range(nb, nb + len(tops))) + [nb - 1]            # the top edge, left .. right
top_ids = sorted(top_ids, key=lambda i: P[i][0].y)
inner0 = len(verts)
for i in top_ids: verts.append((XTOP_IN, P[i][0].y, ZTOP_IN))
for k in range(len(top_ids) - 1):
    faces.append(([top_ids[k], top_ids[k + 1], inner0 + k + 1, inner0 + k], 1))
mesh = D.meshes.new(NEW); mesh.from_pydata(verts, [], [f for f, _ in faces]); mesh.update()
for p, (_, mi) in zip(mesh.polygons, faces): p.material_index = mi
want = {0: None, 1: Vector((0, 0, 1))}
for p in mesh.polygons:                                                 # fill faces outward (+x side), top faces up
    w = cnormal(5.5, 1.727) if p.material_index == 0 else want[1]
    if p.normal.dot(w) < 0: p.flip()
mesh.update()
uvL = mesh.uv_layers.new(name='UV_TEX')
for p in mesh.polygons:
    for li in p.loop_indices:
        vi = mesh.loops[li].vertex_index
        uvL.data[li].uv = P[vi][1] if (p.material_index == 0 and vi < len(P)) else JUV
mesh.materials.append(D.materials['M_Blockout']); mesh.materials.append(D.materials['M_StairWhite'])
for p in mesh.polygons: p.use_smooth = p.material_index == 0
ln = []
for p in mesh.polygons:
    for li in p.loop_indices:
        vi = mesh.loops[li].vertex_index
        ln.append(tuple(P[vi][2]) if (p.material_index == 0 and vi < len(P)) else tuple(p.normal))
mesh.normals_split_custom_set(ln)
obj = D.objects.new(NEW, mesh); D.collections['EXT_Fuselage'].objects.link(obj)
R['new'] = {'verts': len(mesh.vertices), 'faces': len(mesh.polygons), 'fill_tris': len(tris), 'chain_pts': nb, 'y': [round(yl, 4), round(yr, 4)],
            'z': [round(min(v[2] for v in verts[:len(P)]), 4), ZT]}
# ---------------- interior: pull the floor threshold edge and the liner inside the skin line (as r3)
PULL, PULL_THR, Y0, Y1, ZMAX = 0.006, 0.004, 4.982, 6.028, 1.7385
R['pulled'] = {}
for n in MOD:
    o = D.objects[n]; Mo = o.matrix_world; Mi = Mo.inverted(); cnt = 0; dmax = 0.0
    for v in o.data.vertices:
        w = Mo @ v.co
        if Y0 - 0.012 <= w.y <= Y1 + 0.012 and ZP[0] - 0.02 < w.z < ZMAX:
            c = contour(min(max(w.y, YL), YR), min(max(w.z, ZP[0]), ZP[-1]))
            if w.x > c - PULL_THR:
                nx = c - PULL; dmax = max(dmax, w.x - nx); w.x = nx; v.co = Mi @ w; cnt += 1
    R['pulled'][n] = {'verts': cnt, 'max_mm': round(dmax * 1000, 1)}
# ---------------- checks
for o in D.objects:
    if o.library is None and o.name not in MOD and o.name != NEW and FP0.get(o.name) != fp(o): R['problems'].append('changed: ' + o.name)
dg = bpy.context.evaluated_depsgraph_get(); dg.update()
seen = {}; above = {}
for y in np.arange(4.95, 6.06, 0.0025):
    for z in np.arange(1.66, 1.76, 0.00125):
        hit, loc, nor, idx, ob, mat = sc.ray_cast(dg, Vector((3.0, y, z)), Vector((-1, 0, 0)))
        nm = ob.name if hit else '-'; d_ = seen if z < 1.7375 else above; d_[nm] = d_.get(nm, 0) + 1
R['ray_grid_frame0_band'] = seen; R['ray_grid_frame0_door_corners'] = above
if any(k.startswith('CAB_') for k in seen): R['problems'].append('cabin still visible below the door: %s' % {k: v for k, v in seen.items() if k.startswith('CAB_')})
# how well the interpolated contour (interior / top points) meets the real cut edge (chain points are exact)
R['chain_vs_contour_mm'] = round(max(abs(P[i][0].x - contour(P[i][0].y, P[i][0].z)) for i in range(nb)) * 1000, 2)
from mathutils.bvhtree import BVHTree
dn = [o for o in D.objects if o.name.startswith('DOOR_Main') and o.type == 'MESH']; clash = {}
fb = BVHTree.FromObject(obj, dg)
for fr in (0, 10, 20, 40, 60, 80, 100):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for o in dn:
        tb = BVHTree.FromObject(o, dg); n += len(tb.overlap(fb))
    clash[fr] = n
R['door_tri_overlaps'] = clash; sc.frame_set(0)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=False)
R['out_md5'] = md5f(OUT); R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(REP, 'w'), indent=1)
print('SILL_BUILD_DONE', json.dumps(R['problems']))
