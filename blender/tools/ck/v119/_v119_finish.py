# DO328JET v1.19 main-file candidate (BACKGROUND on the AOA-vane build: tools\ck\aoahl\_aoahl_build.py section 'aoa' only on main e3bf5fc8;
# the author 2026-10-25: "Deploy the animations and TCAS fix. For the exit hatch keep the placeholder for now"): checks the build result (clean,
# section aoa only, both vanes back on their modelled pose at frame 50, built from the current main file, the open file = the blend it wrote,
# the LH hatch action untouched), restores image paths under the model folder to '//', saves the candidate COMPRESSED with relative_remap
# off and writes <NEW>.json for the swap step.  As tools\ck\v118\_v118_finish.py.
#   blender -b <aoa_tmp.blend> --python _v119_finish.py -- <MAIN> <NEW> <aoa_build_result.json>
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
    if not jb.get('ok') or jb.get('err'): raise RuntimeError('the AOA build was not clean')
    if jb.get('sections') != ['aoa']: raise RuntimeError('build sections %s (want aoa only)' % jb.get('sections'))
    ck = jb['checks']['aoa']
    for n in ('PROBE_AOA_L', 'PROBE_AOA_R'):
        if ck[n]['frame50_vs_model'] > 1e-5 or ck[n]['zyx_matrix_change'] > 1e-5: raise RuntimeError('%s pose changed: %s' % (n, ck[n]))
    m_main = md5(MAIN); m_src = md5(bpy.data.filepath)
    if m_src != jb.get('out_md5'): raise RuntimeError('open file is not the blend the AOA build wrote')
    if jb.get('base_md5') != m_main: raise RuntimeError('AOA build did not start from the current main file (%s)' % m_main[:8])
    D = bpy.data
    R['aoa'] = {n: {'action': D.objects[n].animation_data.action.name, 'anim': D.objects[n].get('anim'), 'mode': D.objects[n].rotation_mode} for n in ('PROBE_AOA_L', 'PROBE_AOA_R')}
    h = D.objects['HATCH_TypeIII_L']
    R['hatch_l'] = {'pull': h.get('anim_pull'), 'tilt': h.get('anim_tilt_deg'), 'action': h.animation_data.action.name}
    if h.get('anim_pull') != 0.025 or h.get('anim_tilt_deg') != 2: raise RuntimeError('LH hatch motion changed: %s' % R['hatch_l'])
    s8 = D.objects['CAB_Seat_L08']; R['L08_y'] = round(s8.matrix_world.translation.y, 4)
    if abs(R['L08_y'] - 12.174) > 2e-3: raise RuntimeError('seat L08 moved')
    MD = os.path.dirname(MAIN); n = 0
    for im in D.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep):
                im.filepath = '//' + ap[len(MD) + 1:]; n += 1
    R['paths_made_relative'] = n
    R['missing_images'] = sorted(im.name for im in D.images if im.source == 'FILE' and im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)))[:20]
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = m_main; R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V119_FINISH', R.get('ok'))
