# DO328JET v1.99GT main candidate (the author 2026-11-24: "Looks great deploy all"): BACKGROUND on the GSE UV review copy gse_uv_r2.blend
# (= main 94076bdb + gse_uv_build.py r2: UV_TEX on the 6 GSE objects + tex_set_uv tags + GSE_ASU_Hose tube winding reversed), plus the
# stair side-plate CAP UV fix (same logic as tools\dr\capfix_build.py, staged 2026-11-24, "deploy on his word") -> swap-ready copy +
# <NEW>.json (base_md5 = the MAIN's md5, as _v112_swap.py checks).  Nothing else changes; the main is only read (md5).
#   blender -b D:\do328_work\gse_tex\gse_uv_r2.blend --python gsetex_finish.py -- <MAIN> <NEW> <log.json>
import bpy, sys, os, json, hashlib, time, traceback
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, NEW, LOG = a[:3]
SRC = bpy.data.filepath; TAG = 'stair cap UV fix 2026-11-24 (v1.99GT)'
MAIN_MD5 = '94076bdb1866d0105845321c8083c3e0'; UVR2_MD5 = 'f813cca952d9540346e1dc5bd6c46f4b'
GSE = ['GSE_GPU', 'GSE_GPU_Cable', 'GSE_ACU', 'GSE_ACU_Hose', 'GSE_ASU', 'GSE_ASU_Hose']
CAP_EXPECT = {5120: (4717, (1018.9, 786.7)), 5121: (4758, (7109.3, 535.1))}      # capfix_build.py log (9e4a1f88 candidate)
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'src': SRC, 'problems': []}
try:
    R['main_md5'] = md5(MAIN); R['src_md5'] = md5(SRC)
    if R['main_md5'] != MAIN_MD5: raise RuntimeError('main is %s, not 94076bdb' % R['main_md5'][:8])
    if R['src_md5'] != UVR2_MD5: raise RuntimeError('review copy is %s, not f813cca9' % R['src_md5'][:8])
    J = json.load(open(SRC + '.json'))
    if not J.get('ok') or J.get('base_md5') != MAIN_MD5 or J.get('new_md5') != UVR2_MD5: raise RuntimeError('UV r2 build json does not chain to the main')
    # GSE objects: tagged, UV_TEX present (the only UV map), ASU hose reversed in the build
    for n in GSE:
        o = bpy.data.objects[n]; me = o.data
        if 'texture set GSE (' not in str(o.get('tex_set_uv', '')): R['problems'].append(n + ' not tagged')
        if [l.name for l in me.uv_layers] != ['UV_TEX']: R['problems'].append(n + ' uv layers %r' % [l.name for l in me.uv_layers])
    if not J['tube_winding']['GSE_ASU_Hose']['reversed']: R['problems'].append('ASU hose not reversed in the UV build')
    # stair cap fix (as capfix_build.py)
    o = bpy.data.objects['DOOR_MainStairs_L']; me = o.data; ul = me.uv_layers['UV_TEX']
    mats = [m.name if m else None for m in me.materials]; wi = mats.index('M_StairWhite')
    co0 = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co0)
    uv = np.empty(len(me.loops) * 2); ul.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); uv0 = uv.copy()
    N = 8192
    def ext(p): U = uv[p.loop_start:p.loop_start + p.loop_total] * N; return float(max(np.ptp(U[:, 0]), np.ptp(U[:, 1])))
    E = [ext(p) for p in me.polygons]
    bad = [p.index for p in me.polygons if p.material_index == wi and E[p.index] > 400]
    if sorted(bad) != sorted(CAP_EXPECT): raise RuntimeError('cap faces %r (expected %r)' % (bad, sorted(CAP_EXPECT)))
    ef = {}
    for p in me.polygons:
        for ek in p.edge_keys: ef.setdefault(ek, []).append(p.index)
    R['capfix'] = []
    for i in bad:
        p = me.polygons[i]; nb = {f for ek in p.edge_keys for f in ef[ek] if f != i}
        cand = [f for f in nb if me.polygons[f].material_index == wi and 0.5 < E[f] <= 400]
        best = max(cand, key=lambda f: me.polygons[f].area); q = me.polygons[best]
        pt = uv[q.loop_start:q.loop_start + q.loop_total].mean(0)
        ef_, (ex, ey) = CAP_EXPECT[i]
        if best != ef_ or abs(pt[0] * N - ex) > 0.1 or abs(pt[1] * N - ey) > 0.1: raise RuntimeError('cap face %d: from %d uv %r differs from the staged fix' % (i, best, (pt * N).tolist()))
        uv[p.loop_start:p.loop_start + p.loop_total] = pt
        R['capfix'].append({'face': i, 'from_face': best, 'uv_px': [round(float(pt[0] * N), 1), round(float(pt[1] * N), 1)]})
    ul.data.foreach_set('uv', uv.ravel()); me.update()
    chg = np.nonzero(np.any(np.abs(uv - uv0) > 1e-9, axis=1))[0]
    lo = {l for i in bad for l in range(me.polygons[i].loop_start, me.polygons[i].loop_start + me.polygons[i].loop_total)}
    if set(chg.tolist()) - lo: R['problems'].append('other stair loops changed')
    co1 = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co1)
    if not np.array_equal(co0, co1): R['problems'].append('stair geometry changed')
    R['cap_loops_changed'] = int(len(chg))
    if R['cap_loops_changed'] != 88: R['problems'].append('cap loops %d (staged fix: 88)' % R['cap_loops_changed'])
    o['capfix'] = '%s: side-plate cap faces %r -> point UVs from their neighbouring plate faces' % (TAG, bad)
    for x in bpy.data.objects:
        if x.mode != 'OBJECT': R['problems'].append('%s in %s mode' % (x.name, x.mode))
    R['frame_current'] = bpy.context.scene.frame_current
    if R['frame_current'] != 0: R['problems'].append('frame %d (main: 0)' % R['frame_current'])
    if R['problems']: raise RuntimeError('checks failed')
    os.makedirs(os.path.dirname(NEW), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = md5(NEW)
    if md5(MAIN) != MAIN_MD5: raise RuntimeError('main changed during the build')
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(LOG, 'w'), indent=1)
if R.get('ok'): json.dump({'ok': True, 'base_md5': MAIN_MD5, 'new_md5': R['new_md5'], 'build': LOG, 'chain': ['gse_uv_r2 f813cca9', 'gsetex_finish capfix']}, open(NEW + '.json', 'w'), indent=1)
print('GSETEX_FINISH', R.get('ok'))
