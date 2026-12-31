"""sq_gsface.py (BACKGROUND): v1.53 step e - seam lines on the navy glareshield end faces (CKPT_GSEnd5_Face_L/R, coaming r6).
The face mesh has duplicate vertices along internal seams (split patches) and sharp marks on nearly flat edges, which the sim shades as
thin vertical lines / a step.  Merge vertices closer than 0.05 mm; clear 'sharp' on edges whose faces meet at less than 25 deg (real
creases - the rounded nose, the outline - stay).  Shape unchanged (moves < 0.05 mm).
usage: blender -b <in.blend> --factory-startup --python sq_gsface.py -- <out.blend> <report.json>"""
import bpy, bmesh, sys, json, hashlib, math
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
D = bpy.data; vl = bpy.context.view_layer
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'src': D.filepath, 'src_md5': md5(D.filepath)}
for nm in ('CKPT_GSEnd5_Face_L', 'CKPT_GSEnd5_Face_R'):
    o = D.objects.get(nm)
    if o is None: R[nm] = 'missing'; continue
    if o.data.users > 1: o.data = o.data.copy()
    me = o.data; v0 = len(me.vertices)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
    bm.to_mesh(me); bm.free(); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table(); clr = 0; keep = 0
    flat = set()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(25): flat.add(e.index)
    bnd = sum(1 for e in bm.edges if e.is_boundary); bm.free()
    for e in me.edges:
        if e.use_edge_sharp:
            if e.index in flat: e.use_edge_sharp = False; clr += 1
            else: keep += 1
    o['detail_v153e'] = 'v1.53 (2026-11-11) step e: duplicate seam vertices merged, sharp marks cleared on flat edges (no seam lines)'
    R[nm] = {'verts_before': v0, 'verts_after': len(me.vertices), 'sharp_cleared': clr, 'sharp_kept': keep, 'boundary_edges_after': bnd}
vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = md5(OUT)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_GSFACE', json.dumps(R))
