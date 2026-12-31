# DO328JET v1.41 (2026-10-27) - rack r1 (racks moved to the pano: fronts STA 4.507, inboard faces BL +0.327 / -0.326; walkway widened
# behind the rack fronts; observer seat group out 6.3 cm with the LH face) + overhead side trim r2e (roll ends ON the rack front at the
# corner) -> r2f: overhead box sides widened 27 mm (OH_Console outer skin to |BL| 0.327) and the roll moved out with them, dead straight,
# ending on the new rack fronts + visor rail r2 cut at the new rack fronts + visor clip r2: one continuous slide along the rail, 0 = parked
# at the aft end of the side window (pano), 100 = over the windshield at the A-post corner (= old frame 40); no fold-up; carriage merged
# into the swing head.  the author: "You can move the racks as necessary"; "Widen overhead sides"; "Visor looks great"; "Park aft like the pano".
#   blender -b <main copy> --factory-startup --python _v141_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
from mathutils import Vector, Matrix, Quaternion
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'errors': [], 'warn': []}; TAG = P['tag']
bpy.context.scene.frame_set(0)
def obj(n):
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n)
    return o
def fcurves(o):
    ad = o.animation_data
    if not (ad and ad.action): return []
    try: return list(ad.action.fcurves)
    except Exception:
        out = []
        for l in ad.action.layers:
            for s in l.strips:
                for cb in s.channelbags: out += list(cb.fcurves)
        return out
