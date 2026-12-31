# DO328JET cabin B2 r1 (seats) main candidate, finish step (BACKGROUND on D:\do328_work\cab_b2\DO328JET_Exterior_cabB2.blend).
# Candidate = main 84f6d98a + b2_build.py r1 (6 ME_Seat* meshes: side plates, headrest roll, soft pouch; tray panel kept - the author
# 2026-11-20 "Keep the panel and deploy").  Checks the build log, that the main is still the base, puts every image path back to the
# main's own string, marks the seat objects 'cabb2', saves COMPRESSED with relative_remap off + <NEW>.json for _v112_swap.py.
#   blender -b <cabB2.blend> --python cab_b2_finish.py -- <MAIN> <NEW> <BASE> <build log> <main_image_paths.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RW, IMP = a[:5]
MESHES = {'ME_SeatSingle', 'ME_SeatDouble', 'ME_SeatSingleBox', 'ME_SeatSingle_L11', 'ME_SeatDouble_LH', 'ME_SeatDouble_R01'}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rw = json.load(open(RW))
    if os.path.normcase(rw.get('main', '')) != os.path.normcase(MAIN): raise RuntimeError('built from %s' % rw.get('main'))
    if set(rw.get('meshes', {})) != MESHES: raise RuntimeError('build log meshes: %s' % sorted(rw.get('meshes', {})))
    for n, m in rw['meshes'].items():
        if m['pockets'] < 1 or not m['bars']: raise RuntimeError('build log %s: %s' % (n, m))
    seats = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('CAB_Seat_') and o.data.name in MESHES]
    R['seat_objects'] = len(seats)
    for o in seats:
        if not str(o.get('b2', '')).startswith('cab_b2 r1'): raise RuntimeError('no b2 r1 marker on ' + o.name)
        o['cabb2'] = 'cabin B2 r1 2026-11-20 (seat side plates, headrest roll, soft pouch; tray panel kept; the author "Keep the panel and deploy")'
    for me in MESHES:
        if me not in bpy.data.meshes: raise RuntimeError('missing mesh ' + me)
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
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('CABB2_FINISH', R.get('ok'))
