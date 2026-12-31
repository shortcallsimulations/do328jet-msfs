# DO328JET v0.61 (2026-10-13, the author's v0.60 test: 'The rubber boot should stay. Right now theres an extra section of rubber above the
# boot'): the control column's boot clamp flange (M_CkBoot faces of CKPT_Column_<s>, build_simaids.py v3) was stretched +115 mm with the
# column by _register.py while floor_raise.py lifted only the boot (+75 mm), so it floated ~40 mm above the boot top.  Removes those faces
# (and their now-loose vertices) from both columns; idempotent.  build_simaids.py no longer builds the flange.
import bpy, bmesh
result = {}
for s in 'LR':
    o = bpy.data.objects.get('CKPT_Column_' + s)
    if o is None: result[s] = 'missing'; continue
    me = o.data
    idx = [i for i, m in enumerate(me.materials) if m and m.name == 'M_CkBoot']
    bm = bmesh.new(); bm.from_mesh(me)
    faces = [f for f in bm.faces if f.material_index in idx]
    n = len(faces)
    if n:
        bmesh.ops.delete(bm, geom=faces, context='FACES')
        loose = [v for v in bm.verts if not v.link_faces]
        if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(me); me.update()
    bm.free()
    result[s] = {'faces_removed': n, 'verts': len(me.vertices)}
