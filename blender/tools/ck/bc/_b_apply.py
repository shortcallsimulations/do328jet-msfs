# DO328JET v0.91 step B r4 APPLY (the author 2026-10-20 on the r4 sheet: "Ok to apply and I'll check it out in the sim in the morning").
# Live session, bpy.app.timers: backup copy of the saved main file -> _bc_lib.apply_b(b4.json) (same as review bc_v091b4) -> check the
# report against the review -> guard props -> save -> _b_apply_result.json.  Never runs twice (guard prop / backup checks).
import bpy, json, os, sys, time, traceback, shutil, hashlib, importlib
T = r"C:\dev\do328jet\blender\tools\ck\bc"; NA = r"C:\dev\do328jet\blender\tools\ck\na"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_v091b.blend"
EXPECT = {'moved': 264, 'band01_changed': 20, 'verts': 648, 'faces': 605}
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
        if bpy.data.objects['CKPT_Glareshield'].get('b_v091'): raise RuntimeError('already applied')
        R['md5_before'] = md5(F)
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup'] = BK; R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        for p in (T, NA):
            if p not in sys.path: sys.path.insert(0, p)
        import _bc_lib as BL; importlib.reload(BL)
        import _na_lib_r2 as NL
        names0 = sorted(o.name for o in bpy.data.objects)
        rep = BL.apply_b(json.load(open(os.path.join(T, 'b4.json')))); R['patch'] = rep
        R['strain'] = {n: NL.strain_stats(bpy.data.objects[n]) for n in ('CKPT_GSCloseout_L', 'CKPT_GSCloseout_R')}
        g = rep['glare']
        R['match_review'] = (g['moved'] == EXPECT['moved'] and g['band01_changed'] == EXPECT['band01_changed'] and
                             all(rep['closeout_' + s]['verts'] == EXPECT['verts'] and rep['closeout_' + s]['faces'] == EXPECT['faces'] and
                                 rep['closeout_' + s]['bad_faces'] == 0 for s in 'LR') and
                             all(R['strain'][n]['gt50'] == 0 for n in R['strain']))
        R['objects_same'] = sorted(o.name for o in bpy.data.objects) == names0
        R['ok'] = R['match_review'] and R['objects_same']
        if R['ok']:
            for n in ('CKPT_Glareshield', 'CKPT_GSCloseout_L', 'CKPT_GSCloseout_R'): bpy.data.objects[n]['b_v091'] = 'B4'
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_b_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
