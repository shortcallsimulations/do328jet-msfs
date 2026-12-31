# DO328JET ext6b APPLY (the author 2026-10-21: "Flush with the fuselage with no rim") - live session timer:
# backup -> _ext6_lights.run({'items': ['emerg']}) (R4: no rim, lens flush) -> compare with review ext6_lights_r4 -> save
import bpy, json, os, sys, time, traceback, shutil, hashlib, importlib
T = r"C:\dev\do328jet\blender\tools\ext5"
REV = r"C:\dev\do328jet\blender\review\ext6_lights_r4\report.json"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_ext6b.blend"
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
norm = lambda x: json.dumps(json.loads(json.dumps(x, default=str)), sort_keys=True)
def _run():
    R = {'t0': time.time()}
    try:
        F = bpy.data.filepath; R['file'] = F
        if bpy.data.is_dirty: raise RuntimeError('session has unsaved changes - not applying')
        if bpy.data.objects['LIGHT_Emergency'].get('tag') != 'EXT6_LIGHTS_R2': raise RuntimeError('LIGHT_Emergency is not the R2 build')
        rv = json.load(open(REV))
        if not rv.get('ok'): raise RuntimeError('review report not ok')
        R['md5_before'] = md5(F)
        if R['md5_before'] != '257444248aecac9bcd70871ee656a085': raise RuntimeError('main file is not 25744424')
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        if T not in sys.path: sys.path.insert(0, T)
        import _ext6_lights as L; importlib.reload(L)
        R['lights'] = L.run({'items': ['emerg']})
        R['match'] = norm(R['lights']) == norm(rv['run'])
        R['meshes'] = sorted(m.name for m in bpy.data.meshes if m.name.startswith('LIGHT_Emergency'))
        R['ok'] = R['match']
        if R['ok']:
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_ext6b_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
