# DO328JET v1.15 main-file candidate (BACKGROUND on the cpm3 review copy, tools\ck\cpm3\_cpm3_build.py r2 on main 029dc543): restores the
# image paths under the model folder to '//' (the D: save made them absolute), saves the candidate COMPRESSED (as the main file) with
# relative_remap off and writes <NEW>.json for the swap step (base_md5 = the main file now, new_md5, ok).  As tools\ck\v114\_v114_finish.py.
#   blender -b <cpm3_tmp.blend> --python _v115_finish.py -- <MAIN> <NEW> <cpm3_build_result.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, RB = a[0], a[1], a[2]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'src': bpy.data.filepath}
try:
    jb = json.load(open(RB))
    if not jb.get('ok') or jb.get('err'): raise RuntimeError('the cpm3 build was not clean')
    if jb.get('sections') != ['galley', 'bins']: raise RuntimeError('cpm3 build sections %s' % jb.get('sections'))
    m_main = md5(MAIN); m_src = md5(bpy.data.filepath)
    if m_src != jb.get('out_md5'): raise RuntimeError('open file is not the blend the cpm3 build wrote')
    if jb.get('base_md5') != m_main: raise RuntimeError('cpm3 build did not start from the current main file (%s)' % m_main[:8])
    R['chain'] = {'main': m_main[:8], 'cpm3': m_src[:8]}
    MD = os.path.dirname(MAIN); n = 0
    for im in bpy.data.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep):
                im.filepath = '//' + ap[len(MD) + 1:]; n += 1
    R['paths_made_relative'] = n
    R['abs_paths_left'] = sorted(im.filepath for im in bpy.data.images if im.filepath and not im.filepath.startswith('//'))[:20]
    R['missing_images'] = sorted(im.name for im in bpy.data.images if im.source == 'FILE' and im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)))[:20]
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = m_main; R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V115_FINISH', R.get('ok'))
