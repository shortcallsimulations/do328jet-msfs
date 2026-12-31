# CONTROLS texture set r1 (2026-11-25; the author: "Go for all three" - rudder pedals detail + texture, column boots, yoke switch parts).
# Background on the main; saves a REVIEW / SWAP COPY (+ .json report, swap manifest keys ok / base_md5 / new_md5).  Main never saved.
#   blender -b <main.blend> --python ctl_build.py -- <main.blend> <out.blend>
# 1 Pedal detail (CKPT_Pedal_L1 / L2 / R1 / R2; object, origin, parent, animation, custom props unchanged - mesh data replaced):
#   the pad (M_PedalPad, a curved 8-mm slab 115 mm wide, photo-matched profile kept: rebuilt from the old front / back row points) gets
#   rounded corners in its face plane (12 mm top / 6 mm bottom) and 1.6-mm rounded edges, smooth shading; the chrome toe-brake roll
#   (M_CkMetal, 20 sides) is rebuilt as a 40-side cylinder with 1-mm end chamfers (same radius 17.5 mm / length 115 mm / axis).  Width
#   unchanged: the pads sit 2 mm from the pedal housing.  The brass hubs (CKPT_PedalArm_*, 16 sides) -> 32 sides + 1-mm chamfers.
# 2 UV_TEX (new map) for the set: 4 pedals, 4 hubs, CKPT_ColumnBoot_L / _R, CKPT_YK_TRIM / _APDISC / _TCS _L / _R (16 objects, every slot).
#   Smart UV 66 deg, angle-based, average scale; density x3 on the yoke switch parts (2-3 cm parts seen up close), pack margin 0.003
#   (6 px at 2K).
import bpy, bmesh, sys, os, json, math, time, hashlib, traceback
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras import bmesh_utils
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[0], a[1]
D = bpy.data; R = {'t0': time.strftime('%H:%M:%S'), 'problems': [], 'pedals': {}, 'uv': {}}
SHEET = 2048; TAG = 'ctl_tex r1 2026-11-25'
PEDALS = ['CKPT_Pedal_L1', 'CKPT_Pedal_L2', 'CKPT_Pedal_R1', 'CKPT_Pedal_R2']; HUBS = ['CKPT_PedalArm_L1', 'CKPT_PedalArm_L2', 'CKPT_PedalArm_R1', 'CKPT_PedalArm_R2']
BOOTS = ['CKPT_ColumnBoot_L', 'CKPT_ColumnBoot_R']; YKS = ['CKPT_YK_%s_%s' % (k, s) for s in 'LR' for k in ('TRIM', 'APDISC', 'TCS')]
SET = PEDALS + HUBS + BOOTS + YKS
DENS = {n: 3.0 for n in YKS}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(m.name if m else '' for m in me.materials),
            tuple(sorted(u.name for u in me.uv_layers)), tuple(round(x, 5) for r in o.matrix_world for x in r), o.parent.name if o.parent else '',
            tuple(sorted((k, str(o[k])) for k in o.keys())))
def cylinder_x(bm, r, length, segs, chamfer, mi):
    """closed cylinder along local X centred at the origin, chamfered ends; faces get material index mi"""
    h = length / 2; rings = [(-h, r - chamfer), (-h + chamfer, r), (h - chamfer, r), (h, r - chamfer)]
    vs = [[bm.verts.new((x, rr * math.cos(2 * math.pi * k / segs), rr * math.sin(2 * math.pi * k / segs))) for k in range(segs)] for x, rr in rings]
    out = []
    for i in range(3):
        for k in range(segs):
            f = bm.faces.new((vs[i][k], vs[i][(k + 1) % segs], vs[i + 1][(k + 1) % segs], vs[i + 1][k])); out.append(f)
    out.append(bm.faces.new(list(reversed(vs[0])))); out.append(bm.faces.new(vs[3]))
    for f in out: f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=out)
    for f in out[:3 * segs]: f.smooth = True
    return out
