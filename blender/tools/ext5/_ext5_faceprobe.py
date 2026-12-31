
import bpy, json, sys
from collections import defaultdict
out = {}
for name, fl in (('WING_Main', [9188,9208,9411,9429,9430,9432,11913,11914,11915,11977,11978,11980,11981,12058,12059,12062,12365,12681,12683,12776,12954,14289,15061]),
                 ('MLG_Bay_L', [34666,37460,37462,37477])):
    o = bpy.data.objects[name]; me = o.data; M = o.matrix_world
    vs = {}
    for p in me.polygons: vs.setdefault(tuple(sorted(p.vertices)), []).append(p.index)
    ed = defaultdict(list)
    for p in me.polygons:
        n = len(p.vertices)
        for i in range(n): ed[(p.vertices[i], p.vertices[(i+1) % n])].append(p.index)
    rows = []
    for f in fl:
        p = me.polygons[f]; key = tuple(sorted(p.vertices))
        n = len(p.vertices); same_dir = []
        for i in range(n):
            e = (p.vertices[i], p.vertices[(i+1) % n])
            others = [g for g in ed[e] if g != f]
            if others: same_dir.append([list(e), others])
        rows.append({'f': f, 'n': [round(x, 3) for x in (M.to_3x3() @ p.normal).normalized()], 'area_mm2': round(p.area*1e6, 2), 'mat': me.materials[p.material_index].name if me.materials[p.material_index] else None,
                     'verts': [[round(x, 4) for x in (M @ me.vertices[v].co)] for v in p.vertices], 'vidx': list(p.vertices), 'dup_with': [g for g in vs[key] if g != f], 'same_dir_edges': same_dir})
    out[name] = rows
json.dump(out, open(sys.argv[sys.argv.index('--')+1], 'w'), indent=1)
