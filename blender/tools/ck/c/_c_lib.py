# DO328JET v0.91 step C1 - centre post as one clean column (the author 2026-10-20: "center post is very wrinkled"; "Continue with b and c").
# Shared by the review build and the live apply.  apply_c1(C): C = c1.json {'verts' (world), 'faces', 'placard_shift' (world vector)}.
#  - new object CKPT_CentrePost (collection INT_Cockpit, material M_CkLiner, smooth + sharp by angle 40 deg, box UVs at the windshield
#    surround's texel density when it has UVs);
#  - CKPT_PostPlacards (deviation-card holder + EPI) moved aft by placard_shift onto the new face.
# The old surround faces inside the column are left in place (hidden inside it).
import bpy, bmesh, math
from mathutils import Vector, Matrix
NAME = 'CKPT_CentrePost'
def _uv_density(me):
    if not me.uv_layers: return None
    uv = me.uv_layers.active.data; r = []
    for p in me.polygons[:4000]:
        li = list(p.loop_indices); vi = list(p.vertices)
        for a in range(len(li)):
            b = (a + 1) % len(li); L3 = (me.vertices[vi[a]].co - me.vertices[vi[b]].co).length
            if L3 > 1e-5: r.append((uv[li[a]].uv - uv[li[b]].uv).length / L3)
    r.sort(); return r[len(r) // 2] if r else None
def _box_uv(me, dens, name):
    uvl = me.uv_layers.new(name=name); me.uv_layers.active = uvl
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for li, vi in zip(p.loop_indices, p.vertices):
            co = me.vertices[vi].co; uvl.data[li].uv = (co[a] * dens, co[b] * dens)
def apply_c1(C):
    if bpy.data.objects.get(NAME): raise RuntimeError(NAME + ' exists already')
    ref = bpy.data.objects['CKPT_WFWindshield_L']; pl = bpy.data.objects['CKPT_PostPlacards']
    mat = bpy.data.materials.get('M_CkLiner')
    if mat is None: raise RuntimeError('M_CkLiner missing')
    me = bpy.data.meshes.new(NAME); me.materials.append(mat)
    bm = bmesh.new(); bv = [bm.verts.new(Vector(v)) for v in C['verts']]; bad = 0
    for f in C['faces']:
        try: bm.faces.new([bv[i] for i in f])
        except ValueError: bad += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40.0))
    dens = _uv_density(ref.data)
    if dens: _box_uv(me, dens, ref.data.uv_layers.active.name)
    ob = bpy.data.objects.new(NAME, me)
    coll = bpy.data.collections.get('INT_Cockpit') or ref.users_collection[0]; coll.objects.link(ob)
    ob['c_v091'] = 'C1'
    sh = Vector(C['placard_shift'])
    if pl.parent is not None: raise RuntimeError('CKPT_PostPlacards has a parent - shift not handled')
    pl.matrix_world = Matrix.Translation(sh) @ pl.matrix_world; pl['c_v091'] = 'C1'
    return {'verts': len(me.vertices), 'faces': len(me.polygons), 'bad_faces': bad, 'uv_density': dens, 'collection': coll.name,
            'placard_shift_mm': round(sh.length * 1000, 1),
            'sharp': sum(1 for a in me.attributes['sharp_edge'].data if a.value) if 'sharp_edge' in me.attributes else 0}
