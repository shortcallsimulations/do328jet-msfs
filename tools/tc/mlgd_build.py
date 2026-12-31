# Triangle cleanup option 2 (the author 2026-11-29: "we'll start with 1 and 2"): MLG_Bay_L / MLG_Bay_R (the main-gear bay rest, hidden with the
# gear up; hydraulic lines, clamps, fittings at ~98k triangles / m2, ~90 % never seen even in gear transit) replaced by the simplified mesh
# from cloud mlgd_simp.py (lodx edge collapser, collapses onto existing vertices) + mlgd_accept.py (every connected part checked both ways
# on 200k + 200k surface samples; parts deviating > 0.6 mm keep their original triangles).  Per corner: the original custom normal and
# UV_TEX; per face: the original material index (same 11 slots).  Main is only READ; a candidate is saved (+ <out>.json for _v112_swap.py).
#   blender -b <main.blend> --python mlgd_build.py -- <out.blend> <dir with MLG_Bay_L_final.npz / MLG_Bay_R_final.npz>
import bpy, sys, os, json, time, hashlib, traceback
import numpy as np
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT, NPZ = A_[0], A_[1]
D = bpy.data; O = D.objects; sc = bpy.context.scene
TAG = 'triangle cleanup r1 2026-11-29 (option 2)'
R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'problems': [], 'objs': {}}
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
    CHG = set()
    for nm in ('MLG_Bay_L', 'MLG_Bay_R'):
        o = O[nm]; old = o.data
        assert o.matrix_world.is_identity and not o.modifiers and old.users == 1 and old.has_custom_normals, nm
        Z = np.load(os.path.join(NPZ, nm + '_final.npz'))
        V, F, CN, UV, MAT = Z['verts'], Z['tris'], Z['cn'], Z['uv'], Z['mat']
        tris0 = sum(len(p.vertices) - 2 for p in old.polygons)
        me = D.meshes.new(old.name + '_mlgd')
        me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in t) for t in F])
        for m in old.materials: me.materials.append(m)
        me.polygons.foreach_set('material_index', MAT.astype(np.int32))
        me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        uvl = me.uv_layers.new(name='UV_TEX'); uvl.data.foreach_set('uv', UV.reshape(-1).astype(np.float32))
        me.update()
        bad = me.validate(clean_customdata=False)
        if bad or len(me.polygons) != len(F): R['problems'].append('%s mesh validate changed it (%r, %d polys)' % (nm, bad, len(me.polygons)))
        me.normals_split_custom_set([tuple(v) for v in CN.reshape(-1, 3)])
        chk = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', chk)
        nerr = float(np.linalg.norm(chk.reshape(-1, 3) - CN.reshape(-1, 3) / np.linalg.norm(CN.reshape(-1, 3), axis=1, keepdims=True), axis=1).max())
        uvc = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers['UV_TEX'].data.foreach_get('uv', uvc)
        uerr = float(np.abs(uvc - UV.reshape(-1)).max())
        if nerr > 5e-3: R['problems'].append('%s custom normals off %.4f' % (nm, nerr))
        if uerr > 1e-6: R['problems'].append('%s UVs off %.2e' % (nm, uerr))
        oname = old.name; old.name = oname + '_pre_mlgd'; me.name = oname
        o.data = me
        if old.users == 0: D.meshes.remove(old)
        o['mlgd'] = '%s: %d -> %d triangles (lodx edge collapse, parts > 0.6 mm restored; normals / UVs / materials of the kept corners)' % (TAG, tris0, len(F))
        R['objs'][nm] = dict(tris=[tris0, len(F)], verts=[None, len(me.vertices)], normal_err=round(nerr, 5), uv_err=uerr,
                             mats=[int(x) for x in np.bincount(MAT, minlength=len(old.materials) if False else 11)])
        CHG.add(nm)
    FP1 = {o.name: fp(o) for o in O if o.library is None}
    R['changed_meshes'] = sorted(k for k in set(FP0) | set(FP1) if FP0.get(k) != FP1.get(k))
    if set(R['changed_meshes']) != CHG: R['problems'].append('mesh changes %r' % R['changed_meshes'])
    R['counts'] = dict(objects=[n_obj0, len(O)], materials=[n_mat0, len(D.materials)], actions=[n_act0, len(D.actions)], meshes=[n_me0, len(D.meshes)])
    if len(O) != n_obj0 or len(D.materials) != n_mat0 or len(D.actions) != n_act0 or len(D.meshes) != n_me0: R['problems'].append('counts %r' % R['counts'])
    sc.frame_set(0)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_unchanged'] = md5f(D.filepath) == R['base_md5']
    R['new_md5'] = md5f(OUT); R['ok'] = not R['problems'] and R['src_unchanged']
    R['chain'] = 'mlgd_build.py (main %s) -> %s' % (R['base_md5'][:8], os.path.basename(OUT))
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('MLGD_BUILD', R.get('ok'))
