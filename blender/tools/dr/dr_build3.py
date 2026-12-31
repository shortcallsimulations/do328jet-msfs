# Door-area pass r3 (2026-11-17, the author on the photo-match sheet: "Go ahead for the rebuild"): the OPEN-pose rails DOOR_MainRails_L rebuilt
# from the photo match (camera solved on the author's open-airstair photo; parts attached to our own door / stair / frame geometry):
#   aft rail ~12 cm higher, no post: up-turned top end + bracket on the aft jamb, straight to the free end (dark plug), strut to the aft
#   side-plate top edge (~3rd step); forward rail = narrow inverted U (chrome leg standing on the forward arm, black grip leg down to a
#   bracket on the forward jamb, top ~WL 2.33); white hinge arms on both sides (jamb pivot ~WL 2.21 -> side-plate outer face, mirrored
#   about STA 5.48); D-shaped hinge ears with an oval hole outside both side plates at the top step.
# Geometry comes in WORLD coordinates at frame 100 (r3_parts.json, cloud gen_r3.py) and is converted to the rail's local space here.
# Only DOOR_MainRails_L changes (+ an M_StairWhite slot; optional swap retime of the two rail actions with --swap N).  Fingerprint check of
# every other object; clash report frames 76-100 (when the open rails show).  Saves a REVIEW COPY + swap-ready .json; main never saved.
#   blender -b <dr_r2.blend> --python dr_build3.py -- <main.blend> <r3_parts.json> <out.blend> <report.json> [--swap N]
# r3c: --swap N = frame where the open rails reach full scale (ramp N-3..N); clash report also for the stowed rails while they show.
import bpy, bmesh, sys, os, json, time, hashlib, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, PARTS, OUT, REP = a[:4]
SWAP = int(a[a.index('--swap') + 1]) if '--swap' in a else None
D = bpy.data; sc = bpy.context.scene
R = {'src': os.path.basename(D.filepath), 't0': time.strftime('%H:%M:%S'), 'problems': [], 'swap_retime': SWAP}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['src_md5'] = md5f(D.filepath); R['main_md5'] = md5f(MAIN); R['parts_md5'] = md5f(PARTS)
RAIL, STOW = 'DOOR_MainRails_L', 'DOOR_MainRailsStowed_L'
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(s.material.name if s.material else '' for s in o.material_slots),
            tuple(round(x, 5) for r in o.matrix_world for x in r))
def fcurves_of(act):
    out = []
    for L in getattr(act, 'layers', []):
        for st in L.strips:
            for cb in getattr(st, 'channelbags', []): out += list(cb.fcurves)
    return out
def keys(n):
    o = D.objects[n]; act = o.animation_data.action if o.animation_data else None
    return {f'{fc.data_path}[{fc.array_index}]': [(round(k.co[0], 2), round(k.co[1], 4), k.interpolation) for k in fc.keyframe_points] for fc in (fcurves_of(act) if act else []) if 'scale' in fc.data_path}
sc.frame_set(0)
FP0 = {o.name: fp(o) for o in D.objects if o.library is None and o.name != RAIL}
R['keys_before'] = {n: keys(n) for n in (RAIL, STOW)}
# ---------------- swap retime (optional): the open rails (fixed-structure attachments) only once the door is fully open.  The scale curves
# are baked per frame (0..100, 3-frame ramp 77->80); every key takes the value of the key SHIFT frames earlier (ramp -> SWAP-3..SWAP).
if SWAP is not None:
    for n in (RAIL, STOW):
        o_ = D.objects[n]
        for fc in fcurves_of(o_.animation_data.action):
            if 'scale' not in fc.data_path: continue
            kp = sorted(fc.keyframe_points, key=lambda k: k.co[0]); fr = [int(round(k.co[0])) for k in kp]; vals = [k.co[1] for k in kp]
            if fr != list(range(fr[0], fr[0] + len(fr))): R['problems'].append('scale keys not per-frame on ' + n); continue
            step = [i for i in range(1, len(vals)) if abs(vals[i] - vals[i - 1]) > 1e-6]; end = max(step) if step else 0
            shift = SWAP - fr[end]
            for i, k in enumerate(kp):
                v = vals[max(0, i - shift)]; k.co[1] = v; k.handle_left[1] = v; k.handle_right[1] = v
            fc.update()
    R['keys_after'] = {n: keys(n) for n in (RAIL, STOW)}
    FP0.pop(STOW, None)
sc.frame_set(100)
o = D.objects[RAIL]; me = o.data
if me.users != 1: R['problems'].append('rail mesh shared')
if abs(o.matrix_world.to_scale()[0] - 1) > 1e-4: R['problems'].append('rail scale at frame 100 != 1')
Minv = o.matrix_world.inverted()
P = json.load(open(PARTS))['parts']
mats = [s.material.name if s.material else '' for s in o.material_slots]
for mname in sorted({p['mat'] for p in P}):
    if mname not in mats:
        me.materials.append(D.materials[mname]); mats.append(mname)
