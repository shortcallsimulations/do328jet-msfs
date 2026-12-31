# DO328JET v0.91 step D (roof hatch, cabin side) - LIVE apply (run from the UI's Python via exec; the work runs in a timer).
# Guards: open file = main, not dirty, md5 BASE; backup do328jet_model\backups\DO328JET_Exterior_pre_v091d.blend; _hd_lib.apply_all();
# result must equal the review report hd_v091d2 (lining hash / counts, reveal / rack / fill counts, lining follows the hatch at 0 / 50 /
# 100); saves only when it does.  Result -> tools\ck\hd\_hd_apply_result.json
import bpy, os, sys, json, hashlib, shutil, time, traceback, importlib
MAIN = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"; BASE = 'f32227c631295306aee7547107c4149f'
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_v091d.blend"
T = r"C:\dev\do328jet\blender\tools\ck\hd"; REV = r"C:\dev\do328jet\blender\review\hd_v091d2\hd_report.json"
OUT = os.path.join(T, '_hd_apply_result.json')
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def _norm(x): return json.loads(json.dumps(x))
def _run():
    R = {'t0': time.time()}
    try:
        if os.path.normcase(bpy.data.filepath) != os.path.normcase(MAIN): raise RuntimeError('open file is not the main file')
        if bpy.data.is_dirty: raise RuntimeError('main file has unsaved changes')
        if _md5(MAIN) != BASE: raise RuntimeError('main file md5 drift')
        if os.path.exists(BK): raise RuntimeError('backup exists: ' + BK)
        if T not in sys.path: sys.path.insert(0, T)
        import _hd_lib as L; importlib.reload(L)
        rev = json.load(open(REV))['apply']
        shutil.copy2(MAIN, BK)
        if _md5(BK) != BASE: raise RuntimeError('backup md5 mismatch')
        got = L.apply_all(); R['apply'] = got
        R['match_review'] = _norm(got) == _norm(rev)
        if not R['match_review']: raise RuntimeError('result differs from the review - NOT saved (undo with File > Revert)')
        bpy.ops.wm.save_mainfile()
        R['md5_after'] = _md5(MAIN); R['size'] = os.path.getsize(MAIN); R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['sec'] = round(time.time() - R.pop('t0'), 1)
    json.dump(R, open(OUT, 'w'), indent=1, default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.2)
