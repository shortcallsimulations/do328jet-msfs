# ext5 probe: coplanar (same-facing, < TOL) faces of different materials between object pairs, frame 0, evaluated meshes, world space
import bpy, bmesh, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; PAIRS = json.load(open(a[0])); OUT = a[1]; TOL = 2e-4
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
CACHE = {}
def get(n):
    if n in CACHE: return CACHE[n]
    o = bpy.data.objects[n]; oe = o.evaluated_get(dg); m = oe.to_mesh(); bm = bmesh.new(); bm.from_mesh(m); oe.to_mesh_clear()
    bm.transform(o.matrix_world); bm.normal_update(); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    info = {'mods': [md.type for md in o.modifiers], 'parent': o.parent.name if o.parent else '', 'anim': bool(o.animation_data and o.animation_data.action),
            'single_sided': bool(o.get('single_sided')), 'nf_eval': len(bm.faces), 'nf_base': len(o.data.polygons), 'coll': [c.name for c in o.users_collection]}
    CACHE[n] = (bm, BVHTree.FromBMesh(bm), mats, info); return CACHE[n]
R = {}
for pa in PAIRS:
    na, ma, nb, mb = pa
    A, TA, MA, IA = get(na); B, TB, MB, IB = get(nb)
    hits = []; area = 0.0; full = 0
    for f in A.faces:
        if MA[f.material_index] != ma: continue
        c = f.calc_center_median()
        loc, nrm, idx, dist = TB.find_nearest(c, TOL)
        if loc is None or (na == nb and idx == f.index): continue
        g = B.faces[idx]
        if MB[g.material_index] != mb or g.normal.dot(f.normal) < 0.995: continue
        cov = sum(1 for v in f.verts if TB.find_nearest(v.co, TOL)[0] is not None)
        hits.append([f.index, idx, round(dist * 1e3, 3), cov, len(f.verts)]); area += f.calc_area(); full += cov == len(f.verts)
    xs = [A.faces[h[0]].calc_center_median() for h in hits]
    R['|'.join(pa)] = {'faces': len(hits), 'area_cm2': round(area * 1e4, 1), 'fully_on_B': full, 'A_info': IA, 'B_info': IB,
                       'bbox': [[round(min(p[i] for p in xs), 3) for i in range(3)], [round(max(p[i] for p in xs), 3) for i in range(3)]] if xs else None,
                       'sample': hits[:10], 'A_faces': [h[0] for h in hits], 'B_faces': sorted({h[1] for h in hits})}
json.dump(R, open(OUT, 'w'))
print('DONE', {k: (v['faces'], v['area_cm2'], v['fully_on_B']) for k, v in R.items()})
