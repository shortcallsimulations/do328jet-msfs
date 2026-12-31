# per-object overlap of the cargo-door arm parts through the swing (BACKGROUND, read-only):  blender -b <file> --python _ext5_armchk.py -- <out.json>
import bpy, sys, json
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--')+1]
sc = bpy.context.scene
def bvh(n):
    o = bpy.data.objects[n]; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons], all_triangles=False); ev.to_mesh_clear(); return t
ENV = ['FUS_Fuselage', 'DOOR_Baggage_L', 'DOOR_BaggageLiner_L', 'BAG_Jamb', 'BAG_Walls', 'BAG_Lining', 'DOOR_BaggageHandle_L', 'DOOR_BaggageHandleLever_L', 'DOOR_BaggageArmBracket_L', 'DOOR_BaggageArmFitting_L']
rep = {}
for f in (0, 60, 70, 75, 80, 85, 90, 95, 100):
    sc.frame_set(f); ta = bvh('DOOR_BaggageArm_L'); row = {}
    for n in ENV:
        if bpy.data.objects.get(n) is None: continue
        k = len(ta.overlap(bvh(n)))
        if k: row[n] = k
    rep[f] = row
json.dump({'file': bpy.data.filepath, 'arm_overlaps': rep}, open(OUT, 'w'), indent=1)
