# DO328JET v1.13 main-file swap (live Blender, after the deploy; copy of tools\ck\v112\_v112_swap.py): as tools\ck\ltx\_ltx_swap.py, but the candidate lives on D: (C: nearly
# full, 2026-10-24) - os.replace cannot cross drives, so MAIN is backed up to D: and the candidate is COPIED over it (copyfile truncates
# MAIN first, so the C: space needed is only the size difference).  Checks: open file = MAIN, not dirty, MAIN md5 = BASE = the base the
# background build started from, NEW md5 = the one _v113_finish.py wrote, build ok, backup absent.  Reload via timer.  Nothing deleted.
#   g = {'PA': {'MAIN': .., 'NEW': .., 'BK': .., 'BASE': '28ba2810', 'OUT': .., 'DRY': True}}; exec(open(p).read(), g); result = g['result']
import bpy, os, json, shutil, hashlib, time, traceback
PA = globals().get('PA') or {}
MAIN = PA['MAIN']; NEW = PA['NEW']; BK = PA['BK']; BASE = PA['BASE']; OUT = PA['OUT']; DRY = bool(PA.get('DRY', True))
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
A = {'t': time.strftime('%Y-%m-%d %H:%M:%S'), 'dry': DRY, 'steps': []}
try:
    if os.path.normcase(bpy.data.filepath) != os.path.normcase(MAIN): raise RuntimeError('open file is not the main file: ' + bpy.data.filepath)
    if bpy.data.is_dirty: raise RuntimeError('main file has unsaved changes')
    m0 = md5(MAIN); A['main_md5_before'] = m0
    if not m0.startswith(BASE): raise RuntimeError('main md5 %s is not the base %s' % (m0, BASE))
    J = json.load(open(NEW + '.json'))
    if not J.get('ok') or J.get('err'): raise RuntimeError('background build not clean: ' + str(J.get('err'))[-300:])
    if J.get('base_md5') != m0: raise RuntimeError('background build started from %s' % J.get('base_md5'))
    mn = md5(NEW)
    if J.get('new_md5') != mn: raise RuntimeError('new file changed since the build')
    if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
    need = os.path.getsize(NEW) - os.path.getsize(MAIN); free = shutil.disk_usage(os.path.dirname(MAIN)).free
    A['space'] = {'need_extra_mb': round(need / 2**20, 1), 'free_mb': free // 2**20}
    if need > free - 8 * 2**20: raise RuntimeError('not enough space on the main file drive')
    A['new_md5'] = mn; A['steps'].append('checks ok')
    if not DRY:
        os.makedirs(os.path.dirname(BK), exist_ok=True); shutil.copy2(MAIN, BK)
        if md5(BK) != m0: raise RuntimeError('backup md5 mismatch')
        A['steps'].append('backup ' + BK)
        shutil.copyfile(NEW, MAIN); A['main_md5_after'] = md5(MAIN)
        if A['main_md5_after'] != mn: raise RuntimeError('copied main md5 mismatch - restore from ' + BK)
        A['steps'].append('new file in place')
    A['ok'] = True
except Exception:
    A['ok'] = False; A['err'] = traceback.format_exc()[-3000:]
json.dump(A, open(OUT, 'w'), indent=1)
if A.get('ok') and not DRY:
    def _reload():
        try:
            with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]): bpy.ops.wm.revert_mainfile()
        except Exception: A['reload_err'] = traceback.format_exc()[-1500:]; json.dump(A, open(OUT, 'w'), indent=1)
        return None
    bpy.app.timers.register(_reload, first_interval=0.5)
result = A
