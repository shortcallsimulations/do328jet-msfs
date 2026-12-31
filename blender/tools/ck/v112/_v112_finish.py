# DO328JET v1.12 main-file candidate, step 3 (BACKGROUND on the step-2 blend): r19 (_r19_build.py) + cabin c2 (_cab2_build.py) were
# applied in two background runs; this one restores the blueprint image paths under the model folder to '//' (the D: saves made them
# absolute), saves the candidate COMPRESSED (as the main file) with relative_remap off, and writes <NEW>.json for the swap step
# (base_md5 = the main file now, new_md5, ok).
#   blender -b <step2.blend> --python _v112_finish.py -- <MAIN> <NEW> <res_a.json> <res_b.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, RA, RB = a[0], a[1], a[2], a[3]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'step2': bpy.data.filepath}
try:
    ja = json.load(open(RA)); jb = json.load(open(RB))
    R['a'] = {'err': ja.get('err'), 'main': ja.get('main'), 'md5': ja.get('md5'), 'hose': ja.get('hose'), 'tail_lens': ja.get('tail_lens'), 'deleted': ja.get('deleted')}
    R['b'] = {'ok': jb.get('ok'), 'err': jb.get('err'), 'md5': jb.get('md5'), 'hits': {k: v['hits'] for k, v in jb.get('checks', {}).items() if v['hits']},
              'seats': jb.get('A_seat_handles_removed_verts'), 'div': jb.get('C_dividers')}
    if md5(bpy.data.filepath) != jb.get('md5'): raise RuntimeError('step-2 blend is not the one _cab2_build wrote')
    MD = os.path.dirname(MAIN); n = 0
    for im in bpy.data.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep):
                im.filepath = '//' + ap[len(MD) + 1:]; n += 1
    R['paths_made_relative'] = n
    R['rel_paths'] = sorted(im.filepath for im in bpy.data.images if im.filepath.startswith('//'))
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1)
    R['ok'] = bool(not ja.get('err') and ja.get('md5') and jb.get('ok') and not jb.get('err') and not R['b']['hits'])
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V112_FINISH', R.get('ok'))
