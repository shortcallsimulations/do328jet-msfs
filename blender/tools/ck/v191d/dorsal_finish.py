# DO328JET v1.91d main-file candidate, finish step (BACKGROUND on the review copy dorsal_c5.blend; as tools\ck\v191s\sill_finish.py):
# checks the review copy is the one dorsal_build.py wrote (mode, md5, only EMP_DorsalFin changed, UVs unchanged), the main is still the
# base it was built from, restores the image paths under the model folder to '//' (the D: copy made them absolute), saves the candidate
# COMPRESSED with relative_remap off, writes <NEW>.json for tools\ck\v112\_v112_swap.py.
#   blender -b <dorsal_c5.blend> --python dorsal_finish.py -- <MAIN> <NEW> <dorsal_c5_report.json> <MODE> <BASE_MD5>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, REP, MODE, BASE = a[0], a[1], a[2], a[3], a[4]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath, 'mode': MODE}
try:
    rp = json.load(open(REP))
    if md5(bpy.data.filepath) != rp.get('out_md5'): raise RuntimeError('review copy is not the one dorsal_build wrote')
    if rp.get('mode') != MODE: raise RuntimeError('review copy mode %s, expected %s' % (rp.get('mode'), MODE))
    if rp.get('objects_changed') != ['EMP_DorsalFin'] or not rp.get('uv_unchanged'): raise RuntimeError('build changed more than the dorsal: %s' % rp.get('objects_changed'))
    o = bpy.data.objects.get('EMP_DorsalFin')
    if o is None or ('dorsal_' + MODE.lower()) not in o.keys(): raise RuntimeError('EMP_DorsalFin without the %s marker' % MODE)
    MD = os.path.dirname(MAIN); n = 0; missing = []
    for im in bpy.data.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep): im.filepath = '//' + ap[len(MD) + 1:]; n += 1
        if im.filepath and im.source == 'FILE' and not os.path.exists(os.path.normpath(bpy.path.abspath(im.filepath, start=MD))): missing.append(im.filepath)
    R['paths_made_relative'] = n; R['missing_from_main_dir'] = missing[:20]
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1)
    if not R['base_md5'].startswith(BASE): raise RuntimeError('main changed since the build (%s, built from %s)' % (R['base_md5'][:8], BASE))
    R['ok'] = not missing
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('DORSAL_FINISH', R.get('ok'))
