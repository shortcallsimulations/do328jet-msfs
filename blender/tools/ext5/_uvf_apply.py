# DO328JET - apply the FUSELAGE texture-set UV layout r5 to the MAIN file (the author 2026-10-21, on the uvf_r5 review sheet: "You can apply
# the map and commit v0.90").  Writes the new UV map 'UV_TEX' on the 57 FUSELAGE-set objects exactly as reviewed (review\uvf_r5\
# uvf_dump.npz, made by _uvf_build3.py r5 from this same main file 22c50dff); existing UV maps, active / render flags, seams, materials
# untouched (objects without any UV map get UV_TEX as their first and only map).
# Live session only: run from the UI's Python via exec(); the work runs in a bpy.app.timers callback (no blocking of the call).
# Guards: open file == MAIN, not dirty, disk md5 == BASE, npz md5, every object's polygon / loop layout == the dump, no UV_TEX yet.
# Backup -> do328jet_model\backups\DO328JET_Exterior_pre_uvf5.blend.  Read-back check (exact float32) before saving.
# Result -> tools\ext5\_uvf_apply_result.json
import bpy, hashlib, os, shutil, json, time, traceback
import numpy as np
MAIN = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"; BASE = '22c50dffad4b83508901b5e2ba571277'
NPZ = r"C:\dev\do328jet\blender\review\uvf_r5\uvf_dump.npz"; NPZ_MD5 = '124f66e268ed7a9443f83b47b1423863'
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_uvf5.blend"
OUT = r"C:\dev\do328jet\blender\tools\ext5\_uvf_apply_result.json"; UVN = 'UV_TEX'
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def _run():
    R = {'t0': time.time()}
    try:
        if os.path.normcase(bpy.data.filepath) != os.path.normcase(MAIN): raise RuntimeError('open file is not the main file: ' + bpy.data.filepath)
        if bpy.data.is_dirty: raise RuntimeError('main file has unsaved changes')
        if _md5(MAIN) != BASE: raise RuntimeError('main file md5 drift')
        if _md5(NPZ) != NPZ_MD5: raise RuntimeError('npz md5 drift')
        if os.path.exists(BK): raise RuntimeError('backup exists: ' + BK)
        Z = np.load(NPZ); names = sorted(k[4:] for k in Z.files if k.startswith('uv__')); R['objects'] = len(names)
        plan = []
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None or o.type != 'MESH': raise RuntimeError('missing mesh object ' + n)
            me = o.data
            if me.users != 1: raise RuntimeError('shared mesh ' + n)
            if me.uv_layers.get(UVN) is not None: raise RuntimeError('UV_TEX already on ' + n)
            ls = np.zeros(len(me.polygons), np.int64); lt = np.zeros(len(me.polygons), np.int64)
            me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
            uv = Z['uv__' + n]
            if len(uv) != len(me.loops) or not np.array_equal(ls, Z['ls__' + n]) or not np.array_equal(lt, Z['lt__' + n].astype(np.int64)):
                raise RuntimeError('mesh layout differs from the review dump: ' + n)
            if not np.isfinite(uv).all(): raise RuntimeError('non-finite UV in dump: ' + n)
            plan.append((o, uv))
        shutil.copy2(MAIN, BK)
        if _md5(BK) != BASE: raise RuntimeError('backup md5 mismatch')
        R['backup'] = BK; R['first_map'] = []; maxd = 0.0
        for o, uv in plan:
            me = o.data; had = len(me.uv_layers)
            L = me.uv_layers.new(name=UVN, do_init=False)
            if L is None: raise RuntimeError('uv layer limit on ' + o.name)
            L = me.uv_layers[UVN]; L.data.foreach_set('uv', uv.astype(np.float32).ravel())
            if had == 0: R['first_map'].append(o.name)
            back = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[UVN].data.foreach_get('uv', back)
            maxd = max(maxd, float(np.abs(back - uv.astype(np.float32).ravel()).max()) if len(back) else 0.0)
        R['readback_max_diff'] = maxd
        if maxd != 0.0: raise RuntimeError('read-back differs: %g' % maxd)
        bpy.ops.wm.save_mainfile()
        R['md5_after'] = _md5(MAIN); R['size_mb'] = round(os.path.getsize(MAIN) / 1e6, 1); R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['sec'] = round(time.time() - R.pop('t0'), 1)
    json.dump(R, open(OUT, 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.2)
