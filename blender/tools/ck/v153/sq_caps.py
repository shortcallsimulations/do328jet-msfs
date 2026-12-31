"""sq_caps.py (BACKGROUND): v1.53 step a - remove the stray boolean cap faces left by sw5 r4's EXACT cuts.
sw5_build_r4.py cut the open stow walls / window moulding with closed prisms (EXACT, hole tolerant).  On these OPEN meshes the solver kept
pieces of the cutters' own surfaces (caps): plates in front of / behind the join, and on the stow walls the u = 1.15 end cap far outside
the fuselage skin (25 verts up to 238 mm outside) - the striped artifacts outside the nose, the dark striped slot and the crumpled patch.
Here: rebuild the same cutter surfaces (same constants / wing outline as r4), and take out every face of the cut objects that lies ON a
cutter (centroid and all vertices within 0.3 mm, normal parallel within 0.98).
usage: blender -b <main.blend> --factory-startup --python sq_caps.py -- <show.blend|-> <fix.blend|-> <report.json>
  show.blend: caps split into SQ_CAPS_<obj> objects (review only);  fix.blend: caps deleted."""
import bpy, bmesh, sys, json, math, hashlib, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; SHOW, FIX, REP = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'src': D.filepath, 'src_md5': md5(D.filepath), 't0': time.strftime('%H:%M:%S')}
c8, s8 = math.cos(math.radians(8)), math.sin(math.radians(8))
P0 = Vector((0.0, 3.167, 2.540)); UU = Vector((1, 0, 0)); VV = Vector((0, -s8, c8)); DD = Vector((0, c8, s8)); DF = 0.1476
V_B, V_TOP = 0.065, 0.2035
def Wv(u, v, d): return P0 + float(u) * UU + float(v) * VV + float(d) * DD
def Lv(p): q = p - P0; return (q.dot(UU), q.dot(VV), q.dot(DD))
def ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def dJ_of(v): return 0.24 + 0.08 * ss((v - 0.08) / 0.10)
def wing_outline(side):
    o = D.objects['CKPT_PanelWing_%s' % side]; M = o.matrix_world; N = M.inverted().transposed().to_3x3()
    bm = bmesh.new(); bm.from_mesh(o.data)
    front = [f for f in bm.faces if (N @ f.normal).normalized().dot(DD) > 0.95 and Lv(M @ f.calc_center_median())[2] > DF - 0.003]
    fs = set(front); edges = [e for f in front for e in f.edges if sum(1 for g in e.link_faces if g in fs) == 1]
    pts = set()
    for e in edges:
        for vv in e.verts:
            u, v, d = Lv(M @ vv.co); pts.add((round(abs(u), 5), round(v, 5)))
    bm.free()
    return np.array(sorted([p for p in pts if p[0] > 0.5612 and p[1] > -0.0425], key=lambda p: p[1]))
def prism(Vs, n):
    F = [list(range(n)), list(range(n, 2 * n))] + [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
    return BVHTree.FromPolygons(Vs, F)
CUT = {}
for side, sg in (('L', 1.0), ('R', -1.0)):
    poly = [(V_B, -0.25)] + [(float(v), float(dJ_of(v))) for v in np.linspace(V_B, V_TOP, 30)] + [(V_TOP, -0.25)]
    H = wing_outline(side)
    Ho = [(float(x) + 0.0006, float(y)) for x, y in H] + [(0.5584, float(H[-1, 1]) + 0.006), (0.5584, -0.0450), (float(H[0, 0]) + 0.0006, -0.0450)]
    n = len(poly); m = len(Ho)
    CUT[side + 'W'] = prism([Wv(sg * 0.45, v, d) for v, d in poly] + [Wv(sg * 1.15, v, d) for v, d in poly], n)
    CUT[side + 'M'] = prism([Wv(sg * 0.50, v, d) for v, d in poly] + [Wv(sg * 0.80, v, d) for v, d in poly], n)
    CUT[side + 'O'] = prism([Wv(sg * u, v, DF - 0.0015) for u, v in Ho] + [Wv(sg * u, v, DF + 0.80) for u, v in Ho], m)
TG = {'CKPT_StowWall_L': ['LW', 'LO'], 'CKPT_StowWall_R': ['RW', 'RO'], 'CKPT_Liner_SideFwd_L': ['LO'], 'CKPT_Liner_SideFwd_R': ['RO'],
      'CKPT_WinMould': ['LM', 'LO', 'RM', 'RO']}
skin = None
def skin_tree():
    o = D.objects['FUS_Fuselage']; dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); oe.to_mesh_clear(); return t
