# DO328JET cabin B3 r1 (LH overwing exit) main candidate, finish step (BACKGROUND on D:\do328_work\cab_b3m2\DO328JET_Exterior_cabB3.blend).
# Candidate = main 666b2fc1 (v1.99P) + b3_build.py r1: + HATCH_TypeIII_L_InnerPanel (EXT_Doors, child of the hatch), CAB_ExitTrimL moved to
# EXT_Doors under the hatch, CAB_ExitPlacard_L moved inboard, exit-zone panels appended to CAB_SidewallPanels_L; frozen objects untouched.
# the author 2026-11-20 "You can deploy".  Checks the build log + markers, image paths back, 'cabb3' marker, COMPRESSED + <NEW>.json for the swap.
#   blender -b <cabB3.blend> --python cab_b3_finish.py -- <MAIN> <NEW> <BASE> <build log> <main_image_paths.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RW, IMP = a[:5]
OBJ = ['HATCH_TypeIII_L_InnerPanel', 'CAB_ExitTrimL', 'CAB_ExitPlacard_L', 'CAB_SidewallPanels_L']
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rw = json.load(open(RW))
    if os.path.normcase(rw.get('main', '')) != os.path.normcase(MAIN): raise RuntimeError('built from %s' % rw.get('main'))
    ip = rw.get('inner_panel', {}); sw = rw.get('sidewall_L', {})
    if ip.get('faces') != 2374 or sw.get('faces_added') != 1545 or sw.get('faces_before') != 5913: raise RuntimeError('build log %s / %s' % (ip, sw))
    O_ = bpy.data.objects
    if O_['HATCH_TypeIII_L_InnerPanel'].parent != O_['HATCH_TypeIII_L'] or O_['CAB_ExitTrimL'].parent != O_['HATCH_TypeIII_L']: raise RuntimeError('parents')
    for n in ('HATCH_TypeIII_L', 'HATCH_TypeIII_L_Trim', 'GLASS_TypeIII_L'):
        if O_[n].get('ext5_freeze') != 'R2': raise RuntimeError('freeze tag missing on ' + n)
    for n in OBJ:
        o = bpy.data.objects[n]
        if not str(o.get('b3', '')).startswith('cab_b3'): raise RuntimeError('no b3 marker on ' + n)
        o['cabb3'] = 'cabin B3 r1 2026-11-20 (LH overwing exit cabin panel + exit-zone sidewall panels; the author "You can deploy")'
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
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('CABB3_FINISH', R.get('ok'))
