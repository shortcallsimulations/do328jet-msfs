# r2 (b4): band (0,1) outboard material + threshold from the json (band01_outboard_mat / band_xmin); post foot faces come with the
# end piece.
# DO328JET v0.91 step B (glareshield brow to the A-post + new end box; the author 2026-10-20: traced photos, "I believe the glare shield
# should be touching the pillar", "Continue with b and c").  Shared by the review build and the live apply.
#   apply_b(B): B = b1.json ({'glare': {upd, old, ...}, 'ep': {verts, faces, mats, matnames, ...}}), world coordinates, LH end piece.
#   - CKPT_Glareshield: the 264 ring vertices outboard of the tongue (|BL| > 0.628, both sides) moved to the brow section (checked
#     against the expected old positions first); band (0,1) faces outboard of BL 0.55 -> M_CkGlare (navy face).
#   - CKPT_GSCloseout_L / _R: mesh replaced by the new end piece (RH = mirror in BL, winding reversed), smooth + sharp by angle 40 deg,
#     planar box UVs at the old texel density.  The old mesh datablocks are removed when no longer used.
import bpy, bmesh, math
from mathutils import Vector
ANGLE = 40.0
RING = 11
def _uv_density(me):
    """UV units per metre of the old mesh (median over edges), None without UVs"""
    if not me.uv_layers: return None
    uv = me.uv_layers.active.data; r = []
    for p in me.polygons:
        li = list(p.loop_indices); vi = list(p.vertices)
        for a in range(len(li)):
            b = (a + 1) % len(li); L3 = (me.vertices[vi[a]].co - me.vertices[vi[b]].co).length
            if L3 > 1e-5: r.append((uv[li[a]].uv - uv[li[b]].uv).length / L3)
    r.sort(); return r[len(r) // 2] if r else None
def _box_uv(me, dens, layer_name):
    uvl = me.uv_layers.new(name=layer_name) if layer_name not in me.uv_layers else me.uv_layers[layer_name]
    me.uv_layers.active = uvl
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for li, vi in zip(p.loop_indices, p.vertices):
            co = me.vertices[vi].co; uvl.data[li].uv = (co[a] * dens, co[b] * dens)
def patch_glareshield(G, tol=1e-3):
    ob = bpy.data.objects['CKPT_Glareshield']; me = ob.data
    if me.users > 1: raise RuntimeError('shared glareshield mesh')
    if len(me.vertices) != 1111: raise RuntimeError('glareshield vertex count %d (expected 1111)' % len(me.vertices))
    M = ob.matrix_world; Mi = M.inverted(); err = 0.0
    for k, old in G['old'].items():
        err = max(err, (M @ me.vertices[int(k)].co - Vector(old)).length)
    if err > tol: raise RuntimeError('glareshield vertices differ from the dump (max %.4f m) - not patching' % err)
    for k, new in G['upd'].items(): me.vertices[int(k)].co = Mi @ Vector(new)
    names = [m.name if m else None for m in me.materials]
    mn = G.get('band01_outboard_mat', 'M_CkGlare'); xmin = G.get('band_xmin', 0.55)
    if mn not in names: raise RuntimeError(mn + ' slot missing on the glareshield')
    gi = names.index(mn); nmat = 0
    for p in me.polygons:
        roles = {v % RING for v in p.vertices}
        if roles == {0, 1} and min(abs((M @ me.vertices[v].co).x) for v in p.vertices) > xmin and p.material_index != gi:
            p.material_index = gi; nmat += 1
    me.update()
    return {'max_old_err_mm': round(err * 1000, 3), 'moved': len(G['upd']), 'band01_mat': mn, 'band01_changed': nmat}
def build_closeout(side, E):
    ob = bpy.data.objects['CKPT_GSCloseout_' + side]; old = ob.data
    if old.users > 1: raise RuntimeError('shared closeout mesh ' + old.name)
    sgn = 1.0 if side == 'L' else -1.0; Mi = ob.matrix_world.inverted()
    dens = _uv_density(old); uvname = old.uv_layers.active.name if old.uv_layers else 'UVMap'
    slot = [m.name if m else None for m in old.materials]
    for n in E['matnames']:
        if n not in slot:
            m = bpy.data.materials.get(n)
            if m is None: raise RuntimeError('material missing ' + n)
            slot.append(n)
    me = bpy.data.meshes.new(old.name + '_b1')
    for n in slot: me.materials.append(bpy.data.materials.get(n) if n else None)
    V = [Mi @ Vector((sgn * v[0], v[1], v[2])) for v in E['verts']]
    F = [list(f) if sgn > 0 else list(reversed(f)) for f in E['faces']]
    bm = bmesh.new(); bv = [bm.verts.new(v) for v in V]; bm.verts.ensure_lookup_table(); bad = 0
    for f, mi in zip(F, E['mats']):
        try:
            face = bm.faces.new([bv[i] for i in f]); face.material_index = slot.index(E['matnames'][mi])
        except ValueError:
            bad += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(ANGLE))
    if dens: _box_uv(me, dens, uvname)
    oldname = old.name; ob.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    me.name = oldname
    return {'verts': len(me.vertices), 'faces': len(me.polygons), 'bad_faces': bad, 'uv_density': dens,
            'sharp': sum(1 for a in me.attributes['sharp_edge'].data if a.value) if 'sharp_edge' in me.attributes else 0}
def apply_b(B):
    rep = {'glare': patch_glareshield(B['glare'])}
    for s in ('L', 'R'): rep['closeout_' + s] = build_closeout(s, B['ep'])
    return rep
