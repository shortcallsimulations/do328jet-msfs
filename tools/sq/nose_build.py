# v1.99SQ nose ridge fairing (the author 2026-11-29: "Yes you can build the new nose to match the references").  Applied to the SQ candidate
# (sq_build.py output), saved as a second candidate (+ <out>.json for _v112_swap.py; base_md5 = the main the SQ candidate was built from).
#   blender -b <DO328JET_Exterior_sq.blend> --python nose_build.py -- <out.blend> <dz_final.npz> <dump dir>
# The real nose: a crisp centre ridge right under the windshield post that softens about half-way to the radome joint; radome smooth.
# Ours kept the ridge (crest radius 15-25 cm, concave flanks) all the way to the joint and a faint crest on the radome (35 cm vs ~70).
# DZ(x, y) (cloud nose/design4.py): per STA row a smooth even section a + b x^2 + c x^4 (least squares over the top, |x| < X1 where the skin
# slope reaches ~1, max 0.45 m) replaces the ridge, blended back to the original by X1 (height and slope kept there); faded 0 at STA >= 2.72
# (post bottom 2.77, ridge kept crisp), 1 from 2.42 over the joint (2.052) and the radome to 1.90, 0 at 1.78 (tip).  Vertical shift of
# every skin / detail vertex within 6 cm under the outer skin (both 20 mm shell layers, diverter strips, latches, hinge fittings).
# FUS_Fuselage custom normals: each corner normal turned by the change of the local skin slope (old field gradient -> + grad DZ).
import bpy, sys, os, json, time, hashlib, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A_ = sys.argv[sys.argv.index('--') + 1:]
OUT, DZF, DUMP = A_[0], A_[1], A_[2]
D = bpy.data; sc = bpy.context.scene; O = D.objects
TAG = 'nose ridge fairing sq 2026-11-29'
R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'problems': [], 'objs': {}}
OBJS = ['FUS_Fuselage', 'FUS_Radome', 'FUS_RadomeDetails', 'FUS_RadomeHinges', 'FUS_RadomeHingeFittings']
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type,)
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest())
def wco(o):
    me = o.data; co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); return co @ M[:3, :3].T + M[:3, 3], M
def dump(o, path):
    me = o.data; cw, M = wco(o)
    ls = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', ls)
    pst = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', pst)
    pn = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', pn)
    cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn)
    np.savez_compressed(path, co=cw, M=M, loops=ls, pst=pst, pn=pn, cn=cn.reshape(-1, 3))
