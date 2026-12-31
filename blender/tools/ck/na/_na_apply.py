# DO328JET v0.91na (interior normals clean-up, step A; the author: "Ok to apply") apply in the LIVE session from a timer:
# backup copy of the saved main file -> _na_lib_r2.fix_object on the TARGETS (same as the review build na_v091b) -> check the strain
# numbers against the review -> guard props -> save -> _na_apply_result.json.
import bpy, json, os, sys, time, traceback, shutil, hashlib, importlib
T = r"C:\dev\do328jet\blender\tools\ck\na"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_v091na.blend"
EXPECT_GT50 = {'CKPT_WFWindshield_L': 0, 'CKPT_WFWindshield_R': 0, 'CKPT_WFSideWin_L': 0, 'CKPT_WFSideWin_R': 0, 'CKPT_WFAPost_L': 0,
               'CKPT_WFAPost_R': 0, 'CKPT_DocAlcoveFill': 1, 'CKPT_Reveal_RoofHatch': 0}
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
        if any(bpy.data.objects[n].get('na_v091') for n in EXPECT_GT50 if n in bpy.data.objects): raise RuntimeError('already applied')
        R['md5_before'] = md5(F)
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup'] = BK; R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        if T not in sys.path: sys.path.insert(0, T)
        import _na_lib_r2 as L; importlib.reload(L)
        if L.TARGETS != list(EXPECT_GT50): raise RuntimeError('target list differs from the review')
        names0 = sorted(o.name for o in bpy.data.objects)
        R['fix'] = {}; R['after'] = {}
        for n in L.TARGETS:
            ob = bpy.data.objects[n]; R['fix'][n] = L.fix_object(ob); R['after'][n] = L.strain_stats(ob); ob['na_v091'] = 'A'
        R['match_review'] = all(R['after'][n]['gt50'] == EXPECT_GT50[n] for n in EXPECT_GT50)
        R['objects_same'] = sorted(o.name for o in bpy.data.objects) == names0
        R['ok'] = R['match_review'] and R['objects_same']
        if R['ok']:
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_na_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
