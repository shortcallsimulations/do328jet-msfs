# DO328JET ext6c APPLY (the author 2026-10-21: "Yes you can remove the port and move the occluder") - live session timer:
# backup -> _ext6c.run() -> compare with review ext6c_r1 -> save -> _ext6c_apply_result.json
import bpy, json, os, sys, time, traceback, shutil, hashlib, importlib
T = r"C:\dev\do328jet\blender\tools\ext5"
REV = r"C:\dev\do328jet\blender\review\ext6c_r3\report.json"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_ext6c.blend"
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
norm = lambda x: json.dumps(json.loads(json.dumps(x, default=str)), sort_keys=True)
def _run():
    R = {'t0': time.time()}
    try:
        F = bpy.data.filepath
        if bpy.data.is_dirty: raise RuntimeError('session has unsaved changes - not applying')
        rv = json.load(open(REV))
        if not rv.get('ok'): raise RuntimeError('review report not ok')
        R['md5_before'] = md5(F)
        if R['md5_before'] != '6cf83129ecf17643fffd07ace693d271': raise RuntimeError('main file is not 6cf83129')
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        f0 = bpy.context.scene.frame_current
        if T not in sys.path: sys.path.insert(0, T)
        import _ext6c as C; importlib.reload(C)
        R['run'] = C.run({'items': ['s3', 'occl']})
        if bpy.context.scene.frame_current != f0: bpy.context.scene.frame_set(f0)
        R['match'] = norm(R['run']) == norm(rv['run'])
        R['ok'] = R['match']
        if R['ok']:
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_ext6c_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
