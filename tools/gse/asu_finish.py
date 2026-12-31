# DO328JET v1.99GH (HP air-start cart) main candidate, finish step (BACKGROUND on D:\do328_work\asu\DO328JET_Exterior_asu.blend).
# Candidate = main dff5e8fc + asu_build.py r1b: + GSE_ASU / GSE_ASU_Hose (EXT_GSE, gse_asu), FUS_HpAirDoor (EXT_Bays, anim door_ext_air),
# FUS_HpAirRecess (EXT_Bays, hpair_recess).  the author 2026-11-21 "Deploy".  Checks the build log + markers, image paths back to the main's
# strings, 'gse_deploy' marker, COMPRESSED + <NEW>.json for _v112_swap.py.
#   blender -b <asu.blend> --python asu_finish.py -- <MAIN> <NEW> <BASE> <build log> <main_image_paths.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RW, IMP = a[:5]
OBJ = {'GSE_ASU': ('EXT_GSE', 'gse_asu'), 'GSE_ASU_Hose': ('EXT_GSE', 'gse_asu'), 'FUS_HpAirDoor': ('EXT_Bays', None), 'FUS_HpAirRecess': ('EXT_Bays', 'hpair_recess')}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    rw = json.load(open(RW))
    if os.path.normcase(rw.get('main', '')) != os.path.normcase(MAIN): raise RuntimeError('built from %s' % rw.get('main'))
    if rw.get('cart_bbox_overlaps'): raise RuntimeError('cart overlaps %r' % rw['cart_bbox_overlaps'])
    if rw.get('door_hit_mats') != ['M_Blockout'] or rw.get('door_uv_face_extent_px_max', 999) > 40: raise RuntimeError('door UV / hits %r' % rw)
    if rw.get('door_outer_inward_faces') != 0 or not rw['door'].get('bvh_normal_outward'): raise RuntimeError('door normals')
    bad_near = {k: v for k, v in rw.get('hose_near_lt_15cm', {}).items() if not k.startswith('GSE_')}
    if bad_near: raise RuntimeError('hose near aircraft parts %r' % bad_near)
    O_ = bpy.data.objects; R['faces'] = {}
    for n, (cn, g) in OBJ.items():
        o = O_.get(n)
        if o is None: raise RuntimeError('missing ' + n)
        if [c.name for c in o.users_collection] != [cn] or o.parent is not None: raise RuntimeError('collection / parent ' + n)
        if o.get('msfs_group') != g or o.get('tag') != 'asu r1 2026-11-21': raise RuntimeError('markers on ' + n)
        if rw.get('faces', {}).get(n) != len(o.data.polygons): raise RuntimeError('faces ' + n)
        R['faces'][n] = len(o.data.polygons)
        o['gse_deploy'] = 'v1.99GH 2026-11-21 (the author "Deploy")'
    d = O_['FUS_HpAirDoor']
    act = d.animation_data.action if d.animation_data else None
    if act is None or act.name != 'door_ext_air_FUS_HpAirDoor' or d.get('anim') != 'door_ext_air' or list(d.get('tex_slots', [])) != ['M_Blockout']:
        raise RuntimeError('door anim / tex_slots')
    bpy.context.scene.frame_set(0)
    col = bpy.data.collections['EXT_GSE']
    if sorted(o.name for o in col.objects) != sorted(['GSE_GPU', 'GSE_GPU_Cable', 'GSE_ACU', 'GSE_ACU_Hose', 'GSE_ASU', 'GSE_ASU_Hose']):
        raise RuntimeError('EXT_GSE %r' % [o.name for o in col.objects])
    if 'GSE_GPU_CableAC' in O_ or 'FUS_AcPwrDoor' in O_: raise RuntimeError('parked AC plug parts must not be in this candidate')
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
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('ASU_FINISH', R.get('ok'))
