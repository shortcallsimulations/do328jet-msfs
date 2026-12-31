"""DO328JET bin forward section r3 = binfwd r2 + clean-up of what it runs into (the author on the r2 sheet: "Bins look good we'll just have to
clean up what they're running in to" - circled: the forward end at the partition).
CAB_PartitionFwdTrim (partition trim on the RH aft face, STA 5.024-5.055) carries a small dark framed device at BL -0.465..-0.365 /
WL 3.23-3.32 and the navy panel's top trim strip at WL 3.16-3.18 (BL -0.85..-0.52) - both inside the new bin's forward end.
  - device: moved straight down until its top is 6 mm under the bin's underside (it stays on the partition face, below the bin);
  - trim strips / jamb: vertices above the bin underside - 6 mm (within the bin's footprint) clamped down to it.
Usage: blender -b <binfwd_r2.blend> --factory-startup --python fix_binfwd_trim_r1.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, hashlib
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
TB = tree_of(D.objects['CAB_BinFwd_R'])
def under_z(x, y):
    h = TB.ray_cast(Vector((x, y, 2.9)), Vector((0, 0, 1)), 1.0)
    return h[0].z if h[0] is not None else None
tr = D.objects['CAB_PartitionFwdTrim']
if tr.data.users > 1: tr.data = tr.data.copy()
M = tr.matrix_world; Mi = M.inverted()
R['overlap_before'] = len(TB.overlap(tree_of(tr)))
bm = bmesh.new(); bm.from_mesh(tr.data); bm.verts.ensure_lookup_table()
seen = set(); isl = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; comp = []; seen.add(v.index)
    while st:
        a = st.pop(); comp.append(a)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    isl.append(comp)
dev = []; rest = []
for comp in isl:
    P = [M @ v.co for v in comp]; c = sum(P, Vector()) / len(P)
    if -0.48 < c.x < -0.35 and 3.21 < c.z < 3.34 and c.y > 5.02: dev.append(comp)
    else: rest.append(comp)
moved = 0
if dev:
    P = [M @ v.co for comp in dev for v in comp]
    top = max(p.z for p in P); xs = [p.x for p in P]
    uz = [under_z(x, 5.06) for x in (min(xs), (min(xs) + max(xs)) / 2, max(xs))]
    uz = [u for u in uz if u is not None]
    if uz:
        dz = (min(uz) - 0.006) - top
        for comp in dev:
            for v in comp: v.co = Mi @ ((M @ v.co) + Vector((0, 0, dz)))
        R['device'] = {'islands': len(dev), 'dz_mm': round(dz * 1000, 1), 'new_top': round(top + dz, 4)}
clamped = 0
for comp in rest:
    for v in comp:
        p = M @ v.co
        if p.y > 5.02 and -0.84 < p.x < -0.29:
            u = under_z(p.x, 5.06)
            if u is not None and p.z > u - 0.006:
                p.z = u - 0.006; v.co = Mi @ p; clamped += 1
R['clamped_verts'] = clamped
bm.to_mesh(tr.data); bm.free(); tr.data.update()
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
R['overlap_after'] = len(TB.overlap(tree_of(tr)))
TD = tree_of(D.objects['CAB_BinFwdDetail_R']); R['detail_overlap_after'] = len(TD.overlap(tree_of(tr)))
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
