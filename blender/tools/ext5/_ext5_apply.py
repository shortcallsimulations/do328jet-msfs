# DO328JET ext5 APPLY (exterior texture-prep freeze/clean + small items) - live session timer:
# backup -> _ext5_batch.run_all() (same code as review ext5_final_r5) -> compare with the review report -> save -> _ext5_apply_result.json
import bpy, json, os, sys, time, traceback, shutil, hashlib, importlib
T = r"C:\dev\do328jet\blender\tools\ext5"
REV = r"C:\dev\do328jet\blender\review\ext5_final_r5\report.json"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_ext5.blend"
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def _key(r):
    c = r['clean']['summary']; k = r['check']
    return {'clean': c, 'check': k, 'arms': r['_ext5_items'].get('arms'), 'gutters': r['_ext5_items'].get('gutters'),
            'handles': r['_ext5_items'].get('handles'), 'emerg': r['_ext5_items'].get('emerg'), 'canoes': r['_ext5_items2'].get('canoes'),
            'wipers': r['_ext5_items2'].get('wipers'), 'toeboard': r['_ext5_items2'].get('toeboard'), 'topo': r.get('topo', {}).get('summary')}
def _run():
    R = {'t0': time.time()}
    try:
        F = bpy.data.filepath; R['file'] = F
        if bpy.data.is_dirty: raise RuntimeError('session has unsaved changes - not applying')
        if bpy.data.objects['WING_Main'].get('ext5_freeze') or bpy.data.objects.get('DET_RainGutter_SvcR'): raise RuntimeError('already applied')
        rev = json.load(open(REV))
        if not rev.get('ok'): raise RuntimeError('review report not ok')
        R['md5_before'] = md5(F)
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup'] = BK; R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        if T not in sys.path: sys.path.insert(0, T)
        import _ext5_batch as B; importlib.reload(B)
        res = B.run_all({}); R['result_key'] = _key(res)
        norm = lambda x: json.dumps(json.loads(json.dumps(x, default=str)), sort_keys=True)   # round trip first: int frame keys -> strings
        R['match_review'] = norm(_key(res)) == norm(_key(rev['phases']['final']['result']))       # (sort_keys on raw ints ordered them differently)
        R['ok'] = R['match_review']
        if R['ok']:
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_ext5_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
