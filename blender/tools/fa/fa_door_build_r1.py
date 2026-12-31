# DO328JET jump seat + cockpit doorway shift r1 (2026-11-16; the author: "Yes" to moving the seat and the doorway's LH edge after the calibrated
# D-CIRJ entrance-pano match - claude/fa_rail_r1_status.md).  Background on the r2 review copy (fa_rail_r2.blend = main 8f29f9bc + seat r1 +
# rail r2), saves a NEW review copy (+ <out>.json with base_md5 = the MAIN the chain started from, for tools\ck\v112\_v112_swap.py).
#   blender -b <fa_rail_r2.blend> --python fa_door_build_r1.py -- <main.blend> <out.blend>
# Pano (front face, 1792 px, f 896, pose_ent21): seat headrest / back / pan inboard edges BL 0.192-0.198, EXIT sign centre 0.329 (ours 0.43),
# doorway edge 0.198 (ours 0.257) -> seat assembly -0.095 in BL (EXIT centre -> 0.335), doorway LH edge -0.065 (jamb trim inner face 0.1925,
# leaf edge 0.192; the seat's side face 0.195 - from the cabin the seat side and the jamb read as one doorway edge, as in the pano).
#   - seat: CAB_FASeatUnit, CAB_FASeatCushions, CAB_FASeatPan, CAB_ExitSignFA, CAB_FA_InfoPanel, CAB_FA_INFO_EXIT/FSB/NS/OCC moved (object
#     location); CAB_FASeatPanel: the components on the seat (not the placard frame on the partition at BL 0.68-0.78) moved in the mesh;
#     the top housing re-fitted to the ceiling liner at the new BL (verts above WL 3.35 follow the liner change).
#   - doorway: CAB_PartitionFwd_cut (the partition's Boolean cutter) LH verts, CAB_FCD_JambL (location), CAB_FCD_Head / CAB_FCD_Sill LH-end
#     verts (BL > 0.19; the threshold's LH end stops at the seat side 0.194), CAB_FCD_Door CLOSED location key 0.257 -> 0.192 (+ children);
#     the open key (-0.263) stays, so the open leaf sits in the pocket exactly as before.
import bpy, bmesh, sys, os, json, math, time, hashlib, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[0], a[1]
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': []}
DS, DD = -0.095, -0.065                                   # seat side face 0.195, door leaf edge 0.192 (3 mm clear), jamb inner face 0.1925
SEAT_OBJ = ['CAB_FASeatUnit', 'CAB_FASeatCushions', 'CAB_FASeatPan', 'CAB_ExitSignFA', 'CAB_FA_InfoPanel', 'CAB_FA_INFO_EXIT', 'CAB_FA_INFO_FSB', 'CAB_FA_INFO_NS', 'CAB_FA_INFO_OCC']
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp():
    out = {}
    for o in D.objects:
        e = [o.type, tuple(round(x, 5) for r in o.matrix_world for x in r), tuple(s.material.name if s.material else '' for s in o.material_slots)]
        if o.type == 'MESH':
            co = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); e += [len(o.data.vertices), hashlib.md5(np.round(co, 5).tobytes()).hexdigest()]
        out[o.name] = tuple(e)
    return out
def world_bvh(o, frame=None):
    if frame is not None: sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world.copy()
    vs = [mw @ v.co for v in me.vertices]; fs = [list(p.vertices) for p in me.polygons]; ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs, epsilon=0.0)
def fcurves(act):
    try: return list(act.fcurves)
    except Exception: return [c for l in act.layers for s in l.strips for cb in s.channelbags for c in cb.fcurves]
