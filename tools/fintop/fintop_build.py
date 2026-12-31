# DO328JET fin top (photo audit squawk 1, the author 2026-11-24: "You can start 1 2 and 3 now"): the fin cap + rudder top stand ~0.14 m too tall
# (side D-BADA -0.142 m (29 pts, IQR 0), side OE-LJR -0.151 m, front -0.07..-0.11 m; ours 0.586 m above the HT top, photos ~0.45 m).
# Everything above the HT top (z > ZB = HT top 7.215) is shortened by DZ = 0.14 m at the top, linearly from 0 at ZB, and each point also
# moves forward along its own sweep line so the planform keeps its straight lines: the fin LE line, the rudder hinge line (the rudder's
# rotation axis - kept exactly, so the rudder / horn still turn about it) and the rudder TE line; between those lines the sweep is
# interpolated by chordwise position.  The red beacon moves rigidly with its base point.  HT, elevators, fin below the HT, dorsal: untouched.
# Frozen parts (EMP_Rudder 'R2'): the author asked for this fix.  UVs unchanged (the texture above the HT is compressed ~24 % vertically).
# Background, saves a review copy + .json; main never saved.   blender -b <main> --python fintop_build.py -- <main> <out.blend> [DZ]
import bpy, sys, os, json, hashlib, time, traceback, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[:2]; DZ = float(a[2]) if len(a) > 2 else 0.14
D = bpy.data; R_ = {'t0': time.strftime('%H:%M:%S'), 'problems': [], 'objects': {}, 'DZ': DZ}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(m.name if m else '' for m in me.materials))
def wverts(o):
    me = o.data; co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); return co @ M[:3, :3].T + M[:3, 3]
def setw(o, W):
    M = np.array(o.matrix_world); Mi = np.linalg.inv(M); L = W @ Mi[:3, :3].T + Mi[:3, 3]
    o.data.vertices.foreach_set('co', L.astype(np.float32).ravel()); o.data.update()
try:
    R_['base_md5'] = md5f(MAINF); R_['src_md5'] = md5f(D.filepath)
    if R_['base_md5'] != R_['src_md5']: R_['problems'].append('source is not the main')
    bpy.context.scene.frame_set(0)
    MAP = ['EMP_Fin', 'EMP_Rudder', 'EMP_HornHeater_Rudder', 'EMP_StaticWicks_Rudder', 'CUTE_Rudder', 'CUTEG_Rudder', 'CUTE_RudderSweep']
    RIGID = ['LIGHT_BeaconTop']
    FP0 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in MAP + RIGID}
    fin, rud = D.objects['EMP_Fin'], D.objects['EMP_Rudder']
    ZB = float(wverts(D.objects['EMP_HT'])[:, 2].max())
    Wf, Wr = wverts(fin), wverts(rud)
    ZT = float(max(Wf[:, 2].max(), Wr[:, 2].max(), wverts(D.objects['EMP_HornHeater_Rudder'])[:, 2].max()))
    # lines (y as a function of z) above the HT: LE = fin min y per band, TE = rudder max y per band, hinge = the rudder's local Z axis
    def band_fit(W, fn, z0, z1, step=0.05):
        zs, ys = [], []
        for zc in np.arange(z0, z1 + 1e-9, step):
            m = np.abs(W[:, 2] - zc) < step / 2
            if m.sum() > 3: zs.append(zc); ys.append(fn(W[m, 1]))
        k, c = np.polyfit(zs, ys, 1); res = np.array(ys) - (k * np.array(zs) + c)
        return float(k), float(c), float(np.abs(res).max())
    kL, cL, rL = band_fit(Wf, np.min, ZB + 0.08, ZT - 0.15)
    kT, cT, rT = band_fit(Wr, np.max, ZB + 0.08, ZT - 0.08)
    Mr = np.array(rud.matrix_world); ax = Mr[:3, 2] / np.linalg.norm(Mr[:3, 2]); org = Mr[:3, 3]
    kH = float(ax[1] / ax[2]); cH = float(org[1] - kH * org[2])
    R_['lines'] = {'ZB_HT_top': ZB, 'ZT': ZT, 'LE': [kL, cL, rL], 'hinge': [kH, cH], 'TE': [kT, cT, rT]}
    def mapw(W):
        W = W.copy(); z = W[:, 2]; m = z > ZB + 1e-6
        if not m.any(): return W, 0
        dz = DZ * (z[m] - ZB) / (ZT - ZB)
        y = W[m, 1]; yL = kL * z[m] + cL; yH = kH * z[m] + cH; yT = kT * z[m] + cT
        fa = np.clip((y - yL) / np.maximum(yH - yL, 1e-6), 0, 1); fb = np.clip((y - yH) / np.maximum(yT - yH, 1e-6), 0, 1)
        k = np.where(y <= yH, kL * (1 - fa) + kH * fa, kH * (1 - fb) + kT * fb)
        W[m, 2] = z[m] - dz; W[m, 1] = y - k * dz
        return W, int(m.sum())
    for nm in MAP:
        o = D.objects.get(nm)
        if o is None: R_['problems'].append('missing ' + nm); continue
        if o.data.users != 1: R_['problems'].append(nm + ' mesh shared'); continue
        W0 = wverts(o); W1, n = mapw(W0); setw(o, W1)
        R_['objects'][nm] = {'moved_verts': n, 'top_before': round(float(W0[:, 2].max()), 4), 'top_after': round(float(W1[:, 2].max()), 4),
                             'max_shift': round(float(np.linalg.norm(W1 - W0, axis=1).max()), 4)}
    # hinge check: rudder vertices on the axis line stay on it
    Wr1 = wverts(rud); d = Wr1 - org; dist = np.linalg.norm(d - np.outer(d @ ax, ax), axis=1)
    Wr0d = Wr - org; dist0 = np.linalg.norm(Wr0d - np.outer(Wr0d @ ax, ax), axis=1)
    on = dist0 < 0.004; R_['hinge_check'] = {'verts_on_axis': int(on.sum()), 'max_dist_after': round(float(dist[on].max()), 5) if on.any() else None}
    for nm in RIGID:
        o = D.objects[nm]; W0 = wverts(o); base = np.array([[W0[:, 0].mean(), W0[:, 1].mean(), W0[:, 2].min()]])
        b1, _ = mapw(base); dv = b1[0] - base[0]
        if o.parent is None:
            o.matrix_world.translation = Vector(o.matrix_world.translation) + Vector(dv.tolist())
        else:
            setw(o, W0 + dv)
        R_['objects'][nm] = {'rigid_shift_m': [round(float(x), 4) for x in dv], 'base_before': [round(float(x), 4) for x in base[0]]}
        R_['beacon_shift'] = [round(float(x), 4) for x in dv]
    bpy.context.view_layer.update()
    FP1 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in MAP + RIGID}
    R_['others_changed'] = [n for n in FP0 if FP0[n] != FP1.get(n)]
    if R_['others_changed']: R_['problems'].append('other objects changed: %d' % len(R_['others_changed']))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=False)
    R_['out'] = OUT; R_['out_md5'] = md5f(OUT)
except Exception:
    R_['problems'].append(traceback.format_exc())
R_['t1'] = time.strftime('%H:%M:%S')
json.dump(R_, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1, default=str)
