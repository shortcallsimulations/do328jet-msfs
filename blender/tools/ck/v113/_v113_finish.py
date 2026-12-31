# DO328JET v1.13 main-file candidate (BACKGROUND on the r21e review copy): r20 (RH service door lowered, on main 28ba2810) + r21 (LH
# baggage door lowered + compartment floor to the sill) were built in background runs on D:; this restores the blueprint image paths under
# the model folder to '//' (the D: saves made them absolute), saves the candidate COMPRESSED (as the main file) with relative_remap off and
# writes <NEW>.json for the swap step (base_md5 = the main file now, new_md5, ok).
#   blender -b <r21e.blend> --python _v113_finish.py -- <MAIN> <NEW> <r20_result.json> <r21_result.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, R20, R21 = a[0], a[1], a[2], a[3]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'src': bpy.data.filepath}
try:
    j20 = json.load(open(R20)); j21 = json.load(open(R21))
    if not (j20.get('ok') and j21.get('ok')): raise RuntimeError('a build step was not clean')
    m_main = md5(MAIN); m_src = md5(bpy.data.filepath)
    if m_src != j21.get('new_md5'): raise RuntimeError('open file is not the blend _r21_bagdoor_build wrote')
    if j21.get('base_md5') != j20.get('md5'): raise RuntimeError('r21 did not start from the r20 copy')
    if j20.get('base_md5') != m_main: raise RuntimeError('r20 did not start from the current main file (%s)' % m_main[:8])
    R['chain'] = {'main': m_main[:8], 'r20': j20['md5'][:8], 'r21': m_src[:8]}
    MD = os.path.dirname(MAIN); n = 0
    for im in bpy.data.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep):
                im.filepath = '//' + ap[len(MD) + 1:]; n += 1
    R['paths_made_relative'] = n
    R['abs_paths_left'] = sorted(im.filepath for im in bpy.data.images if im.filepath and not im.filepath.startswith('//'))[:20]
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = m_main; R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V113_FINISH', R.get('ok'))
