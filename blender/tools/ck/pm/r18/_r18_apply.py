# r18: sun visors clickable + draggable (the author 2026-10-23: "Yes you can make the visors click and dragable"; plan "sounds great").
# Background build next to the main file (never edits main):
#   blender -b <main.blend> --factory-startup --python _r18_apply.py -- apply_bg <new.blend> <r18_guard.json>
# Per side s = L / R (L at +BL):
#   CKPT_Visor_<s>_Car    static carriage in the visor rail at the A-post corner (pivot STA YP)
#   CKPT_Visor_<s>_Mount  swing head: pin down from the carriage, ribbed knob, hinge rod along the panel's top edge.  Origin = pivot P,
#                         world = Rot(axis A, psi) about P applied to the side-window frame.  Keyed action 'visor_<s>_<name>'
#   CKPT_Visor_<s>        tinted panel 240 x 170 x 4 mm + 3 clip sleeves on the rod; child of the Mount, flips about the rod (local X)
#   CKPT_Visor_<s>_Click  invisible grab box over the panel (M_OH_Click, msfs_node), child of the panel, origin at the free lower corner
# One clip visor_<s> (exporter 2a: sampled from the keyed actions, frames 0..100), L:DO328_VISOR_<s> (0 at a new flight = stowed):
#   0 = stowed: flipped up under the header above the windshield (clip rest = what the LODs bake)
#   KA (40) = down at the windshield, panel as near parallel to the windshield glass as the clearance allows
#   100 = down at the side window beside the pilot, parallel to the side glass (the r15 pose, moved forward to the A-post corner)
#   0-KA flip about the rod, KA-100 swing about the VERTICAL pin through the pivot while the flip blends to 0 (as a car visor: it is
#   swung while hanging down; the face toward the pilot at the windshield faces the side glass at the side).
# Clearance: every frame, panel samples (both faces, 1 cm grid) + rod vs the cockpit around it (BVH, glass included).
import bpy, bmesh, sys, os, json, time, traceback, hashlib, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTP, GUARD = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene
R = {'mode': MODE, 'warn': [], 't0': time.strftime('%H:%M:%S')}
SCR = r"C:\dev\do328jet\blender"
TAG = 'pm_r18'; made = []
exec(open(SCR + r"\geo_lib.py", encoding='utf-8').read())
P_ = json.loads(os.environ.get('R18_PARAMS', '{}'))
YP = P_.get('YP', 3.865)          # pivot STA on the rail corner
DROP = P_.get('DROP', 0.011)      # pivot below the rail bottom
LEN, HT, U0, V0 = 0.24, 0.17, 0.014, 0.007
RROD = 0.004
CLR_STOW = P_.get('CLR_STOW', 0.008)   # clearance wanted for the stowed / transit flip angles
FB, FA = P_.get('FB'), P_.get('FA')    # forced flip angles (deg), else searched
KA = P_.get('KA', 40); K = (0, KA, 100)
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
dg = None
def rc(o_, d_, dist=1.5, want=None):
    o_ = Vector(o_); d_ = Vector(d_).normalized()
    for _ in range(14):
        h = sc.ray_cast(dg, o_, d_, distance=dist)
        if not h[0]: return None
        n = h[4].name
        if (n.endswith(('_Click', '_Lit')) or n.startswith(('CUT', 'REF_', 'BP_', 'BAKE_', 'LIVE_', 'CKPT_Visor')) or (want and n not in want)
                or h[4].type != 'MESH'):
            o_ = h[1] + d_ * 0.0004; continue
        return h[1].copy(), h[2].normalized(), n
    return None
def fitplane(P):
    c = sum(P, Vector()) / len(P); M = np.array([tuple(p - c) for p in P]); _, _, vt = np.linalg.svd(M, full_matrices=False)
    return c, Vector(vt[2])
def ring_pts(c, ex, ey, r, n, rib=0.0):
    return [c + (ex * math.cos(2 * math.pi * k / n) + ey * math.sin(2 * math.pi * k / n)) * (r * (1.0 - rib * (k % 2))) for k in range(n)]
