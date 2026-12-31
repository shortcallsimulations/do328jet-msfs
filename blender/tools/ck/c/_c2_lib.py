# DO328JET v0.91 step C2 - A-post column + top junction + visor rail, both sides (the author 2026-10-20: "pillar is wrinkled at the top",
# visor rail "needs to be refined").  Shared by the review build and the live apply.  apply_c2(C): C = c2_r1.json
#   {'post': {verts (world, LH), faces, mats, materials}, 'rail': {...}, 'rule': {...}}; RH = mirror x -> -x (the _R objects are
#   exact mirrors of the _L ones).
#  - new objects CKPT_APost_L / _R (INT_Cockpit; M_CkLiner + M_SealRubber; smooth + sharp by angle 45 deg; box UVs at the windshield
#    surround's texel density);
#  - old faces under the new part removed from CKPT_WFSideWin_<s>, CKPT_WFWindshield_<s>, CKPT_WFAPost_<s> (frames: polygons whose
#    vertices all lie inside the new outline or within 4 mm outside its glass edges) and CKPT_WFSideWinSeal_<s>,
#    CKPT_WFWindshieldSeal_<s> (seals: wholly inside the outline) - always keeping a 20 mm band at the side / bottom cuts and 15 mm at
#    the top edge where the new part blends into the kept surfaces.  Old meshes kept as '<mesh>_pre_c2' (fake user).
#  - CKPT_VisorRail_<s>: mesh replaced by the new rail (old mesh kept as '<mesh>_pre_c2', fake user).
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
def _to_a(R):
    P0, D, U, WV = (np.array(R[k], float) for k in ('P0', 'D', 'U', 'WV'))
    return lambda X: np.stack([(np.asarray(X)-P0)@D, (np.asarray(X)-P0)@U, (np.asarray(X)-P0)@WV], -1)
def _inside(P, poly):
    poly = np.asarray(poly, float); x, y = P[:, 0], P[:, 1]; ins = np.zeros(len(P), bool)
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[i-1]
        if yi == yj: continue
        c = ((yi > y) != (yj > y)) & (x < (xj-xi)*(y-yi)/(yj-yi)+xi); ins ^= c
    return ins
def _seg_dist(P, poly):
    poly = np.asarray(poly, float); d = np.full(len(P), np.inf)
    for a, b in zip(poly[:-1], poly[1:]):
        ab = b-a; tt = np.clip(((P-a)@ab)/max(ab@ab, 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(P-(a+np.outer(tt, ab)), axis=1))
    return d
def vert_ok(R, co, frame):
    """co: (n,3) LH-world coordinates.  True per vertex = may go (the polygon goes when all its vertices may)."""
    A = _to_a(R)(co); ts = A[:, [1, 0]]; ins = _inside(ts, R['POLY'])
    if frame: ins = ins | ((np.minimum(_seg_dist(ts, R['BL']), _seg_dist(ts, R['BR'])) < R['DIL']) & (A[:, 2] < R['DIL_W_MAX']))
    dl = np.min([_seg_dist(ts, p) for p in R['LR']], axis=0); dt = np.min([_seg_dist(ts, p) for p in R['TB']], axis=0)
    return ins & (dl >= R['KEEP_LR']) & (dt >= R['KEEP_TB']) & (A[:, 0] >= R['S_MIN']) & (A[:, 2] > R['W_MIN']) & (A[:, 2] < R['W_MAX'])
def _keep_copy(me):
    nm = me.name+'_pre_c2'
    if bpy.data.meshes.get(nm) is None:
        c = me.copy(); c.name = nm; c.use_fake_user = True
    return nm
def trim(ob, R, frame, mirror):
    me = ob.data; mw = ob.matrix_world
    co = np.array([(mw @ v.co)[:] for v in me.vertices])
    if mirror: co[:, 0] = -co[:, 0]
    ok = vert_ok(R, co, frame)
    idx = [p.index for p in me.polygons if all(ok[v] for v in p.vertices)]
    if not idx: return {'deleted': 0, 'polys_before': len(me.polygons)}
    kept = _keep_copy(me); n0 = len(me.polygons)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in idx], context='FACES'); bm.to_mesh(me); bm.free(); me.update()
    return {'deleted': len(idx), 'polys_before': n0, 'polys_after': len(me.polygons), 'backup': kept}
