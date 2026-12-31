# Door round 2 r4c (2026-11-17, the author's door video + pano21): flip step motion in three phases, same hinge (r4a pivot: R5 riser plane, mid
# height, on the alu bracket arms) and same geometry - only the door_main rotation keys of DOOR_MainFlipStep_L change.
#   pano21 (door closed, from the cabin): the panel lies over T4, placard face (PULL HANDLE AND PUSH DOOR) to the cabin  -> keep -180 deg.
#   video (door coming down, from outside): the panel already STANDS UPRIGHT at the stair end, placard face outboard, before anyone touches
#   it; with the door down it is tipped outward and down (about 90 deg) onto its stop as the lowest step  -> -90 deg during the swing,
#   -90 -> 0 at the end.
#   Keys (per frame, as before): 0-F1 -180 | F1-F2 rise -180 -> -90 (smoothstep) while the door is 20-50 deg open | F2-93 -90 |
#   94-100 unfold -90 -> 0 (the old 94-100 easing scaled 180 -> 90 deg).
#   Checks: sweep -180 -> -90 -> 0 (5 % steps) vs door parts + open rails + stowed rails; standing pose vs the same; door swing (every
#   frame 0-100) vs every static mesh near the swept volume, old animation first as the baseline.
#   blender -b <dr_r4a.blend> --python fs_rekey.py -- <base.json> <out.blend> <report.json> [F1 F2]
import bpy, sys, os, json, math, time, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; BASEJ, OUT, REP = a[:3]
F1, F2 = (int(a[3]), int(a[4])) if len(a) >= 5 else (46, 58)
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer
sc.frame_set(0); vl.update()
R = {'t0': time.strftime('%H:%M:%S'), 'problems': [], 'F1': F1, 'F2': F2}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['src_md5'] = md5f(D.filepath); BJ = json.load(open(BASEJ)); R['base_md5'] = BJ['base_md5']
if BJ.get('new_md5') and BJ['new_md5'] != R['src_md5']: R['problems'].append('input is not the r4a candidate named in %s' % BASEJ)
c130, s130 = math.cos(math.radians(130)), math.sin(math.radians(130))
W = Vector((c130, 0.0, s130)); U = Vector((-s130, 0.0, c130))
door = D.objects['DOOR_Main_L']; fs = D.objects['DOOR_MainFlipStep_L']
O = door.matrix_world.translation.copy()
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
def world_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    P_ = [M @ v.co for v in me.vertices]; F_ = [list(p.vertices) for p in me.polygons]; oe.to_mesh_clear(); return P_, F_
def tree_of(o, M=None):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = M if M is not None else o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
FSET = [fs] + list(fs.children)
fcy = [f for f in fcurves(fs) if f.data_path == 'rotation_euler' and f.array_index == 1]
if len(fcy) != 1: raise RuntimeError('flip step Y rotation curve not found')
fcy = fcy[0]; S0 = fcy.keyframe_points[0].co[1]
R['old_stow_deg'] = round(math.degrees(S0), 3); R['n_keys'] = len(fcy.keyframe_points)
if abs(S0 + math.pi) > 1e-3: R['problems'].append('old stow is not -180 deg (%r)' % math.degrees(S0))
OLD = {int(round(k.co[0])): k.co[1] for k in fcy.keyframe_points}
if sorted(OLD) != list(range(0, 101)): R['problems'].append('keys are not one per frame 0-100')
if any(abs(OLD[f] - S0) > 1e-6 for f in range(0, 94)): R['problems'].append('old keys move before frame 94')
# ------------------------------------------------------------------ baseline door swing (old keys) vs the static world
FR = list(range(0, 101))
def swept_box():
    lo = Vector((9, 9, 9)); hi = Vector((-9, -9, -9))
    for fr in range(0, 101, 2):
        sc.frame_set(fr); vl.update()
        for o in FSET:
            for p in world_mesh(o)[0]:
                for i in range(3): lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
    return lo, hi
lo0, hi0 = swept_box()
ST = []
for x in D.objects:
    if x.type != 'MESH' or x.name.startswith(('DOOR_Main', 'COLLISION_', 'REF_', 'CUT_')) or x.hide_render: continue
    if x.animation_data and x.animation_data.action: continue
    if x.parent and x.parent.name.startswith('DOOR_Main'): continue
    bb = [x.matrix_world @ Vector(c) for c in x.bound_box]
    if all(max(p[i] for p in bb) >= lo0[i] - 0.35 and min(p[i] for p in bb) <= hi0[i] + 0.35 for i in range(3)): ST.append(x)
sc.frame_set(0); vl.update()
STT = {x.name: tree_of(x) for x in ST}; R['static_candidates'] = len(STT)
def swing_hits():
    out = {}
    for fr in FR:
        sc.frame_set(fr); vl.update()
        for o in FSET:
            P_, F_ = world_mesh(o); t = BVHTree.FromPolygons(P_, F_)
            for n, ts in STT.items():
                k = len(t.overlap(ts))
                if k: out.setdefault(n, {}).setdefault(o.name, []).append((fr, k))
    return out
