# ext3: planar slices through the door edges (frame 0, world space) -> segments per object, for jamb / seal design
#   blender -b <file> --factory-startup --python slice_doors.py -- <slices.json> <out.json>
#   slices.json: {name: {"co": [x,y,z], "no": [nx,ny,nz], "lo": [x,y,z], "hi": [x,y,z]}}
import bpy, bmesh, sys, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; SL = json.load(open(a[0])); OUT = a[1]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
objs = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and not o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_'))]
BB = {}
for o in objs:
    bb = [o.matrix_world @ Vector(x) for x in o.bound_box]
    BB[o.name] = ([min(p[i] for p in bb) for i in range(3)], [max(p[i] for p in bb) for i in range(3)])
R = {}
for sn, s in SL.items():
    lo, hi = s['lo'], s['hi']; co = Vector(s['co']); no = Vector(s['no'])
    segs = {}
    for o in objs:
        bl, bh = BB[o.name]
        if any(bh[i] < lo[i] or bl[i] > hi[i] for i in range(3)): continue
        oe = o.evaluated_get(dg); m = oe.to_mesh()
        bm = bmesh.new(); bm.from_mesh(m); oe.to_mesh_clear(); bm.transform(o.matrix_world)
        mats = [ms.material.name if ms.material else '' for ms in o.material_slots]
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-6)
        out = []
        for e in r['geom_cut']:
            if not isinstance(e, bmesh.types.BMEdge): continue
            p, q = e.verts[0].co, e.verts[1].co
            if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)) or all(lo[i] - 1e-4 <= q[i] <= hi[i] + 1e-4 for i in range(3)):
                mi = e.link_faces[0].material_index if e.link_faces else 0
                out.append([round(p.x, 5), round(p.y, 5), round(p.z, 5), round(q.x, 5), round(q.y, 5), round(q.z, 5), mats[mi] if mi < len(mats) else ''])
        bm.free()
        if out: segs[o.name] = out
    R[sn] = segs
json.dump(R, open(OUT, 'w'))
print('SLICES', {k: {n: len(v) for n, v in s.items()} for k, s in R.items()})
