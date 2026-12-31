import bpy, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
sc = bpy.context.scene
def tree(name):
    o = bpy.data.objects[name]; dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]; F = [list(p.vertices) for p in me.polygons]
    mats = [s.material.name if s.material else None for s in o.material_slots]; fm = [mats[p.material_index] if mats else None for p in me.polygons]
    o.evaluated_get(dg).to_mesh_clear(); return BVHTree.FromPolygons(V, F), V, F, fm
R = {}
for f, other in ((0, 'CAB_Frames'), (12, 'DOOR_ServiceArmFitting_R')):
    sc.frame_set(f); bpy.context.view_layer.update()
    L = tree('DOOR_Service_R_Lining'); T = tree(other)
    ov = L[0].overlap(T[0])
    pts = []
    for a, b in ov[:40]:
        ca = sum((L[1][i] for i in L[2][a]), Vector()) / len(L[2][a]); cb = sum((T[1][i] for i in T[2][b]), Vector()) / len(T[2][b])
        pts.append({'lin': [round(x, 3) for x in ca], 'lin_mat': L[3][a], 'oth': [round(x, 3) for x in cb], 'oth_mat': T[3][b]})
    R['%s_f%d' % (other, f)] = {'n': len(ov), 'pts': pts}
json.dump(R, open(REP, 'w'), indent=1)
