import bpy, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
sc = bpy.context.scene; vl = bpy.context.view_layer
def tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]; F = [list(p.vertices) for p in me.polygons]
    mats = [s.material.name if s.material else None for s in o.material_slots]; fm = [mats[p.material_index] for p in me.polygons]
    o.evaluated_get(dg).to_mesh_clear(); return BVHTree.FromPolygons(V, F), V, F, fm
R = {}
for f in (0.0, 3.5, 13.0):
    sc.frame_set(int(f), subframe=f - int(f)); vl.update()
    bar = bpy.data.objects['HATCH_TypeIII_L_ExtBar']; M = bar.matrix_world; Mi = M.inverted()
    B = tree(bar)
    R['f%.1f' % f] = {'bar_origin': [round(c, 4) for c in M.translation], 'barZ': [round(c, 3) for c in M.to_3x3() @ Vector((0, 0, 1))]}
    for other in ('HATCH_TypeIII_L', 'HATCH_TypeIII_L_ExtHandle'):
        T = tree(bpy.data.objects[other]); ov = B[0].overlap(T[0]); pts = []
        for a, b in ov[:12]:
            ca = sum((B[1][i] for i in B[2][a]), Vector()) / len(B[2][a]); cb = sum((T[1][i] for i in T[2][b]), Vector()) / len(T[2][b])
            pts.append({'bar_local': [round(x * 1000, 1) for x in Mi @ ca], 'bar_mat': B[3][a], 'oth_local': [round(x * 1000, 1) for x in Mi @ cb], 'oth_mat': T[3][b]})
        R['f%.1f' % f][other] = {'n': len(ov), 'pts': pts}
json.dump(R, open(REP, 'w'), indent=1)
