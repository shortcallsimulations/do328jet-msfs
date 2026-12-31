# DO328JET ext6 APPLY (the author 2026-10-21: "Wiper and lights look good. Deploy.") - live session timer:
# backup -> _wiper_v2.install() (R3) + build_rain_v2 (mask into the export staging folder) + _ext6_lights.run() (R2)
# -> compare with the review reports (ext6_wiper_v2r3, ext6_lights_r2) -> save -> _ext6_apply_result.json
import bpy, json, os, sys, time, traceback, shutil, hashlib, importlib
T = r"C:\dev\do328jet\blender\tools\ext5"
REV_W = r"C:\dev\do328jet\blender\review\ext6_wiper_v2r3\report.json"
REV_L = r"C:\dev\do328jet\blender\review\ext6_lights_r2\report.json"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_ext6.blend"
TEX = r"C:\dev\do328jet\blender\_export_ext6_tex"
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
        if bpy.data.objects['FUS_Wiper_L'].get('wiper_v2') or bpy.data.objects['LIGHT_Emergency'].get('ext6_2LD'): raise RuntimeError('already applied')
        rw = json.load(open(REV_W)); rl = json.load(open(REV_L))
        if not (rw.get('ok') and rl.get('ok')): raise RuntimeError('review report not ok')
        R['md5_before'] = md5(F)
        if R['md5_before'] != 'ab58d57e79a3de089a48fd3af1b4d040': raise RuntimeError('main file is not the reviewed base ab58d57e')
        if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
        shutil.copy2(F, BK); R['backup'] = BK; R['backup_md5'] = md5(BK)
        if R['backup_md5'] != R['md5_before']: raise RuntimeError('backup md5 mismatch')
        f0 = bpy.context.scene.frame_current; bpy.context.scene.frame_set(0)
        if T not in sys.path: sys.path.insert(0, T)
        import _wiper_v2 as W; importlib.reload(W)
        R['install'] = W.install()
        os.makedirs(TEX, exist_ok=True)
        src = open(os.path.join(T, 'build_rain_v2.py')).read()
        g = {'__name__': '__build_rain__', 'RAIN_TEX_DIR': TEX}; exec(compile(src, 'build_rain_v2', 'exec'), g)
        R['build_rain'] = g.get('result')
        R['keys'] = {n: list(bpy.data.objects[n]['anim_keys']) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}
        import _ext6_lights as L; importlib.reload(L)
        R['lights'] = L.run({'items': ['emerg', 'wingR']})
        br = dict(R['build_rain']); br.pop('mask', None); brv = dict(rw['build_rain']); brv.pop('mask', None)
        R['match'] = {'install': norm(R['install']) == norm(rw['install']), 'build_rain': norm(br) == norm(brv),
                      'keys': norm(R['keys']) == norm(rw['keys']), 'lights': norm(R['lights']) == norm(rl['run'])}
        R['ok'] = all(R['match'].values())
        if bpy.context.scene.frame_current != f0: bpy.context.scene.frame_set(f0)
        if R['ok']:
            bpy.ops.wm.save_mainfile(); R['saved'] = True; R['md5_after'] = md5(F); R['size_after'] = os.path.getsize(F)
            R['mask_md5'] = md5(os.path.join(TEX, 'DO328_WIPER_MASK.PNG'))
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    R['t'] = round(time.time() - R['t0'], 2)
    json.dump(R, open(os.path.join(T, '_ext6_apply_result.json'), 'w'), default=str, indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.5)
