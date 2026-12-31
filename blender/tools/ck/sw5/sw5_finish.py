# DO328JET sw5 r4 - main candidate finish (BACKGROUND on D:\do328_work\sw5\sw5_r4.blend; the author: "Deploy" 2026-11-11): restore image paths
# under the model folder to '//' (the D: save made them absolute), save COMPRESSED with relative_remap off as sw5_r4f.blend, write <NEW>.json
# for tools\ck\v112\_v112_swap.py (base_md5 = the main file now, new_md5, ok).  As tools\ck\gs\_coaming_r6_finish.py.
#   blender -b D:\do328_work\sw5\sw5_r4.blend --factory-startup --python sw5_finish.py -- <MAIN> <NEW>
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
    if not R['src_md5'].startswith('96211d67'): raise RuntimeError('source is not the reviewed sw5_r4.blend')
    MD = os.path.dirname(MAIN); n = 0; absn = []
    for im in bpy.data.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep): im.filepath = '//' + ap[len(MD) + 1:]; n += 1
            else: absn.append(p)
    R['paths_made_relative'] = n; R['other_abs_paths'] = absn[:20]
    R['rel_paths_n'] = sum(1 for im in bpy.data.images if im.filepath.startswith('//'))
    R['other_ids_abs'] = [(c, x.name, x.filepath) for c in ('libraries', 'fonts', 'sounds', 'movieclips', 'cache_files')
                          for x in getattr(bpy.data, c) if getattr(x, 'filepath', '') and not x.filepath.startswith('//') and x.filepath != '<builtin>'][:20]
    R['imgs'] = sorted((i.name, i.filepath) for i in bpy.data.images)[:400]
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1)
    R['ok'] = R['base_md5'].startswith('69360797'); R['err'] = None if R['ok'] else 'main is not coaming r6 69360797'
    R['built_by'] = 'tools\\ck\\sw5\\sw5_build_r4.py 613f2948 via _sw5_r4.bat (on main 69360797) + sw5_finish.py'
    R['note'] = 'side wall sw5 r4: CKPT_SideWallFwd / SillBand / BandFill L+R, side framing unhidden + cut (the author: "Deploy" 2026-11-11)'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('SW5_FINISH', R.get('ok'))
