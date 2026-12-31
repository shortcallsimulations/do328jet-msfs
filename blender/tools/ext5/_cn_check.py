# custom-normal check (read-only, background): FUS_Fuselage corner normals vs freshly computed smooth normals (same mesh, auto by
# sharp edges) -> deviation stats, clusters of corners deviating > 4 deg (world centroids), json
import bpy, bmesh, json, math, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--')+1]
res = {}
for name in ('FUS_Fuselage', 'FUS_DorsalQuad', 'FUS_BellyQuad', 'FUS_Radome'):
    o = bpy.data.objects.get(name)
    if o is None: continue
    me = o.data; M = o.matrix_world; R3 = M.to_3x3()
    if not me.has_custom_normals: res[name] = 'no custom normals'; continue
    cn = [Vector(c.vector) for c in me.corner_normals]
    m2 = me.copy(); m2.free_normals_split() if hasattr(m2, 'free_normals_split') else None
    try:
        with bpy.context.temp_override(): pass
    except Exception: pass
    # clear custom normals on the copy -> smooth normals from the same sharp edges / face smoothing
    o2 = bpy.data.objects.new('cn_tmp', m2); bpy.context.scene.collection.objects.link(o2)
    bpy.context.view_layer.objects.active = o2
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception as e:
        res.setdefault('err', []).append(str(e)[:200])
    fn = [Vector(c.vector) for c in m2.corner_normals]
    dev = []; bad = []
    for li, (a, b) in enumerate(zip(cn, fn)):
        d = math.degrees(a.angle(b)) if a.length > 0 and b.length > 0 else 0.0
        dev.append(d)
        if d > 4.0: bad.append(li)
    dev_s = sorted(dev); n = len(dev_s)
    # cluster bad corners by world position (5 cm grid)
    cl = {}
    for li in bad:
        p = M @ me.vertices[me.loops[li].vertex_index].co
        k = (round(p.x/0.15), round(p.y/0.15), round(p.z/0.15)); c = cl.setdefault(k, [Vector(), 0, 0.0]); c[0] += p; c[1] += 1; c[2] = max(c[2], dev[li])
    top = sorted(cl.values(), key=lambda c: -c[1])[:25]
    res[name] = {'corners': n, 'p50': round(dev_s[n//2], 2), 'p90': round(dev_s[int(n*0.9)], 2), 'p99': round(dev_s[int(n*0.99)], 2), 'max': round(dev_s[-1], 1),
                 'gt4': len(bad), 'gt10': sum(1 for d in dev if d > 10), 'clusters': [[[round(x, 2) for x in (c[0]/c[1])], c[1], round(c[2], 1)] for c in top]}
    bpy.data.objects.remove(o2, do_unlink=True); bpy.data.meshes.remove(m2)
json.dump(res, open(OUT, 'w'), indent=1)
print('CN done')
