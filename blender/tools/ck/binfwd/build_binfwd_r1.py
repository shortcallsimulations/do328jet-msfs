"""DO328JET RH overhead bin forward section - binfwd r1 (2026-10-29; the author: "take a look at the overhead bins at the front entrance. I
believe there is a diagonal part to the front of them").  Proposal on a copy of main, NOT deployed.
pano21 (entrance node) 'up' face: the RH bin carries on forward of row 1 over the RH forward exit to the forward partition; its inboard
side runs diagonally outboard toward the front (top inboard edge BL -0.04 at STA ~5.85 -> BL ~-0.33 at the partition, back-projected at
the bin-top height).  Underside: an aft door with a grip slot near its outboard side, a smaller forward panel with labels; the 'right'
face shows blank PSU panels forward of row 1's PSU.  Ours: CAB_Bin_R ends square at STA 5.75 (row 1), nothing over the exit.
1. CAB_BinFwd_R: the bin's end-cap profile (STA 5.75 face of CAB_Bin_R) extruded forward to the partition aft face + 3 mm, trimmed by a
   vertical plane through (BL -0.030, STA 5.75) and (BL -0.31, partition); the cut is closed by a flat diagonal face; open at the aft end
   (butts onto the bin's end cap).  M_CabBin; door / panel joint grooves (M_CabGroove, 3 mm, 0.6 mm proud) and a grip slot (M_GripDark).
2. CAB_PSUFwd_R: two blank PSU panels (M_PSU, 4 mm thick, groove border) under the new section forward of row 1's PSU.
Checks: overlaps vs cabin parts at rest and vs the RH Type III hatch over its clip (frames 0-100 / 5), gaps to the lining.
Usage: blender -b <in.blend> --factory-startup --python build_binfwd_r1.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
R = {'mode': MODE, 'warn': []}
dg = bpy.context.evaluated_depsgraph_get()
def tree_of(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); W = o.matrix_world
    t = BVHTree.FromPolygons([W @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
binr = D.objects['CAB_Bin_R']; BW = binr.matrix_world; BN = BW.to_3x3()
# ---- end-cap profile: the largest face of CAB_Bin_R facing -y at STA 5.75
best = None
for p in binr.data.polygons:
    n = (BN @ p.normal).normalized(); c = BW @ p.center
    if n.y < -0.99 and abs(c.y - 5.75) < 0.002 and (best is None or p.area > best.area): best = p
prof = [(BW @ binr.data.vertices[i].co) for i in best.vertices]
R['profile_n'] = len(prof); R['profile_area'] = round(best.area, 4)
P2 = [(v.x, v.z) for v in prof]
pf = D.objects['CAB_PartitionFwd']
S0 = 4.9865 + 0.003
YA = 5.75
NS = 12
X_AFT, X_FWD = -0.030, -0.31
bm = bmesh.new()
rings = []
for j in range(NS + 1):
    s = S0 + (YA - S0) * j / NS
    rings.append([bm.verts.new((x, s, z)) for x, z in P2])
n = len(P2)
for j in range(NS):
    a, b = rings[j], rings[j + 1]
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((a[i], a[k], b[k], b[i]))
bm.faces.new(list(reversed(rings[0])))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
# ---- diagonal trim
p0 = Vector((X_AFT, YA, 0.0)); p1 = Vector((X_FWD, S0, 0.0)); d = (p1 - p0).normalized()
nk = Vector((d.y, -d.x, 0.0))            # keep side normal (outboard)
if nk.dot(Vector((-0.8, 5.4, 0)) - p0) < 0: nk = -nk
res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=p0, plane_no=nk, clear_inner=True)
cut_e = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
R['cut_edges'] = len(cut_e)
hf = bmesh.ops.holes_fill(bm, edges=cut_e, sides=0)
R['cut_faces'] = len(hf['faces'])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
# the aft end is open: faces there are the side walls only (no cap was built)
mb = D.meshes.new('CAB_BinFwd_R'); bm.to_mesh(mb); bm.free()
M_BIN = D.materials['M_CabBin']; M_GR = D.materials['M_CabGroove']; M_GD = D.materials['M_GripDark']; M_PSU = D.materials['M_PSU']
mb.materials.append(M_BIN)
ob = D.objects.new('CAB_BinFwd_R', mb)
for c in binr.users_collection: c.objects.link(ob)
ob['binfwd'] = 'r1 2026-10-29: forward section to the partition with the diagonal inboard side (pano21 up face)'
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
TB = tree_of(ob)
def under_z(x, y):
    h = TB.ray_cast(Vector((x, y, 2.9)), Vector((0, 0, 1)), 1.0)
    return h[0].z if h[0] is not None else None
def xcut(y): return X_AFT + (X_FWD - X_AFT) * (YA - y) / (YA - S0)
# ---- grooves + grip on the underside (separate object, merged into the same node by the exporter? no node -> static mesh)
gb = bmesh.new(); gmats = [M_GR, M_GD, M_PSU]
def strip(pts, w, off, mi):
    """quad strip along a polyline of (x, y) on the underside, w wide, off below the surface"""
    out = 0
    for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
        L = math.hypot(xb - xa, yb - ya); m = max(1, int(L / 0.02))
        tx, ty = (xb - xa) / L, (yb - ya) / L; nx, ny = -ty * w / 2, tx * w / 2
        for q in range(m):
            t0, t1 = q / m, (q + 1) / m
            P = []
            for (t, sgn) in ((t0, -1), (t1, -1), (t1, 1), (t0, 1)):
                x = xa + (xb - xa) * t + sgn * nx; y = ya + (yb - ya) * t + sgn * ny; z = under_z(x, y)
                if z is None: break
                P.append(Vector((x, y, z - off)))
            if len(P) == 4:
                f = gb.faces.new([gb.verts.new(p) for p in P]); f.material_index = mi; f.normal_update()
                if f.normal.z > 0: f.normal_flip()
                out += 1
    return out
INSET = 0.012
def panel(y0, y1, xo):
    """closed groove outline: outboard x = xo, inboard follows the diagonal minus the inset (and the bin's lower-door edge)"""
    xi0 = min(xcut(y0) - INSET, -0.215); xi1 = min(xcut(y1) - INSET, -0.215)
    return [(xo, y0), (xo, y1), (xi1, y1), (xi0, y0), (xo, y0)]
ng = strip(panel(5.420, 5.738, -0.785), 0.003, 0.0006, 0) + strip(panel(5.010, 5.405, -0.785), 0.003, 0.0006, 0)
# grip slot near the outboard side of the aft door
ng += strip([(-0.70, 5.53), (-0.70, 5.64)], 0.022, 0.0006, 1)
# ---- blank PSU panels (thin boxes, bottom 4 mm below the bin underside)
def blank(xc, yc, w, l):
    xs = (xc - w / 2, xc + w / 2); ys = (yc - l / 2, yc + l / 2)
    C = []
    for i in range(8):
        x = xs[i & 1]; y = ys[(i >> 1) & 1]; z = under_z(x, y)
        C.append(Vector((x, y, z - (0.004 if i < 4 else -0.002))))
    cen = sum(C, Vector()) / 8
    for qd in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        f = gb.faces.new([gb.verts.new(C[i]) for i in qd]); f.material_index = 2; f.normal_update()
        if f.normal.dot(sum((C[i] for i in qd), Vector()) / 4 - cen) < 0: f.normal_flip()
blank(-0.50, 5.39, 0.15, 0.135); blank(-0.50, 5.575, 0.15, 0.135)
mg = D.meshes.new('CAB_BinFwdDetail_R'); gb.to_mesh(mg); gb.free()
for m in gmats: mg.materials.append(m)
od = D.objects.new('CAB_BinFwdDetail_R', mg)
for c in binr.users_collection: c.objects.link(od)
od['binfwd'] = 'r1: grooves, grip slot, 2 blank PSU panels'
R['groove_quads'] = ng
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
R['tris'] = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in (ob, od)}
P = [v.co for v in ob.data.vertices]
R['bbox'] = ([round(min(p[i] for p in P), 4) for i in range(3)], [round(max(p[i] for p in P), 4) for i in range(3)])
# ---- checks
def near(o, pad=0.02):
    me = o.evaluated_get(dg).to_mesh(); Q = [o.matrix_world @ v.co for v in me.vertices]; o.evaluated_get(dg).to_mesh_clear()
    lo = [min(q[i] for q in Q) - pad for i in range(3)]; hi = [max(q[i] for q in Q) + pad for i in range(3)]; out = []
    for x in D.objects:
        if x.type != 'MESH' or x in (ob, od) or x.hide_render: continue
        bb = [x.matrix_world @ Vector(c) for c in x.bound_box]
        if all(max(p[i] for p in bb) >= lo[i] and min(p[i] for p in bb) <= hi[i] for i in range(3)): out.append(x)
    return out
