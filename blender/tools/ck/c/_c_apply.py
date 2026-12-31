# DO328JET v0.91 step C1 APPLY (centre post column + post placards seated) - live session timer; backup -> _c_lib.apply_c1(c1.json)
# (same as review c_v091c1) -> check against the review -> guard props -> save -> _c_apply_result.json.
import bpy, json, os, sys, time, traceback, shutil, hashlib, importlib
T = r"C:\dev\do328jet\blender\tools\ck\c"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_v091c.blend"
EXPECT = {'verts': 2349, 'faces': 2240, 'bad_faces': 0, 'placard_shift_mm': 30.5}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def _run():
    R = {'t0': time.time()}
    try:
        F = bpy.data.filepath; R['file'] = F
        if bpy.data.is_dirty: raise RuntimeError('session has unsaved changes - not applying')
        if bpy.data.objects.get('CKPT_CentrePost') or bpy.data.objects['CKPT_PostPlacards'].get('c_v091'): raise RuntimeError('already applied')
        if not bpy.data.objects['CKPT_Glareshield'].get('b_v091'): raise RuntimeError('step B not in the saved file')
        R['md5_before'] = md5(F)
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup'] = BK; R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        if T not in sys.path: sys.path.insert(0, T)
        import _c_lib as CL; importlib.reload(CL)
        names0 = set(o.name for o in bpy.data.objects)
        rep = CL.apply_c1(json.load(open(os.path.join(T, 'c1.json')))); R['patch'] = rep
        R['match_review'] = all(rep[k] == v for k, v in EXPECT.items())
        R['objects_added'] = sorted(set(o.name for o in bpy.data.objects) - names0)
        R['ok'] = R['match_review'] and R['objects_added'] == ['CKPT_CentrePost']
        if R['ok']:
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_c_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
