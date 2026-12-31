# DO328JET v1.24f glareshield ends v5 (the author 2026-10-25 evening, sim screenshot + 'the best reference': "a little too much moving in to the
# a pillar and the top of the dashboard looks very messy. It should be a smooth flat surface based on reference pics").
# BACKGROUND on the main file:  blender -b <MAIN> --python _v124f_gs.py -- <gsend5.json> <NEW.blend> <MAIN path for md5>
#  - CKPT_GSEnd3_L / _R: mesh replaced by v5 (cloud gs_design5.py / gs_build5.py -> gsend5.json): the top is ONE straight ruled surface from
#    the windshield foot to the lip top (v3's 13 mm plateau snapped onto the centre lip's underside at |BL| 0.47 - the notch / two-tone top);
#    the 13 mm bull-nose lip and the face / bead as v3; the lip and the face stop at |BL| 0.730 (the A-post's inboard face at the lip top,
#    4 mm inside it) instead of running on across the post's flared foot to 0.785; the top's aft edge and the underside at the glass still
#    run into the post / windshield corner.  First section snapped onto the CKPT_Glareshield |BL| 0.47 boundary (<= 2 mm).
#  - CKPT_GSCloseout_L / _R: the tongue under the lip (v1.24 M_CkGlare -> M_CkLiner) -> M_CkGlare again (the author: the grey wedge read as messy).
#  Then (as v124): image paths under the model folder made relative, candidate saved COMPRESSED (copy, relative_remap off),
#  <NEW>.json = {base_md5, new_md5, ok, report} for _v112_swap.py.
import bpy, bmesh, sys, os, json, hashlib, time, traceback, math
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]; GJ, NEW, MAIN = a[0], a[1], a[2]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'cand_from': bpy.data.filepath}
try:
    D = bpy.data; G = json.load(open(GJ))
    order = ['M_GS_Top', 'M_GS_Under', 'M_CkGlare']; mats = {n: D.materials[n] for n in order}
    R['ends'] = {}
    for name, ob in G['objects'].items():
        obj = D.objects[name]; old = obj.data
        me = D.meshes.new(name + '_v5'); me.from_pydata([tuple(v) for v in ob['v']], [], [tuple(f) for f in ob['f']])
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
        if obj.matrix_world != Matrix.Identity(4): raise RuntimeError(name + ' is not at the identity transform')
        obj.data = me; oldname = old.name
        if old.users == 0: D.meshes.remove(old)
        me.name = oldname
        obj['detail'] = ('Glareshield end v5 (the author 2026-10-25: "too much moving in to the a pillar", "should be a smooth flat surface"): flat ruled '
                         'top windshield foot -> lip, 13 mm bull-nose lip to |BL| 0.730 (A-post face), navy face to a rounded tip at |BL| 0.60, black bead; '
                         'tools/ck/v124f/gs_design5.py')
        R['new_' + name] = {'v': len(me.vertices), 'f': len(me.polygons), 'sharp': nsharp,
                            'mats': {n: sum(1 for p in me.polygons if p.material_index == i) for i, n in enumerate(order)}}
    R['closeout'] = {}
    for s in ('L', 'R'):
        o = D.objects['CKPT_GSCloseout_' + s]; me = o.data
        names = [m.name if m else None for m in me.materials]
        iL = names.index('M_CkLiner'); iG = names.index('M_CkGlare'); n = 0
        for p in me.polygons:
            if p.material_index == iL: p.material_index = iG; n += 1
        me.update(); R['closeout'][s] = n
    ok = (all(R['new_' + k]['f'] >= 500 for k in G['objects']) and all(n > 0 for n in R['closeout'].values()))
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
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V124F_GS', R.get('ok'))
