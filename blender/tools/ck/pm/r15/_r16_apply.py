# r16 (2026-10-23, the author: "Yes please it should be full width"): full-width finger scoop forward of the LDG EMG grip.
#   blender -b <main.blend> --factory-startup --python _r16_apply.py -- apply_bg <new.blend> <r16_guard.json>
# On the v1.03 main (r15 item 9): the grip moves aft in its pocket (rest 123.0 -> 112.5 deg about the pivot axis, same lever mesh, same
# clip: lift 19.5 mm then 21.7 deg aft), the pocket grows forward / aft (116-130 -> 105.5-130 deg) so a 20 mm full-width finger scoop
# opens in front of the grip; the scoop floor ramps up toward the blank panel edge (0.0905 -> 0.0985 m from the pivot axis).
import bpy, bmesh, sys, os, json, time, traceback, hashlib, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTP, GUARD = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene
R = {'mode': MODE, 'warn': [], 't0': time.strftime('%H:%M:%S')}
L = dict(AS=112.5, RS=0.0995, HX=0.034, HY=0.010, HZ=0.005, LIFT=0.0195, PULL=21.7, A0=105.5, A1=130.0, RF=0.0905, RT=0.118, PX=0.038,
         RAMP0=120.5, RFWD=0.0985)
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def md5_mesh(me):
    h = hashlib.md5()
    for v in me.vertices: h.update(('%.6f,%.6f,%.6f;' % tuple(v.co)).encode())
    return h.hexdigest()
G = json.load(open(GUARD))
def guard(n):
    o = D.objects[n]
    if o.data.users > 1: raise RuntimeError(n + ': shared mesh')
    if md5_mesh(o.data) != G[n]: raise RuntimeError(n + ': mesh changed since the guard dump')
    return o
def rfloor(a):
    if a <= L['RAMP0']: return L['RF']
    t = min(1.0, (a - L['RAMP0']) / (L['A1'] - L['RAMP0'])); t = t * t * (3 - 2 * t)
    return L['RF'] + (L['RFWD'] - L['RF']) * t
