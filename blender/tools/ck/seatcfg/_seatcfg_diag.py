# seatcfg: where does the LH double touch the lining?  blender -b <tmp.blend> --python _seatcfg_diag.py -- <out.json>
import bpy, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]
def bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear(); return BVHTree.FromPolygons(V, F), V, F
R = {}
for sn in ('CAB_Seat_L11D', 'CAB_Seat_L11'):
    S = bpy.data.objects[sn]; TS, VS, FS = bvh(S)
    for on in ('CAB_Liner', 'CAB_SidewallPanels_L'):
        TL, VL, FL = bvh(bpy.data.objects[on])
        pairs = TS.overlap(TL)
        cs = [[round(c, 3) for c in sum((VS[i] for i in FS[a]), Vector()) / len(FS[a])] for a, b in pairs]
        R['%s|%s' % (sn, on)] = {'n': len(pairs), 'seat_tri_centres': cs[:40]}
    # seat material at the overlapping tris
    me = S.data
R['mats'] = [m.name for m in bpy.data.objects['CAB_Seat_L11D'].data.materials]
json.dump(R, open(OUT, 'w'), indent=1); print('DIAG_DONE')
