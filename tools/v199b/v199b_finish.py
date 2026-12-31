# v1.99b finish (= v199_finish_c.py, object list NAC_DoorRDetails_R only; tag 'v199b').
# DO328JET v1.99 main candidate, finish step (BACKGROUND on D:\do328_work\v199\v199_r1d.blend; as v198_finish.py).
# v199_r1d.blend = main 2d24f114 + (v199_build.py) PYL_DrainMast_L / _R rebuilt as a tube, NAC_DoorRDetails_L / _R with the new drain blade
# (old blade islands removed), new PYL_OutbdMarks_L / _R (outboard pylon vent + ground symbol).  Checks the build report (main path, ok,
# no problems, exactly those objects changed / added), that the main is still the base; image paths; marks the objects 'v199'; saves
# COMPRESSED with relative_remap off + <NEW>.json for tools\ck\v112\_v112_swap.py.
#   blender -b <v199_r1d.blend> --python v199_finish.py -- <MAIN> <NEW> <BASE_MD5> <v199_r1d.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RW = a[:4]
CHG = ['NAC_DoorRDetails_R']; NEWO = []
NOTE = {'PYL_DrainMast': 'v1.99 main 2026-11-19 (pylon drain mast rebuilt as a TUBE: dark flange 66 mm, 22 mm tube, scarf end; STA 10.68)',
        'NAC_DoorRDetails': 'v1.99 main 2026-11-19 (nacelle drain blade: 0.16 m, chord 0.12, rake 17, root x 3.37 / STA 8.36-8.48, painted; old blade removed)',
        'PYL_OutbdMarks': 'v1.99 main 2026-11-19 (NEW: outboard pylon flush vent STA 9.48 / WL 3.59 + ground symbol STA 9.69 / WL 3.55, ESTIMATED)'}
NOTE['NAC_DoorRDetails'] = 'v1.99b main 2026-11-19 (RH drain blade samples its own cowl door NAC_CowlDoorR_R)'
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rw = json.load(open(RW))
    if os.path.normcase(rw.get('main', '')) != os.path.normcase(MAIN): raise RuntimeError('built from %s' % rw.get('main'))
    if not rw.get('ok') or rw.get('problems') or rw.get('err'): raise RuntimeError('build report: %s' % {k: rw.get(k) for k in ('ok', 'problems', 'err')})
    if sorted(rw['objects_changed']) != CHG or sorted(rw['objects_new']) != NEWO: raise RuntimeError('objects: %s' % {k: rw[k] for k in ('objects_changed', 'objects_new')})
    if not rw.get('main_md5', '').startswith(BASE): raise RuntimeError('built on %s' % rw.get('main_md5'))
    O = bpy.data.objects
    for n in CHG + NEWO:
        if n not in O: raise RuntimeError('missing ' + n)
        O[n]['v199b'] = NOTE[n.rsplit('_', 1)[0]]
    MD = os.path.dirname(MAIN); missing = []
    for im in bpy.data.images:
        if im.filepath and im.source == 'FILE' and not os.path.exists(os.path.normpath(bpy.path.abspath(im.filepath, start=MD))): missing.append(im.filepath)
    R['missing_from_main_dir'] = missing[:20]
    os.makedirs(os.path.dirname(NEW), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW)
    if not R['base_md5'].startswith(BASE): raise RuntimeError('main changed since the build (%s)' % R['base_md5'][:8])
    R['ok'] = not missing
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V199B_FINISH', R.get('ok'))
