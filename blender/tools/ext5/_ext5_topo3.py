# DO328JET ext5 - topology follow-up R3 (after the ext5 apply, 2026-10-21): the last non-manifold edges on the exterior
#   handles   DOOR_ServiceHandle_R / DOOR_BaggageHandle_L: the copy's merge-by-distance joined the main-door handle's three separate
#             islands (recess middle + two end caps) at their touching end walls -> 8 edges with 4 faces (back-to-back walls). The edges are
#             split again, so the parts are separate islands exactly like the source DOOR_MainHandle_L (no vertex moves).
#   WING_Main 3 folded slivers (0.09-0.23 mm2) left at a spoiler-lip end on two 4-face edges -> deleted (+ loose edges / verts).
#   Every change is accepted per object only if its non-manifold and wrongly-wound edges drop to 0 and no open edge is added
#   (split edges become open borders by design - counted separately).
import bpy, bmesh
TAG = 'EXT5_TOPO3_R1'
SMALL = 0.5e-6
def _state(bm):
    nonman = sum(1 for e in bm.edges if len(e.link_loops) > 2)
    flip = sum(1 for e in bm.edges if len(e.link_loops) == 2 and e.link_loops[0].vert == e.link_loops[1].vert)
    openn = sum(1 for e in bm.edges if len(e.link_loops) == 1)
    return {'nonman': nonman, 'flip': flip, 'open': openn, 'faces': len(bm.faces), 'verts': len(bm.verts)}
def fix(ob, mode):
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); s0 = _state(bm)
    co0 = sorted(tuple(round(c, 7) for c in v.co) for v in bm.verts)
    if mode == 'split':
        es = [e for e in bm.edges if len(e.link_faces) > 2]
        bmesh.ops.split_edges(bm, edges=es)
        n = len(es)
    else:
        kill = {f for e in bm.edges if len(e.link_faces) > 2 for f in e.link_faces if f.calc_area() < SMALL}
        n = len(kill)
        bmesh.ops.delete(bm, geom=list(kill), context='FACES_ONLY')
        le = [e for e in bm.edges if not e.link_faces]
        if le: bmesh.ops.delete(bm, geom=le, context='EDGES')
        lv = [v for v in bm.verts if not v.link_edges]
        if lv: bmesh.ops.delete(bm, geom=lv, context='VERTS')
    s1 = _state(bm)
    co1 = sorted(set(tuple(round(c, 7) for c in v.co) for v in bm.verts))
    moved = len(set(co1) - set(co0))                  # positions that did not exist before (must be 0)
    ok = s1['nonman'] == 0 and s1['flip'] == 0 and moved == 0 and (mode == 'split' or s1['open'] <= s0['open'])
    if ok:
        bm.to_mesh(me); me.update(); ob['ext5_topo3'] = TAG
    bm.free()
    return {'mode': mode, 'n': n, 'before': s0, 'after': s1, 'new_positions': moved, 'ok': ok}
def run(args=None):
    out = {'tag': TAG}
    for n, m in (('DOOR_ServiceHandle_R', 'split'), ('DOOR_BaggageHandle_L', 'split'), ('WING_Main', 'slivers')):
        o = bpy.data.objects.get(n)
        if o is None or o.get('ext5_topo3'): out[n] = 'skip'; continue
        out[n] = fix(o, m)
    return out
