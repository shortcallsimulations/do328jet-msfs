# DO328JET main door / airstairs r7 main candidate, finish step (BACKGROUND on D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r7.blend).
# Chain: main f56a69ae -> doorrig_build.py r4 (stairs carrier, door motion, open riser, soffit, stubs) -> r7_build.py (fixed pin inside the
# floor edge, open stairs 12 cm in, hinge fins + slots in the frame lip / cabin floor, oval step lights, aft gas strut, crank).
# the author 2026-11-23: "You can deploy and I'll let you know if it needs changing in sim".
# Checks both build logs (ok, sources, md5s), the r7 markers / face counts / actions, no leftover cutters; image paths back to the main's
# strings; 'doorrig_deploy' marker; saves COMPRESSED + <NEW>.json for _v112_swap.py.
#   blender -b <r7.blend> --python r7_finish.py -- <MAIN> <NEW> <BASE> <r7 build log> <r4 build log> <r4.blend> <main_image_paths.json>
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, BASE, RW, R4W, R4B, IMP = a[:7]
MARK = 'doorrig r7 2026-11-23 (the author "You can deploy")'
EXP_FACES = {'CAB_Floor': 2249, 'DOOR_MainRails_L': 1067, 'DOOR_MainStairs_L': 5146, 'DOOR_MainStepLights_L': 296, 'DOOR_MainStructure_L': 8010,
             'DOOR_MainStrutBody_L': 132, 'DOOR_MainStrutRod_L': 108, 'FUS_DoorFrameMain_L': 5253}
EXP_PROPS = {'DOOR_MainStairs_L': ['r7_hinge'], 'DOOR_MainStrutBody_L': ['r7'], 'DOOR_MainStrutRod_L': ['r7'], 'FUS_DoorFrameMain_L': ['r7_slot', 'r7_bracket'],
             'CAB_Floor': ['r7_slot'], 'DOOR_MainStructure_L': ['r7_crank']}
EXP_ACT = {'DOOR_Main_L': 'door_main_DOOR_Main_L', 'DOOR_MainStairs_L': 'door_main_DOOR_MainStairs_L', 'DOOR_MainRails_L': 'door_main_DOOR_MainRails_L',
           'DOOR_MainStrutBody_L': 'door_main_DOOR_MainStrutBody_L', 'DOOR_MainStrutRod_L': 'door_main_DOOR_MainStrutRod_L'}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'review': bpy.data.filepath}
try:
    r4 = json.load(open(R4W)); rw = json.load(open(RW))
    if os.path.normcase(r4.get('src', '')) != os.path.normcase(MAIN) or not r4.get('src_md5', '').startswith(BASE) or not r4.get('ok') or r4.get('problems'):
        raise RuntimeError('r4 log: src %s %s ok %s %r' % (r4.get('src'), r4.get('src_md5', '')[:8], r4.get('ok'), r4.get('problems')))
    if os.path.normcase(r4.get('out', '')) != os.path.normcase(R4B) or os.path.normcase(rw.get('src', '')) != os.path.normcase(R4B):
        raise RuntimeError('chain: r4 out %s / r7 src %s' % (r4.get('out'), rw.get('src')))
    R['r4_md5'] = md5(R4B)
    if R['r4_md5'] != rw.get('src_md5') or not rw.get('src_unchanged'): raise RuntimeError('r4 candidate changed since the r7 build (%s)' % R['r4_md5'][:8])
    if not rw.get('ok') or rw.get('problems') or rw.get('clash_new') or rw.get('poses_changed') or not rw.get('other_meshes_unchanged'):
        raise RuntimeError('r7 log not clean')
    if os.path.normcase(rw.get('out', '')) != os.path.normcase(bpy.data.filepath): raise RuntimeError('r7 log is for %s' % rw.get('out'))
    O_ = bpy.data.objects; R['faces'] = {}
    for n, nf in EXP_FACES.items():
        o = O_.get(n)
        if o is None: raise RuntimeError('missing ' + n)
        R['faces'][n] = len(o.data.polygons)
        if len(o.data.polygons) != nf or rw['counts'][n][1] != nf: raise RuntimeError('faces %s %d' % (n, len(o.data.polygons)))
    for n, ks in EXP_PROPS.items():
        for k in ks:
            if 'door r7 2026-11-23' not in str(O_[n].get(k, '')): raise RuntimeError('marker %s on %s' % (k, n))
    for n, an in EXP_ACT.items():
        ad = O_[n].animation_data
        if ad is None or ad.action is None or ad.action.name != an: raise RuntimeError('action on %s: %s' % (n, ad.action.name if ad and ad.action else None))
    for n in ('DOOR_MainStrutBody_L', 'DOOR_MainStrutRod_L'):
        o = O_[n]
        if [c.name for c in o.users_collection] != ['EXT_Doors'] or o.parent is not None or o.hide_render: raise RuntimeError('collection / parent ' + n)
    if O_['DOOR_MainStairs_L'].parent is not None: raise RuntimeError('stairs carrier has a parent')
    if [c.name for c in O_['CAB_Floor'].users_collection] != ['INT_Cabin']: raise RuntimeError('CAB_Floor collection')
    left = [o.name for o in O_ if o.name.startswith(('R7_CUT', 'R6_CUT', 'R5_CUT', 'CUTC_HingeSlot', 'TMP_', 'tmp'))]
    left += [m.name for m in bpy.data.meshes if m.users == 0 and m.name.startswith(('R7_', 'CUTC_'))]
    if left: raise RuntimeError('leftovers %r' % left[:10])
    R['fake_user_actions'] = sorted(x.name for x in bpy.data.actions if x.use_fake_user)
    R['actions_no_users'] = sorted(x.name for x in bpy.data.actions if x.users == 0)
    for n in ('DOOR_Main_L', 'DOOR_MainStairs_L', 'DOOR_MainStrutBody_L', 'DOOR_MainStrutRod_L', 'FUS_DoorFrameMain_L', 'CAB_Floor', 'DOOR_MainStructure_L'):
        O_[n]['doorrig_deploy'] = MARK
    bpy.context.scene.frame_set(0)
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
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('R7_FINISH', R.get('ok'))
