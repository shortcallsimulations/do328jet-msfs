# Door-area pass r2 (2026-11-17, the author on the r1 sheet: "door is looking ok however the bottom hinge appears to be too large and it should be
# on both sides" + photos: the open airstair, a video frame of the curved white hinge arm at the step): on top of dr_r1.blend.
#   1. the forward stowed rail's curved hinge arm (pivot WL 2.29 -> the stair stack) 40 % shorter (0.49 -> ~0.29 m) and 20 % narrower
#      (45 -> 36 mm, bow 5 -> 4 cm, the 3 lightening holes scale with it), still from the same pivot / collar; its lower end lands on the
#      stair stack's side plate (checked)
#   2. the aft stowed rail = the forward one mirrored about the stair centre plane (STA 5.48): S-bend, yellow collar, pivot boss and the new
#      arm on both sides (the aft straight tube + its two fittings are replaced; the stair stack is symmetric about 5.48)
#   Only DOOR_MainRailsStowed_L changes (fingerprint check of every other object).  Clash check through the door swing (frames 0-80).
#   blender -b <dr_r1.blend> --python dr_build2.py -- <main.blend> <out.blend> <report.json>
import bpy, bmesh, sys, os, json, time, hashlib, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; MAIN, OUT, REP = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['src_md5'] = md5f(D.filepath); R['main_md5'] = md5f(MAIN)
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(s.material.name if s.material else '' for s in o.material_slots),
            tuple(round(x, 5) for r in o.matrix_world for x in r))
RAIL = 'DOOR_MainRailsStowed_L'
FP0 = {o.name: fp(o) for o in D.objects if o.library is None and o.name != RAIL}
o = D.objects[RAIL]; me = o.data; M = o.matrix_world; Mi = M.inverted(); M3 = M.to_3x3()
if me.users != 1: R['problems'].append('rail mesh shared')
st = D.objects['DOOR_MainStairs_L']; SV = np.array([(st.matrix_world @ v.co)[:] for v in st.data.vertices]); YM = float((SV[:, 1].min() + SV[:, 1].max()) / 2)
R['mirror_sta'] = round(YM, 4)
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
def comps():
    seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; fl = []; seen.add(f.index)
        while stack:
            g = stack.pop(); fl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        vs = {v for g in fl for v in g.verts}; P = np.array([(M @ v.co)[:] for v in vs])
        out.append({'faces': fl, 'verts': vs, 'mat': o.material_slots[fl[0].material_index].material.name, 'lo': P.min(0), 'hi': P.max(0), 'c': P.mean(0)})
    return out
C = comps()
fwd = [c for c in C if c['c'][1] < YM]; aft = [c for c in C if c['c'][1] >= YM]
arm = [c for c in fwd if c['mat'] == 'M_Alu' and c['hi'][2] - c['lo'][2] > 0.3]
if len(arm) != 1: R['problems'].append('forward hinge arm not found (%d)' % len(arm))
R['comps_fwd'] = [(c['mat'], len(c['faces']), np.round(c['lo'], 3).tolist(), np.round(c['hi'], 3).tolist()) for c in fwd]
R['comps_aft_removed'] = [(c['mat'], len(c['faces']), np.round(c['lo'], 3).tolist(), np.round(c['hi'], 3).tolist()) for c in aft]
# ---------------------------------------------------------------- 1. shorter / narrower arm (about its pivot end)
SL, SW = 0.60, 0.80
A = arm[0]; P = np.array([(M @ v.co)[:] for v in A['verts']])
top = P[P[:, 2] > P[:, 2].max() - 0.015].mean(0); bot = P[P[:, 2] < P[:, 2].min() + 0.015].mean(0)
ax = (bot - top) / np.linalg.norm(bot - top); nrm = np.array([0.0, 1.0, 0.0]); pw = np.cross(ax, nrm); pw /= np.linalg.norm(pw)
R['arm_before'] = {'pivot_end': np.round(top, 4).tolist(), 'low_end': np.round(bot, 4).tolist(), 'length_m': round(float(np.linalg.norm(bot - top)), 3),
                   'width_m': round(float(((P - top) @ pw).max() - ((P - top) @ pw).min()), 3)}
for v in A['verts']:
    w = np.array((M @ v.co)[:]); r = w - top; al, pe = r @ ax, r @ pw
    w2 = top + ax * (al * SL) + pw * (pe * SW) + nrm * (r @ nrm)
    v.co = Mi @ Vector(w2.tolist())
P2 = np.array([(M @ v.co)[:] for v in A['verts']]); bot2 = P2[P2[:, 2] < P2[:, 2].min() + 0.015].mean(0)
R['arm_after'] = {'low_end': np.round(bot2, 4).tolist(), 'length_m': round(float(np.linalg.norm(bot2 - top)), 3),
                  'width_m': round(float(((P2 - top) @ pw).max() - ((P2 - top) @ pw).min()), 3)}
# ---------------------------------------------------------------- 2. aft rail = the forward one mirrored about STA YM
bmesh.ops.delete(bm, geom=[f for c in aft for f in c['faces']], context='FACES')
loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.faces.ensure_lookup_table()
src = [f for f in bm.faces]                                             # only the forward rail is left
dup = bmesh.ops.duplicate(bm, geom=src)
nv = [g for g in dup['geom'] if isinstance(g, bmesh.types.BMVert)]; nf = [g for g in dup['geom'] if isinstance(g, bmesh.types.BMFace)]
for v in nv:
    w = M @ v.co; w = Vector((w.x, 2 * YM - w.y, w.z)); v.co = Mi @ w