def outside(o, T):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world; n = 0; dm = 0.0
    for v in me.vertices:
        c = M @ v.co
        if abs(c.x) < 0.25: continue
        org = Vector((0.0, c.y, c.z)); d = c - org; L = d.length
        hit = T.ray_cast(org, d.normalized(), L + 1.0)
        if hit[0] is not None and (hit[0] - org).length < L - 0.0002: n += 1; dm = max(dm, L - (hit[0] - org).length)
    oe.to_mesh_clear(); return n, round(dm * 1000, 1)
T = skin_tree()
CAPS = {}
for nm, cuts in TG.items():
    o = D.objects[nm]; me = o.data; M = o.matrix_world; N3 = M.inverted().transposed().to_3x3(); idx = []; by = {}; area = 0.0
    for p in me.polygons:
        c = M @ p.center; nrm = (N3 @ p.normal).normalized()
        for k in cuts:
            loc, nb, i, d = CUT[k].find_nearest(c, 0.0003)
            if loc is None or abs(nrm.dot(nb)) < 0.98: continue
            if all(CUT[k].find_nearest(M @ me.vertices[vi].co, 0.0003)[0] is not None for vi in p.vertices):
                idx.append(p.index); by[k] = by.get(k, 0) + 1; area += p.area; break
    CAPS[nm] = idx
    R[nm] = {'faces': len(me.polygons), 'caps': len(idx), 'by_cutter': by, 'cap_area_cm2': round(area * 1e4, 1), 'outside_before': outside(o, T)}
def split_or_delete(mode):
    for nm, idx in CAPS.items():
        if not idx: continue
        o = D.objects[nm]
        if o.data.users > 1: o.data = o.data.copy()
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); fs = [bm.faces[i] for i in idx]
        if mode == 'show':
            bm2 = bmesh.new(); vm = {}
            for f in fs:
                vs = []
                for v in f.verts:
                    if v.index not in vm: vm[v.index] = bm2.verts.new(v.co)
                    vs.append(vm[v.index])
                try: bm2.faces.new(vs)
                except ValueError: pass
            me2 = D.meshes.new('SQ_CAPS_' + nm); bm2.to_mesh(me2); bm2.free(); ob = D.objects.new('SQ_CAPS_' + nm, me2); ob.matrix_world = o.matrix_world
            for c in o.users_collection: c.objects.link(ob)
        bmesh.ops.delete(bm, geom=fs, context='FACES')
        loose = [v for v in bm.verts if not v.link_faces]
        if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(o.data); bm.free(); o.data.update()
vl.update()
if SHOW != '-':
    split_or_delete('show'); vl.update()
    bpy.ops.wm.save_as_mainfile(filepath=SHOW, copy=True, compress=True); R['show_md5'] = md5(SHOW)
    for nm in CAPS:
        ob = D.objects.get('SQ_CAPS_' + nm)
        if ob is not None: D.objects.remove(ob)
else:
    split_or_delete('fix')
vl.update()
for nm in TG: R[nm]['faces_after'] = len(D.objects[nm].data.polygons); R[nm]['outside_after'] = outside(D.objects[nm], T)
if FIX != '-':
    for nm in TG: D.objects[nm]['detail_v153a'] = 'v1.53 (2026-11-11) step a: sw5 r4 boolean cap faces removed (tools\\ck\\v153\\sq_caps.py)'
    bpy.ops.wm.save_as_mainfile(filepath=FIX, compress=True); R['fix_md5'] = md5(FIX)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_CAPS', json.dumps(R)[:1500])