try:
    R['src_md5'] = md5f(D.filepath); R['base_md5'] = md5f(MAINF)
    J2 = json.load(open(D.filepath + '.json'))
    if J2.get('new_md5') != R['src_md5'] or J2.get('base_md5') != R['base_md5']: R['problems'].append('chain: fa_rail_r2 json does not match (src / main)')
    sc.frame_set(0); F0 = fp()
    for n in SEAT_OBJ + ['CAB_FASeatPanel', 'CAB_FCD_JambL', 'CAB_FCD_Head', 'CAB_FCD_Sill', 'CAB_FCD_Door', 'CAB_PartitionFwd_cut']:
        if D.objects.get(n) is None: R['problems'].append('missing ' + n)
    for n in SEAT_OBJ + ['CAB_FCD_JambL']:
        o = D.objects[n]
        if o.animation_data and o.animation_data.action and any(c.data_path == 'location' for c in fcurves(o.animation_data.action)): R['problems'].append('%s has location keys' % n)
    if R['problems']: raise RuntimeError(str(R['problems']))
    # ---------------------------------------------------------------- baseline clashes (seat vs doorway / door, door vs doorway) frames 0..100
    SEATS = ['CAB_FASeatUnit', 'CAB_FASeatCushions', 'CAB_FASeatPan', 'CAB_FASeatPanel']
    DOOR = ['CAB_FCD_Door', 'CAB_FCD_Upper', 'CAB_FCD_Flap', 'CAB_FCD_FlapFrame', 'CAB_FCD_KeyCyl', 'CKPT_FCD_Knob']
    FIX = ['CAB_FCD_JambL', 'CAB_FCD_Head', 'CAB_FCD_Sill', 'CAB_PartitionFwd', 'CAB_FCD_PocketSkin', 'CAB_Liner', 'CAB_FA_Panel', 'DOOR_MainRailsStowed_L', 'CAB_FloorBeams', 'CAB_Floor']
    def clash(frames, pairs):
        out = {}
        for f in frames:
            sc.frame_set(f); B = {}
            def bv(n):
                if n not in B: B[n] = world_bvh(D.objects[n])
                return B[n]
            for p, q in pairs:
                if D.objects.get(p) is None or D.objects.get(q) is None: continue
                k = len(bv(p).overlap(bv(q)))
                if k: out.setdefault(str(f), {})[p + '|' + q] = k
        sc.frame_set(0); return out
    PAIRS = [(s, d) for s in SEATS for d in DOOR + FIX if d not in ('CAB_FA_Panel',)] + [(d, x) for d in DOOR for x in ('CAB_FCD_JambL', 'CAB_FCD_Head', 'CAB_FCD_Sill', 'CAB_FCD_PocketSkin', 'CAB_PartitionFwd')]
    FRD = [0, 10, 25, 50, 75, 100]
    R['clash_old'] = clash(FRD, PAIRS)
    # ---------------------------------------------------------------- ceiling liner z above a point (evaluated scene, CAB_Liner only)
    dg = bpy.context.evaluated_depsgraph_get(); lin = world_bvh(D.objects['CAB_Liner'])
    def ceil_z(bl, sta):
        loc, n, i, d = lin.ray_cast(Vector((bl, sta, 3.0)), Vector((0, 0, 1)), 1.5)
        return None if loc is None else loc.z
    # ---------------------------------------------------------------- A. seat assembly
    topfix = {}
    for n in ('CAB_FASeatUnit', 'CAB_FASeatPanel'):
        o = D.objects[n]; mw = o.matrix_world; dz = {}
        for v in o.data.vertices:
            w = mw @ v.co
            if w.z > 3.35:
                z0, z1 = ceil_z(w.x, w.y), ceil_z(w.x + DS, w.y)
                if z0 is not None and z1 is not None: dz[v.index] = z1 - z0
        topfix[n] = dz
    R['top_dz'] = {n: (len(d), round(min(d.values()), 4) if d else None, round(max(d.values()), 4) if d else None) for n, d in topfix.items()}
    # SeatPanel: move the components on the seat (bbox max BL < 0.66), keep the placard frame on the partition
    o = D.objects['CAB_FASeatPanel']; me = o.data; mwi = o.matrix_world.inverted(); mw = o.matrix_world
    par = list(range(len(me.vertices)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for p in me.polygons:
        vs = list(p.vertices)
        for v in vs[1:]:
            x, y = find(vs[0]), find(v)
            if x != y: par[x] = y
    grp = {}
    for v in me.vertices: grp.setdefault(find(v.index), []).append(v.index)
    moved = 0; kept = 0
    for g in grp.values():
        if max((mw @ me.vertices[i].co).x for i in g) < 0.66:
            for i in g:
                w = mw @ me.vertices[i].co; w.x += DS; w.z += topfix['CAB_FASeatPanel'].get(i, 0.0); me.vertices[i].co = mwi @ w
            moved += 1
        else: kept += 1
    R['seatpanel_components'] = {'moved': moved, 'kept': kept}
    o = D.objects['CAB_FASeatUnit']; me = o.data; mw = o.matrix_world; mwi = mw.inverted()
    for i, dzv in topfix['CAB_FASeatUnit'].items():
        w = mw @ me.vertices[i].co; w.z += dzv; me.vertices[i].co = mwi @ w
    me.update()
    for n in SEAT_OBJ:
        o = D.objects[n]
        if o.parent is not None: R['problems'].append('%s has a parent' % n)
        o.location.x += DS
    # riders: parts of merged objects that sit on the seat unit - the FA EXIT sign's lit letters (CAB_LitExit, 97 faces) and the pictogram
    # plates on the housing's aft face (CAB_PictoStrips, 4 decal quads).  Moved with the seat (verts in a box around each).
    def shift_box(n, lo, hi, dx, expect):
        o = D.objects[n]; mw = o.matrix_world; mwi = mw.inverted(); k = 0
        for v in o.data.vertices:
            w = mw @ v.co
            if all(lo[i] <= w[i] <= hi[i] for i in range(3)): w.x += dx; v.co = mwi @ w; k += 1
        o.data.update()
        if k != expect: R['problems'].append('%s: %d verts in the seat box (expected %d)' % (n, k, expect))
        return k
    R['riders'] = {'CAB_LitExit': shift_box('CAB_LitExit', (0.38, 5.08, 3.12), (0.50, 5.10, 3.18), DS, 150),
                   'CAB_PictoStrips': shift_box('CAB_PictoStrips', (0.60, 5.10, 3.26), (0.66, 5.115, 3.40), DS, 16)}
    # ---------------------------------------------------------------- B. doorway
    def shift_verts(n, pred, dx):
        o = D.objects[n]; mw = o.matrix_world; mwi = mw.inverted(); k = 0
        for v in o.data.vertices:
            w = mw @ v.co
            if pred(w): w.x += dx; v.co = mwi @ w; k += 1
        o.data.update(); return k
    R['doorway'] = {'cutter': shift_verts('CAB_PartitionFwd_cut', lambda w: w.x > 0.2, DD), 'head': shift_verts('CAB_FCD_Head', lambda w: w.x > 0.19, DD),
                    'sill': 0}
    o = D.objects['CAB_FCD_Sill']; mw = o.matrix_world; mwi = mw.inverted(); k = 0
    for v in o.data.vertices:                                  # the threshold's LH end stops at the seat's side face (was at the old seat edge too)
        w = mw @ v.co
        if w.x > 0.19: w.x = min(w.x + DD, 0.194); v.co = mwi @ w; k += 1
    o.data.update(); R['doorway']['sill'] = k
    D.objects['CAB_FCD_JambL'].location.x += DD
    fd = D.objects['CAB_FCD_Door']; keys = []
    for c in fcurves(fd.animation_data.action):
        if c.data_path == 'location' and c.array_index == 0:
            for kp in c.keyframe_points:                       # only the CLOSED key: the open position (pocket depth) stays
                if kp.co[0] < 0.5: kp.co[1] += DD; kp.handle_left[1] += DD; kp.handle_right[1] += DD
                keys.append((round(kp.co[0]), round(kp.co[1], 4)))
            c.update()
    R['door_keys'] = keys
    if len(keys) < 2: R['problems'].append('door location keys not found')
    bpy.context.view_layer.update(); sc.frame_set(1); sc.frame_set(0)
    # ---------------------------------------------------------------- checks
    def bbox(n):
        o = D.objects[n]; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
        V = np.array([(mw @ v.co)[:] for v in me.vertices]); ev.to_mesh_clear(); return [np.round(V.min(0), 4).tolist(), np.round(V.max(0), 4).tolist()]
    R['bbox'] = {n: bbox(n) for n in ('CAB_FASeatUnit', 'CAB_FASeatCushions', 'CAB_FASeatPan', 'CAB_ExitSignFA', 'CAB_FCD_JambL', 'CAB_FCD_Door', 'CAB_FCD_Head', 'CAB_FCD_Sill')}
    sc.frame_set(100); R['bbox_door_open'] = bbox('CAB_FCD_Door'); sc.frame_set(0)
    # doorway opening through the evaluated partition: ray along -STA at mid height
    pb = world_bvh(D.objects['CAB_PartitionFwd']); op = []
    for bl in np.arange(0.10, 0.32, 0.005):
        loc, n_, i_, d_ = pb.ray_cast(Vector((float(bl), 5.2, 2.6)), Vector((0, -1, 0)), 0.5)
        op.append((round(float(bl), 3), loc is not None))
    edge = [b for b, h in op if h]; R['opening_lh_edge'] = min(edge) if edge else None
    R['clash_new'] = clash(FRD, PAIRS)
    worse = []
    for f, row in R['clash_new'].items():
        for k, v in row.items():
            if v > R['clash_old'].get(f, {}).get(k, 0): worse.append((f, k, R['clash_old'].get(f, {}).get(k, 0), v))
    R['clash_worse'] = worse
    # accepted: the closed leaf's LH 2 mm runs into the seat's side (the seat side is the doorway edge from the cabin); report, do not block
    CONTACT = ('CAB_FCD_JambL', 'CAB_Floor', 'CAB_FloorBeams', 'CAB_Liner', 'CAB_PartitionFwd')     # seat contacts (base on the floor, back on the partition, top at the liner, jamb inside the unit)
    def is_block(w):
        p, q = w[1].split('|')
        if p in SEATS and q in CONTACT: return False
        if p in SEATS and q == 'CAB_FCD_Sill': return False          # the seat base sits on the threshold's end (contact)
        return True
    blocking = [w for w in worse if is_block(w)]
    R['clash_blocking'] = blocking
    if blocking: R['problems'].append('new clashes: %s' % blocking[:6])
    F1 = fp(); R['changed'] = sorted(k for k in set(F0) | set(F1) if F0.get(k) != F1.get(k))
    allowed = set(SEAT_OBJ) | {'CAB_FASeatPanel', 'CAB_FCD_JambL', 'CAB_FCD_Head', 'CAB_FCD_Sill', 'CAB_PartitionFwd_cut', 'CAB_FCD_Door', 'CAB_FCD_Upper', 'CAB_FCD_Flap',
                               'CAB_FCD_FlapFrame', 'CAB_FCD_FlapClick', 'CAB_FCD_DoorPlacard', 'CAB_FCD_KeyClick', 'CAB_FCD_KeyCyl', 'CKPT_FCD_Knob', 'CKPT_FCD_KnobClick',
                               'CAB_LitExit', 'CAB_PictoStrips'}
    nz = {}                                                     # report: other objects with verts in the strip the seat now covers
    for o in D.objects:
        if o.type != 'MESH' or o.name in allowed or o.name.startswith(('FUS_', 'REF_', 'CUT', 'BAKE_', 'INT_Env')): continue
        mw = o.matrix_world
        k = sum(1 for v in o.data.vertices if (lambda w: 0.195 <= w.x < 0.29 and 4.985 <= w.y <= 5.2085 and 1.71 <= w.z <= 3.6)(mw @ v.co))
        if k: nz[o.name] = k
    R['new_zone_others'] = nz
    if set(R['changed']) - allowed: R['problems'].append('other objects changed: %s' % sorted(set(R['changed']) - allowed)[:10])
    for n in SEAT_OBJ + ['CAB_FASeatPanel']: D.objects[n]['fa_shift_r1'] = 'BL %+.3f (entrance pano match 2026-11-16)' % DS
    for n in ('CAB_FCD_JambL', 'CAB_FCD_Head', 'CAB_FCD_Sill', 'CAB_FCD_Door', 'CAB_PartitionFwd_cut'): D.objects[n]['fcd_lh_r1'] = 'LH doorway edge BL %+.3f (entrance pano match 2026-11-16)' % DD
    if R['problems']: raise RuntimeError(str(R['problems']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('FA_DOOR_BUILD_DONE', R.get('ok'))
