# DO328JET main-door rails swap glitch fix r1 (the author 2026-11-19: "go ahead and work on ... doors glitch").
# Found 2026-11-18 (dr2 clearance sweep): DOOR_MainRails_L (open rails) scales 0 -> 0.041 -> 0.82 -> 1 over frames 90-93 and
# DOOR_MainRailsStowed_L 1 -> 0.96 -> 0.18 -> 0 (v1.86 r3 rails swap).  Both objects sit at location 0 under DOOR_Main_L, whose origin is
# on the door hinge line at STA 0, so the scale keys shrink / grow the rails about a point ~5 m forward of them: for 2-3 frames the
# rails fly in from / out to the nose (up to ~1 m off at frame 92).
# Fix: re-origin both objects at their own bounding-box centre (mesh shifted by -p, object location = p in the parent space); the scale
# keys are untouched, so at scale 1 every vertex stays exactly where it was and the swap happens in place.
# Checks: only the two rails objects change (fingerprints of all others); world vertex positions at frames 0 / 50 / 89 / 90 / 93 / 94 / 100
# unchanged (< 0.01 mm); during the swap (frames 90-93, every 0.25 frame) the bbox centre of each rails object stays within 1 mm of its
# full-size centre (was up to ~5.7 m - at frame 91.5 a half-size rail sat ~3.3 m forward).
#   blender -b <main> --python rails_fix.py -- <out.blend> <report.json>
import bpy, sys, json, hashlib, time, traceback
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'main': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'rev': 'r1'}
NAMES = ['DOOR_MainRails_L', 'DOOR_MainRailsStowed_L']
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def fp(ob):
    if ob.type != 'MESH': return None
    m = ob.data; c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c)
    h = hashlib.md5(c.tobytes() + np.array(ob.matrix_world, np.float32).tobytes() + np.array([len(m.polygons)], np.int64).tobytes())
    h.update(np.array(ob.location, np.float32).tobytes())
    for l in m.uv_layers:
        u = np.zeros(len(m.loops) * 2, np.float32); l.data.foreach_get('uv', u); h.update(u.tobytes())
    return h.hexdigest()[:12]
sc = bpy.context.scene
def world(o, fr):
    sc.frame_set(int(fr), subframe=float(fr) - int(fr))
    m = o.data; c = np.zeros(len(m.vertices) * 3, np.float64); m.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
    M = np.array(o.matrix_world); return c @ M[:3, :3].T + M[:3, 3]
FR_SAME = [0, 50, 89, 90, 93, 94, 100]; FR_SWAP = list(np.arange(90.0, 93.01, 0.25))
try:
    R['main_md5'] = md5(bpy.data.filepath)
    sc.frame_set(0)
    before = {o.name: fp(o) for o in bpy.data.objects}
    O = [bpy.data.objects[n] for n in NAMES]
    ref = {o.name: {fr: world(o, fr) for fr in FR_SAME} for o in O}
    full = {o.name: (world(o, 100) if o.name == 'DOOR_MainRails_L' else world(o, 0)) for o in O}
    def swap_stats(o):
        # the centre of the object's vertices relative to where its full-size copy would be at that frame (door pose of that frame)
        out = []
        for fr in FR_SWAP:
            W = world(o, fr)
            sc.frame_set(int(fr), subframe=float(fr) - int(fr))
            s = o.scale[0]
            if s < 1e-4: continue
            # full-size pose at this frame = the object's mesh with scale 1 under the current parent matrix
            P = np.array(o.parent.matrix_world) @ np.array(o.matrix_parent_inverse) @ np.array(Matrix.Translation(o.location))
            m = o.data; c = np.zeros(len(m.vertices) * 3, np.float64); m.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
            F = c @ P[:3, :3].T + P[:3, 3]
            # drift of the rails' own centre (mesh-local bbox centre) between the actual pose and the full-size pose (world AABB centres
            # are biased for a rotated object, so the local centre is carried through both matrices)
            cl = (c.min(0) + c.max(0)) / 2; Ma = np.array(o.matrix_world)
            cw = Ma[:3, :3] @ cl + Ma[:3, 3]; cf = P[:3, :3] @ cl + P[:3, 3]
            out.append((round(float(fr), 2), round(float(s), 4), round(float(np.linalg.norm(cw - cf) * 1000), 2)))
        return out
    R['swap_before'] = {o.name: swap_stats(o) for o in O}
    for o in O:
        me = o.data
        if me.users != 1: raise RuntimeError('%s mesh is shared (%d users)' % (o.name, me.users))
        c = np.zeros(len(me.vertices) * 3, np.float64); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
        p = Vector(((c.min(0) + c.max(0)) / 2).tolist())
        if any(abs(v) > 1e-9 for v in o.location): raise RuntimeError('%s location is not 0 - unexpected' % o.name)
        me.transform(Matrix.Translation(-p)); me.update()
        o.location = p
        o['rails_pivot_r1'] = ('v1.97 rails swap fix 2026-11-19: origin moved from the DOOR_Main_L origin (hinge line at STA 0) to the mesh bbox '
                               'centre (%.3f, %.3f, %.3f) so the frame 90-93 scale keys swap the rails in place (they flew in / out from up to ~1 m '
                               'forward); scale keys unchanged.' % tuple(p))
        R[o.name + '_pivot'] = [round(v, 4) for v in p]
    sc.frame_set(0); bpy.context.view_layer.update()
    dmax = {}
    for o in O:
        for fr in FR_SAME:
            W = world(o, fr); d = float(np.abs(W - ref[o.name][fr]).max()) if fr in (0, 50, 89, 90, 93, 94, 100) else 0.0
            if o.scale[0] > 1e-4: dmax[o.name + '@%d' % fr] = round(d * 1000, 4)
    R['same_frames_max_mm'] = dmax
    bad = {k: v for k, v in dmax.items() if v > 0.01}
    if bad: R['problems'].append('vertices moved at full scale: %s' % bad)
    R['swap_after'] = {o.name: swap_stats(o) for o in O}
    worst = max((t[2] for v in R['swap_after'].values() for t in v), default=0)
    R['swap_after_worst_mm'] = worst
    if worst > 1.0: R['problems'].append('rails still move during the swap: %.1f mm' % worst)
    sc.frame_set(0)
    after = {o.name: fp(o) for o in bpy.data.objects}
    changed = sorted(n for n in before if before[n] != after.get(n)); new = [n for n in after if n not in before]
    R['objects_changed'] = changed; R['objects_new'] = new
    if changed != sorted(NAMES) or new: R['problems'].append('changed %s new %s' % (changed[:10], new))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['out_md5'] = md5(OUT); R['ok'] = not R['problems']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(REP, 'w'), indent=1); print('RAILS_FIX', R.get('ok'))
