# DO328JET v1.99DR follow-up: stair side-plate CAP UVs (BACKGROUND on the main, read only -> swap-ready copy + <NEW>.json for _v112_swap.py).
# The r4 trim caps at the top of each side plate (DOOR_MainStairs_L, M_StairWhite) copied UVs per vertex from both plate faces (inner and
# outer = two islands far apart), so each cap spans ~900-1100 px of the FUS map (paint kit: "unused" area; default map: white / grey / dark
# smear).  Fix: every loop of such a face gets ONE point = the UV centroid of its largest neighbouring M_StairWhite face that has a real
# island (> 0.5 px).  Nothing else changes (geometry, other faces, other objects).  the author 2026-11-24 (answer to the kit question): fix on
# our side, deploy only on his word.
#   blender -b <MAIN> --python capfix_build.py -- <NEW> <log.json>
import bpy, sys, os, json, hashlib, time, traceback
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; NEW, LOG = a[:2]
MAIN = bpy.data.filepath; TAG = 'stair cap UV fix 2026-11-24'
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'main': MAIN, 'problems': []}
try:
    R['base_md5'] = md5(MAIN)
    o = bpy.data.objects['DOOR_MainStairs_L']; me = o.data; ul = me.uv_layers['UV_TEX']
    mats = [m.name if m else None for m in me.materials]; wi = mats.index('M_StairWhite')
    co0 = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co0)
    uv = np.empty(len(me.loops) * 2); ul.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); uv0 = uv.copy()
    N = 8192
    def ext(p): U = uv[p.loop_start:p.loop_start + p.loop_total] * N; return float(max(np.ptp(U[:, 0]), np.ptp(U[:, 1])))
    E = [ext(p) for p in me.polygons]
    bad = [p.index for p in me.polygons if p.material_index == wi and E[p.index] > 400]
    R['bad_faces'] = [{'i': i, 'ext_px': round(E[i]), 'area_cm2': round(me.polygons[i].area * 1e4, 1), 'nverts': me.polygons[i].loop_total} for i in bad]
    if len(bad) != 2: raise RuntimeError('expected the 2 cap faces, found %d' % len(bad))
    # edge -> faces
    ef = {}
    for p in me.polygons:
        for ek in p.edge_keys: ef.setdefault(ek, []).append(p.index)
    R['fix'] = []
    for i in bad:
        p = me.polygons[i]; nb = {f for ek in p.edge_keys for f in ef[ek] if f != i}
        cand = [f for f in nb if me.polygons[f].material_index == wi and 0.5 < E[f] <= 400]
        if not cand: raise RuntimeError('no island neighbour for face %d' % i)
        best = max(cand, key=lambda f: me.polygons[f].area); q = me.polygons[best]
        pt = uv[q.loop_start:q.loop_start + q.loop_total].mean(0)
        uv[p.loop_start:p.loop_start + p.loop_total] = pt
        R['fix'].append({'face': i, 'from_face': best, 'uv_px': [round(float(pt[0] * N), 1), round(float(pt[1] * N), 1)]})
    ul.data.foreach_set('uv', uv.ravel()); me.update()
    # checks: only the 2 faces' loops changed; geometry unchanged
    chg = np.nonzero(np.any(np.abs(uv - uv0) > 1e-9, axis=1))[0]
    lo = {l for i in bad for l in range(me.polygons[i].loop_start, me.polygons[i].loop_start + me.polygons[i].loop_total)}
    if set(chg.tolist()) - lo: R['problems'].append('other loops changed')
    co1 = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co1)
    if not np.array_equal(co0, co1): R['problems'].append('geometry changed')
    R['loops_changed'] = int(len(chg)); R['max_ext_after_px'] = round(max(ext(p) for p in me.polygons if p.material_index == wi))
    o['capfix'] = '%s: side-plate cap faces %r -> point UVs from their neighbouring plate faces' % (TAG, bad)
    if R['problems']: raise RuntimeError('checks failed')
    os.makedirs(os.path.dirname(NEW), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = md5(NEW)
    if md5(MAIN) != R['base_md5']: raise RuntimeError('main changed during the build')
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(LOG, 'w'), indent=1)
if R.get('ok'): json.dump({'ok': True, 'base_md5': R['base_md5'], 'new_md5': R['new_md5'], 'build': LOG}, open(NEW + '.json', 'w'), indent=1)
print('CAPFIX', R.get('ok'))