try:
    R['base_md5'] = md5f(MAINF); R['src_md5'] = md5f(D.filepath)
    if R['base_md5'] != R['src_md5']: R['problems'].append('opened file is not the main')
    bpy.context.scene.frame_set(0)
    FP0 = {o.name: fp(o) for o in D.objects if o.library is None}
    # ---------------------------------------------------------------- 1 pedals
    for n in PEDALS:
        o = D.objects[n]; me = o.data
        if me.users != 1: raise RuntimeError(n + ' mesh shared')
        mats = [m.name for m in me.materials]; mi_pad = mats.index('M_PedalPad'); mi_met = mats.index('M_CkMetal')
        bm = bmesh.new(); bm.from_mesh(me)
        v0 = len(bm.verts); f0 = len(bm.faces)
        # profile of the old pad: front (aft-facing, larger y) and back points of each row, sorted bottom -> top
        padv = {v.index: v.co.copy() for f in bm.faces if f.material_index == mi_pad for v in f.verts}
        X1 = max(abs(c.x) for c in padv.values())
        side = [c for c in padv.values() if abs(c.x - X1) < 1e-5]
        side.sort(key=lambda c: c.z)
        rows = []                                                    # pair the points of each row (front / back) by nearest z
        used = set()
        for i, c in enumerate(side):
            if i in used: continue
            j = min((k for k in range(len(side)) if k != i and k not in used), key=lambda k: (side[k] - c).length)
            used |= {i, j}; p, q = (c, side[j]) if c.y > side[j].y else (side[j], c); rows.append((p, q))
        rows.sort(key=lambda pq: pq[0].z)
        F = np.array([[p.y, p.z] for p, q in rows]); B = np.array([[q.y, q.z] for p, q in rows])
        def arc(P): d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return d / d[-1], d[-1]
        tF, LF = arc(F); tB, LB = arc(B)
        R['pedals'][n] = {'rows': len(rows), 'height_front_m': round(float(LF), 4), 'thickness_mm': round(float(np.median(np.linalg.norm(F - B, axis=1))) * 1000, 2)}
        bmesh.ops.delete(bm, geom=list(bm.faces), context='FACES')                # old pad + roll
        for v in list(bm.verts): bm.verts.remove(v)
        RT, RB, NS, NX = 0.012, 0.006, 44, 14
        def prof(P, t_, t): return np.array([np.interp(t, t_, P[:, 0]), np.interp(t, t_, P[:, 1])])
        def halfw(sm):                                              # rounded-rectangle outline in (x, arc length) of the front face
            if sm > LF - RT: d = sm - (LF - RT); return X1 - RT + math.sqrt(max(RT * RT - d * d, 0.0))
            if sm < RB: d = RB - sm; return X1 - RB + math.sqrt(max(RB * RB - d * d, 0.0))
            return X1
        ss = np.unique(np.r_[np.linspace(0, RB, 5), np.linspace(RB, LF - RT, NS - 12), np.linspace(LF - RT, LF, 8)])
        grid = {}
        for side_k, (P, t_) in enumerate(((F, tF), (B, tB))):
            for i, sm in enumerate(ss):
                t = sm / LF; y, z = prof(P, t_, t); hw = max(halfw(sm), 0.0005)
                for k in range(NX):
                    x = -hw + 2 * hw * k / (NX - 1); grid[(side_k, i, k)] = bm.verts.new((x, float(y), float(z)))
        ns = len(ss); faces = []
        for side_k in (0, 1):
            for i in range(ns - 1):
                for k in range(NX - 1):
                    q = [grid[(side_k, i, k)], grid[(side_k, i, k + 1)], grid[(side_k, i + 1, k + 1)], grid[(side_k, i + 1, k)]]
                    faces.append(bm.faces.new(q if side_k == 1 else q[::-1]))
        ring = [(i, 0) for i in range(ns)] + [(ns - 1, k) for k in range(1, NX)] + [(i, NX - 1) for i in range(ns - 2, -1, -1)] + [(0, k) for k in range(NX - 2, 0, -1)]
        for j in range(len(ring)):
            a_, b_ = ring[j], ring[(j + 1) % len(ring)]
            faces.append(bm.faces.new([grid[(0,) + a_], grid[(0,) + b_], grid[(1,) + b_], grid[(1,) + a_]]))
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()                                          # r1b: recalc can leave a thin curved slab inside-out -> signed volume
        vol = sum(f.calc_area() * f.normal.dot(f.calc_center_median()) for f in bm.faces) / 3.0
        if vol < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces)); bm.normal_update()
        R['pedals'][n]['pad_volume_cm3'] = round(abs(vol) * 1e6, 2); R['pedals'][n]['pad_reversed'] = vol < 0
        rim = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(55)]
        bmesh.ops.bevel(bm, geom=rim, offset=0.0016, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        for f in bm.faces: f.material_index = mi_pad; f.smooth = True
        cylinder_x(bm, 0.0175, 0.115, 40, 0.001, mi_met)
        bm.normal_update()
        for e in bm.edges:
            e.smooth = not (len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(40))
        bm.to_mesh(me); me.update()
        bmc = bmesh.new(); bmc.from_mesh(me); bmc.normal_update()
        vol2 = sum(f.calc_area() * f.normal.dot(f.calc_center_median()) for f in bmc.faces if f.material_index == mi_pad) / 3.0; bmc.free()
        R['pedals'][n]['pad_volume_after_cm3'] = round(vol2 * 1e6, 2)
        if vol2 <= 0: R['problems'].append(n + ': pad normals point inward')
        xs2 = [v.co.x for v in me.vertices]
        R['pedals'][n].update({'verts': [v0, len(me.vertices)], 'faces': [f0, len(me.polygons)], 'x_extent': [round(min(xs2), 4), round(max(xs2), 4)]})
        if min(xs2) < -X1 - 1e-4 or max(xs2) > X1 + 1e-4: R['problems'].append(n + ' got wider')
        bmv = bmesh.new(); bmv.from_mesh(me); nm_ = [e for e in bmv.edges if not e.is_manifold]; R['pedals'][n]['non_manifold_edges'] = len(nm_); bmv.free()
    for n in HUBS:
        o = D.objects[n]; me = o.data
        if me.users != 1: raise RuntimeError(n + ' mesh shared')
        co = np.array([v.co[:] for v in me.vertices]); ext = co.max(0) - co.min(0); ax = int(np.argmax(ext)); c = (co.max(0) + co.min(0)) / 2
        rad = float(np.max(np.linalg.norm(np.delete(co - c, ax, axis=1), axis=1)))
        bm = bmesh.new(); mi = 0
        cylinder_x(bm, rad, float(ext[ax]), 32, 0.001, mi)
        if ax != 0:
            rot = Matrix.Rotation(math.pi / 2, 4, 'Z') if ax == 1 else Matrix.Rotation(-math.pi / 2, 4, 'Y')
            bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector(c.tolist()), verts=bm.verts)
        for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(40))
        nv0 = len(me.vertices); bm.to_mesh(me); me.update(); bm.free()
        R['pedals'][n] = {'axis': ax, 'radius': round(rad, 4), 'length': round(float(ext[ax]), 4), 'verts': [nv0, len(me.vertices)]}
    # clearance of the pads to the pedal housings at brake 0 and 15 deg (world, vertex - BVH distance)
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); R['clearance_mm'] = {}
    for s in 'LR':
        box = D.objects['CKPT_PedalBox_' + s]; bt = BVHTree.FromObject(box, dg)
        Mb = box.matrix_world.inverted()
        for n in [p for p in PEDALS if p.endswith('_' + s + '1') or p.endswith('_' + s + '2')]:
            o = D.objects[n]; best = 9.0
            for ang in (0.0, 15.0):
                rot = Matrix.Rotation(math.radians(ang), 4, 'X')
                for v in o.data.vertices:
                    w = o.matrix_world @ (rot @ v.co); loc, nrm, idx, dist = bt.find_nearest(Mb @ w)
                    if dist is not None: best = min(best, dist)
            R['clearance_mm'][n] = round(best * 1000, 2)
    # ---------------------------------------------------------------- 2 UVs
    objs = [D.objects[n] for n in SET]
    for o in objs:
        if o.data.uv_layers.get('UV_TEX') is not None: raise RuntimeError(o.name + ' has UV_TEX')
        if o.data.users > 1: raise RuntimeError(o.name + ' mesh shared')
        uv = o.data.uv_layers.new(name='UV_TEX'); o.data.uv_layers.active = uv
    vl = bpy.context.view_layer
    for x in vl.objects: x.select_set(False)
    for o in objs: o.select_set(True)
    vl.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, correct_aspect=True, margin=0.0)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs:
        fm = DENS.get(o.name, 1.0)
        if fm == 1.0: continue
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); ul = bm.loops.layers.uv['UV_TEX']
        for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
            ls = [l for fc in isl for l in fc.loops]; cx = sum(l[ul].uv.x for l in ls) / len(ls); cy = sum(l[ul].uv.y for l in ls) / len(ls)
            for l in ls: l[ul].uv = (cx + (l[ul].uv.x - cx) * fm, cy + (l[ul].uv.y - cy) * fm)
        bm.to_mesh(me); bm.free()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False,
                            margin_method='FRACTION', margin=0.003, pin=False, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    tot = 0.0
    for o in objs:
        me = o.data; uvl = me.uv_layers['UV_TEX'].data; a3 = 0.0; au = 0.0; nflip = 0
        for p in me.polygons:
            uvs = [uvl[li].uv for li in p.loop_indices]; a3 += p.area; sa = 0.0
            for k in range(1, len(uvs) - 1): sa += abs((uvs[k].x - uvs[0].x) * (uvs[k + 1].y - uvs[0].y) - (uvs[k + 1].x - uvs[0].x) * (uvs[k].y - uvs[0].y)) * 0.5
            au += sa; nflip += sum((uvs[k].x * uvs[(k + 1) % len(uvs)].y - uvs[(k + 1) % len(uvs)].x * uvs[k].y) for k in range(len(uvs))) < 0
        R['uv'][o.name] = {'area_cm2': round(a3 * 1e4, 1), 'px_per_m': round(SHEET * math.sqrt(au / a3), 1) if a3 else None, 'flipped': nflip}
        tot += au; o['tex_set_uv'] = '%s: UV_TEX for texture set CONTROLS (ctl_build.py)' % TAG
    R['uv_used'] = round(tot, 4)
    bpy.context.view_layer.update()
    FP1 = {o.name: fp(o) for o in D.objects if o.library is None}
    ch = sorted(n for n in set(FP0) | set(FP1) if FP0.get(n) != FP1.get(n)); R['changed'] = ch
    if set(ch) - set(SET): R['problems'].append('other objects changed: %r' % sorted(set(ch) - set(SET))[:10])
    for n in SET:   # object level (transform / parent) unchanged
        if FP0[n][5:7] != FP1[n][5:7]: R['problems'].append(n + ': transform / parent changed')
    if not R['problems']:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
        R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True; R['err'] = None
except Exception:
    R['problems'].append(traceback.format_exc()[-3000:]); R['ok'] = False; R['err'] = R['problems'][-1]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str)
print('CTL_BUILD', R.get('ok'), R['problems'][:2])
