# DO328JET cabin B1 r3 main candidate, finish step (BACKGROUND on D:\do328_work\cab_b1r3\DO328JET_Exterior_cabB1r3.blend).
# Candidate = main d0165f1b + b1_build.py r3 (CAB_SidewallPanels_L / _R new mesh data, CAB_WinBezels reshaped; fingerprints: exactly those 3).
# Checks the build log, that the main is still the base, puts every image path back to the main's own string (the copy-save moved
# relative paths), marks the 3 objects 'cabb1', saves COMPRESSED with relative_remap off + <NEW>.json for tools\ck\v112\_v112_swap.py.
#   blender -b <r3.blend> --python cab_b1_finish.py -- <MAIN> <NEW> <BASE> <build log> <main_image_paths.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RW, IMP = a[:5]
OBJ = ['CAB_SidewallPanels_L', 'CAB_SidewallPanels_R', 'CAB_WinBezels']
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rw = json.load(open(RW))
    if os.path.normcase(rw.get('main', '')) != os.path.normcase(MAIN): raise RuntimeError('built from %s' % rw.get('main'))
    if rw.get('bezel_moved_verts') != 12768 or rw.get('filler_faces') != 510: raise RuntimeError('build log: %s' % {k: rw.get(k) for k in ('bezel_moved_verts', 'filler_faces')})
    O = bpy.data.objects
    for n in OBJ:
        if n not in O: raise RuntimeError('missing ' + n)
        if not str(O[n].get('b1', '')).startswith('cab_b1'): raise RuntimeError('no b1 marker on ' + n)
        O[n]['cabb1'] = 'cabin B1 r3 2026-11-19 (sidewall bay panels + recessed window reveals; the author "Deploy")'
    if not str(O['CAB_WinBezels'].get('b1')).startswith('cab_b1 r3'): raise RuntimeError('bezels are not r3')
    want = json.load(open(IMP)); fixed = []; missing = []
    for im in bpy.data.images:
        if im.source != 'FILE' or not im.filepath: continue
        w = want.get(im.name)
        if w is None: missing.append('not in main: ' + im.name); continue
        if im.filepath != w: fixed.append((im.name, im.filepath, w)); im.filepath = w
        if not os.path.exists(os.path.normpath(bpy.path.abspath(w, start=os.path.dirname(MAIN)))): missing.append(w)
    R['image_paths_restored'] = len(fixed); R['image_fix_sample'] = fixed[:4]; R['missing'] = missing[:20]
    os.makedirs(os.path.dirname(NEW), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW)
    if not R['base_md5'].startswith(BASE): raise RuntimeError('main changed since the build (%s)' % R['base_md5'][:8])
    R['ok'] = not missing
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('CABB1_FINISH', R.get('ok'))
