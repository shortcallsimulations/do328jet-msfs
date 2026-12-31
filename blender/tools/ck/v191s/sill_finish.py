# DO328JET v1.91s main-file candidate, finish step (BACKGROUND on the review copy sill_r4.blend; as tools\ck\v112\_v112_finish.py):
# checks the review copy is the one sill_build.py r4 wrote, restores the image paths under the model folder to '//' (the D: copy made them
# absolute), saves the candidate COMPRESSED (as the main file) with relative_remap off, writes <NEW>.json for _v112_swap.py.
#   blender -b <sill_r4.blend> --python sill_finish.py -- <MAIN> <NEW> <sill_r4_report.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, REP = a[0], a[1], a[2]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rp = json.load(open(REP))
    if md5(bpy.data.filepath) != rp.get('out_md5'): raise RuntimeError('review copy is not the one sill_build r4 wrote')
    known = [p for p in rp.get('problems', []) if not p.startswith('cabin still visible below the door')]
    R['build_problems'] = rp.get('problems'); R['build_src_md5'] = rp.get('src_md5')
    if known: raise RuntimeError('build problems: %s' % known)
    if 'FUS_DoorSillMain_L' not in bpy.data.objects: raise RuntimeError('FUS_DoorSillMain_L missing')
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
    if R['base_md5'] != rp.get('src_md5'): raise RuntimeError('main changed since the build (%s, built from %s)' % (R['base_md5'][:8], rp.get('src_md5', '')[:8]))
    R['ok'] = not missing
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('SILL_FINISH', R.get('ok'))
