# DO328JET v1.28b - lower A-post + post foot cleaned (the author 2026-10-26: "Deploy and go ahead and rebuild the lower part").
# BACKGROUND on the v1.28 file:  blender -b <IN> --factory-startup --python _v128b_fair.py -- <lib dir> <NEW.blend> <IN>
#  - Per side: CKPT_APost_<s> + CKPT_WinSill_<s> welded into one surface and faired (v128b_fair_lib.fair, Taubin 60 x 0.5 / -0.53):
#    the lower post (below WL 3.08) and the post foot (sill forward of STA 3.575); lips on the glass, open boundaries and the rest pinned.
#    Removes the foot lumps ('wrinkled', the author 2026-10-20) and the v1.28 crease / notch where the lip enters the post.
#  - Lining loops in the faired region get the welded surface's normals (both objects; APost gains custom normals) -> no seam line.
#  - CKPT_PostFootCap_<s> / CKPT_APost_<s>_Cards ride along (displacement of the nearest surface vertex).
#  Then: candidate saved COMPRESSED (copy), <NEW>.json = {base_md5, new_md5, ok, report}.
import bpy, sys, os, json, hashlib, time, traceback
import numpy as np
from mathutils import Matrix
import mathutils.kdtree as mk
a = sys.argv[sys.argv.index('--') + 1:]; LIB, NEW, IN = a[0], a[1], a[2]
sys.path.insert(0, LIB); import v128b_fair_lib as FL
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def mesh_arrays(me):
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co)
    ps = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', ps)
    ls = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', ls)
    if not np.array_equal(ls, np.concatenate([[0], np.cumsum(ps)[:-1]])): raise RuntimeError(me.name + ': loops not contiguous')
    pv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', pv)
    pm = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', pm)
    return co.reshape(-1, 3), ps, pv, pm
R = {'t0': time.strftime('%H:%M:%S'), 'cand_from': bpy.data.filepath, 'sides': {}}
try:
    D = bpy.data
    gl = D.objects['GLASS_Cockpit']; gme = gl.data; gM = np.array(gl.matrix_world)
    gco = np.empty(len(gme.vertices) * 3); gme.vertices.foreach_get('co', gco); gco = gco.reshape(-1, 3) @ gM[:3, :3].T + gM[:3, 3]
    gpm = np.empty(len(gme.polygons), np.int64); gme.polygons.foreach_get('material_index', gpm)
    gmn = [m.name if m else '' for m in gme.materials]
    for s in ('L', 'R'):
        mi = gmn.index('M_WSOut_' + s); gv = sorted({v for p in gme.polygons if p.material_index == mi for v in p.vertices}); glass = gco[gv]
        objs = [D.objects['CKPT_APost_' + s], D.objects['CKPT_WinSill_' + s]]
        for o in objs:
            if o.matrix_world != Matrix.Identity(4) or len(o.modifiers) or o.data.shape_keys or o.data.users != 1: raise RuntimeError(o.name + ': transform / modifiers / users')
        arr = [mesh_arrays(o.data) for o in objs]
        parts = [(arr[0][0], arr[0][1], arr[0][2], 'post'), (arr[1][0], arr[1][1], arr[1][2], 'sill')]
        out, Y, W, inv, offs = FL.fair(parts, glass, iters=60, mirror=(s == 'R'))
        masks = [np.array([o.data.materials[k].name == 'M_CkLiner' if o.data.materials[k] else False for k in ar[3]]) for o, ar in zip(objs, arr)]
        NS = FL.surface_normals(Y, parts, inv, offs, masks)
        rep = {}
        for i, (o, ar) in enumerate(zip(objs, arr)):
            me = o.data; co0 = ar[0]; new = out[i]; d = np.linalg.norm(new - co0, axis=1)
            me.vertices.foreach_set('co', new.ravel()); me.update()
            nl = len(me.loops); cn = np.empty(nl * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
            lv = ar[2]; wv = W[inv[offs[i]:offs[i + 1]]][lv]; nv = NS[inv[offs[i]:offs[i + 1]]][lv]
            lface = np.repeat(masks[i], ar[1]); use = lface & (wv > 0) & (np.linalg.norm(nv, axis=1) > 0)
            nn = cn.copy(); nn[use] = (1 - wv[use, None]) * cn[use] + wv[use, None] * nv[use]
            nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
            me.normals_split_custom_set([tuple(v) for v in nn]); me.update()
            rep[o.name] = {'moved': int((d > 5e-4).sum()), 'max_mm': round(float(d.max()) * 1000, 1), 'loops_renormal': int(use.sum())}
        # riders: displacement of the nearest welded surface vertex (within 2 cm)
        X0 = np.concatenate([p[0] for p in parts]); X1 = np.concatenate(out)
        t = mk.KDTree(len(X0))
        for k, p in enumerate(X0): t.insert(p, k)
        t.balance()
        for rn in ('CKPT_PostFootCap_' + s, 'CKPT_APost_%s_Cards' % s):
            ro = D.objects.get(rn)
            if ro is None: continue
            if ro.matrix_world != Matrix.Identity(4) or ro.data.users != 1: raise RuntimeError(rn + ': transform / users')
            rme = ro.data; rco = np.empty(len(rme.vertices) * 3); rme.vertices.foreach_get('co', rco); rco = rco.reshape(-1, 3)
            dd = np.zeros_like(rco)
            for k, p in enumerate(rco):
                _, j, dist = t.find(p)
                if dist < 0.02: dd[k] = X1[j] - X0[j]
            rme.vertices.foreach_set('co', (rco + dd).ravel()); rme.update()
            rep[rn] = {'max_mm': round(float(np.linalg.norm(dd, axis=1).max()) * 1000, 1)}
        R['sides'][s] = rep
        for o in objs: o['detail_v128b'] = 'Lower A-post + post foot faired (v1.28b): tools/ck/v128b/v128b_fair_lib.py'
    ok = all(r['CKPT_APost_' + s]['moved'] > 100 and r['CKPT_APost_' + s]['max_mm'] < 60 and r['CKPT_WinSill_' + s]['max_mm'] < 30 for s, r in R['sides'].items())
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(IN); R['new_md5'] = md5(NEW); R['ok'] = bool(ok)
    if not ok: R['err'] = 'check failed'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V128B', R.get('ok'))