try:
    sc.frame_set(0); R['base_md5'] = md5f(D.filepath)
    o = guard('CKPT_PED_LDGEMG'); lo = guard('CKPT_PED_LDGEMG_Pocket')
    tg = {n: guard(n) for n in ('CKPT_PED_TQHump', 'CKPT_Pedestal', 'CKPT_PED_SlotSurrounds')}
    if o.rotation_mode != 'XYZ' or abs(o.rotation_euler.y) > 1e-6 or abs(abs(o.rotation_euler.z) - math.pi) > 1e-4 or o.parent: raise RuntimeError('LDGEMG frame')
    O = o.matrix_world.translation.copy()
    rx_old = o.rotation_euler.x
    rx = math.atan2(math.cos(math.radians(L['AS'])), math.sin(math.radians(L['AS'])))
    o.rotation_euler = (rx, 0.0, math.pi)
    o['anim_pts'] = [0.0, 0.0, 0.0, 35.0, 0.0, L['LIFT'], 100.0, L['PULL'], L['LIFT']]
    o['positions'] = 'stowed %.1f flush in its pocket (r16, finger scoop in front) / lifted %.1f mm (f35) / pulled %.1f deg' % (math.degrees(rx), L['LIFT'] * 1000, math.degrees(rx) + L['PULL'])
    o['clip_keys'] = 'f0 %.1f deg / f35 %.1f deg +%.1f mm / f100 %.1f deg +%.1f mm' % (math.degrees(rx), math.degrees(rx), L['LIFT'] * 1000, math.degrees(rx) + L['PULL'], L['LIFT'] * 1000)
    o['rest'] = '%.1f deg' % math.degrees(rx)
    o['detail'] = ('Landing gear emergency extension handle (LDG EMG), r15 item 9 + r16 (the author: "the handle sits in a recess so it\'s flush with the '
                   'pedestal", "it should be full width"): black T-grip 68 x 20 mm with red LDG / EMG lettering and slanted red stripes on top, stowed '
                   'flush in a dark pocket with a 20 mm full-width finger scoop in front of it; pull = lift 19.5 mm out of the pocket, then aft 21.7 deg')
    o['pm_r16'] = 'r16_ldg_scoop'
    bpy.context.view_layer.update()
    def P(x, r, a):
        a = math.radians(a); return Vector((x, O.y + r * math.cos(a), O.z + r * math.sin(a)))
    # markings inside the new pocket (reported, not cut)
    mk = D.objects['CKPT_PED_Markings']; nin = 0
    for v in mk.data.vertices:
        w = mk.matrix_world @ v.co; d = w - O; r = math.hypot(d.y, d.z); ang = math.degrees(math.atan2(d.z, d.y))
        if abs(w.x - O.x) <= L['PX'] and L['A0'] - 0.5 <= ang <= L['A1'] + 0.5 and 0.086 <= r <= 0.12: nin += 1
    R['markings_in_pocket'] = nin
    if nin: R['warn'].append('%d marking verts inside the pocket' % nin)
    # cutter: closed annular sector (inner = scoop floor, outer above the surface)
    NA = 33; AA = [L['A0'] + (L['A1'] - L['A0']) * k / (NA - 1) for k in range(NA)]
    V = []; F = []
    for a_ in AA:
        V += [P(O.x - L['PX'], rfloor(a_), a_), P(O.x + L['PX'], rfloor(a_), a_), P(O.x + L['PX'], L['RT'], a_), P(O.x - L['PX'], L['RT'], a_)]
    for k in range(NA - 1):
        b0 = 4 * k; b1 = 4 * (k + 1)
        for j in range(4): F.append((b0 + j, b0 + (j + 1) % 4, b1 + (j + 1) % 4, b1 + j))
    F.append((0, 1, 2, 3)); F.append((4 * (NA - 1) + 3, 4 * (NA - 1) + 2, 4 * (NA - 1) + 1, 4 * (NA - 1)))
    cme = D.meshes.new('R16_LDG_CUT'); cme.from_pydata([tuple(v) for v in V], [], F); cme.update()
    bm = bmesh.new(); bm.from_mesh(cme); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cme); bm.free()
    cut = D.objects.new('R16_LDG_CUT', cme); sc.collection.objects.link(cut); cut.hide_render = True
    bres = {}
    for n, t in tg.items():
        if len(t.modifiers): raise RuntimeError(n + ': has modifiers')
        nv0, nf0 = len(t.data.vertices), len(t.data.polygons)
        md = t.modifiers.new('r16cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
        try: md.use_hole_tolerant = True
        except Exception: pass
        bpy.context.view_layer.update(); dgx = bpy.context.evaluated_depsgraph_get()
        nm = D.meshes.new_from_object(t.evaluated_get(dgx))
        t.modifiers.remove(md); old = t.data
        for k in old.keys(): nm[k] = old[k]
        nm.name = old.name.replace('_r15', '') + '_r16'; t.data = nm
        if old.users == 0: D.meshes.remove(old)
        t['pm_r16'] = 'r16_ldg_scoop'
        bres[n] = [nv0, nf0, len(nm.vertices), len(nm.polygons), md5_mesh(nm)]
    D.objects.remove(cut, do_unlink=True); D.meshes.remove(cme)
    # liner: floor (flat under the grip, ramping up in the scoop) + four walls, faces into the pocket
    pk = D.materials['M_PedPocket']
    e = 0.0002; rtop = 0.1050; xa, xb = O.x - L['PX'] + e, O.x + L['PX'] - e; a0, a1 = L['A0'] + 0.1, L['A1'] - 0.1
    AA = [a0 + (a1 - a0) * k / (NA - 1) for k in range(NA)]
    V = []; F = []
    def add(q):
        V.append(tuple(q)); return len(V) - 1
    fl = [(add(P(xa, rfloor(a_) + e, a_)), add(P(xb, rfloor(a_) + e, a_))) for a_ in AA]
    for k in range(NA - 1): F.append((fl[k][0], fl[k][1], fl[k + 1][1], fl[k + 1][0]))
    for x in (xa, xb):
        col = [(add(P(x, rfloor(a_) + e, a_)), add(P(x, rtop, a_))) for a_ in AA]
        for k in range(NA - 1): F.append((col[k][0], col[k + 1][0], col[k + 1][1], col[k][1]))
    for a_ in (a0, a1):
        F.append((add(P(xa, rfloor(a_) + e, a_)), add(P(xb, rfloor(a_) + e, a_)), add(P(xb, rtop, a_)), add(P(xa, rtop, a_))))
    old = lo.data; lme = D.meshes.new('CKPT_PED_LDGEMG_Pocket_r16'); lme.from_pydata(V, [], F); lme.update(); lme.materials.append(pk)
    cen = P(O.x, 0.098, (a0 + a1) / 2); nflip = 0
    bm = bmesh.new(); bm.from_mesh(lme); bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(cen - f.calc_center_median()) < 0: f.normal_flip(); nflip += 1
    bm.to_mesh(lme); bm.free(); lo.data = lme
    if old.users == 0: D.meshes.remove(old)
    lo['detail'] = ('Dark liner of the LDG EMG handle pocket (r15 item 9, r16 full-width finger scoop): floor and walls of the recess cut into '
                    'the hump / pedestal / slot surround; the scoop floor in front of the grip ramps up toward the blank panel edge')
    lo['pm_r16'] = 'r16_ldg_scoop'
    # clearance along the clip (as msfs_export RXP: W0 @ Rx(deg) @ T(0, 0, lift))
    bpy.context.view_layer.update()
    W0 = o.matrix_world.copy(); K = list(o['anim_pts']); K = [(K[i], K[i + 1], K[i + 2]) for i in range(0, len(K), 3)]
    def pw(f, j):
        for a_, b_ in zip(K[:-1], K[1:]):
            if f <= b_[0]: return a_[j] + (b_[j] - a_[j]) * (f - a_[0]) / max(1e-9, b_[0] - a_[0])
        return K[-1][j]
    def allowed(w):
        d = w - O; r = math.hypot(d.y, d.z); ang = math.degrees(math.atan2(d.z, d.y))
        if ang > L['A1']: return r - 0.1075
        if ang >= L['A0']: return r - rfloor(ang)
        return r - 0.1052
    corners = [Vector((sx * L['HX'], sy * L['HY'], L['RS'] + sz * L['HZ'])) for sx in (-1, 1) for sy in (-1, 0, 1) for sz in (-1, 1)]
    worst = (9, None)
    for f in range(0, 101, 5):
        Mf = W0 @ Matrix.Rotation(math.radians(pw(f, 1)), 4, 'X') @ Matrix.Translation((0, 0, pw(f, 2)))
        for c_ in corners:
            m = allowed(Mf @ c_)
            if m < worst[0]: worst = (m, f)
    def ang_of(w):
        d = w - O; return math.degrees(math.atan2(d.z, d.y))
    gang = sorted(ang_of(W0 @ c_) for c_ in corners)
    R['ldg'] = {'rx_old_deg': round(math.degrees(rx_old), 2), 'rx_new_deg': round(math.degrees(rx), 2), 'grip_angles': [round(gang[0], 2), round(gang[-1], 2)],
                'scoop_mm': round((L['A1'] - gang[-1]) * math.pi / 180 * 0.1, 4), 'booleans [nv0,nf0,nv1,nf1,md5]': bres, 'liner_flipped': nflip,
                'clip_min_clear_mm': [round(worst[0] * 1000, 2), worst[1]], 'md5': md5_mesh(o.data), 'liner_md5': md5_mesh(lme)}
    R['ok'] = True
    if MODE == 'apply_bg':
        if os.path.normcase(os.path.dirname(OUTP)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUTP); R['new_md5'] = md5f(OUTP)
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUTP + '.json', 'w'), indent=1); print('R16_DONE', R.get('ok'), R.get('err', '')[-300:])
