# DO328JET v1.18 main-file candidate (BACKGROUND on the cpm5 r2 review copy, tools\ck\cpm5\_cpm5_build.py on main fb9e9521): checks the
# build result (clean, every clash check empty, built from the current main file, the open file = the blend it wrote), restores the image
# paths under the model folder to '//' (the D: save made them absolute), saves the candidate COMPRESSED with relative_remap off and writes
# <NEW>.json for the swap step (base_md5, new_md5, ok).  As tools\ck\v117\_v117_finish.py.
# the author 2026-10-25 (deploy OK): "That curtain can be removed the placement will need much more work" -> CAB_EntranceCurtain (curtain + its track)
# is deleted here with its mesh and the M_CurtainBronze material.
#   blender -b <cpm5_tmp.blend> --python _v118_finish.py -- <MAIN> <NEW> <cpm5_build_result.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, RB = a[0], a[1], a[2]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'src': bpy.data.filepath}
try:
    jb = json.load(open(RB))
    if not jb.get('ok') or jb.get('err'): raise RuntimeError('the cpm5 build was not clean')
    ck = jb.get('checks', {})
    for k in ('exit_box_clash', 'door_placard_sweep', 'exitR_clash', 'curtain_clash'):
        if k not in ck or ck[k]: raise RuntimeError('cpm5 check %s: %s' % (k, ck.get(k, 'missing')))
    want = ['CAB_ExitSignFA', 'CAB_FCD_DoorPlacard', 'CAB_BulkheadPlacardsR', 'CAB_ExitTrimR', 'HATCH_TypeIII_R_CoverText', 'CAB_MainDoorPlacards']
    miss = [n for n in want if n not in bpy.data.objects]
    if miss: raise RuntimeError('cpm5 objects missing: %s' % miss)
    m_main = md5(MAIN); m_src = md5(bpy.data.filepath)
    if m_src != jb.get('out_md5'): raise RuntimeError('open file is not the blend the cpm5 build wrote')
    if jb.get('base_md5') != m_main: raise RuntimeError('cpm5 build did not start from the current main file (%s)' % m_main[:8])
    R['chain'] = {'main': m_main[:8], 'cpm5': m_src[:8]}
    R['cpm5_parents'] = {n: (bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None) for n in want}
    cu = bpy.data.objects.get('CAB_EntranceCurtain')
    if cu is None: raise RuntimeError('CAB_EntranceCurtain not in the cpm5 build')
    me = cu.data; mname = me.name; bpy.data.objects.remove(cu, do_unlink=True)
    if me.users == 0: bpy.data.meshes.remove(me)
    mc = bpy.data.materials.get('M_CurtainBronze')
    if mc is not None:
        mc.use_fake_user = False
        if mc.users == 0: bpy.data.materials.remove(mc)
    R['curtain_removed'] = {'object_left': 'CAB_EntranceCurtain' in bpy.data.objects, 'mesh_left': mname in bpy.data.meshes,
                            'material_left': 'M_CurtainBronze' in bpy.data.materials}
    if any(R['curtain_removed'].values()): raise RuntimeError('curtain not fully removed: %s' % R['curtain_removed'])
    MD = os.path.dirname(MAIN); n = 0
    for im in bpy.data.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep):
                im.filepath = '//' + ap[len(MD) + 1:]; n += 1
    R['paths_made_relative'] = n
    R['abs_paths_left'] = sorted(im.filepath for im in bpy.data.images if im.filepath and not im.filepath.startswith('//'))[:20]
    R['missing_images'] = sorted(im.name for im in bpy.data.images if im.source == 'FILE' and im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)))[:20]
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = m_main; R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V118_FINISH', R.get('ok'))
