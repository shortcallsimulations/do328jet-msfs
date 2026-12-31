"""DO328JET RH overhead bin forward section - binfwd r2 (2026-10-29; the author: "take a look at the overhead bins at the front entrance. I
believe there is a diagonal part to the front of them").  Proposal on a copy of main, NOT deployed.
pano21 'up' face: the RH bin carries on forward of row 1 over the RH forward exit to the forward partition, and its inboard side runs
diagonally outboard toward the front.  r1 cut the section with a vertical plane (a tall white diagonal wall seen from below); the pano
shows only a short vertical band at the top with the bin's sloped lower door + underside panel beside it -> r2 keeps the bin's own
cross-section and SLIDES its inboard part outboard toward the front:
  per station s (partition aft face + 3 mm -> STA 5.75): Delta(s) = -0.27 m at the partition -> 0 at 5.75; lower outline (underside +
  sloped lower door + vertical face): x > -0.20 translated by Delta, the flat underside -0.62..-0.20 squeezed to absorb it; top outline =
  the bin's own top curve (follows the ceiling) cut at the shifted inboard edge.  Open at the aft end (butts onto the bin's end cap).
  M_CabBin; door / panel grooves (M_CabGroove), grip slot (M_GripDark), 2 blank PSU panels (M_PSU) as in r1.
r2 also: forward end at the partition skin (FCD pocket skin STA 5.0238) + 2.7 mm (r1 was 3.5 cm inside it), and the RH Type III hatch's
lift (door clip 'hatch_typeiii_r', frames 50-62: +29 mm) scaled to 55 % (+16 mm) so the hatch top clears the new section's underside.
Usage: blender -b <in.blend> --factory-startup --python build_binfwd_r2.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector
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
best = None
for p in binr.data.polygons:
    n = (BN @ p.normal).normalized(); c = BW @ p.center
    if n.y < -0.99 and abs(c.y - 5.75) < 0.002 and (best is None or p.area > best.area): best = p
P = [(round((BW @ binr.data.vertices[i].co).x, 6), round((BW @ binr.data.vertices[i].co).z, 6)) for i in best.vertices]
# split: top-inboard corner (max z among x > -0.06) and the outboard top end (min x on the top side)
n = len(P)
iC = max(range(n), key=lambda i: (P[i][0] > -0.06, P[i][1]))
# walk both directions from iC; the top curve is the direction whose next points drop slowly in z while x decreases
def walk(i0, step):
    out = [P[i0]]; i = i0
    for _ in range(n - 1):
        i = (i + step) % n; out.append(P[i])
    return out
A = walk(iC, 1); B = walk(iC, -1)
def is_top(seq): return seq[1][0] < seq[0][0] - 0.01 and seq[1][1] > 3.55
top_dir = A if is_top(A) else B
# top curve: from the corner along the top until the outboard wall (x minimum region, z falling below 3.20)
TOP = []
for p in top_dir:
    TOP.append(p)
    if p[0] < -0.82: break
LOW = top_dir[len(TOP) - 1:] + [P[iC]]            # wall top -> wall bottom -> underside -> lower door -> corner
R['profile'] = {'n': n, 'top_pts': len(TOP), 'low_pts': len(LOW), 'corner': P[iC], 'wall_top': TOP[-1], 'low_first': LOW[0], 'low_last': LOW[-1]}
YA = 5.75; S0 = 5.0238 + 0.0027; DEL0 = -0.27; XA, XB = -0.62, -0.20; NS = 10; NT = 28
def delta(s): return DEL0 * (YA - s) / (YA - S0)
def remap(x, dl):
    if x <= XA: return x
    if x <= XB: return XA + (x - XA) * ((XB + dl) - XA) / (XB - XA)
    return x + dl
def top_z(x):
    # top curve (TOP: corner -> wall, x decreasing) interpolated
    for a, b in zip(TOP[:-1], TOP[1:]):
        if b[0] <= x <= a[0] or a[0] <= x <= b[0]:
            t = 0.0 if abs(a[0] - b[0]) < 1e-9 else (x - a[0]) / (b[0] - a[0]); return a[1] + t * (b[1] - a[1])
    return TOP[0][1] if x > TOP[0][0] else TOP[-1][1]
def top_resampled(xf):
    """the top curve from x = xf (inboard end) to the wall end, NT points by arc length"""
    pts = [(xf, top_z(xf))] + [p for p in TOP if p[0] < xf - 1e-6]
    L = [0.0]
    for a, b in zip(pts[:-1], pts[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out = []
    for k in range(NT):
        t = L[-1] * k / (NT - 1); j = max(i for i in range(len(L)) if L[i] <= t + 1e-12); j = min(j, len(pts) - 2)
        u = 0.0 if L[j + 1] - L[j] < 1e-12 else (t - L[j]) / (L[j + 1] - L[j])
        out.append((pts[j][0] + u * (pts[j + 1][0] - pts[j][0]), pts[j][1] + u * (pts[j + 1][1] - pts[j][1])))
    return out
def section(s):
    dl = delta(s); xf = -0.035 + dl
    low = []
    for x, z in LOW:
        x2 = remap(x, dl); zc = top_z(x2) - 0.0005
        low.append((x2, min(z, zc)))
    top = top_resampled(xf)
    # low runs wall -> corner, top runs corner -> wall: drop the duplicated join points
    return low[:-1] + top[:-1]
bm = bmesh.new(); rings = []
for j in range(NS + 1):
    s = S0 + (YA - S0) * j / NS
    rings.append([bm.verts.new((x, s, z)) for x, z in section(s)])
m = len(rings[0]); R['ring_n'] = m
for j in range(NS):
    a, b = rings[j], rings[j + 1]
    for i in range(m):
        k = (i + 1) % m
        try: bm.faces.new((a[i], a[k], b[k], b[i]))
        except ValueError: pass
bm.faces.new(list(reversed(rings[0])))
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0003)
bmesh.ops.dissolve_degenerate(bm, dist=0.0002, edges=bm.edges[:])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
mb = D.meshes.new('CAB_BinFwd_R'); bm.to_mesh(mb); bm.free()
M_BIN = D.materials['M_CabBin']; M_GR = D.materials['M_CabGroove']; M_GD = D.materials['M_GripDark']; M_PSU = D.materials['M_PSU']
mb.materials.append(M_BIN)
ob = D.objects.new('CAB_BinFwd_R', mb)
for c in binr.users_collection: c.objects.link(ob)
ob['binfwd'] = 'r2 2026-10-29: forward section to the partition, inboard side slid outboard toward the front (pano21 up face)'
# aft ring must match the bin end cap profile (continuity)
R['aft_ring_vs_cap_mm'] = round(max(min(math.hypot(x - px, z - pz) for px, pz in P) for x, z in section(YA)) * 1000, 2)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
TB = tree_of(ob)
def under_z(x, y):
    h = TB.ray_cast(Vector((x, y, 2.9)), Vector((0, 0, 1)), 1.0)
    return h[0].z if h[0] is not None else None
gb = bmesh.new(); gmats = [M_GR, M_GD, M_PSU]
def strip(pts, w, off, mi):
    out = 0
    for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
        L = math.hypot(xb - xa, yb - ya); mm = max(1, int(L / 0.02))
        tx, ty = (xb - xa) / L, (yb - ya) / L; nx, ny = -ty * w / 2, tx * w / 2
        for q in range(mm):
            t0, t1 = q / mm, (q + 1) / mm; Pq = []
            for (t, sg) in ((t0, -1), (t1, -1), (t1, 1), (t0, 1)):
                x = xa + (xb - xa) * t + sg * nx; y = ya + (yb - ya) * t + sg * ny; z = under_z(x, y)
                if z is None: break
                Pq.append(Vector((x, y, z - off)))
            if len(Pq) == 4:
                f = gb.faces.new([gb.verts.new(p) for p in Pq]); f.material_index = mi; f.normal_update()
                if f.normal.z > 0: f.normal_flip()
                out += 1
    return out
def xb_at(y): return remap(XB, delta(y)) - 0.012      # inboard edge of the flat underside (start of the sloped door) minus inset
def panel(y0, y1, xo): return [(xo, y0), (xo, y1), (xb_at(y1), y1), (xb_at(y0), y0), (xo, y0)]
ng = strip(panel(5.420, 5.738, -0.785), 0.003, 0.0006, 0) + strip(panel(S0 + 0.012, 5.405, -0.785), 0.003, 0.0006, 0)
ng += strip([(-0.70, 5.53), (-0.70, 5.64)], 0.022, 0.0006, 1)
def blank(xc, yc, w, l):
    xs = (xc - w / 2, xc + w / 2); ys = (yc - l / 2, yc + l / 2); C = []
    for i in range(8):
        x = xs[i & 1]; y = ys[(i >> 1) & 1]; z = under_z(x, y)
        C.append(Vector((x, y, z - (0.004 if i < 4 else -0.002))))
    cen = sum(C, Vector()) / 8
    for qd in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        f = gb.faces.new([gb.verts.new(C[i]) for i in qd]); f.material_index = 2; f.normal_update()
        if f.normal.dot(sum((C[i] for i in qd), Vector()) / 4 - cen) < 0: f.normal_flip()
blank(-0.55, 5.39, 0.15, 0.135); blank(-0.55, 5.575, 0.15, 0.135)
mg = D.meshes.new('CAB_BinFwdDetail_R'); gb.to_mesh(mg); gb.free()
for mt in gmats: mg.materials.append(mt)
od = D.objects.new('CAB_BinFwdDetail_R', mg)
for c in binr.users_collection: c.objects.link(od)
od['binfwd'] = 'r2: grooves, grip slot, 2 blank PSU panels'
R['groove_quads'] = ng
# ---- hatch R lift 29 -> 16 mm
h = D.objects['HATCH_TypeIII_R']; act = h.animation_data.action; FC = []
try: FC = list(act.fcurves)
except Exception: FC = []
if not FC:
    for L_ in act.layers:
        for st in L_.strips:
            for cb in st.channelbags: FC += list(cb.fcurves)
fz = [f for f in FC if f.data_path == 'location' and f.array_index == 2][0]
z50 = fz.evaluate(50); LS = 0.55; nk = 0
for kp in fz.keyframe_points:
    if kp.co[0] > 50:
        kp.co[1] = z50 + (kp.co[1] - z50) * LS; kp.handle_left[1] = z50 + (kp.handle_left[1] - z50) * LS; kp.handle_right[1] = z50 + (kp.handle_right[1] - z50) * LS; nk += 1
fz.update(); R['hatch_lift'] = {'z50': round(z50, 4), 'keys_scaled': nk, 'lift_mm_after': round((fz.evaluate(80) - z50) * 1000, 1)}
sc.frame_set(1); sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
R['tris'] = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in (ob, od)}
Pv = [v.co for v in ob.data.vertices]
R['bbox'] = ([round(min(p[i] for p in Pv), 4) for i in range(3)], [round(max(p[i] for p in Pv), 4) for i in range(3)])
R['fwd_section'] = [(round(x, 3), round(z, 3)) for x, z in section(S0)][::6]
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
hn = [n_ for n_ in ('HATCH_TypeIII_R', 'HATCH_TypeIII_R_Trim', 'HATCH_TypeIII_R_CoverText', 'HATCH_TypeIII_R_ExtBar', 'HATCH_TypeIII_R_ExtHandle') if n_ in D.objects]
hc = {}
for f in range(0, 101, 5):
    sc.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    for n_ in hn:
        th = tree_of(D.objects[n_]); a = len(TO.overlap(th)); b = len(TD.overlap(th))
        if a or b: hc.setdefault(f, {})[n_] = (a, b)
    hz = []
    for n_ in ('HATCH_TypeIII_R', 'HATCH_TypeIII_R_Trim'):
        o = D.objects[n_]; oe = o.evaluated_get(dg); me = oe.to_mesh(); hz += [o.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear()
    cl = [under_z(q.x, q.y) - q.z for q in hz if S0 < q.y < YA and under_z(q.x, q.y) is not None]
    if cl: hc.setdefault(f, {})['min_clear_mm'] = round(min(cl) * 1000, 1)
sc.frame_set(0); vl.update()
R['hatch_R'] = hc
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:3000])
