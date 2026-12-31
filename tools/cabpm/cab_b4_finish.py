# DO328JET cabin B4 r3 (small items) main candidate, finish step (BACKGROUND on D:\do328_work\cab_b4\DO328JET_Exterior_cabB4.blend).
# Candidate = main ede3a76e + b4_build.py r3 (S7 toilet lid in CAB_LavInterior, S6 ATLAS containers in CAB_GalleyFittings, S5 PSU photo
# layout in CAB_PSU / CAB_LayA-D + the 126 CAB_PSU_* click / lit objects) - the author 2026-11-20 "Deploy".  Checks the build log, markers,
# image paths back to the main's own strings, 'cabb4' marker, saves COMPRESSED with relative_remap off + <NEW>.json for _v112_swap.py.
#   blender -b <cabB4.blend> --python cab_b4_finish.py -- <MAIN> <NEW> <BASE> <build log> <main_image_paths.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RW, IMP = a[:5]
OBJ = ['CAB_LavInterior', 'CAB_GalleyFittings', 'CAB_PSU', 'CAB_LayA', 'CAB_LayB', 'CAB_LayC', 'CAB_LayD']
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rw = json.load(open(RW))
    if os.path.normcase(rw.get('main', '')) != os.path.normcase(MAIN): raise RuntimeError('built from %s' % rw.get('main'))
    ps = rw.get('psu', {})
    if sorted(ps) != ['CAB_LayA', 'CAB_LayB', 'CAB_LayC', 'CAB_LayD', 'CAB_PSU'] or sum(v['pods'] for v in ps.values()) != 37: raise RuntimeError('psu log %s' % ps)
    if rw.get('psu_clicklit_moved') != 126 or rw.get('galley', {}).get('removed_islands') != [5, 5] or rw.get('removed', {}).get('lid_verts') != 320:
        raise RuntimeError('build log: %s' % {k: rw.get(k) for k in ('psu_clicklit_moved', 'galley', 'removed')})
    for n in OBJ:
        o = bpy.data.objects[n]
        if not str(o.get('b4', '')).startswith('cab_b4'): raise RuntimeError('no b4 marker on ' + n)
        o['cabb4'] = 'cabin B4 r3 2026-11-20 (toilet long-D lid, galley ATLAS containers, PSU photo layout; the author "Deploy")'
    R['objects_marked'] = len(OBJ)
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
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('CABB4_FINISH', R.get('ok'))
