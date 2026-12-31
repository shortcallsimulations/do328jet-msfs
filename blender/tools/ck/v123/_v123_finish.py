# DO328JET v1.23 main-file candidate, finish step (BACKGROUND on D:\do328_work\blend\DO328JET_Exterior_v123.blend = main 3546439b +
# _v123_lit.py v2 + _v123_ped.py; the author 2026-10-25 on review sheet 1: "OK to use the copy").  As tools\ck\v112\_v112_finish.py: restores
# the image paths under the model folder to '//' (the D: saves made them absolute), saves the candidate COMPRESSED with relative_remap off,
# writes <NEW>.json for _v112_swap.py (base_md5 = the main file now, new_md5, ok).
#   blender -b <v123.blend> --python _v123_finish.py -- <MAIN> <NEW> <lit_report.json> <ped_report.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, RL, RP = a[0], a[1], a[2], a[3]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'cand': bpy.data.filepath}
try:
    jl = json.load(open(RL)); jp = json.load(open(RP))
    R['lit'] = {'n_pairs': jl.get('n_pairs'), 'moved_objects': jl.get('moved_objects'), 'limited': jl.get('limited'), 'flat_ok': jl.get('flat_ok')}
    R['ped'] = {'deleted': jp.get('deleted_faces'), 'after': jp.get('after')}
    after = jp.get('after') or {}
    ped_ok = jp.get('deleted_faces') == 48 and all((v == 0 or v == []) for v in after.values())
    lit_ok = jl.get('n_pairs') == 141 and jl.get('moved_objects') == 38 and jl.get('flat_ok') == 102
    # the edits themselves, re-checked in this file
    D = bpy.data
    R['hump_faces'] = len(D.objects['CKPT_PED_TQHump'].data.polygons)
    MD = os.path.dirname(MAIN); n = 0
    for im in D.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep):
                im.filepath = '//' + ap[len(MD) + 1:]; n += 1
    R['paths_made_relative'] = n
    R['abs_paths_left'] = sorted(im.filepath for im in D.images if im.filepath and not im.filepath.startswith('//'))[:20]
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1)
    R['ok'] = bool(ped_ok and lit_ok and R['hump_faces'] == 333 and R['base_md5'].startswith('3546439b'))
    if not R['ok']: R['err'] = 'check failed: ped_ok %s lit_ok %s hump %s base %s' % (ped_ok, lit_ok, R['hump_faces'], R['base_md5'][:8])
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V123_FINISH', R.get('ok'))