def build_mesh(name, verts, faces, fmat, mats, sharp_deg, weld):
    me = D.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(Vector(v)) for v in verts]; bm.verts.ensure_lookup_table()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld); bm.verts.ensure_lookup_table()
    # remove_doubles keeps one vert per cluster: map every input vert to its survivor by position
    from mathutils import kdtree
    kd = kdtree.KDTree(len(bm.verts))
    for k, v in enumerate(bm.verts): kd.insert(v.co, k)
    kd.balance(); surv = list(bm.verts); idx = [kd.find(Vector(v))[1] for v in verts]
    nf = 0; bad = 0
    for f, k in zip(faces, fmat):
        vv = [surv[idx[i]] for i in f]
        if len(set(vv)) < len(vv): bad += 1; continue
        try:
            fc = bm.faces.new(vv); fc.material_index = k; fc.smooth = True; nf += 1
        except ValueError: bad += 1
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.normal_update(); lim = math.radians(sharp_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > lim: e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in mats: me.materials.append(D.materials.get(mn))
    return me, nf, bad
def replace_mesh(n, j):
    o = obj(n)
    if o is None: return
    if o.type != 'MESH': R['errors'].append('not a mesh ' + n); return
    for mn in j['mats']:
        if D.materials.get(mn) is None: R['errors'].append('material %s (%s)' % (mn, n)); return
    if o.animation_data and o.animation_data.action: R['errors'].append('animated, not replaced ' + n); return
    Mi = o.matrix_world.inverted(); V = [list(Mi @ Vector(v)) for v in j['verts']]
    old = o.data; nm = old.name
    me, nf, bad = build_mesh(nm + '_v141', V, j['faces'], j['fmat'], j['mats'], j['sharp_deg'], j['weld'])
    o.data = me
    if old.users == 0: D.meshes.remove(old)
    me.name = nm; o['detail_v141'] = TAG + j['note']
    R.setdefault('meshes', {})[n] = [len(me.vertices), nf, bad]
    if bad: R['warn'].append('%s: %d faces not created' % (n, bad))
# ---------------------------------------------------------------- 1 racks, floors, trim, rail
for n, j in P['meshes'].items(): replace_mesh(n, j)
# ---------------------------------------------------------------- 1b overhead box sides widened
def console():
    C = P['console']; o = obj('OH_Console')
    if o is None: return
    if o.animation_data and o.animation_data.action: R['errors'].append('console animated'); return
    Mw = o.matrix_world.copy(); Mi = Mw.inverted(); n = 0
    for v in o.data.vertices:
        w = Mw @ v.co
        if abs(w.x) > C['x']: w.x += math.copysign(C['d'], w.x); v.co = Mi @ w; n += 1
    o.data.update(); o['detail_v141'] = TAG + 'overhead box sides widened %.0f mm (outer skin + rim to |BL| %.3f; panels unchanged)' % (C['d'] * 1000, C['x'] + C['d'] + 0.0015)
    R['console'] = {'moved_verts': n, 'verts': len(o.data.vertices)}
console()
# ---------------------------------------------------------------- 1c the widened strip reads as panel face (the author: "Strip becomes panel face")
def deadfront():
    C = P['console']; o = D.objects.get('OH_Console')
    if o is None or 'console' not in R: return
    src = D.materials.get('M_OH_Wall')
    if src is None: R['errors'].append('no M_OH_Wall'); return
    m = D.materials.get('M_OH_DeadFront')
    if m is None:
        m = src.copy(); m.name = 'M_OH_DeadFront'
    col = C['deadfront_rgb']; m.diffuse_color = (col[0], col[1], col[2], 1.0)
    if m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.type == 'BSDF_PRINCIPLED': nd.inputs['Base Color'].default_value = (col[0], col[1], col[2], 1.0)
    me = o.data
    if 'M_OH_DeadFront' not in [s.name for s in me.materials if s]: me.materials.append(m)
    k = [i for i, s in enumerate(me.materials) if s and s.name == 'M_OH_DeadFront'][0]
    Mw = o.matrix_world; n3 = Mw.to_3x3(); n = 0
    for p in me.polygons:
        c = Mw @ p.center; nz = (n3 @ p.normal).normalized().z
        if nz < -0.7 and abs(c.x) > C['x'] - 0.004: p.material_index = k; n += 1
    me.update(); R['deadfront'] = {'faces': n, 'slot': k}
    o['detail_v141'] = o.get('detail_v141', '') + '; widened bottom strip = M_OH_DeadFront (panel navy, texture later)'
deadfront()
# ---------------------------------------------------------------- 2 observer seat group (out with the LH rack face)
dx = Vector((P['observer']['dx'], 0, 0)); R['observer'] = {}
for n in P['observer']['anim']:
    o = obj(n)
    if o is None: continue
    if o.parent is not None: R['errors'].append('parented ' + n); continue
    nk = 0
    for fc in fcurves(o):
        if fc.data_path == 'location':
            for kp in fc.keyframe_points:
                kp.co[1] += dx[fc.array_index]; kp.handle_left[1] += dx[fc.array_index]; kp.handle_right[1] += dx[fc.array_index]; nk += 1
            fc.update()
    o.location = o.location + dx; o['detail_v141'] = TAG + 'observer seat moved out %.3f with the LH rack face (rack r1)' % dx.x
    R['observer'][n] = {'loc_keys': nk}
for n in P['observer']['static']:
    o = obj(n)
    if o is None: continue
    if o.animation_data and o.animation_data.action: R['errors'].append('animated ' + n); continue
    Mi = o.matrix_world.inverted(); Mw = o.matrix_world.copy()
    for v in o.data.vertices: v.co = Mi @ (Mw @ v.co + dx)
    o.data.update(); o['detail_v141'] = TAG + 'moved out %.3f with the LH rack face (rack r1)' % dx.x; R['observer'][n] = 'verts'
# ---------------------------------------------------------------- 3 visor slide r1
VS = P['visor_slide']; F0, F1 = VS['frames']; R['visor'] = {}
def set_keys(o, path, vals_by_frame, n_comp):
    fcs = [fc for fc in fcurves(o) if fc.data_path == path]
    if len(fcs) != n_comp: R['errors'].append('%s %s: %d fcurves' % (o.name, path, len(fcs))); return 0
    n = 0
    for fc in fcs:
        kps = {int(round(kp.co[0])): kp for kp in fc.keyframe_points}
        for f in range(F0, F1 + 1):
            if f not in kps: R['errors'].append('%s %s[%d]: no key at %d' % (o.name, path, fc.array_index, f)); return n
        # sanity: the new windshield pose (frame 100) is the old frame-40 pose
        d = abs(kps[40].co[1] - vals_by_frame[100][fc.array_index])
        if d > 1e-5: R['errors'].append('%s %s[%d]: frame 100 != old frame 40 (%.6f)' % (o.name, path, fc.array_index, d)); return n
        vals = {f: vals_by_frame[f][fc.array_index] for f in range(F0, F1 + 1)}
        for f in range(F0, F1 + 1):
            kp = kps[f]; v = vals[f]
            kp.co[1] = v; kp.interpolation = 'LINEAR'; kp.handle_left_type = 'VECTOR'; kp.handle_right_type = 'VECTOR'
            kp.handle_left = (f - 0.3, v); kp.handle_right = (f + 0.3, v); n += 1
        fc.update()
    return n
for sd in 'LR':
    K = VS[sd]; m = obj('CKPT_Visor_%s_Mount' % sd); v = obj('CKPT_Visor_%s' % sd); car = obj('CKPT_Visor_%s_Car' % sd)
    if m is None or v is None: continue
    if m.parent is not None or v.parent != m: R['errors'].append('visor hierarchy ' + sd); continue
    loc = {int(f): k['mount_loc'] for f, k in K.items()}; qm = {int(f): k['mount_q'] for f, k in K.items()}; qv = {int(f): k['visor_q'] for f, k in K.items()}
    r = {'mount_loc': set_keys(m, 'location', loc, 3), 'mount_q': set_keys(m, 'rotation_quaternion', qm, 4), 'visor_q': set_keys(v, 'rotation_quaternion', qv, 4)}
    # carriage (static object, at the A-post corner) merged into the swing head so it slides with it: evaluate the head at frame 100
    # (= the old frames 0-40 corner pose, where the carriage sits)
    bpy.context.scene.frame_set(100); bpy.context.view_layer.update()
    if car is not None and not R['errors']:
        Mi = m.matrix_world.inverted(); Wc = car.matrix_world
        k_mat = [i for i, s in enumerate(m.data.materials) if s and s.name == 'M_PM_SpotBlack']
        if not k_mat: R['errors'].append('mount has no M_PM_SpotBlack ' + sd)
        else:
            bm = bmesh.new(); bm.from_mesh(m.data); n0 = len(bm.verts)
            cme = car.data; nv = [bm.verts.new(Mi @ (Wc @ p.co)) for p in cme.vertices]; nf = 0
            for p in cme.polygons:
                try:
                    fc = bm.faces.new([nv[i] for i in p.vertices]); fc.material_index = k_mat[0]; fc.smooth = False; nf += 1
                except ValueError: pass
            bm.to_mesh(m.data); bm.free(); m.data.update()
            D.objects.remove(car, do_unlink=True); r['car_merged_faces'] = nf
    m['detail_v141'] = TAG + 'visor clip r2: visor_%s 0 = parked at the aft end of the side window (STA %.3f, pano) -> 100 = over the windshield at the A-post corner; slides along the rail, panel follows it (flip %.0f -> 69 deg); carriage merged in' % (sd.lower(), VS['sta_park'], VS['flip_park'])
    v['detail_v141'] = TAG + 'visor clip r2 (see the mount)'
    R['visor'][sd] = r
for f in (0, 50, 100):
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    for sd in 'LR':
        m = D.objects.get('CKPT_Visor_%s_Mount' % sd)
        if m: R['visor'][sd]['f%d' % f] = [round(x, 4) for x in m.matrix_world.translation]
bpy.context.scene.frame_set(0)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=1); print('V141', R['errors'], R['warn'][:5])
