# DO328JET coaming flat r6 - main candidate finish (BACKGROUND on D:\do328_work\gs\coaming_r6.blend): restore image paths under the
# model folder to '//' (the D: save made them absolute), save COMPRESSED with relative_remap off as coaming_r6f.blend, write <NEW>.json
# for tools\ck\v112\_v112_swap.py (base_md5 = the main file now, new_md5, ok).
#   blender -b D:\do328_work\gs\coaming_r6.blend --factory-startup --python _coaming_r6_finish.py -- <MAIN> <NEW>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW = a[0], a[1]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'src': bpy.data.filepath, 'src_md5': None}
try:
    R['src_md5'] = md5(bpy.data.filepath)
    if not R['src_md5'].startswith('1b9ae479'): raise RuntimeError('source is not the reviewed coaming_r6.blend')
    MD = os.path.dirname(MAIN); n = 0; absn = []
    for im in bpy.data.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep): im.filepath = '//' + ap[len(MD) + 1:]; n += 1
            else: absn.append(p)
    R['paths_made_relative'] = n; R['other_abs_paths'] = absn[:20]
    R['rel_paths_n'] = sum(1 for im in bpy.data.images if im.filepath.startswith('//'))
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1)
    R['ok'] = R['base_md5'].startswith('8e4b49d4'); R['err'] = None if R['ok'] else 'main is not p3r4 8e4b49d4'
    R['built_by'] = 'tools\\ck\\gs\\coaming_flat_r6.py d4f97664 via _coaming_r6.bat (on main 8e4b49d4) + _coaming_r6_finish.py'
    R['note'] = 'glareshield coaming flat sections r6 (the author: "You can apply the change to the blend"); side framing still hidden (p3r4)'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('COAMING_FINISH', R.get('ok'))
