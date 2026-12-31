# DO328JET v1.28 A-post foot (the author 2026-10-26: "Next should be the window frame that reaches the top of the pfd").
# BACKGROUND on the main file:  blender -b <MAIN> --factory-startup --python _v128_wt.py -- <v128_field.py dir> <gsend11.json> <NEW.blend> <MAIN>
#  - CKPT_APost_L/R, CKPT_WinSill_L/R (post-foot part), CKPT_PostFootCap_L/R: vertices moved by v128_field.field (RH mirrored): the
#    lining's windshield-side lip moves inboard along the windshield 3 cm at WL 3.12 -> ~6 cm at the foot (photo line matched within
#    4 mm in the solved wide camera; the 10-17 corner check read 2-6 cm on five other photos), fading across the post (side-window lip
#    and post top unchanged); at the foot it turns straight inboard so the post meets the glareshield lip.  Topology unchanged.
#    WinSill custom normals carried through the field's Jacobian (inverse transpose).
#  - CKPT_GSEnd3_L/R <- gsend11.json: v10 with lipend 0.73 -> 0.70 (the lip ends into the widened post).
#  Then: candidate saved COMPRESSED (copy), <NEW>.json = {base_md5, new_md5, ok, report}.
import bpy, bmesh, sys, os, json, hashlib, time, traceback, math
import numpy as np
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]; FD, GJ, NEW, MAIN = a[0], a[1], a[2], a[3]
sys.path.insert(0, FD); import v128_field as FLD
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'cand_from': bpy.data.filepath, 'moved': {}}
try:
    D = bpy.data
    # ---------------------------------------------------------------- 1. post / sill foot / foot cap
    for name in ('CKPT_APost_L', 'CKPT_APost_R', 'CKPT_WinSill_L', 'CKPT_WinSill_R', 'CKPT_PostFootCap_L', 'CKPT_PostFootCap_R'):
        obj = D.objects[name]; me = obj.data; mir = name.endswith('_R')
        if obj.matrix_world != Matrix.Identity(4) or len(obj.modifiers) or me.shape_keys or me.users != 1: raise RuntimeError(name + ': transform / modifiers / users not as expected')
        n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        new, w = FLD.field(co, mirror=mir); dmv = np.linalg.norm(new - co, axis=1)
        rep = {'v': n, 'moved': int((dmv > 1e-5).sum()), 'max_cm': round(float(dmv.max()) * 100, 2), 'custom_normals': bool(me.has_custom_normals)}
        if me.has_custom_normals:
            nl = len(me.loops); lv = np.empty(nl, np.int64); me.loops.foreach_get('vertex_index', lv)
            cn = np.empty(nl * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
            mv = np.where(dmv > 1e-6)[0]; J = np.tile(np.eye(3), (n, 1, 1)); h = 1e-3
            for i in range(3):
                e = np.zeros(3); e[i] = h
                J[mv, :, i] = (FLD.field(co[mv] + e, mirror=mir)[0] - FLD.field(co[mv] - e, mirror=mir)[0]) / (2 * h)
            JiT = np.transpose(np.linalg.inv(J), (0, 2, 1))
            nn = np.einsum('kij,kj->ki', JiT[lv], cn); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
            rep['normal_turn_max_deg'] = round(float(np.degrees(np.arccos(np.clip((nn * cn).sum(1), -1, 1))).max()), 1)
            me.vertices.foreach_set('co', new.ravel()); me.update()
            me.normals_split_custom_set([tuple(v) for v in nn])
        else:
            me.vertices.foreach_set('co', new.ravel())
        me.update(); R['moved'][name] = rep
        obj['detail_v128'] = 'A-post foot v1.28 (the author 2026-10-26): moved by tools/ck/v128/v128_field.py (lining widened toward the windshield, foot meets the lip)'
    # ---------------------------------------------------------------- 2. glareshield end lip ends into the post
    G = json.load(open(GJ))
    order = ['M_GS_Top', 'M_GS_Under', 'M_CkGlare', 'M_CkLiner']; mats = {k: D.materials[k] for k in order}
    for name, ob in G['objects'].items():
        obj = D.objects[name]; old = obj.data
        if obj.matrix_world != Matrix.Identity(4): raise RuntimeError(name + ' is not at the identity transform')
        me = D.meshes.new(name + '_v11'); me.from_pydata([tuple(v) for v in ob['v']], [], [tuple(f) for f in ob['f']])
        for k in order: me.materials.append(mats[k])
        me.polygons.foreach_set('material_index', [order.index(m) for m in ob['m']])
        me.validate(clean_customdata=False); me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces: f.smooth = True
        nsharp = 0
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(35): e.smooth = False; nsharp += 1
        bm.to_mesh(me); bm.free(); me.update()
        obj.data = me; oldname = old.name
        if old.users == 0: D.meshes.remove(old)
        me.name = oldname
        obj['detail'] = 'Glareshield end v11 (v1.28): v10 with the lip ending into the widened A-post (lipend 0.73 -> 0.70): tools/ck/v124h/gs_design10.py'
        R['new_' + name] = {'v': len(me.vertices), 'f': len(me.polygons), 'sharp': nsharp}
    ok = (all(R['new_' + k]['f'] >= 500 for k in G['objects']) and all(r['moved'] > 0 for r in R['moved'].values())
          and all(r['max_cm'] < 6.5 for r in R['moved'].values()))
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
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V128_WT', R.get('ok'))
