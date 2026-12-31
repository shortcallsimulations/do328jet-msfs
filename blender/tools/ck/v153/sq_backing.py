"""sq_backing.py (BACKGROUND): v1.53 step b - light backing behind the cockpit side-window surrounds.
In the sim the fuselage skin's inner side shows through ragged gaps between the ceiling liner and the window moulding along both window
heads and at the aft frame edges (sq_diag: FUS_Fuselage pixels in the cockpit views).  This adds CKPT_WinBacking_<s> (M_CkLiner): the skin
faces around each side window (|BL| 0.55-1.15, STA 3.40-4.80, WL 2.70-3.60), moved inward along the skin normal by
delta = clamp(t / 2, 1 mm, 8 mm), where t = distance to the first interior lining surface along that normal.  Vertices with a lining
closer than 2.5 mm (no gap possible) drop their faces.  Hidden behind the lining everywhere except through the gaps.
usage: blender -b <in.blend> --factory-startup --python sq_backing.py -- <out.blend> <report.json>"""
import bpy, bmesh, sys, json, hashlib, re, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'src': D.filepath, 'src_md5': md5(D.filepath)}
EXCL = re.compile(r'^(CUT|BAKE_|REF_|BP_|PrevCam|CmpCam|GLASS|INT_EnvOccluder|SQ_)')
def world_mesh(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); oe.to_mesh_clear(); return bm
# interior lining tree (everything interior that renders, except click spots)
V = []; F = []
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render or EXCL.match(o.name) or o.name.endswith('_Click') or '_Click' in o.name: continue
    if not any(c.name.startswith('INT_') for c in o.users_collection): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if max(abs(v.x) for v in bb) < 0.5 or min(v.y for v in bb) > 4.9 or max(v.y for v in bb) < 3.3 or min(v.z for v in bb) > 3.7 or max(v.z for v in bb) < 2.6: continue
    bm = world_mesh(o); b = len(V); V += [v.co.copy() for v in bm.verts]; F += [[b + v.index for v in f.verts] for f in bm.faces]; bm.free()
TI = BVHTree.FromPolygons(V, F); R['int_faces'] = len(F)
sk = D.objects['FUS_Fuselage']; bm = world_mesh(sk); bm.normal_update(); bm.verts.ensure_lookup_table()
def inreg(c, sg): return sg * c.x > 0.55 and abs(c.x) < 1.15 and 3.40 < c.y < 4.80 and 2.70 < c.z < 3.60
for side, sg in (('L', 1.0), ('R', -1.0)):
    faces = [f for f in bm.faces if inreg(f.calc_center_median(), sg)]
    vs = {v for f in faces for v in f.verts}; NEW = {}; tlist = []; drop = 0
    for v in vs:
        n = -v.normal.copy()
        ax = Vector((0.0, v.co.y, v.co.z)) - v.co
        if n.dot(ax) < 0: n = -n
        hit = TI.ray_cast(v.co + n * 0.0002, n, 0.30)
        t = 0.30 if hit[0] is None else (hit[0] - v.co).length
        tlist.append(t)
        if t < 0.0025: NEW[v] = None; drop += 1; continue
        d = min(max(0.5 * t, 0.001), 0.008); NEW[v] = v.co + n * d
    bo = bmesh.new(); vm = {}
    nf = 0
    for f in faces:
        if any(NEW[v] is None for v in f.verts): continue
        q = []
        for v in f.verts:
            if v not in vm: vm[v] = bo.verts.new(NEW[v])
            q.append(vm[v])
        try: nf_ = bo.faces.new(q); nf += 1
        except ValueError: pass
    bo.normal_update()
    cen = Vector((0.0, 4.1, 3.1))
    for f in bo.faces:
        if f.normal.dot(cen - f.calc_center_median()) < 0: f.normal_flip()
    me = D.meshes.new('CKPT_WinBacking_' + side); bo.to_mesh(me); bo.free()
    for p in me.polygons: p.use_smooth = True
    m = D.materials.get('M_CkLiner')
    if m: me.materials.append(m)
    ob = D.objects.new('CKPT_WinBacking_' + side, me)
    ref = D.objects.get('CKPT_Liner')
    for c in (ref.users_collection if ref else [sc.collection]): c.objects.link(ob)
    ob['detail_v153b'] = 'v1.53 (2026-11-11) step b: light backing behind the side-window surround (skin showed through liner / moulding gaps)'
    tl = np.array(tlist)
    R[side] = {'skin_faces': len(faces), 'backing_faces': len(me.polygons), 'verts_dropped': drop, 't_mm_pct': [round(float(np.percentile(tl, q)) * 1000, 1) for q in (1, 10, 50, 90)]}
bm.free()
vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = md5(OUT)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_BACKING', json.dumps(R))
