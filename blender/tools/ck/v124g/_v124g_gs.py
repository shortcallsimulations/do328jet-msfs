# DO328JET v1.24g glareshield v9 (the author 2026-10-25 night: "deploy v9" after the v8 / v9 previews).
# BACKGROUND on the main file:  blender -b <MAIN> --factory-startup --python _v124g_gs.py -- <gsend8.json> <closeout9.json> <NEW.blend> <MAIN>
#  - CKPT_GSEnd3_L / _R: mesh <- v8 (cloud gs_design8.py / gs_build8.py -> gsend8.json).  the author on v1.24f in the sim: "It shoudn't go up
#    right before it reaches the A pillar ... it should be a straight line from the pilots pov" (+ the Avsoft panel poster: flat centre,
#    one straight slope to each end).  The end lip is the straight 3D continuation of the centre lip (STA +0.157 / m, WL -0.21 / m from
#    |BL| 0.47; v7 bent up 38 mm at the post), lip top WL 2.896 at |BL| 0.73; the ~1 mm fascia under it stays dark; end cap black.
#    Materials M_GS_Top / M_GS_Under / M_CkGlare (+ M_CkLiner kept in the slot list, unused).
#  - CKPT_GSCloseout_L / _R: the 6 verts of the outboard top corner at the post (|BL| ~0.75, up to WL 2.913) that rose above the lowered
#    v8 top come down under it (closeout9.json, matched by position; R = mirror).
#  - CKPT_WSFrame_L / _R deleted: the 4 cm black strip on the glass along the windshield foot (gw_v2) - the author: "the glass starts right at
#    the windshield top" (the main-file backup keeps them).
#  - Centre CKPT_Glareshield: unchanged (v1.24f clamp + single-sided).
#  Then: image paths made relative, candidate saved COMPRESSED (copy), <NEW>.json = {base_md5, new_md5, ok, report}.
import bpy, bmesh, sys, os, json, hashlib, time, traceback, math
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; GJ, CJ, NEW, MAIN = a[0], a[1], a[2], a[3]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'cand_from': bpy.data.filepath}
try:
    D = bpy.data; G = json.load(open(GJ)); CL = json.load(open(CJ))['closeout_L']
    # ---------------------------------------------------------------- 1. end pieces v8
    order = ['M_GS_Top', 'M_GS_Under', 'M_CkGlare', 'M_CkLiner']; mats = {n: D.materials[n] for n in order}
    for name, ob in G['objects'].items():
        obj = D.objects[name]; old = obj.data
        if obj.matrix_world != Matrix.Identity(4): raise RuntimeError(name + ' is not at the identity transform')
        me = D.meshes.new(name + '_v8'); me.from_pydata([tuple(v) for v in ob['v']], [], [tuple(f) for f in ob['f']])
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
        obj['detail'] = ('Glareshield end v8 (the author 2026-10-25: "it should be a straight line from the pilots pov" - lip = straight '
                         'continuation of the centre lip to the post): tools/ck/v124g/gs_design8.py')
        R['new_' + name] = {'v': len(me.vertices), 'f': len(me.polygons), 'sharp': nsharp,
                            'mats': {n: sum(1 for p in me.polygons if p.material_index == i) for i, n in enumerate(order)}}
    # ---------------------------------------------------------------- 2. closeout corner clamp (L + mirrored R)
    R['closeout'] = {}
    for name, sx in (('CKPT_GSCloseout_L', 1.0), ('CKPT_GSCloseout_R', -1.0)):
        obj = D.objects[name]
        if obj.matrix_world != Matrix.Identity(4) or len(obj.modifiers): raise RuntimeError(name + ': transform / modifiers not as expected')
        me = obj.data; hit = 0; maxd = 0.0
        for t in CL:
            p = Vector((sx * t['x'], t['y'], t['z'])); best = None
            for v in me.vertices:
                d = (v.co - p).length
                if d < 2e-4 and (best is None or d < best[0]): best = (d, v)
            if best is None: continue
            v = best[1]; maxd = max(maxd, v.co.z - t['z_new']); v.co.z = t['z_new']; hit += 1
        me.update(); R['closeout'][name] = {'targets': len(CL), 'moved': hit, 'max_mm': round(1000 * maxd, 1)}
    # ---------------------------------------------------------------- 3. windshield frame strips out
    R['deleted'] = []
    for name in ('CKPT_WSFrame_L', 'CKPT_WSFrame_R'):
        obj = D.objects.get(name)
        if obj is None: continue
        me = obj.data; D.objects.remove(obj, do_unlink=True)
        if me is not None and me.users == 0: D.meshes.remove(me)
        R['deleted'].append(name)
    R['wscap_present'] = [o.name for o in D.objects if o.name.startswith('CKPT_WSCap')]
    ok = (all(R['new_' + k]['f'] >= 550 for k in G['objects']) and all(v['moved'] == len(CL) for v in R['closeout'].values())
          and len(R['deleted']) == 2)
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
