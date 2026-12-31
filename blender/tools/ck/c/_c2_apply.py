# DO328JET v0.91 step C2 APPLY (A-post column + top junction + visor rail, both sides) - live session timer; backup ->
# _c2_lib.apply_c2(c2_r2.json) (same as review c2_v091r2) -> compare with the review report -> guard props -> save -> _c2_apply_result.json.
import bpy, json, os, sys, time, traceback, shutil, hashlib, importlib
T = r"C:\dev\do328jet\blender\tools\ck\c"; C2 = os.path.join(T, 'c2_r2.json')
REV = r"C:\dev\do328jet\blender\review\c2_v091r2\c2_report.json"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_v091c2.blend"
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def _strip(d):
    if isinstance(d, dict): return {k: _strip(v) for k, v in d.items() if k not in ('backup',)}
    return d
def _run():
    R = {'t0': time.time()}
    try:
        F = bpy.data.filepath; R['file'] = F
        if bpy.data.is_dirty: raise RuntimeError('session has unsaved changes - not applying')
        if bpy.data.objects.get('CKPT_APost_L') or bpy.data.objects['CKPT_VisorRail_L'].get('c2_v091'): raise RuntimeError('already applied')
        if not bpy.data.objects.get('CKPT_CentrePost'): raise RuntimeError('step C1 not in the saved file')
        rev = json.load(open(REV))
        if not rev.get('ok'): raise RuntimeError('review report not ok')
        R['md5_before'] = md5(F)
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup'] = BK; R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        if T not in sys.path: sys.path.insert(0, T)
        import _c2_lib as CL; importlib.reload(CL)
        names0 = set(o.name for o in bpy.data.objects)
        rep = CL.apply_c2(json.load(open(C2))); R['patch'] = rep
        R['match_review'] = _strip(rep) == _strip(rev['patch'])
        R['objects_added'] = sorted(set(o.name for o in bpy.data.objects) - names0)
        R['ok'] = R['match_review'] and R['objects_added'] == ['CKPT_APost_L', 'CKPT_APost_R']
        if R['ok']:
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_c2_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
