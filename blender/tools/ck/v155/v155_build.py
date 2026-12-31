# DO328JET v1.55 main candidate (BACKGROUND on the main file; main itself is never saved here):
#   1. PFD bezel top-corner restore: CKPT_DU_PFD_L/R_Bezel vertices that tools/ck/cr/jn_clip.py pulled in (v0.81) go back to their
#      pre-clip object-local coords (DO328JET_Exterior_pre_cr.blend -> tools\ck\du_fix\pfd_pre_cr.json; 27 L / 25 R; same topology + UVs)
#   2. Yoke: CKPT_Column_L/R anim_keys [-10, 0, 10] -> [-20, -10, 0] (= the v1.54 .bin key patch, so the export keeps it)
# Saves a COPY (compressed, relative_remap off -> '//' image paths unchanged) + <NEW>.json for tools\ck\v112\_v112_swap.py.
#   blender -b <MAIN> --python v155_build.py -- <MAIN> <NEW> <pfd_pre_cr.json>
import bpy, sys, os, json, hashlib, time, traceback
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, PJ = a[0], a[1], a[2]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'src': bpy.data.filepath}
try:
    if os.path.normcase(bpy.data.filepath) != os.path.normcase(MAIN): raise RuntimeError('not opened on MAIN')
    R['base_md5'] = md5(MAIN)
    P = json.load(open(PJ)); EXPECT = {'L': 27, 'R': 25}; R['pfd'] = {}
    for s in 'LR':
        o = bpy.data.objects['CKPT_DU_PFD_%s_Bezel' % s]; me = o.data
        if me.users > 1: raise RuntimeError('PFD %s mesh shared' % s)
        n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        pre = np.array(P[s]['co'])
        if pre.shape != co.shape: raise RuntimeError('PFD %s topology changed' % s)
        idx = np.where(np.linalg.norm(co - pre, axis=1) > 1e-5)[0]
        if len(idx) != EXPECT[s]: raise RuntimeError('PFD %s: %d moved verts, expected %d' % (s, len(idx), EXPECT[s]))
        R['pfd'][s] = {'n': int(len(idx)), 'max_mm': round(float(np.linalg.norm(co[idx] - pre[idx], axis=1).max()) * 1000, 2)}
        co[idx] = pre[idx]; me.vertices.foreach_set('co', co.ravel()); me.update()
        o['pfd_top_restore'] = 'v1.55 2026-11-12: %d verts back to pre-clip (jn_clip undone; the author: deploy)' % len(idx)
        if 'jn_clip' in o.keys(): del o['jn_clip']
    R['yoke'] = {}
    for s in 'LR':
        o = bpy.data.objects['CKPT_Column_%s' % s]; old = list(o['anim_keys'])
        if [round(x, 3) for x in old] != [-10, 0, 10]: raise RuntimeError('Column %s anim_keys %s' % (s, old))
        o['anim_keys'] = [-20.0, -10.0, 0.0]; o['v155_yoke'] = 'v1.55: anim_keys -10/0/10 -> -20/-10/0 (= v1.54 bin patch)'
        R['yoke'][s] = [old, list(o['anim_keys'])]
    R['img_rel_before'] = sum(1 for im in bpy.data.images if im.filepath.startswith('//'))
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1); R['main_mb'] = round(os.path.getsize(MAIN) / 2**20, 1)
    R['main_md5_after'] = md5(MAIN); R['ok'] = R['main_md5_after'] == R['base_md5']; R['err'] = None if R['ok'] else 'main changed during the build'
    R['note'] = 'v1.55: PFD bezel top corners restored (jn_clip undone) + yoke anim_keys -20/-10/0'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V155_BUILD', R.get('ok'))