def rot_about(Pt, ax, ang):
    return Matrix.Translation(Pt) @ Matrix.Rotation(ang, 4, ax) @ Matrix.Translation(-Pt)
def frame4(c, X, Y, Z):
    return Matrix(((X.x, Y.x, Z.x, c.x), (X.y, Y.y, Z.y, c.y), (X.z, Y.z, Z.z, c.z), (0, 0, 0, 1)))
def piece(f, vals):
    for (f0, v0), (f1, v1) in zip(zip(K[:-1], vals[:-1]), zip(K[1:], vals[1:])):
        if f <= f1: return v0 + (v1 - v0) * (f - f0) / (f1 - f0)
    return vals[-1]

def side(s, sd):
    out = {}
    rail = guard('CKPT_VisorRail_%s' % sd); vis = guard('CKPT_Visor_%s' % sd); mnt = guard('CKPT_Visor_%s_Mount' % sd)
    RV = [rail.matrix_world @ v.co for v in rail.data.vertices]
    def rail_at(y, w=0.006):
        sel = [v for v in RV if abs(v.y - y) < w]
        xs = [v.x for v in sel]; return Vector(((min(xs) + max(xs)) / 2, y, min(v.z for v in sel)))   # centre x, bottom z
    def rail_dir(y0, y1, sgn):
        pts = [rail_at(y0 + (y1 - y0) * k / 8) for k in range(9)]
        c = sum(pts, Vector()) / len(pts); M = np.array([tuple(p - c) for p in pts]); _, _, vt = np.linalg.svd(M, full_matrices=False)
        d = Vector(vt[0]); return d if d.y * sgn > 0 else -d
    PC = rail_at(YP); Pv = PC - Vector((0, 0, DROP))
    e_s = rail_dir(3.97, 4.16, +1)                      # side rail, aft
    e_w = rail_dir(3.60, 3.78, -1)                      # windshield rail, inboard-forward
    # glass planes
    SG = []
    for y in (3.95, 4.02, 4.09, 4.16, 4.23):
        for z in (3.05, 3.10, 3.15, 3.20):
            h = rc((s * 0.55, y, z), (s, 0, 0), want={'GLASS_Cockpit'})
            if h: SG.append(h[0])
    WS = []
    for x in (0.42, 0.47, 0.52, 0.57):
        for z in (3.10, 3.14, 3.18):
            h = rc((s * x, 4.0, z), (0, -1, 0), want={'GLASS_Cockpit'})
            if h: WS.append(h[0])
    cg, n_g = fitplane(SG); cw, n_w = fitplane(WS)
    if n_g.x * s > 0: n_g = -n_g                      # into the cabin
    if n_w.y < 0: n_w = -n_w
    def pframe(e, n):
        X = (e - n * e.dot(n)).normalized(); Y = n.cross(X)
        if Y.z > 0: Y = -Y                              # down the panel
        Z = X.cross(Y); return X, Y, Z
    Xs, Ys, Zs = pframe(e_s, n_g); Xw, Yw, Zw = pframe(e_w, n_w)
    hs = Vector((Xs.x, Xs.y)).normalized(); hw = Vector((Xw.x, Xw.y)).normalized()
    ax = Vector((0, 0, 1)); th = math.atan2(hs.x * hw.y - hs.y * hw.x, hs.dot(hw))        # vertical pin, minimal swing (through the cabin)
    Ms = frame4(Pv, Xs, Ys, Zs)                        # panel / mount frame, side-window pose (Z into the cabin)
    def M_mount(psi): return rot_about(Pv, ax, psi) @ Ms
    def M_panel(psi, phi): return M_mount(psi) @ Matrix.Rotation(phi, 4, 'X')
    # clearance BVH: everything near the visor workspace (visor parts excluded)
    lo = Vector((min(s * 0.22, s * 1.02), 3.30, 2.90)); hi = Vector((max(s * 0.22, s * 1.02), 4.50, 3.65))
    V = []; F = []; FO = []
    for o in D.objects:
        if o.type != 'MESH' or o.name.startswith(('CKPT_Visor', 'CUT', 'REF_', 'BP_', 'BAKE_', 'LIVE_')) or o.name.endswith(('_Click', '_Lit')): continue
        if not any(c.name.startswith('INT') for c in o.users_collection) and not o.name.startswith('GLASS_Cockpit'): continue
        if o.hide_render and not o.name.startswith('GLASS_'): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if any(max(p[i] for p in bb) < lo[i] or min(p[i] for p in bb) > hi[i] for i in range(3)): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); Mw = oe.matrix_world
        vw = [Mw @ v.co for v in me.vertices]
        for p in me.polygons:
            pv = [vw[i] for i in p.vertices]
            if all(any(pp[i] < lo[i] or pp[i] > hi[i] for i in range(3)) for pp in pv): continue
            base = len(V); V += pv; F.append(tuple(range(base, base + len(pv)))); FO.append(o.name)
        oe.to_mesh_clear()
    T = BVHTree.FromPolygons(V, F)
    out['bvh_faces'] = len(F)
    GU = [U0 + LEN * i / 24 for i in range(25)]; GV = [V0 + HT * j / 17 for j in range(18)]
    PS = [Vector((u, v, z)) for u in GU for v in GV for z in (-0.0025, 0.0025)]
    RS = [Vector((0.016 + 0.24 * i / 24, 0, 0)) for i in range(25)]
    def clr(M, pts, sub=0.0):
        best = (9.0, None, None)
        for p in pts:
            w = M @ p; h = T.find_nearest(w, 0.5)
            if h[0] is not None and h[3] - sub < best[0]: best = (h[3] - sub, FO[h[2]], w)
        return best
    FREE = Vector((U0 + LEN, V0 + HT, 0))
    # windshield-down flip: panel as parallel to the windshield glass as possible, free edge below the rod, clearance >= CLR_STOW
    cand = []
    for k in range(-150, 151):
        M = M_panel(th, math.radians(k)); Zp = M.to_3x3() @ Vector((0, 0, 1)); Yp = M.to_3x3() @ Vector((0, 1, 0))
        if Yp.z > -0.2: continue
        cand.append((math.degrees(Zp.angle(n_w)) if Zp.dot(n_w) >= 0 else math.degrees(Zp.angle(-n_w)), k))
    cand.sort()
    fa = None
    for ang, k in cand:
        if FA is not None: fa = FA; break
        if clr(M_panel(th, math.radians(k)), PS)[0] >= CLR_STOW: fa = k; out['fa_off_parallel_deg'] = round(ang, 1); break
    # stow: from fa toward the cabin (free edge moving aft) until the clearance limit
    y0 = (M_panel(th, math.radians(fa)) @ FREE).y; y1 = (M_panel(th, math.radians(fa - 5)) @ FREE).y
    DIR = -1 if y1 > y0 else 1
    last = fa
    for st in range(1, 200):
        k = fa + DIR * st
        if clr(M_panel(th, math.radians(k)), PS)[0] < CLR_STOW: break
        last = k
    fb = FB if FB is not None else last - DIR * 3
    out['flip_deg_stow_ws'] = [fb, fa]
    PH = [math.radians(fb), math.radians(fa), 0.0]; PS_ = [th, th, 0.0]
    path = []; worst = (9, None, None, None)
    for f in range(0, 101):
        psi = piece(f, PS_); phi = piece(f, PH)
        c1 = clr(M_panel(psi, phi), PS); c2 = clr(M_mount(psi), RS, RROD)
        c = c1 if c1[0] < c2[0] else c2
        path.append(round(c[0] * 1000, 1))
        if c[0] < worst[0]: worst = (c[0], f, c[1], [round(x, 4) for x in c[2]])
    out['path_clear_mm'] = path; out['worst'] = [round(worst[0] * 1000, 1), worst[1], worst[2], worst[3]]
    # pilot eye: closest panel approach
    eye = Vector((s * 0.466, 4.15, 3.163)); de = (9, None)
    for f in range(0, 101, 2):
        M = M_panel(piece(f, PS_), piece(f, PH))
        d = min((M @ p - eye).length for p in PS[::2])
        if d < de[0]: de = (d, f)
    out['eye_min_mm'] = [round(de[0] * 1000), de[1]]
    # ---------------------------------------------------------------- meshes
    tint = D.materials['M_VisorTint']; blk = D.materials['M_PM_SpotBlack']; kl = D.materials['M_OH_KnobLine']; ck = D.materials['M_OH_Click']
    def fm(a_, b_, c_): return Ms @ Vector((a_, b_, c_))
    # panel (side-window pose, panel local = Ms frame)
    Pp = fillet(ccw([(U0, V0), (U0 + LEN, V0), (U0 + LEN, V0 + HT), (U0, V0 + HT)]), 0.022, 4)
    mbp = MB(); mbp.add(pillow(Pp, 0.004, 0.0015, lambda x, y, z: fm(x, y, z - 0.002)), tint, smooth=True)
    for u in (U0 + 0.018, U0 + LEN / 2, U0 + LEN - 0.018):           # clip sleeves round the rod
        mbp.add(cyl(fm(u - 0.008, 0, 0), fm(u + 0.008, 0, 0), RROD + 0.0022, 20), blk, smooth=True)
        mbp.add(box(fm(u, V0 * 0.5 + 0.0015, 0), Ms.to_3x3() @ Vector((1, 0, 0)), Ms.to_3x3() @ Vector((0, 1, 0)), Ms.to_3x3() @ Vector((0, 0, 1)),
                    0.0075, V0 * 0.5 + 0.0018, 0.0016), blk)
    # mount: pin up to the rail (along the swing axis side that points up), knob, rod
    up = ax if ax.z > 0 else -ax
    mbm = MB()
    mbm.add(cyl(Pv + up * 0.002, PC + up * 0.004, 0.0032, 16), blk, smooth=True)
    e1 = up.orthogonal().normalized(); e2 = up.cross(e1)
    kr = [ring_pts(Pv + up * t, e1, e2, 0.0135, 36, rib=0.07) for t in (-0.007, 0.004)]
    mbm.add(loop_tube(kr, cap0=True, cap1=True), blk, smooth=False)
    mbm.add(box(Pv - up * 0.0072 + e1 * 0.007, e1, e2, up, 0.004, 0.0009, 0.0003), kl)
    mbm.add(cyl(fm(0.0, 0, 0), fm(0.256, 0, 0), RROD, 20), blk, smooth=True)
    mbm.add(loop_tube([ring_pts(fm(0.256, 0, 0), Ms.to_3x3() @ Vector((0, 1, 0)), Ms.to_3x3() @ Vector((0, 0, 1)), RROD, 20),
                       ring_pts(fm(0.259, 0, 0), Ms.to_3x3() @ Vector((0, 1, 0)), Ms.to_3x3() @ Vector((0, 0, 1)), RROD * 0.6, 20)], cap0=False, cap1=True), blk, smooth=True)
    # carriage (static) in the rail
    tg = (rail_at(YP + 0.01) - rail_at(YP - 0.01)); tg.z = 0; tg.normalize(); nz = Vector((0, 0, 1)); tn = nz.cross(tg)
    mbc = MB(); mbc.add(box(PC + Vector((0, 0, 0.002)), tg, tn, nz, 0.010, 0.0055, 0.004), blk)
    # click box (panel child), origin at the free lower corner
    mbk = MB(); mbk.add(box(fm(U0 + LEN / 2, V0 + HT / 2, 0), Ms.to_3x3() @ Vector((1, 0, 0)), Ms.to_3x3() @ Vector((0, 1, 0)), Ms.to_3x3() @ Vector((0, 0, 1)),
                            LEN / 2 + 0.006, HT / 2 + 0.006, 0.008), ck)
    Mk = Ms @ Matrix.Translation((U0 + LEN - 0.02, V0 + HT - 0.02, 0.0))
    # ---------------------------------------------------------------- objects
    def setmesh(o, mb, origin, sharp):
        old = o.data; me = mb.mesh(o.name + '_r18', sharp=sharp, origin=origin); o.data = me
        if old.users == 0: D.meshes.remove(old)
    setmesh(mnt, mbm, Ms, 40); setmesh(vis, mbp, Ms, 0)
    for o in (mnt, vis):
        o.animation_data_clear(); o.parent = None; o.matrix_world = Ms.copy(); o.rotation_mode = 'QUATERNION'
    vis.parent = mnt; vis.matrix_parent_inverse = Matrix.Identity(4); vis.matrix_basis = Matrix.Identity(4)
    car = mbc.build('CKPT_Visor_%s_Car' % sd, [D.collections['INT_Cockpit']], sharp=40)
    clk = mbk.build('CKPT_Visor_%s_Click' % sd, [D.collections['INT_Cockpit']], sharp=0, origin=Mk)
    clk.parent = vis; clk.matrix_parent_inverse = Matrix.Identity(4); clk.matrix_basis = Ms.inverted() @ Mk
    clk['msfs_node'] = '1'; clk.display_type = 'WIRE'; clk.hide_set(True)
    mnt['detail'] = ('Sun visor %s swing head (r18): vertical pin from the carriage at the A-post corner of the visor rail, ribbed knob, hinge rod '
                     'along the panel top edge; clip visor_%s (0 stowed up above the windshield / %d down at the windshield / 100 down at the side '
                     'window), L:DO328_VISOR_%s' % (sd, sd.lower(), KA, sd))
    vis['detail'] = 'Sun visor %s (r15 item 5 panel, r18 movable): blue see-through panel 240 x 170 mm on 3 clips round the hinge rod; flips with clip visor_%s' % (sd, sd.lower())
    car['detail'] = 'Sun visor %s carriage in the visor rail at the A-post corner (r18) - static' % sd
    clk['detail'] = 'Sun visor %s grab box (r18): drag along the clip visor_%s, click cycles stowed -> windshield -> side -> stowed, wheel steps' % (sd, sd.lower())
    # ---------------------------------------------------------------- keyed actions (exporter 2a samples frames 0..100)
    clip = 'visor_%s' % sd.lower()
    qprev = {}
    for f in range(0, 101):
        psi = piece(f, PS_); phi = piece(f, PH)
        mnt.matrix_world = M_mount(psi); bpy.context.view_layer.update()
        vis.matrix_basis = Matrix.Rotation(phi, 4, 'X')
        for o in (mnt, vis):
            qq = o.rotation_quaternion.copy()
            if o.name in qprev and qq.dot(qprev[o.name]) < 0: qq.negate(); o.rotation_quaternion = qq
            qprev[o.name] = qq
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
    for o in (mnt, vis):
        act = o.animation_data.action; act.name = clip + '_' + o.name; o['anim'] = clip
    sc.frame_set(0)
    out.update({'P': [round(x, 4) for x in Pv], 'rail_P': [round(x, 4) for x in PC], 'e_s': [round(x, 3) for x in e_s], 'e_w': [round(x, 3) for x in e_w],
                'n_side': [round(x, 3) for x in n_g], 'n_ws': [round(x, 3) for x in n_w], 'swing_axis': [round(x, 3) for x in ax], 'swing_deg': round(math.degrees(th), 1),
                'clip': clip, 'n_glass_pts': [len(SG), len(WS)]})
    return out

try:
    sc.frame_set(0); R['base_md5'] = md5f(D.filepath)
    if R['base_md5'] != G.get('_main_md5'): raise RuntimeError('base file is not the guard main ' + R['base_md5'])
    dg = bpy.context.evaluated_depsgraph_get()
    R['L'] = side(1, 'L'); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    R['R'] = side(-1, 'R')
    R['made'] = made; R['ok'] = True
    if MODE == 'apply_bg':
        if os.path.normcase(os.path.dirname(OUTP)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUTP); R['new_md5'] = md5f(OUTP)
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUTP + '.json', 'w'), indent=1); print('R18_DONE', R.get('ok'), R.get('err', '')[-300:])
