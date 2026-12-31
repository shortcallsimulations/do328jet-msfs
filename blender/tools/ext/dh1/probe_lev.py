# probe: lever vs door overlaps during door_main frames 0-12 (background, read-only)
import bpy, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]
scn = bpy.context.scene; vl = bpy.context.view_layer
lev = bpy.data.objects['DOOR_MainHandleLever_L']; door = bpy.data.objects['DOOR_Main_L']
def bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    V = [o.matrix_world @ v.co for v in me.vertices]; T = [tuple(t.vertices) for t in me.loop_triangles]
    mi = [me.polygons[t.polygon_index].material_index for t in me.loop_triangles]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, T), V, T, mi
R = {}
for f10 in range(0, 121, 5):
    f = f10 / 10.0; scn.frame_set(int(f), subframe=f - int(f)); vl.update()
    bl, Vl, Tl, ml = bvh(lev); bd, Vd, Td, md = bvh(door)
    pr = bl.overlap(bd)
    if not pr: R[f] = 0; continue
    Mi = lev.matrix_world.inverted()
    loc = []
    for a, b in pr[:40]:
        c = sum((Vl[i] for i in Tl[a]), Vector()) / 3; cl = Mi @ c
        # penetration: distance of lever tri verts behind the door surface along the door normal (signed via nearest)
        loc.append(dict(lev_local_mm=[round(x * 1000, 1) for x in cl], lev_mat=lev.material_slots[ml[a]].material.name if lev.material_slots else None,
                        door_mat=door.material_slots[md[b]].material.name))
    # depth: max distance of lever verts that are inside the door solid (ray parity along +normal)
    R[f] = dict(n=len(pr), sample=loc[:12])
scn.frame_set(0)
json.dump(R, open(OUT, 'w'), indent=1)
