# Live swap step for a background-built main file (generic; used for LTX v0.92): run in the open Blender with PA = {...}.
#   checks: open file = MAIN, not dirty, MAIN md5 = BASE = the base the background build started from, NEW md5 = the one it wrote, build ok,
#           backup absent; then MAIN -> BK (copy2, md5 checked), NEW -> MAIN (os.replace), result json, reload via timer.  Nothing deleted.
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
    A['new_md5'] = mn; A['steps'].append('checks ok')
    if not DRY:
        os.makedirs(os.path.dirname(BK), exist_ok=True); shutil.copy2(MAIN, BK)
        if md5(BK) != m0: raise RuntimeError('backup md5 mismatch')
        A['steps'].append('backup ' + BK)
        os.replace(NEW, MAIN); A['main_md5_after'] = md5(MAIN); A['steps'].append('new file in place')
        os.replace(NEW + '.json', os.path.join(os.path.dirname(OUT), os.path.basename(NEW) + '.json'))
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
