# DO328JET ground equipment (GPU + A/C cart) r2 main candidate, finish step (BACKGROUND on D:\do328_work\gse\DO328JET_Exterior_gse.blend).
# Candidate = main 1b0f68d7 (v1.99X) + gse_build.py r2: + EXT_GSE (GSE_GPU, GSE_GPU_Cable, GSE_ACU, GSE_ACU_Hose, 14 M_GSE_* materials) and
# BAY_LPAir_Cover msfs_group 'lp_cover' (freeze exception, the author 2026-11-21 "Deploy and you can change it").  Checks the build log + markers,
# image paths back to the main's strings, 'gse' marker, COMPRESSED + <NEW>.json for the swap.
#   blender -b <gse.blend> --python gse_finish.py -- <MAIN> <NEW> <BASE> <build log> <main_image_paths.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RW, IMP = a[:5]
OBJ = {'GSE_GPU': 'gse_gpu', 'GSE_GPU_Cable': 'gse_gpu', 'GSE_ACU': 'gse_acu', 'GSE_ACU_Hose': 'gse_acu'}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rw = json.load(open(RW))
    if os.path.normcase(rw.get('main', '')) != os.path.normcase(MAIN): raise RuntimeError('built from %s' % rw.get('main'))
    if any(rw.get('bbox_overlaps', {}).get(k) for k in ('GSE_GPU', 'GSE_ACU')): raise RuntimeError('overlaps %r' % rw['bbox_overlaps'])
    lc = rw.get('lp_cover', {})
    if lc.get('group') != 'lp_cover' or lc.get('faces') != 546 or lc.get('parent') is not None: raise RuntimeError('lp_cover log %r' % lc)
    O_ = bpy.data.objects; col = bpy.data.collections.get('EXT_GSE')
    if col is None or sorted(o.name for o in col.objects) != sorted(OBJ): raise RuntimeError('EXT_GSE %r' % (col and [o.name for o in col.objects]))
    if col.name not in bpy.data.collections['EXT'].children or col.name in bpy.context.scene.collection.children: raise RuntimeError('EXT_GSE must sit under EXT only')
    R['faces'] = {}
    for n, g in OBJ.items():
        o = O_[n]
        if o.get('msfs_group') != g or not str(o.get('gse', '')).startswith('gse r1'): raise RuntimeError('markers on ' + n)
        if [c.name for c in o.users_collection] != ['EXT_GSE'] or o.parent is not None: raise RuntimeError('collection / parent ' + n)
        if rw.get(n, {}).get('faces') != len(o.data.polygons): raise RuntimeError('faces ' + n)
        R['faces'][n] = len(o.data.polygons)
        o['gse_deploy'] = 'v1.99G 2026-11-21 (the author "Deploy and you can change it")'
    cv = O_['BAY_LPAir_Cover']
    if cv.get('msfs_group') != 'lp_cover' or cv.get('ext5_freeze') != 'R2' or len(cv.data.polygons) != 546: raise RuntimeError('cover %r' % dict(cv.items()))
    mats = sorted(m.name for m in bpy.data.materials if m.name.startswith('M_GSE_'))
    if len(mats) != 14: raise RuntimeError('materials %r' % mats)
    R['materials'] = mats
    want = json.load(open(IMP)); fixed = []; missing = []
    for im in bpy.data.images:
        if im.source != 'FILE' or not im.filepath: continue
        w = want.get(im.name)
        if w is None: missing.append('not in main: ' + im.name); continue
        if im.filepath != w: fixed.append((im.name, im.filepath, w)); im.filepath = w
        if not os.path.exists(os.path.normpath(bpy.path.abspath(w, start=os.path.dirname(MAIN)))): missing.append(w)
    extra = sorted(set(want) - {im.name for im in bpy.data.images})
    if extra: missing.append('images missing from the candidate: %r' % extra[:5])
    R['image_paths_restored'] = len(fixed); R['image_fix_sample'] = fixed[:4]; R['missing'] = missing[:20]
    os.makedirs(os.path.dirname(NEW), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW)
    if not R['base_md5'].startswith(BASE): raise RuntimeError('main changed since the build (%s)' % R['base_md5'][:8])
    R['ok'] = not missing
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('GSE_FINISH', R.get('ok'))
