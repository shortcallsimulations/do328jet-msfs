# Triangle reduction option 4 (the author 2026-11-29 "continue with the triangle reduction"): over-dense parts replaced by their simplified meshes
# from cloud tred_simp.py (lodx edge collapse + per-part acceptance: every connected part within TOL of the original, else original kept).
# Per corner: original corner normal (set as custom normals) and every UV layer; per face: original material index (same slots).
# Main is only READ; a candidate is saved (+ <out>.json for _v112_swap.py).
#   blender -b <main.blend> --python tred_build.py -- <out.blend> <dir with <obj>_red.npz>
import bpy, sys, os, json, time, hashlib, traceback, glob
import numpy as np
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT, NPZ = A_[0], A_[1]
D = bpy.data; O = D.objects; sc = bpy.context.scene
TAG = 'triangle reduction r2 2026-11-29 (option 4)'
R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'problems': [], 'objs': {}}
STD = {'position', '.edge_verts', '.corner_vert', '.corner_edge', 'material_index', 'sharp_edge', 'sharp_face', 'custom_normal', 'uv_seam',
       '.select_vert', '.select_edge', '.select_poly', '.uv_select_vert', '.uv_select_edge', '.uv_select_face', '.pin', 'freestyle_edge', 'freestyle_face'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type,)
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest())
try:
    R['base_md5'] = md5f(D.filepath)
    FP0 = {o.name: fp(o) for o in O if o.library is None}
    n_obj0, n_mat0, n_act0, n_me0 = len(O), len(D.materials), len(D.actions), len(D.meshes)
    CHG = set(); tot0 = tot1 = 0
    for f in sorted(glob.glob(os.path.join(NPZ, '*_red.npz'))):
        nm = os.path.basename(f)[:-8]; o = O[nm]; old = o.data
        assert not o.modifiers and old.users == 1 and not old.shape_keys, nm
        extra = sorted(a.name for a in old.attributes if a.name not in STD and a.name not in [u.name for u in old.uv_layers])
        if extra: R['problems'].append('%s has other attributes %r' % (nm, extra))
        Z = np.load(f); V, F, CN, MAT = Z['verts'], Z['tris'], Z['cn'], Z['mat']; UVN = [str(x) for x in Z['uvnames']]
        if UVN != [u.name for u in old.uv_layers]: R['problems'].append('%s UV layers %r vs %r' % (nm, UVN, [u.name for u in old.uv_layers]))
        act = old.uv_layers.active_index; act_r = [i for i, u in enumerate(old.uv_layers) if u.active_render]
        tris0 = sum(len(p.vertices) - 2 for p in old.polygons)
        me = D.meshes.new(old.name + '_tred')
        me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in t) for t in F])
        for m in old.materials: me.materials.append(m)
        me.polygons.foreach_set('material_index', MAT.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        for k, un in enumerate(UVN):
            uvl = me.uv_layers.new(name=un); uvl.data.foreach_set('uv', Z['uv_' + un].reshape(-1).astype(np.float32))
        me.uv_layers.active_index = act
        if act_r: me.uv_layers[act_r[0]].active_render = True
        me.update()
        bad = me.validate(clean_customdata=False)
        if bad or len(me.polygons) != len(F): R['problems'].append('%s validate changed the mesh (%d polys)' % (nm, len(me.polygons)))
        me.normals_split_custom_set([tuple(v) for v in CN.reshape(-1, 3)])
        chk = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', chk)
        nerr = float(np.linalg.norm(chk.reshape(-1, 3) - CN.reshape(-1, 3) / np.linalg.norm(CN.reshape(-1, 3), axis=1, keepdims=True), axis=1).max())
        uerr = 0.0
        for un in UVN:
            a = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[un].data.foreach_get('uv', a); uerr = max(uerr, float(np.abs(a - Z['uv_' + un].reshape(-1)).max()))
        if nerr > 5e-3: R['problems'].append('%s custom normals off %.4f' % (nm, nerr))
        if uerr > 1e-6: R['problems'].append('%s UVs off %.2e' % (nm, uerr))
        oname = old.name; old.name = oname + '_pre_tred'; me.name = oname; o.data = me
        if old.users == 0: D.meshes.remove(old)
        o['tred'] = '%s: %d -> %d triangles (lodx edge collapse, parts beyond the tolerance restored; normals / UVs / materials of the kept corners)' % (TAG, tris0, len(F))
        R['objs'][nm] = dict(tris=[tris0, len(F)], normal_err=round(nerr, 5), uv_err=uerr, uv_active=act, uvs=UVN)
        CHG.add(nm); tot0 += tris0; tot1 += len(F)
    R['tris_total'] = [tot0, tot1, tot0 - tot1]
    FP1 = {o.name: fp(o) for o in O if o.library is None}
    R['changed_meshes'] = sorted(k for k in set(FP0) | set(FP1) if FP0.get(k) != FP1.get(k))
    if set(R['changed_meshes']) != CHG: R['problems'].append('mesh changes %r' % sorted(set(R['changed_meshes']) ^ CHG))
    R['counts'] = dict(objects=[n_obj0, len(O)], materials=[n_mat0, len(D.materials)], actions=[n_act0, len(D.actions)], meshes=[n_me0, len(D.meshes)])
    if len(O) != n_obj0 or len(D.materials) != n_mat0 or len(D.actions) != n_act0 or len(D.meshes) != n_me0: R['problems'].append('counts %r' % R['counts'])
    sc.frame_set(0)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_unchanged'] = md5f(D.filepath) == R['base_md5']
    R['new_md5'] = md5f(OUT); R['ok'] = not R['problems'] and R['src_unchanged']
    R['chain'] = 'tred_build.py (main %s) -> %s' % (R['base_md5'][:8], os.path.basename(OUT))
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('TRED_BUILD', R.get('ok'))
