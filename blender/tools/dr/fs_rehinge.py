# Door round 2 r4b (2026-11-17, the author's door video): flip step re-hinged like the real one.
#   Video (reference only): while the door swings down the flip panel stands UPRIGHT at the outer end of the stair, framed/placard face
#   outboard; with the door down the attendant tips it outward and down (about 90 deg) onto its stop as the lowest step, placard face
#   underneath.  Ours (v1.50b): stowed upside down over T4 and flipped 180 deg over the T4 nose.
#   New: hinge = the panel's inner top edge (walking-face line, just outboard of the T4 nose, at the foot of R5); stowed = -90 deg about it
#   (panel standing in front of R5, walking face to the riser, placard face outboard / to the cabin when closed); open = 0 (deployed pose
#   UNCHANGED).  Same keys / frames / easing (0-93 stowed, 94-100 unfold), scaled 180 -> 90 deg.
#   Checks: deployed deviation, stowed vs door parts + stowed rails, unfold sweep (5 % steps) vs door parts + open rails, door swing
#   (frames 0-100, every 2nd) vs every static mesh near the swept volume, old animation run first as the baseline.
#   blender -b <dr_r4a.blend> --python fs_rehinge.py -- <base.json> <out.blend> <report.json>
import bpy, sys, os, json, math, time, hashlib, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; BASEJ, OUT, REP = a[:3]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer
sc.frame_set(0); vl.update()
R = {'t0': time.strftime('%H:%M:%S'), 'problems': [], 'warn': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['src_md5'] = md5f(D.filepath); BJ = json.load(open(BASEJ)); R['base_md5'] = BJ['base_md5']
if BJ.get('new_md5') and BJ['new_md5'] != R['src_md5']: R['problems'].append('input is not the r4a candidate named in %s' % BASEJ)
c130, s130 = math.cos(math.radians(130)), math.sin(math.radians(130))
W = Vector((c130, 0.0, s130)); U = Vector((-s130, 0.0, c130)); YV = Vector((0.0, 1.0, 0.0))
door = D.objects['DOOR_Main_L']; fs = D.objects['DOOR_MainFlipStep_L']; st = D.objects['DOOR_MainStairs_L']
O = door.matrix_world.translation.copy(); dm = door.matrix_world.to_3x3()
R['door_rest_rot_dev'] = max(abs(dm[i][j] - (1.0 if i == j else 0.0)) for i in range(3) for j in range(3))
chk = door.matrix_world @ fs.matrix_parent_inverse
R['fs_chain_dev'] = max(abs(chk[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
if R['door_rest_rot_dev'] > 1e-5 or R['fs_chain_dev'] > 1e-4: raise RuntimeError('door / flip step not in the expected rest frame: %r' % R)
def P(s, h, y): return Vector((O.x, 0.0, O.z)) + s * W + h * U + Vector((0.0, y, 0.0))
def SH(p):
    q = Vector((p.x - O.x, 0.0, p.z - O.z)); return (W.dot(q), U.dot(q), p.y)
def fcurves(o):
    ad = o.animation_data; act = ad.action if ad else None; out = []
    if act is None: return out
    try: out = list(act.fcurves)
    except Exception: out = []
    if not out:
        for L in act.layers:
            for s_ in L.strips:
                for cb in s_.channelbags: out += list(cb.fcurves)
    return out
def tree_pts(P_, F_): return BVHTree.FromPolygons(P_, F_)
def world_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    P_ = [M @ v.co for v in me.vertices]; F_ = [list(p.vertices) for p in me.polygons]; oe.to_mesh_clear(); return P_, F_
def tree_of(o, M=None):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = M if M is not None else o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
KIDS = [c for c in fs.children]
R['fs_children'] = [c.name for c in KIDS]
FSET = [fs] + KIDS
# ------------------------------------------------------------------ old animation baseline: door swing vs the static world
fcy = [f for f in fcurves(fs) if f.data_path == 'rotation_euler' and f.array_index == 1]
if len(fcy) != 1: raise RuntimeError('flip step Y rotation curve not found')
fcy = fcy[0]; S0 = fcy.keyframe_points[0].co[1]; R['old_stow_deg'] = round(math.degrees(S0), 3)
if abs(abs(S0) - math.pi) > 1e-3: R['problems'].append('old stow is not 180 deg (%r)' % math.degrees(S0))
FR = list(range(0, 101, 2)) + [93, 95, 97, 99]
FR = sorted(set(FR))
def swept_box(frames):
    lo = Vector((9, 9, 9)); hi = Vector((-9, -9, -9))
    for fr in frames:
        sc.frame_set(fr); vl.update()
        for o in FSET:
            for p in world_mesh(o)[0]:
                for i in range(3): lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
    return lo, hi
lo0, hi0 = swept_box(FR)
def statics(lo, hi, pad=0.05):
    out = []
    for x in D.objects:
        if x.type != 'MESH' or x.name.startswith(('DOOR_Main', 'COLLISION_', 'REF_', 'CUT_')) or x.hide_render: continue
        if x.animation_data and x.animation_data.action: continue
        if x.parent and x.parent.name.startswith('DOOR_Main'): continue
        bb = [x.matrix_world @ Vector(c) for c in x.bound_box]
        if all(max(p[i] for p in bb) >= lo[i] - pad and min(p[i] for p in bb) <= hi[i] + pad for i in range(3)): out.append(x)
    return out
sc.frame_set(0); vl.update()
ST = statics(lo0 - Vector((0.3, 0.3, 0.3)), hi0 + Vector((0.3, 0.3, 0.3)))
STT = {x.name: tree_of(x) for x in ST}
R['static_candidates'] = len(STT)
def swing_hits():
    out = {}
    for fr in FR:
        sc.frame_set(fr); vl.update()
        for o in FSET:
            P_, F_ = world_mesh(o); t = tree_pts(P_, F_)
            for n, ts in STT.items():
                k = len(t.overlap(ts))
                if k: out.setdefault(n, {}).setdefault(o.name, []).append((fr, k))
    return out
R['swing_old'] = swing_hits()
sc.frame_set(0); vl.update()
# ------------------------------------------------------------------ geometry: deployed panel, T4 nose, R5 face (open-stair frame)
A_old = fs.location.copy(); YC = A_old.y
if fs.data.users > 1: fs.data = fs.data.copy()
VD = [A_old + v.co for v in fs.data.vertices]                         # deployed pose (rotation 0) in the rest frame
FP = [list(p.vertices) for p in fs.data.polygons]
shd = [SH(p) for p in VD]
hs = [x[1] for x in shd]; ss = [x[0] for x in shd]
R['deployed_s'] = (round(min(ss), 4), round(max(ss), 4)); R['deployed_h'] = (round(min(hs), 4), round(max(hs), 4))
# walking face = the upper skin; its top incl. the raised hazard nose
h_top = max(hs)
top_s = [x[0] for x in shd if x[1] > h_top - 0.03]
R['walk_top_h'] = round(h_top, 4); R['walk_s'] = (round(min(top_s), 4), round(max(top_s), 4))
SP, SF = world_mesh(st); ssh = [SH(p) for p in SP]
t4 = [x[0] for x in ssh if -0.70 < x[1] < -0.60 and abs(x[2] - YC) < 0.20]
r5 = [x[0] for x in ssh if h_top + 0.01 < x[1] < -0.67 and abs(x[2] - YC) < 0.20]
T4N = max(t4); R5F = max(r5) if r5 else None
prof = {}
for x in ssh:
    if abs(x[2] - YC) < 0.20 and -0.95 < x[1] < -0.35:
        b = round(math.floor(x[1] / 0.02) * 0.02, 2); prof[b] = max(prof.get(b, -9), x[0])
R['stairs_profile_max_s'] = {('%.2f' % k): round(v, 4) for k, v in sorted(prof.items())}
ang = {}
for fr in (0, 16, 30, 40, 50, 55, 60, 65, 70, 75, 80, 85, 90, 92, 93, 100):
    sc.frame_set(fr); vl.update(); m3 = door.matrix_world.to_3x3(); zc = m3.col[2]
    ang[fr] = round(math.degrees(math.atan2(zc.x, zc.z)), 1)
R['door_angle'] = ang
sc.frame_set(0); vl.update()
R['t4_nose_s'] = round(T4N, 4); R['r5_face_s'] = round(R5F, 4) if R5F else None
LP, LF = world_mesh(D.objects['DOOR_MainStepLights_L']); lsh = [SH(p) for p in LP]
r5l = [x for x in lsh if h_top < x[1] < -0.64]
R['r5_light'] = ([round(min(x[0] for x in r5l), 4), round(max(x[0] for x in r5l), 4), round(min(x[1] for x in r5l), 4), round(max(x[1] for x in r5l), 4)] if r5l else None)
# ------------------------------------------------------------------ obstacles in the rest frame (door parts + rails)
OB = {n: tree_of(D.objects[n]) for n in ('DOOR_MainStairs_L', 'DOOR_MainStepLights_L', 'DOOR_MainStructure_L', 'DOOR_Main_L', 'DOOR_MainHandle_L')
      if n in D.objects}
for n in ('DOOR_MainStepRecess_L',):
    if n in D.objects: OB[n] = tree_of(D.objects[n])
DR = door.matrix_world.copy()
sc.frame_set(100); vl.update()
rl = D.objects['DOOR_MainRails_L']
OB['rails_open'] = tree_of(rl, DR @ door.matrix_world.inverted() @ rl.matrix_world)
sc.frame_set(0); vl.update()
TS = tree_of(D.objects['DOOR_MainRailsStowed_L'])
KP = {}
for c in KIDS:
    mpi = c.matrix_parent_inverse; mb_ = c.matrix_basis
    dev = max(abs((mpi @ mb_)[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
    if dev > 1e-5: R['problems'].append('%s: parent inverse / basis not identity (%.2g)' % (c.name, dev))
    KP[c.name] = ([A_old + v.co for v in c.data.vertices], [list(p.vertices) for p in c.data.polygons])
def posed(A, phi, pts):
    Rm = Matrix.Rotation(phi, 3, 'Y'); return [A + Rm @ (p - A) for p in pts]
def all_posed(A, phi):
    out = [(posed(A, phi, VD), FP)]
    for n, (pp, ff) in KP.items(): out.append((posed(A, phi, pp), ff))
    return out
def hits(A, phi, obs):
    res = {}
    for pp, ff in all_posed(A, phi):
        t = tree_pts(pp, ff)
        for n, ob in obs.items():
            k = len(t.overlap(ob))
            if k: res[n] = res.get(n, 0) + k
    return res
base = hits(A_old, 0.0, OB); R['deployed_contacts'] = base
PHI = -math.pi / 2
cands = []
for k in range(0, 21):
    sp = T4N + 0.004 + 0.002 * k; A = P(sp, h_top, YC)
    up = posed(A, PHI, VD); hmax = max(SH(p)[1] for p in up)
    if hmax < h_top + 0.15: R['problems'].append('stow sign does not lift the panel (hmax %.3f)' % hmax); break
    stw = hits(A, PHI, {**{n: t for n, t in OB.items() if n != 'rails_open'}, 'rails_stowed': TS})
    sw = []
    for j in range(1, 20):
        hh = hits(A, PHI * (1 - j / 20.0), OB)
        bad = {n: v for n, v in hh.items() if v > base.get(n, 0)}
        if bad: sw.append((round(j / 20.0, 2), bad))
    cands.append({'s': round(sp, 4), 'stowed': stw, 'sweep': sw[:6], 'n_sweep': len(sw)})
    if not stw and not sw: break
R['cands'] = cands
ok = [c for c in cands if not c['stowed'] and not c['n_sweep']]
if not ok:
    R['problems'].append('no clean hinge position in the search range'); best = min(cands, key=lambda c: (len(c['stowed']) + c['n_sweep']))
else: best = ok[0]
SPV = best['s']; A_new = P(SPV, h_top, YC)
R['hinge'] = {'s': SPV, 'h': round(h_top, 4), 'gap_to_t4_nose_mm': round((SPV - T4N) * 1000, 1), 'world': [round(c, 4) for c in A_new]}
# ------------------------------------------------------------------ apply: re-origin (deployed pose unchanged) + keys
d = A_old - A_new
fs.data.transform(Matrix.Translation(d)); fs.data.update(); fs.location = A_new
for c in KIDS:
    if c.data.users > 1: c.data = c.data.copy()
    c.data.transform(Matrix.Translation(d)); c.data.update()
VN = [A_new + v.co for v in fs.data.vertices]
R['deployed_dev'] = max((VN[i] - VD[i]).length for i in range(len(VD)))
for c in KIDS:
    pn = [A_new + v.co for v in c.data.vertices]
    R['deployed_dev_' + c.name] = max((pn[i] - KP[c.name][0][i]).length for i in range(len(pn)))
for kp in fcy.keyframe_points:
    v = PHI * (kp.co[1] / S0); kp.co[1] = v; kp.handle_left[1] = PHI * (kp.handle_left[1] / S0); kp.handle_right[1] = PHI * (kp.handle_right[1] / S0)
fcy.update()
fs['stow_deg'] = -90
fs['open_motion'] = ('Flip step (r4b 2026-11-17, the author\'s door video): 90 deg about local Y through its origin = the hinge on the panel\'s inner top edge '
                     'at the foot of R5 (open-stair s %.3f / h %.3f); open = 0, stowed = -90 deg: standing in front of the R5 riser, walking face to the '
                     'riser, placard face outboard (cabin side when closed); unfold frames 94-100 (tipped outward and down)' % (SPV, h_top))
sc.frame_set(1); sc.frame_set(0); vl.update()
R['keys'] = [(int(k.co[0]), round(math.degrees(k.co[1]), 2)) for k in fcy.keyframe_points if k.co[0] >= 92]
R['fs_rot_frame0'] = [round(math.degrees(x), 3) for x in fs.rotation_euler]
sc.frame_set(100); vl.update(); R['fs_rot_frame100'] = [round(math.degrees(x), 3) for x in fs.rotation_euler]
PN = [fs.matrix_world @ v.co for v in fs.data.vertices]
sc.frame_set(0); vl.update()
# stowed numbers
PS = [fs.matrix_world @ v.co for v in fs.data.vertices]; sps = [SH(p) for p in PS]
R['stowed_s'] = (round(min(x[0] for x in sps), 4), round(max(x[0] for x in sps), 4)); R['stowed_h'] = (round(min(x[1] for x in sps), 4), round(max(x[1] for x in sps), 4))
R['stowed_above_t4_nose_cm'] = round((max(x[1] for x in sps) - (-0.648)) * 100, 1)
R['stowed_wl_closed'] = (round(min(p.z for p in PS), 4), round(max(p.z for p in PS), 4)); R['stowed_bl_closed'] = (round(min(p.x for p in PS), 4), round(max(p.x for p in PS), 4))
R['old_stowed_wl_closed'] = (round(min(p.z for p in posed(A_old, S0, VD)), 4), round(max(p.z for p in posed(A_old, S0, VD)), 4))
R['old_stowed_bl_closed'] = (round(min(p.x for p in posed(A_old, S0, VD)), 4), round(max(p.x for p in posed(A_old, S0, VD)), 4))
# ------------------------------------------------------------------ new animation: door swing vs the static world (and vs the old baseline)
R['swing_new'] = swing_hits()
newh = {}
for n, per in R['swing_new'].items():
    for on, lst in per.items():
        old = {f: k for f, k in R['swing_old'].get(n, {}).get(on, [])}
        extra = [(f, k) for f, k in lst if k > old.get(f, 0)]
        if extra: newh.setdefault(n, {})[on] = extra[:12]
R['swing_new_vs_old'] = newh
if newh: R['problems'].append('door swing: new contacts with %s' % ', '.join(sorted(newh)[:8]))
if R['deployed_dev'] > 1e-5: R['problems'].append('deployed pose moved %.2g m' % R['deployed_dev'])
sc.frame_set(0); vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
R['out_md5'] = md5f(OUT)
json.dump({'ok': not R['problems'], 'err': '; '.join(R['problems']), 'base_md5': R['base_md5'], 'new_md5': R['out_md5']}, open(OUT + '.json', 'w'), indent=1)
json.dump(R, open(REP, 'w'), indent=1, default=str); print('FS_REHINGE_DONE', R['problems'])
