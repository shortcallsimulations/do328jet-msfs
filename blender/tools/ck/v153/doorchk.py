import bpy, bmesh, sys, json
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1:][0]
dg = bpy.context.evaluated_depsgraph_get(); D = bpy.data
def tree(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); oe.to_mesh_clear(); bm.normal_update(); return bm
R = {}
for dn, jn in [('DOOR_HydA_L', 'BAY_HydA_Jamb'), ('DOOR_HydB_R', 'BAY_HydB_Jamb'), ('DOOR_O2Bottle_R', 'BAY_O2_Jamb'), ('DOOR_O2Service_R', 'BAY_O2_Jamb'), ('DOOR_LPAir_R', 'BAY_LPAir_Jamb')]:
    db = tree(D.objects[dn]); T = BVHTree.FromBMesh(db); jb = tree(D.objects[jn]); b = [0, 0, 0, 0]
    for f in jb.faces:
        loc, n, i, d = T.find_nearest(f.calc_center_median(), 0.002)
        if loc is None or abs(n.dot(f.normal)) < 0.95: continue
        b[0 if d < 0.0002 else 1 if d < 0.0005 else 2 if d < 0.001 else 3] += 1
    R[dn] = b; db.free(); jb.free()
json.dump(R, open(OUT, 'w')); print('DOORCHK', R)
