# DO328JET v0.61 (2026-10-13) - glareshield ears in front of the lining everywhere (the author's v0.60 test: "some clipping and funkiness near
# glareshield").  The light-grey ear skirt CKPT_GSEar_<s> (glare_v7) runs a few mm in front of the airframe lining and, by design, tucks
# behind it past the lip end; where the two coarse meshes cross, the lining pokes through the skirt in long thin shards (ID renders
# fix61/cmp/inv).  This step, run after _register apply + liner_earcut (final positions), works on the ear mesh only:
#   * every ear vertex closer than CLR to the lining (or behind it), measured along the lining normal towards the cabin, is moved out to CLR;
#   * ear faces whose vertices all lie more than HIDE behind the lining (the tucked-in part nobody sees) are deleted first, so the ear now
#     ends in a clean edge on the lining instead of a crossing.
# Idempotent per build (glare is rebuilt by every chain run; a second run finds nothing to move).  Writes nothing but its result dict.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
CLR = float(globals().get('EAR_CLR', 0.003)); HIDE = float(globals().get('EAR_HIDE', 0.008)); REACH = 0.06
R = {}
dg = bpy.context.evaluated_depsgraph_get()
lin = bpy.data.objects['CKPT_Liner']; le = lin.evaluated_get(dg); lm = le.to_mesh()
LT = BVHTree.FromPolygons([le.matrix_world @ v.co for v in lm.vertices], [tuple(p.vertices) for p in lm.polygons]); le.to_mesh_clear()
def sd_of(p):
    loc, nrm, fi, dist = LT.find_nearest(p, REACH)
    if loc is None: return None, None
    n = nrm.normalized()
    if n.dot(Vector((0.0, loc.y, 2.60))-loc) < 0: n = -n            # towards the cabin
    return (p-loc).dot(n), n
for s in 'LR':
    ob = bpy.data.objects.get('CKPT_GSEar_'+s)
    if ob is None: R[s] = 'missing'; continue
    M = ob.matrix_world; Mi = M.inverted(); me = ob.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    info = {}
    for v in bm.verts:
        p = M @ v.co; sd, n = sd_of(p); info[v.index] = (sd, n)
    dead = [f for f in bm.faces if all(info[v.index][0] is not None and info[v.index][0] < -HIDE for v in f.verts)]
    nf0 = len(bm.faces)
    if dead: bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.verts.ensure_lookup_table()
    moved = 0; mx = 0.0
    for v in bm.verts:
        p = M @ v.co; sd, n = sd_of(p)
        if sd is not None and sd < CLR:
            d = CLR-sd; v.co = Mi @ (p+n*d); moved += 1; mx = max(mx, d)
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    ob['ear61'] = 1
    R[s] = {'faces_deleted': len(dead), 'faces': nf0, 'verts_moved': moved, 'max_push_mm': round(mx*1000, 1)}
EAR61 = R
result = R