R['slots'] = mats
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV_TEX'); part_of_face = []
for pi, p in enumerate(P):
    vs = [bm.verts.new((Minv @ Vector(v))[:]) for v in p['v']]; fs = []
    for f in p['f']:
        try: fs.append(bm.faces.new([vs[i] for i in f]))
        except ValueError: R['problems'].append('dup face in ' + p['name'])
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    for f in fs:
        f.material_index = mats.index(p['mat']); f.smooth = bool(p['smooth'])
        for l in f.loops: l[uvl].uv = p['uv']
    part_of_face += [pi] * len(fs)
old = {'nv': len(me.vertices), 'nf': len(me.polygons)}
bm.to_mesh(me); bm.free(); me.update()
R['mesh'] = {'old': old, 'new': {'nv': len(me.vertices), 'nf': len(me.polygons)}, 'uv_layers': [u.name for u in me.uv_layers]}
o['rail_r5'] = ('door-area pass r3 2026-11-17 (the author: "Go ahead for the rebuild" on the photo-match sheet): open-pose rails rebuilt from the '
                'photo match - aft rail ~12 cm higher, no post, up-turned end + jamb bracket, strut to the side-plate edge; forward narrow '
                'inverted U with black grip to a jamb bracket; white hinge arms both sides (jamb pivot WL 2.21 -> side plate); D hinge ears '
                'with an oval hole outside both side plates. Positions ESTIMATED from one photo (~5 cm).')
o['detail'] = 'Handrails, OPEN pose (r3 photo match): see rail_r5'
# ---------------- every other object unchanged
sc.frame_set(0)
FP1 = {ob.name: fp(ob) for ob in D.objects if ob.library is None and ob.name != RAIL and ob.name in FP0}
diff = [n for n in FP0 if FP0[n] != FP1.get(n)]
if diff: R['problems'].append('other objects changed: ' + ', '.join(diff[:10]))
R['n_checked'] = len(FP0)
# ---------------- clash report: the open rails vs nearby objects while they show (frames 76-100)
names = [p['name'] for p in P]
dg = bpy.context.evaluated_depsgraph_get(); R['clash'] = {}
near = None
for fr in (76, 78, 80, 82, 84, 86, 88, 90, 91, 92, 93, 94, 96, 100):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
    if o.matrix_world.to_scale()[0] < 0.5: R['clash'][fr] = 'rails hidden'; continue
    M = o.matrix_world; V = [M @ v.co for v in me.vertices]; F = [list(p.vertices) for p in me.polygons]; bv = BVHTree.FromPolygons(V, F)
    lo = Vector([min(v[i] for v in V) for i in range(3)]) - Vector((0.1, 0.1, 0.1)); hi = Vector([max(v[i] for v in V) for i in range(3)]) + Vector((0.1, 0.1, 0.1))
    hits = {}
    for ob in D.objects:
        if ob.type != 'MESH' or ob.name in (RAIL, STOW) or ob.hide_render or ob.name.startswith(('COLLISION_', 'REF_', 'CUT_', 'INT_EnvOccluder')): continue
        if ob.matrix_world.to_scale().length < 1e-4: continue
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        if any(max(c[i] for c in bb) < lo[i] or min(c[i] for c in bb) > hi[i] for i in range(3)): continue
        ev = ob.evaluated_get(dg); m2 = ev.to_mesh(); M2 = ob.matrix_world
        b2 = BVHTree.FromPolygons([M2 @ v.co for v in m2.vertices], [list(p.vertices) for p in m2.polygons]); ev.to_mesh_clear()
        ov = bv.overlap(b2)
        if ov:
            parts = sorted({names[part_of_face[i]] for i, _ in ov})
            hits[ob.name] = {'pairs': len(ov), 'parts': parts}
    R['clash'][fr] = hits
R['clash_stowed'] = {}
so = D.objects[STOW]
for fr in (78, 80, 82, 84, 86, 88, 90, 92):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
    if so.matrix_world.to_scale()[0] < 0.5: R['clash_stowed'][fr] = 'hidden'; continue
    M = so.matrix_world; V = [M @ v.co for v in so.data.vertices]; bv = BVHTree.FromPolygons(V, [list(p.vertices) for p in so.data.polygons]); hits = {}
    for ob in D.objects:
        if ob.type != 'MESH' or ob.name in (RAIL, STOW) or ob.hide_render or ob.name.startswith(('COLLISION_', 'REF_', 'CUT_', 'INT_EnvOccluder')) or ob.parent == D.objects['DOOR_Main_L'] or ob.name == 'DOOR_Main_L': continue
        if ob.matrix_world.to_scale().length < 1e-4: continue
        ev = ob.evaluated_get(dg); m2 = ev.to_mesh(); M2 = ob.matrix_world
        b2 = BVHTree.FromPolygons([M2 @ v.co for v in m2.vertices], [list(p.vertices) for p in m2.polygons]); ev.to_mesh_clear()
        ov = bv.overlap(b2)
        if ov: hits[ob.name] = len(ov)
    R['clash_stowed'][fr] = hits
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
R['out_md5'] = md5f(OUT); R['t1'] = time.strftime('%H:%M:%S')
json.dump({'ok': not R['problems'], 'err': '; '.join(R['problems']), 'base_md5': R['main_md5'], 'new_md5': R['out_md5']}, open(OUT + '.json', 'w'), indent=1)
json.dump(R, open(REP, 'w'), indent=1); print('DR_BUILD3_DONE', R['problems'])