bmesh.ops.reverse_faces(bm, faces=nf, flip_multires=False)
bm.normal_update()
R['faces'] = {'before': len(me.polygons), 'after': len(bm.faces), 'mirrored': len(nf)}
bm.to_mesh(me); bm.free(); me.update()
o['rail_r4'] = ('door-area pass r2 2026-11-17 (the author: "the bottom hinge appears to be too large and it should be on both sides"): hinge arm '
                '0.6 x length / 0.8 x width about the pivot; aft stowed rail = forward rail mirrored about STA %.3f (S-bend, collar, boss, arm)' % YM)
# ---------------------------------------------------------------- checks
sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
W = np.array([(M @ v.co)[:] for v in me.vertices])
CC = []                                                                  # components again (from the final mesh)
par = list(range(len(me.vertices)))
def f_(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for p in me.polygons:
    vs = list(p.vertices)
    for v in vs[1:]:
        x, y = f_(vs[0]), f_(v)
        if x != y: par[x] = y
grp = {}
for p in me.polygons: grp.setdefault(f_(p.vertices[0]), []).append(p.index)
for fl in grp.values():
    mt = o.material_slots[me.polygons[fl[0]].material_index].material.name; vi = sorted({v for fi in fl for v in me.polygons[fi].vertices})
    CC.append({'mat': mt, 'faces': fl, 'vi': vi, 'arm': mt == 'M_Alu' and (W[vi, 2].max() - W[vi, 2].min()) > 0.15, 'side': 'fwd' if W[vi, 1].mean() < YM else 'aft'})
R['comps_final'] = sorted([(c['side'], c['mat'], len(c['faces'])) for c in CC])
def obj_bvh(ob):
    ev = ob.evaluated_get(dg); m2 = ev.to_mesh(); MW = ob.matrix_world
    b = BVHTree.FromPolygons([MW @ v.co for v in m2.vertices], [list(p.vertices) for p in m2.polygons], epsilon=0.0); ev.to_mesh_clear(); return b
lo_ = W.min(0) - 0.25; hi_ = W.max(0) + 0.25; NEAR = []
for ob in D.objects:
    if ob.type != 'MESH' or ob.name == RAIL or not ob.data.polygons or ob.name.startswith(('CUT', 'COLLISION_', 'REF_', 'INT_EnvOccluder')) or ob.hide_render: continue
    bb = np.array([(ob.matrix_world @ Vector(c))[:] for c in ob.bound_box])
    if (bb.min(0) <= hi_).all() and (bb.max(0) >= lo_).all(): NEAR.append(ob.name)
R['near_objects'] = len(NEAR)
FR = [0, 8, 16, 25, 35, 45, 55, 65, 75, 80]
def moving(ob):
    p = ob
    while p is not None:
        if p.name == 'DOOR_Main_L' or (p.animation_data and p.animation_data.action): return True
        p = p.parent
    return False
STATIC = {}; clash = {}; dmin = {}
for fr in FR:
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); Mf = o.matrix_world
    Pw = [Mf @ v.co for v in me.vertices]
    TB = [(c, BVHTree.FromPolygons(Pw, [list(me.polygons[fi].vertices) for fi in c['faces']], epsilon=0.0)) for c in CC]
    for nme in NEAR:
        ob = D.objects[nme]
        if moving(ob): b = obj_bvh(ob)
        else:
            if nme not in STATIC: STATIC[nme] = obj_bvh(ob)
            b = STATIC[nme]
        for c, tb in TB:
            if tb.overlap(b): clash.setdefault('%s %s %s' % (c['side'], 'arm' if c['arm'] else c['mat'], nme), []).append(fr)
            if fr == 0 and c['side'] == 'aft':
                d = min(b.find_nearest(Pw[v])[3] for v in c['vi'][::3]); k = '%s %s' % ('arm' if c['arm'] else c['mat'], nme)
                dmin[k] = min(dmin.get(k, 9.0), round(d, 4))
sc.frame_set(0)
R['overlaps'] = clash
R['aft_dmin_frame0'] = dict(sorted(dmin.items(), key=lambda kv: kv[1])[:20])
for k, frs in clash.items():
    side, part, nme = k.split(' ', 2)
    if part == 'arm' and nme == 'DOOR_MainStairs_L': continue          # the arm is mounted on the stair stack
    R['problems'].append('rail r4 %s touches %s at frames %s' % (side + ' ' + part, nme, frs))
# the arm's lower end must land on the stair stack (within 5 mm)
sb = obj_bvh(st)
for c in CC:
    if not c['arm']: continue
    low = [Vector(W[v].tolist()) for v in c['vi'] if W[v, 2] < W[c['vi'], 2].min() + 0.02]
    d = min(sb.find_nearest(p)[3] for p in low); R.setdefault('arm_low_end_to_stairs_mm', {})[c['side']] = round(d * 1000, 1)
    if d > 0.005: R['problems'].append('%s arm lower end %.1f mm off the stair stack' % (c['side'], d * 1000))
FP1 = {ob.name: fp(ob) for ob in D.objects if ob.library is None and ob.name != RAIL}
R['untouched_same'] = FP0 == FP1
if not R['untouched_same']: R['problems'].append('objects other than the rail changed')
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
R['out'] = OUT; R['out_md5'] = md5f(OUT); R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(REP, 'w'), indent=1, default=float)
json.dump({'ok': not R['problems'], 'err': None if not R['problems'] else str(R['problems']), 'base_md5': R['main_md5'], 'new_md5': R['out_md5'],
           'note': 'door-area pass r2 = dr_r1 (r1e) + rail hinge arms (dr_build2.py)'}, open(OUT + '.json', 'w'), indent=1)
print('DR_BUILD2_DONE', R['problems'][:5], flush=True)
