# Pillar r7e apply, step 2 (live UI, after the author's OK).  Step 1 (pst_build.py apply_bg, background) has built the reviewed r7e state on
# the main file as it is on disk and saved it as NEW next to it.  This step, run in the open Blender (exec with PA = {...} set):
#   checks: the open file is MAIN, not dirty, MAIN md5 = BASE (and = the md5 apply_bg started from), NEW md5 = the one apply_bg wrote,
#           apply_bg ok without errors, the backup does not exist yet
#   then:   MAIN -> backups/DO328JET_Exterior_pre_pst.blend (copy2), NEW -> MAIN (os.replace), cfg/positions.py console lights 7LR / 8LR
#           moved to the new fin (exact one-match text replace), result json, and a timer reloads MAIN (revert) so the UI shows it.
# Nothing is deleted: the old main file stays as the backup, NEW is renamed onto MAIN.
import bpy, os, json, shutil, hashlib, time, traceback
PA = globals().get('PA') or {}
MAIN = PA.get('MAIN', r"C:\dev\do328jet_model\DO328JET_Exterior.blend")
NEW = PA.get('NEW', r"C:\dev\do328jet_model\DO328JET_Exterior_pst_new.blend")
BK = PA.get('BK', r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_pst.blend")
BASE = PA.get('BASE', 'e93a2f31')
POS = PA.get('POS', r"C:\dev\do328jet\cfg\positions.py")
OUT = PA.get('OUT', r"C:\dev\do328jet\blender\review\pst_apply_result.json")
DRY = bool(PA.get('DRY', False))
POS_EDITS = [("'p': (3.931, 0.980, 2.689), 'rot': '-52,0,-8'", "'p': (3.832, 0.978, 2.668), 'rot': '-52,0,-8'"),
             ("'p': (3.931, -0.980, 2.689), 'rot': '-52,0,8'", "'p': (3.832, -0.978, 2.668), 'rot': '-52,0,8'")]
POS_NOTE = ("console LH 7LR", "console LH 7LR (r7e pst: under the new molded fin, STA 3.832 / WL 2.668; was 3.931 / 0.980 / 2.689)")
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
A = {'t': time.strftime('%Y-%m-%d %H:%M:%S'), 'dry': DRY, 'steps': []}
def step(s): A['steps'].append(s)
try:
    if os.path.normcase(bpy.data.filepath) != os.path.normcase(MAIN): raise RuntimeError('open file is not the main file: ' + bpy.data.filepath)
    if bpy.data.is_dirty: raise RuntimeError('main file has unsaved changes')
    m0 = md5(MAIN); A['main_md5_before'] = m0
    if not m0.startswith(BASE): raise RuntimeError('main file md5 %s is not the reviewed base %s' % (m0, BASE))
    if not os.path.exists(NEW): raise RuntimeError('no new file ' + NEW)
    J = json.load(open(NEW + '.json'))
    if not J.get('ok') or J.get('err'): raise RuntimeError('apply_bg did not finish cleanly: ' + str(J.get('err', ''))[-300:])
    if J.get('base_md5') != m0: raise RuntimeError('apply_bg started from a different main file (%s)' % J.get('base_md5'))
    mn = md5(NEW)
    if J.get('new_md5') != mn: raise RuntimeError('new file changed since apply_bg (%s vs %s)' % (mn, J.get('new_md5')))
    A['new_md5'] = mn; step('checks ok')
    txt = open(POS, encoding='utf-8', newline='').read(); new_txt = txt   # newline='' keeps the file's line endings
    for a, b in POS_EDITS:
        if new_txt.count(a) != 1: raise RuntimeError('positions.py: expected one match of %r, found %d' % (a, new_txt.count(a)))
        new_txt = new_txt.replace(a, b)
    if new_txt.count(POS_NOTE[0] + ' (v0.66') == 1: new_txt = new_txt.replace(POS_NOTE[0] + ' (v0.66', POS_NOTE[1] + '; v0.66', 1)
    step('positions.py edit prepared')
    if os.path.exists(BK): raise RuntimeError('backup exists already: ' + BK)
    if not DRY:
        os.makedirs(os.path.dirname(BK), exist_ok=True); shutil.copy2(MAIN, BK)
        if md5(BK) != m0: raise RuntimeError('backup copy md5 mismatch')
        step('backup ' + BK)
        os.replace(NEW, MAIN); A['main_md5_after'] = md5(MAIN); step('new file in place')
        with open(POS, 'w', encoding='utf-8', newline='') as f: f.write(new_txt)
        step('positions.py console lights moved')
        os.replace(NEW + '.json', os.path.join(os.path.dirname(OUT), 'pst_apply_bg.json')) if os.path.exists(NEW + '.json') else None
    A['ok'] = True
except Exception:
    A['ok'] = False; A['err'] = traceback.format_exc()[-3000:]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(A, open(OUT, 'w'), indent=1)
if A.get('ok') and not DRY:
    def _reload():
        try:
            win = bpy.context.window_manager.windows[0]
            with bpy.context.temp_override(window=win):
                bpy.ops.wm.revert_mainfile()
        except Exception:
            A['reload_err'] = traceback.format_exc()[-1500:]; json.dump(A, open(OUT, 'w'), indent=1)
        return None
    bpy.app.timers.register(_reload, first_interval=0.5)
result = A
