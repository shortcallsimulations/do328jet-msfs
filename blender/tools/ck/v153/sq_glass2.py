"""sq_glass2.py (BACKGROUND): v1.53 step f - second pass of step d + backing clearance.
 - CKPT_WinMould faces whose centre is still within 0.6 mm of GLASS_Cockpit with antiparallel normals: all their vertices move 1.2 mm along
   the face normal (toward the cabin), once per vertex.
 - CKPT_WinBacking_L/R faces whose centre is within 0.8 mm of FUS_Fuselage / FUS_WinRetainer_L/R / GLASS_Cockpit are deleted (no new z-fight).
usage: blender -b <in.blend> --factory-startup --python sq_glass2.py -- <out.blend> <report.json>"""
import bpy, bmesh, sys, json, hashlib
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def tree(names):
    V = []; F = []
    for n in names:
        o = D.objects.get(n)
        if o is None: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world; b = len(V)
        V += [M @ v.co for v in me.vertices]; F += [[b + i for i in p.vertices] for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
R = {'src': D.filepath, 'src_md5': md5(D.filepath)}
TG = tree(['GLASS_Cockpit'])
o = D.objects['CKPT_WinMould']; M = o.matrix_world; Mi = M.inverted(); N3 = M.inverted().transposed().to_3x3()
bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); moved = set(); nf = 0
for f in bm.faces:
    c = M @ f.calc_center_median(); n = (N3 @ f.normal).normalized()
    loc, nb, i, d = TG.find_nearest(c, 0.0006)
    if loc is None or n.dot(nb) > -0.8: continue
    nf += 1
    for v in f.verts:
        if v.index in moved: continue
        v.co = Mi @ ((M @ v.co) + n * 0.0012); moved.add(v.index)
bm.to_mesh(o.data); bm.free(); o.data.update()
R['mould_faces'] = nf; R['mould_verts_moved'] = len(moved)
TX = tree(['FUS_Fuselage', 'FUS_WinRetainer_L', 'FUS_WinRetainer_R', 'GLASS_Cockpit'])
for s in 'LR':
    b = D.objects.get('CKPT_WinBacking_' + s)
    if b is None: continue
    Mb = b.matrix_world; bm = bmesh.new(); bm.from_mesh(b.data)
    kill = [f for f in bm.faces if TX.find_nearest(Mb @ f.calc_center_median(), 0.0008)[0] is not None]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(b.data); bm.free(); b.data.update(); R['backing_' + s + '_deleted'] = len(kill); R['backing_' + s + '_faces'] = len(b.data.polygons)
vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = md5(OUT)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_GLASS2', json.dumps(R))
