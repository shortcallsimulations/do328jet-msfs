# DO328JET v1.92 combined main candidate, finish step (BACKGROUND on combo_c.blend; as tools\ck\v191d\dorsal_finish.py).
# the author 2026-11-18 "Deploy all": chrono r2 (chrono_build.py) -> boot r1d (boot_uv_build.py) -> cargo r1b (cargo_build.py), each on the
# previous one's output, starting from the main 69ea8fb0.  Checks the chain (each report: input = the previous output md5, problems [],
# only its own objects changed; markers on the objects), the main is still the base, restores the image paths under the model folder to
# '//', saves COMPRESSED with relative_remap off, writes <NEW>.json for tools\ck\v112\_v112_swap.py.
#   blender -b <combo_c.blend> --python v192_finish.py -- <MAIN> <NEW> <BASE_MD5> <chrono_report> <boot_report> <cargo_report>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RC, RB, RG = a[:6]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rc, rb, rg = (json.load(open(p)) for p in (RC, RB, RG))
    if not rc['main_md5'].startswith(BASE): raise RuntimeError('chrono built from %s' % rc['main_md5'][:8])
    if rc['objects_changed'] != ['GS_Chrono_L', 'GS_Chrono_L_LCD', 'GS_Chrono_R', 'GS_Chrono_R_LCD']: raise RuntimeError('chrono objects %s' % rc['objects_changed'])
    if rb['main_md5'] != rc['out_md5'] or rb.get('problems') or rb.get('rev') != 'r1d' or rb['objects_changed'] != ['WING_DeiceBoot_L', 'WING_DeiceBoot_R']:
        raise RuntimeError('boot step: %s' % {k: rb.get(k) for k in ('main_md5', 'rev', 'objects_changed', 'problems')})
    if rg['main_md5'] != rb['out_md5'] or rg.get('problems') or rg.get('rev') != 'r1b' or rg['objects_changed'] != ['BAG_Jamb', 'CAB_Frames']:
        raise RuntimeError('cargo step: %s' % {k: rg.get(k) for k in ('main_md5', 'rev', 'objects_changed', 'problems')})
    if md5(bpy.data.filepath) != rg['out_md5']: raise RuntimeError('combo_c is not the file cargo_build wrote')
    O = bpy.data.objects
    marks = {'GS_Chrono_L': 'chrono_r2', 'GS_Chrono_R': 'chrono_r2', 'WING_DeiceBoot_L': 'boot_uv_r1', 'WING_DeiceBoot_R': 'boot_uv_r1',
             'BAG_Jamb': 'cargo_gap_r1', 'CAB_Frames': 'cargo_gap_r1'}
    for n, k in marks.items():
        if n not in O or k not in O[n].keys(): raise RuntimeError('%s without marker %s' % (n, k))
    if 'r1d' not in O['WING_DeiceBoot_L']['boot_uv_r1'] or 'r1b' not in O['BAG_Jamb']['cargo_gap_r1']: raise RuntimeError('marker revisions')
    for n in marks: O[n]['v192'] = 'v1.92 main 2026-11-18 (chrono r2 + boot r1d + cargo r1b; the author "Deploy all")'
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
    R['chain'] = [rc['out_md5'][:8], rb['out_md5'][:8], rg['out_md5'][:8]]
    R['ok'] = not missing
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V192_FINISH', R.get('ok'))