try:
    R['src_md5'] = md5f(D.filepath)
    sqj = json.load(open(D.filepath + '.json'))
    if not sqj.get('ok') or sqj.get('new_md5') != R['src_md5']: R['problems'].append('source is not the checked SQ candidate (%s)' % sqj.get('new_md5'))
    R['base_md5'] = sqj['base_md5']                      # the main the SQ candidate was built from (swap checks it)
    FP0 = {o.name: fp(o) for o in O if o.library is None}
    n_obj0, n_mat0, n_act0 = len(O), len(D.materials), len(D.actions)
    F = np.load(DZF); xs, ys, DZ, Z = F['xs'], F['ys'], F['DZ'], F['Z']
    dx, dy = xs[1] - xs[0], ys[1] - ys[0]
    Zf = np.where(np.isnan(Z), -9.0, Z)
    gZy, gZx = np.gradient(np.where(np.isnan(Z), 0.0, Z), dy, dx)
    gDy, gDx = np.gradient(DZ, dy, dx)
    def bil(G, x, y, fill=0.0):
        fx = (x - xs[0]) / dx; fy = (y - ys[0]) / dy
        ok = (fx >= 0) & (fx <= len(xs) - 1.001) & (fy >= 0) & (fy <= len(ys) - 1.001)
        i = np.clip(fx.astype(int), 0, len(xs) - 2); j = np.clip(fy.astype(int), 0, len(ys) - 2); u = fx - i; v = fy - j
        out = G[j, i] * (1 - u) * (1 - v) + G[j, i + 1] * u * (1 - v) + G[j + 1, i] * (1 - u) * v + G[j + 1, i + 1] * u * v
        return np.where(ok, out, fill)
    R['field'] = dict(dz_min_mm=round(float(DZ.min()) * 1000, 2), dz_max_mm=round(float(DZ.max()) * 1000, 2), grid=[len(xs), len(ys)])
    # before: radome-details vs radome surface, joint ring gap
    def bvh_of(o):
        cw, _ = wco(o); me = o.data
        return BVHTree.FromPolygons([Vector(p) for p in cw], [tuple(p.vertices) for p in me.polygons])
    rad0 = bvh_of(O['FUS_Radome'])
    det0, _ = wco(O['FUS_RadomeDetails'])
    d_det0 = np.array([rad0.find_nearest(Vector(p))[3] for p in det0])
    fus0, _ = wco(O['FUS_Fuselage']); rco0, _ = wco(O['FUS_Radome'])
    jf = np.nonzero((np.abs(fus0[:, 1] - 2.052) < 0.004) & (fus0[:, 2] > 2.2))[0]; jr = np.nonzero((np.abs(rco0[:, 1] - 2.051) < 0.004) & (rco0[:, 2] > 2.2))[0]
    def joint_gap(f, r):
        return np.array([np.min(np.linalg.norm(r[jr] - p, axis=1)) for p in f[jf]])
    jg0 = joint_gap(fus0, rco0)
    CHG = set()
    for nm in OBJS:
        o = O[nm]; me = o.data; cw, M = wco(o)
        zs = bil(Zf, cw[:, 0], cw[:, 1], -9.0); d = bil(DZ, cw[:, 0], cw[:, 1])
        sel = (zs > 0) & (cw[:, 2] >= zs - 0.06) & (np.abs(d) > 1e-6)
        R['objs'][nm] = dict(moved=int(sel.sum()), of=len(me.vertices), dz_mm=[round(float(d[sel].min()) * 1000, 2) if sel.any() else 0, round(float(d[sel].max()) * 1000, 2) if sel.any() else 0])
        if not sel.any(): continue
        cw2 = cw.copy(); cw2[sel, 2] += d[sel]
        Mi = np.linalg.inv(M); loc = cw2 @ Mi[:3, :3].T + Mi[:3, 3]
        if me.has_custom_normals:
            assert np.allclose(M, np.eye(4)), nm
            ls = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', ls)
            cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3).astype(np.float64)
            lv = sel[ls]; x, y = cw[ls[lv], 0], cw[ls[lv], 1]
            u0 = np.stack([-bil(gZx, x, y), -bil(gZy, x, y), np.ones(len(x))], 1)
            u1 = u0 - np.stack([bil(gDx, x, y), bil(gDy, x, y), np.zeros(len(x))], 1)
            u0 /= np.linalg.norm(u0, axis=1, keepdims=True); u1 /= np.linalg.norm(u1, axis=1, keepdims=True)
            # rotation u0 -> u1 (Rodrigues) applied to each corner normal
            ax = np.cross(u0, u1); s = np.linalg.norm(ax, axis=1); c = (u0 * u1).sum(1)
            n = cn[lv]; k = np.where(s[:, None] > 1e-12, ax / np.maximum(s, 1e-12)[:, None], 0.0)
            n2 = n * c[:, None] + np.cross(k, n) * s[:, None] + k * (k * n).sum(1, keepdims=True) * (1 - c)[:, None]
            cn2 = cn.copy(); cn2[lv] = n2 / np.linalg.norm(n2, axis=1, keepdims=True)
            R['objs'][nm]['normal_turn_max_deg'] = round(float(np.degrees(np.arcsin(np.clip(s.max(), 0, 1)))), 3)
            me.vertices.foreach_set('co', loc.astype(np.float32).ravel()); me.update()
            me.normals_split_custom_set([tuple(v) for v in cn2])
            chk = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', chk); chk = chk.reshape(-1, 3)
            R['objs'][nm]['custom_normal_err_untouched'] = round(float(np.linalg.norm(chk[~lv] - cn[~lv], axis=1).max()), 5)
            R['objs'][nm]['custom_normal_err_touched'] = round(float(np.linalg.norm(chk[lv] - cn2[lv], axis=1).max()), 5)
            if R['objs'][nm]['custom_normal_err_untouched'] > 5e-3 or R['objs'][nm]['custom_normal_err_touched'] > 5e-3:
                R['problems'].append('%s custom normals off %r' % (nm, R['objs'][nm]))
        else:
            me.vertices.foreach_set('co', loc.astype(np.float32).ravel()); me.update()
        CHG.add(nm)
        o['sq_nose'] = '%s: %d verts shifted vertically by the fairing field (%.1f .. %.1f mm)' % (TAG, sel.sum(), d[sel].min() * 1000, d[sel].max() * 1000)
    bpy.context.view_layer.update()
    # after: details still on the radome, joint ring unchanged
    rad1 = bvh_of(O['FUS_Radome']); det1, _ = wco(O['FUS_RadomeDetails'])
    d_det1 = np.array([rad1.find_nearest(Vector(p))[3] for p in det1])
    R['details_on_radome_change_mm'] = round(float(np.abs(d_det1 - d_det0).max()) * 1000, 3)
    if R['details_on_radome_change_mm'] > 0.5: R['problems'].append('radome details moved off the skin (%.2f mm)' % R['details_on_radome_change_mm'])
    fus1, _ = wco(O['FUS_Fuselage']); rco1, _ = wco(O['FUS_Radome'])
    jg1 = joint_gap(fus1, rco1); R['joint'] = dict(n=len(jf), gap_before_mm=round(float(jg0.max()) * 1000, 3), gap_after_mm=round(float(jg1.max()) * 1000, 3),
                                                    change_mm=round(float(np.abs(jg1 - jg0).max()) * 1000, 3))
    if R['joint']['change_mm'] > 0.3: R['problems'].append('radome joint changed %r' % R['joint'])
    os.makedirs(DUMP, exist_ok=True)
    for nm in ('FUS_Fuselage', 'FUS_Radome'): dump(O[nm], os.path.join(DUMP, nm + '_sq2.npz'))
    FP1 = {o.name: fp(o) for o in O if o.library is None}
    R['changed_meshes'] = sorted(k for k in set(FP0) | set(FP1) if FP0.get(k) != FP1.get(k))
    if set(R['changed_meshes']) - CHG: R['problems'].append('unexpected mesh changes: %r' % sorted(set(R['changed_meshes']) - CHG))
    R['counts'] = dict(objects=[n_obj0, len(O)], materials=[n_mat0, len(D.materials)], actions=[n_act0, len(D.actions)])
    if len(O) != n_obj0 or len(D.materials) != n_mat0 or len(D.actions) != n_act0: R['problems'].append('counts %r' % R['counts'])
    sc.frame_set(0)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_unchanged'] = md5f(D.filepath) == R['src_md5']
    R['new_md5'] = md5f(OUT); R['ok'] = not R['problems'] and R['src_unchanged']
    R['chain'] = 'sq_build.py (main %s) -> %s (%s) -> nose_build.py -> %s' % (R['base_md5'][:8], os.path.basename(D.filepath), R['src_md5'][:8], os.path.basename(OUT))
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('NOSE_BUILD', R.get('ok'))
