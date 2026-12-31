# DO328JET v1.24h glareshield v10 (the author 2026-10-26 after v1.24g: "There's a small seam in the trim and of course underneath will need
# cleaning up ... the bottom under the chrono appears to be sloping up? It should be pretty much flat on the bottom").
# BACKGROUND on the main file:  blender -b <MAIN> --factory-startup --python _v124h_gs.py -- <gsend10.json> <NEW.blend> <MAIN>
#  - CKPT_GSEnd3_L / _R <- v10 (cloud gs_design10.py / gs_build10.py -> gsend10.json): the navy face stays in the centre glareshield's
#    face plane with its flat bottom (WL 2.8899) and ends where it meets the windshield foot (|BL| ~0.54) - v7-v9 swept it 15 cm aft
#    and 1 cm up right after the joint (the 'sloping up' bottom; that sheet pierced the top = the seam).  Light lining from the lip's lower
#    edge down over the closeout's top edge; a lining filler between the closeout floor and the panel top and a dark backstop behind
#    the closeout's upper part (the see-through slits to the nose / wiper from a lowered eye).  No bead.
#  - M_SLIP_Back (slip indicator window): cream -> dark grey (the wide photo: dark window, white centre lines).
#  Centre glareshield, closeouts: unchanged (v1.24g).  Then: candidate saved COMPRESSED (copy), <NEW>.json = {base_md5, new_md5, ok}.
import bpy, bmesh, sys, os, json, hashlib, time, traceback, math
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; GJ, NEW, MAIN = a[0], a[1], a[2]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'cand_from': bpy.data.filepath}
try:
    D = bpy.data; G = json.load(open(GJ))
    # ---------------------------------------------------------------- 1. end pieces v10
    order = ['M_GS_Top', 'M_GS_Under', 'M_CkGlare', 'M_CkLiner']; mats = {n: D.materials[n] for n in order}
    for name, ob in G['objects'].items():
        obj = D.objects[name]; old = obj.data
        if obj.matrix_world != Matrix.Identity(4): raise RuntimeError(name + ' is not at the identity transform')
        me = D.meshes.new(name + '_v10'); me.from_pydata([tuple(v) for v in ob['v']], [], [tuple(f) for f in ob['f']])
        for n in order: me.materials.append(mats[n])
        me.polygons.foreach_set('material_index', [order.index(m) for m in ob['m']])
        me.validate(clean_customdata=False); me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces: f.smooth = True
        nsharp = 0
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(35): e.smooth = False; nsharp += 1
        bm.to_mesh(me); bm.free(); me.update()
        obj.data = me; oldname = old.name
        if old.users == 0: D.meshes.remove(old)
        me.name = oldname
        obj['detail'] = ('Glareshield end v10 (the author 2026-10-26: flat face bottom, seam, underside): face in the centre plane with its flat '
                         'bottom, lining under the lip, filler + backstop: tools/ck/v124h/gs_design10.py')
        R['new_' + name] = {'v': len(me.vertices), 'f': len(me.polygons), 'sharp': nsharp,
                            'mats': {n: sum(1 for p in me.polygons if p.material_index == i) for i, n in enumerate(order)}}
    # ---------------------------------------------------------------- 2. slip indicator window colour
    mt = D.materials['M_SLIP_Back']; mt.diffuse_color = (0.10, 0.10, 0.11, 1.0)
    if mt.use_nodes and mt.node_tree.nodes.get('Principled BSDF'): mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.10, 0.10, 0.11, 1.0)
    R['slip_back'] = list(mt.diffuse_color)
    ok = all(R['new_' + k]['f'] >= 500 for k in G['objects'])
    MD = os.path.dirname(MAIN); n = 0
    for im in D.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep): im.filepath = '//' + ap[len(MD) + 1:]; n += 1
    R['paths_made_relative'] = n
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1)
    R['ok'] = bool(ok)
    if not ok: R['err'] = 'check failed'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V124G_GS', R.get('ok'))
