# DO328JET v1.78 finalize (background on the approved review copy cabdec_r7_cargo.blend bada78c2; the author 2026-11-16 "I think that looks much
# better deploy").  The only change: M_CabDecal gets tex_base / tex_orm (the 4K CAB_DECALS atlas) so msfs_export.tex_wire exports it textured
# on every object (and tex_keep keeps it inside the CAB_CARGO set on BAG_Walls).  Writes <out>.json for tools\ck\v112\_v112_swap.py
# (ok, base_md5 = the main the chain started from, new_md5).
#   blender -b <review.blend> --python v178_finalize.py -- <main.blend> <out.blend>
import bpy, sys, json, hashlib, time, traceback, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[0], a[1]
D = bpy.data; R = {'t0': time.strftime('%Y-%m-%d %H:%M:%S'), 'src': D.filepath, 'problems': []}
SRC_MD5 = 'bada78c262e06b13870c279a0e4dd5e1'
CHAIN = [('main', 'C:\\dev\\do328jet_model\\DO328JET_Exterior.blend', '8e99b8c2'), ('entr_fix A3', 'D:\\do328_work\\cabdec\\entr_A3.blend', 'ae6da4b1a2d9b5f87f5a4271b2f2cd69'),
         ('cabdec_build r7', 'D:\\do328_work\\cabdec\\cabdec_r7.blend', '8f3d55aea59f80c79b526d20c2f070a2'), ('cargo_build r5', 'D:\\do328_work\\cabdec\\cabdec_r7_cargo.blend', SRC_MD5)]
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp():
    out = {}
    for o in D.objects:
        e = [o.type, tuple(round(x, 5) for r in o.matrix_world for x in r), tuple(s.material.name if s.material else '' for s in o.material_slots), tuple(sorted(o.keys()))]
        if o.type == 'MESH':
            co = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); e += [len(o.data.vertices), hashlib.md5(np.round(co, 5).tobytes()).hexdigest()]
        out[o.name] = tuple(e)
    return out
try:
    R['src_md5'] = md5f(D.filepath)
    if R['src_md5'] != SRC_MD5: raise RuntimeError('source is not the approved review copy: ' + R['src_md5'])
    R['base_md5'] = md5f(MAINF)
    if not R['base_md5'].startswith('8e99b8c2'): raise RuntimeError('main is not 8e99b8c2: ' + R['base_md5'])
    R['chain'] = CHAIN
    def pv(v): return v.to_list() if hasattr(v, 'to_list') else (v.to_dict() if hasattr(v, 'to_dict') else v)
    def mprops(): return {x.name: {k: pv(v) for k, v in x.items()} for x in D.materials if x.name != 'M_CabDecal'}
    F0 = fp(); M0 = mprops()
    m = D.materials['M_CabDecal']
    m['tex_base'] = 'DO328_CAB_DECALS_ALBD.PNG'; m['tex_orm'] = 'DO328_CAB_DECALS_COMP.PNG'
    m['cab_decal'] = 'CAB_DECALS 4K atlas (cabdec_build.py r7, Painter CAB_DECALS.spp); exports textured through tex_base / tex_orm (msfs_export tex_wire), v1.78'
    R['m_cabdec'] = {k: str(v) for k, v in m.items()}; R['m_cabdec_users'] = m.users
    F1 = fp(); M1 = mprops(); R['objects_same'] = F1 == F0; R['other_mats_same'] = M1 == M0; R['untouched_same'] = R['objects_same'] and R['other_mats_same']
    if not R['objects_same']: R['obj_diff'] = sorted(k for k in set(F0) | set(F1) if F0.get(k) != F1.get(k))[:10]
    if not R['other_mats_same']: R['mat_diff'] = sorted(k for k in set(M0) | set(M1) if M0.get(k) != M1.get(k))[:10]
    if not R['untouched_same']: R['problems'].append('something other than the M_CabDecal props changed')
    if R['problems']: raise RuntimeError(str(R['problems']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('V178_FINALIZE_DONE', R.get('ok'), R.get('new_md5'))