TO = tree_of(ob); TD = tree_of(od); ov = {}
for x in near(ob):
    tx = tree_of(x); a = len(TO.overlap(tx)); b = len(TD.overlap(tx))
    if a or b: ov[x.name] = (a, b)
R['overlaps_rest'] = ov
# hatch R over its clip
hn = [n for n in ('HATCH_TypeIII_R', 'HATCH_TypeIII_R_Trim', 'HATCH_TypeIII_R_CoverText', 'HATCH_TypeIII_R_ExtBar', 'HATCH_TypeIII_R_ExtHandle') if n in D.objects]
hc = {}
for f in range(0, 101, 5):
    sc.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    for n_ in hn:
        th = tree_of(D.objects[n_]); a = len(TO.overlap(th)); b = len(TD.overlap(th))
        if a or b: hc.setdefault(f, {})[n_] = (a, b)
    hz = []
    for n_ in ('HATCH_TypeIII_R', 'HATCH_TypeIII_R_Trim'):
        o = D.objects[n_]; oe = o.evaluated_get(dg); me = oe.to_mesh(); hz += [o.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear()
    # vertical clearance: for hatch verts under the new section, distance to its underside
    cl = []
    for q in hz:
        if S0 < q.y < YA and q.x < xcut(q.y):
            z = under_z(q.x, q.y)
            if z is not None: cl.append(z - q.z)
    if cl: hc.setdefault(f, {})['min_clear_mm'] = round(min(cl) * 1000, 1)
sc.frame_set(0); vl.update()
R['hatch_R'] = hc
# gap from the section's outboard faces to the lining
liner = D.objects['CAB_Liner']; TL = tree_of(liner)
gaps = []
for v in ob.data.vertices:
    p = v.co
    if p.x < -0.80:
        h = TL.find_nearest(p); gaps.append(round((h[0] - p).length * 1000, 1) if h[0] is not None else None)
R['outboard_gap_mm'] = (min(g for g in gaps if g is not None), max(g for g in gaps if g is not None)) if gaps else None
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:3000])
