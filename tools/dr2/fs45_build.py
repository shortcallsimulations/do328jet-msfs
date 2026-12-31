# DO328JET door round dr2 r2 = r1 (side-jamb lining) + flip-step panel +45 mm (open item from v1.87: pano21 shows the panel ~4.5 cm
# taller and the placards ~4.5 cm higher than ours; the author 2026-11-18 door list "flip step +4.5 cm").
# Edits (frozen objects, door-round request): DOOR_MainFlipStep_L + its child DOOR_MainFlipStepUnder_L, done in the DEPLOYED pose (frame 100,
# panel flat, long axis = world +X away from the hinge):
#   x <= 2.320 (hinge brackets, alu)          unchanged
#   2.320 < x < 2.561 (tread with its ribs)    stretched uniformly x1.1867 (rib pitch 40 -> 47.5 mm)
#   x >= 2.561 (yellow / black nose strip)     +45 mm
#   placard faces (M_Placard*) on the underside: +45 mm rigid (white underside stretched like the tread)
# Same vertex counts / faces / UVs / materials; mapped back through each object's frame-100 world matrix (rigid with the door).
# Checks: deployed length; triangle-overlap sweep frames 0-100 of the flip step pair against the door parts (per frame) and the static
# objects near the door, BEFORE (r1 as built) and AFTER -> only NEW contacts count; every other object unchanged (fingerprints).
#   blender -b <dr2_r1.blend> --python fs45_build.py -- <out.blend> <report.json>
import bpy, bmesh, sys, os, json, hashlib, time, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'src': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'rev': 'r2'}
X0, X1, D = 2.320, 2.561, 0.045
K = (X1 + D - X0) / (X1 - X0)
FS, FU = 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L'
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def fp(ob):
    if ob.type != 'MESH': return None
    m = ob.data; c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c)
    h = hashlib.md5(c.tobytes() + np.array(ob.matrix_world, np.float32).tobytes() + np.array([len(m.polygons)], np.int64).tobytes())
    for l in m.uv_layers:
        u = np.zeros(len(m.loops) * 2, np.float32); l.data.foreach_get('uv', u); h.update(u.tobytes())
    return h.hexdigest()[:12]
sc = bpy.context.scene
def world_bvh(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    if me is None or not len(me.polygons): ev.to_mesh_clear(); return None
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(ev.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); ev.to_mesh_clear(); return t
def sweep(tag):
    """triangle-pair overlaps of the flip step pair vs door parts (per frame) and static objects near the door"""
    sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    door_parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('DOOR_Main') and o.name not in (FS, FU)]
    lo, hi = Vector((0.3, 4.6, 0.4)), Vector((3.7, 6.4, 3.8))
    static = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name.startswith('DOOR_Main') or o.name.startswith('INT_EnvOccluder'): continue
        if any(c.name.startswith('CUT') for c in o.users_collection): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mn = Vector([min(b[i] for b in bb) for i in range(3)]); mx = Vector([max(b[i] for b in bb) for i in range(3)])
        if any(mx[i] < lo[i] or mn[i] > hi[i] for i in range(3)): continue
        if o.animation_data and o.animation_data.action: continue        # animated non-door objects: skip (not near the door path)
        static.append(o)
    sb = {o.name: world_bvh(o, dg) for o in static}
    out = {}
    for fr in range(0, 101):
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
        fb = [t for t in (world_bvh(bpy.data.objects[FS], dg), world_bvh(bpy.data.objects[FU], dg)) if t]
        for o in door_parts:
            t = world_bvh(o, dg)
            if t is None: continue
            n = sum(len(f.overlap(t)) for f in fb)
            if n: out.setdefault(o.name, {})[fr] = n
        for nm, t in sb.items():
            if t is None: continue
            n = sum(len(f.overlap(t)) for f in fb)
            if n: out.setdefault(nm, {})[fr] = n
    sc.frame_set(0)
    R['static_n_' + tag] = len(static)
    return out
try:
    R['src_md5'] = md5(bpy.data.filepath)
    before = {o.name: fp(o) for o in bpy.data.objects}
    base = sweep('before')
    sc.frame_set(100); dg = bpy.context.evaluated_depsgraph_get()
    info = {}
    for nm in (FS, FU):
        o = bpy.data.objects[nm]; M = o.matrix_world.copy(); Mi = M.inverted(); me = o.data
        if me.users != 1: raise RuntimeError(nm + ' mesh shared')
        plac = set()
        for p in me.polygons:
            mn = o.material_slots[p.material_index].material.name if o.material_slots[p.material_index].material else ''
            if mn.startswith('M_Placard'): plac.update(p.vertices)
        xs_b = []; xs_a = []
        for v in me.vertices:
            w = M @ v.co; x = w.x; xs_b.append(x)
            if v.index in plac: nx = x + D
            elif x <= X0: nx = x
            elif x < X1: nx = X0 + (x - X0) * K
            else: nx = x + D
            v.co = Mi @ Vector((nx, w.y, w.z)); xs_a.append(nx)
        me.update()
        info[nm] = {'x_before': [round(min(xs_b), 4), round(max(xs_b), 4)], 'x_after': [round(min(xs_a), 4), round(max(xs_a), 4)], 'placard_verts': len(plac)}
        o['fs45'] = 'dr2 r2 2026-11-18: panel +45 mm at the free end (tread x%.4f between deployed x %.3f-%.3f, nose strip / placards +45 mm), pano21 v1.87 finding' % (K, X0, X1)
    R['edit'] = info
    sc.frame_set(0)
    aft = sweep('after')
    new = {}
    for nm, d in aft.items():
        for fr, n in d.items():
            if n > base.get(nm, {}).get(fr, 0): new.setdefault(nm, {})[fr] = (base.get(nm, {}).get(fr, 0), n)
    R['contacts_before'] = {k: {'frames': [min(v), max(v)], 'n': len(v)} for k, v in base.items()}
    R['new_contacts'] = {k: {'frames': sorted(v)[:12], 'n_frames': len(v)} for k, v in new.items()}
    if new: R['problems'].append('new contacts: %s' % list(new.keys()))
    after = {o.name: fp(o) for o in bpy.data.objects}
    changed = [n for n in before if before[n] != after.get(n)]
    R['objects_changed'] = changed
    if sorted(changed) != sorted([FS, FU]): R['problems'].append('unexpected changes: %s' % changed)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['out_md5'] = md5(OUT); R['ok'] = not R['problems']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(REP, 'w'), indent=1); print('FS45', R.get('ok'))
