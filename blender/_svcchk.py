# galley service door: lining / door clearance over the whole door_service motion (after door_anim)
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
scn = bpy.context.scene; vl = bpy.context.view_layer
def bvh(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
FIX = [n for n in ("FUS_Body", "CAB_Liner", "CAB_Frames", "CAB_Galley", "CAB_GalleyFittings", "CAB_LavShell", "CAB_SignExitService") if bpy.data.objects.get(n)]
MOV = [n for n in ("DOOR_Service_R", "DOOR_Service_R_Lining", "DOOR_ServiceArm_R", "DOOR_ServiceArmBracket_R", "DOOR_Baggage_L", "DOOR_BaggageArm_L") if bpy.data.objects.get(n)]
scn.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
FB = {n: bvh(bpy.data.objects[n], dg) for n in FIX}
out = {}
for f in range(0, 101, 5):
    scn.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    for m in MOV:
        mb = bvh(bpy.data.objects[m], dg)
        for n in FIX:
            k = len(mb.overlap(FB[n]))
            if k: out.setdefault(m+'/'+n, []).append((f, k))
    if f in (0, 100):
        lb = bvh(bpy.data.objects["DOOR_Service_R_Lining"], dg)
        out['lining_vs_arm_%d' % f] = len(lb.overlap(bvh(bpy.data.objects["DOOR_ServiceArm_R"], dg)))
scn.frame_set(0); vl.update()
d = bpy.data.objects["DOOR_Service_R"]
result = {'overlaps_by_frame': out, 'door_note': d.get('anim_note', '')}
