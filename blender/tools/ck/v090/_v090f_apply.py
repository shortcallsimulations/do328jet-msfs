# DO328JET v0.90f (pedal redo) apply in the LIVE session from a timer: backup copy of the saved main file -> _v090f_patch.py -> save ->
# _v090f_apply_result.json.  The backup is a plain file copy of the file on disk (the session is clean: checked before the patch).
import bpy, json, os, time, traceback, shutil, hashlib
T = r"C:\dev\do328jet\blender\tools\ck\v090"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_v090f.blend"
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def _run():
    R = {'t0': time.time()}
    try:
        F = bpy.data.filepath; R['file'] = F; R['dirty_before'] = bpy.data.is_dirty
        if bpy.data.is_dirty: raise RuntimeError('session has unsaved changes - not applying')
        R['md5_before'] = md5(F)
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup'] = BK; R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        names0 = sorted(o.name for o in bpy.data.objects); nm0 = len(bpy.data.meshes)
        g = {'__name__': '__v090f_apply__'}
        p = os.path.join(T, '_v090f_patch.py'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
        R['patch'] = g.get('RESULT')
        names1 = sorted(o.name for o in bpy.data.objects)
        R['new_objects'] = sorted(set(names1) - set(names0)); R['gone_objects'] = sorted(set(names0) - set(names1)); R['n_obj'] = len(names1)
        R['meshes'] = [nm0, len(bpy.data.meshes)]
        R['orphan_mats'] = [m.name for m in bpy.data.materials if m.users == 0]
        R['ok'] = bool(R['patch'] and R['patch'].get('ok'))
        if R['ok']:
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_v090f_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
