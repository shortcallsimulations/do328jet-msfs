# list the islands of PYL_Details_L near the forward inboard panel (y 8.45-8.85, x < 3.556) in a candidate file
import bpy, bmesh, sys, json
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
o = bpy.data.objects['PYL_Details_L']; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
seen = set(); rows = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; comp = []; seen.add(f.index)
    while st:
        x = st.pop(); comp.append(x)
        for v in x.verts:
            for g in v.link_faces:
                if g.index not in seen: seen.add(g.index); st.append(g)
    vs = {v for g in comp for v in g.verts}
    ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]; xs = [v.co.x for v in vs]
    if sum(xs) / len(xs) < 3.556 and min(ys) > 8.40 and max(ys) < 8.90 and len(vs) != 16:
        rows.append({'n': len(vs), 'mat': comp[0].material_index, 'y': [round(min(ys), 4), round(max(ys), 4)], 'z': [round(min(zs), 4), round(max(zs), 4)], 'x': [round(min(xs), 4), round(max(xs), 4)]})
json.dump(rows, open(OUT, 'w'), indent=1)
