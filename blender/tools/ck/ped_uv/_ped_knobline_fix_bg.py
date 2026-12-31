# DO328JET v0.93 fix (2026-10-22): the PED texture apply put the knob index lines (M_PedKnobLine = integrally lit, exported MI_M_PedKnobLine,
# they glow with the PED circuit) on M_PED_TX -> they would go dark at night.  This background build gives those faces their own lit
# material back: per part the M_PED_TX faces (index order) correspond 1:1 to the reviewed TEX faces of its layout master in
# tools/ck/ped_uv/_ped_uv_dump.json (same topology - checked by the apply); the ones that were M_PedKnobLine get M_PedKnobLine again
# (UV_TEX unchanged).  blender -b <main.blend> --python _ped_knobline_fix_bg.py -- <new.blend>   -> new + <new>.json
import bpy, sys, os, json, hashlib, traceback
NEW = sys.argv[sys.argv.index('--') + 1:][0]
T = r"C:\dev\do328jet\blender\tools\ck\ped_uv"; D = bpy.data; R = {'fixed_faces': 0, 'parts': 0, 'bad': []}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
try:
    R['base_md5'] = md5(D.filepath)
    DUMP = json.load(open(os.path.join(T, '_ped_uv_dump.json'))); UVS = json.load(open(os.path.join(T, '_ped_uv_uvs.json')))
    kl = D.materials['M_PedKnobLine']; R['knobline'] = {'diffuse': list(kl.diffuse_color), 'props': {k: str(kl[k]) for k in kl.keys()}}
    plan = {}
    for n, e in UVS.items():
        o = D.objects[n]; me = o.data; names = [s.material.name if s.material else '' for s in o.material_slots]
        if 'M_PED_TX' not in names: R['bad'].append((n, 'no M_PED_TX')); continue
        k = names.index('M_PED_TX'); tx = [p.index for p in me.polygons if p.material_index == k]; dm = [f[-1] for f in DUMP[e['master']]]
        if len(tx) != len(dm): R['bad'].append((n, 'count %d vs %d' % (len(tx), len(dm)))); continue
        sel = [pi for pi, mn in zip(tx, dm) if mn == 'M_PedKnobLine']
        if sel: plan[n] = sel
    if R['bad']: raise RuntimeError('pre-check failed: %s' % R['bad'][:10])
    for n, sel in plan.items():
        o = D.objects[n]; me = o.data
        if me.users > 1: raise RuntimeError('shared mesh ' + n)
        names = [s.material.name if s.material else '' for s in o.material_slots]
        if 'M_PedKnobLine' not in names: me.materials.append(kl); names.append('M_PedKnobLine')
        j = names.index('M_PedKnobLine')
        for pi in sel: me.polygons[pi].material_index = j
        R['fixed_faces'] += len(sel); R['parts'] += 1
    D.objects['CKPT_PED_CDU']['ped_knobline_fix'] = 1
    if os.path.normcase(os.path.dirname(NEW)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=NEW); R['new_md5'] = md5(NEW); R['ok'] = R['fixed_faces'] > 0
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('KNOBLINE_FIX_DONE', R.get('ok'), R.get('err', '')[-300:])