R['swing_old'] = swing_hits()
sc.frame_set(0); vl.update()
# ------------------------------------------------------------------ rest-frame obstacles + pose test about the (unchanged) pivot
A = fs.location.copy()
R['pivot_sh'] = [round(x, 4) for x in SH(A)]
VD = {o.name: ([A + v.co for v in o.data.vertices] if o is fs else [A + (o.matrix_parent_inverse @ o.matrix_basis @ v.co) for v in o.data.vertices],
               [list(p.vertices) for p in o.data.polygons]) for o in FSET}
OB = {n: tree_of(D.objects[n]) for n in ('DOOR_MainStairs_L', 'DOOR_MainStepLights_L', 'DOOR_MainStructure_L', 'DOOR_Main_L', 'DOOR_MainHandle_L',
                                         'DOOR_MainStepRecess_L') if n in D.objects}
DR = door.matrix_world.copy()
sc.frame_set(100); vl.update()
rl = D.objects['DOOR_MainRails_L']; OB['rails_open'] = tree_of(rl, DR @ door.matrix_world.inverted() @ rl.matrix_world)
sc.frame_set(0); vl.update()
OB['rails_stowed'] = tree_of(D.objects['DOOR_MainRailsStowed_L'])
def posed(phi, pts):
    Rm = Matrix.Rotation(phi, 3, 'Y'); return [A + Rm @ (p - A) for p in pts]
def hits(phi, obs):
    res = {}
    for n0, (pp, ff) in VD.items():
        t = BVHTree.FromPolygons(posed(phi, pp), ff)
        for n, ob in obs.items():
            k = len(t.overlap(ob))
            if k: res[n] = res.get(n, 0) + k
    return res
base0 = hits(0.0, OB); baseS = hits(-math.pi, OB)
R['contacts_deployed'] = base0; R['contacts_over_t4'] = baseS
sweep = []
for j in range(0, 21):
    phi = -math.pi + math.pi * j / 20.0; hh = hits(phi, OB)
    bad = {n: v for n, v in hh.items() if v > max(base0.get(n, 0), baseS.get(n, 0))}
    if bad: sweep.append((round(math.degrees(phi), 1), bad))
R['sweep_bad'] = sweep
if sweep: R['problems'].append('pose sweep overlaps: %r' % sweep[:4])
stand = [SH(p) for p in posed(-math.pi / 2, VD[fs.name][0])]
R['standing_s'] = (round(min(x[0] for x in stand), 4), round(max(x[0] for x in stand), 4))
R['standing_h'] = (round(min(x[1] for x in stand), 4), round(max(x[1] for x in stand), 4))
# ------------------------------------------------------------------ new keys
def sm(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)
NEW = {}
for f in range(0, 101):
    if f <= F1: v = -math.pi
    elif f < F2: v = -math.pi + (math.pi / 2) * sm((f - F1) / float(F2 - F1))
    elif f <= 93: v = -math.pi / 2
    else: v = (-math.pi / 2) * (OLD[f] / S0)
    NEW[f] = v
for kp in fcy.keyframe_points:
    f = int(round(kp.co[0])); v = NEW[f]; kp.co[1] = v; kp.handle_left[1] = v; kp.handle_right[1] = v
fcy.update()
R['keys'] = {f: round(math.degrees(NEW[f]), 2) for f in sorted(NEW) if F1 - 1 <= f <= F2 + 1 or f >= 92}
fs['stow_deg'] = -180
fs['open_motion'] = ('Flip step (r4c 2026-11-17: pano21 + the author\'s door video): about local Y through its origin (R5 riser plane, mid height, '
                     'on the alu bracket arms).  Closed -180 deg: over the T4 tread, placard face to the cabin; frames %d-%d (door 20-50 deg open) it '
                     'rises to -90 deg, standing upright at the stair end, placard face outboard; frames 94-100 tipped outward and down to 0 = deployed' % (F1, F2))
ang = {}
for fr in (0, 40, F1, (F1 + F2) // 2, F2, 70, 93, 97, 100):
    sc.frame_set(fr); vl.update(); zc = door.matrix_world.to_3x3().col[2]
    ang[fr] = (round(math.degrees(math.atan2(zc.x, zc.z)), 1), round(math.degrees(fs.rotation_euler[1]), 2))
R['door_and_step_deg'] = ang
sc.frame_set(0); vl.update()
R['swing_new'] = swing_hits()
newh = {}
for n, per in R['swing_new'].items():
    for on, lst in per.items():
        old = {f: k for f, k in R['swing_old'].get(n, {}).get(on, [])}
        extra = [(f, k) for f, k in lst if k > old.get(f, 0)]
        if extra: newh.setdefault(n, {})[on] = extra[:12]
R['swing_new_vs_old'] = newh
real = [n for n in newh if n != 'INT_EnvOccluder']
if real: R['problems'].append('door swing: new contacts with %s' % ', '.join(sorted(real)[:8]))
sc.frame_set(0); vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
R['out_md5'] = md5f(OUT)
json.dump({'ok': not R['problems'], 'err': '; '.join(R['problems']), 'base_md5': R['base_md5'], 'new_md5': R['out_md5']}, open(OUT + '.json', 'w'), indent=1)
json.dump(R, open(REP, 'w'), indent=1, default=str); print('FS_REKEY_DONE', R['problems'])