def _uv_density(me):
    if not me.uv_layers: return None
    uv = me.uv_layers.active.data; r = []
    for p in me.polygons[:4000]:
        li = list(p.loop_indices); vi = list(p.vertices)
        for a in range(len(li)):
            b = (a+1) % len(li); L3 = (me.vertices[vi[a]].co-me.vertices[vi[b]].co).length
            if L3 > 1e-5: r.append((uv[li[a]].uv-uv[li[b]].uv).length/L3)
    r.sort(); return r[len(r)//2] if r else None
def _box_uv(me, dens, name):
    uvl = me.uv_layers.new(name=name); me.uv_layers.active = uvl
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for li, vi in zip(p.loop_indices, p.vertices):
            co = me.vertices[vi].co; uvl.data[li].uv = (co[a]*dens, co[b]*dens)
def build_mesh(name, M, mirror, sharp_deg, uv_ref):
    me = bpy.data.meshes.new(name)
    for mn in M['materials']:
        m = bpy.data.materials.get(mn)
        if m is None: raise RuntimeError('material missing: '+mn)
        me.materials.append(m)
    bm = bmesh.new(); bv = []
    for v in M['verts']: bv.append(bm.verts.new(Vector((-v[0], v[1], v[2]) if mirror else v)))
    bad = 0
    for f, mi in zip(M['faces'], M['mats']):
        try:
            fa = bm.faces.new([bv[i] for i in (f[::-1] if mirror else f)]); fa.material_index = mi
        except ValueError: bad += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(sharp_deg))
    dens = _uv_density(uv_ref.data) if uv_ref is not None else None
    if dens: _box_uv(me, dens, uv_ref.data.uv_layers.active.name)
    return me, bad, dens
def apply_c2(C, sides=('L', 'R')):
    R = C['rule']; rep = {'version': C.get('version')}
    for s in sides:
        mirror = s == 'R'; name = 'CKPT_APost_'+s
        if bpy.data.objects.get(name): raise RuntimeError(name+' exists already')
        ref = bpy.data.objects['CKPT_WFWindshield_'+s]
        r = {}
        for base in R['frames']+R['seals']:
            ob = bpy.data.objects[base+'_'+s]; r[ob.name] = trim(ob, R, base in R['frames'], mirror)
        me, bad, dens = build_mesh(name, C['post'], mirror, 45.0, ref)
        ob = bpy.data.objects.new(name, me); coll = bpy.data.collections.get('INT_Cockpit') or ref.users_collection[0]; coll.objects.link(ob)
        ob['c2_v091'] = 'C2R1'
        r[name] = {'verts': len(me.vertices), 'faces': len(me.polygons), 'bad_faces': bad, 'uv_density': dens, 'collection': coll.name,
                   'mats': [m.name for m in me.materials], 'seal_faces': sum(1 for p in me.polygons if p.material_index == 1)}
        rail = bpy.data.objects['CKPT_VisorRail_'+s]; old = rail.data
        if any(abs(rail.matrix_world[i][j]-(1 if i == j else 0)) > 1e-9 for i in range(4) for j in range(4)): raise RuntimeError('rail transform not identity')
        Rm = dict(C['rail']); Rm['materials'] = [m.name for m in old.materials][:1] or Rm['materials']
        new, bad2, dens2 = build_mesh(old.name+'_c2', Rm, mirror, 40.0, rail if old.uv_layers else None)
        kept = _keep_copy(old); oldname = old.name; rail.data = new
        if old.users == 0: bpy.data.meshes.remove(old)
        new.name = oldname; rail['c2_v091'] = 'C2R1'
        r[rail.name] = {'verts': len(new.vertices), 'faces': len(new.polygons), 'bad_faces': bad2, 'backup': kept, 'mats': [m.name for m in new.materials]}
        rep[s] = r
    return rep
